"""Identificador por pedido: o mesmo pedido (e a mesma nota dentro dele) não vira duas notas. Governo trocado por dublê, dados inventados."""
import json
from pathlib import Path

import apoio_nfse  # noqa: F401
from apoio_nfse import SENHA_TESTE, fabricar_pfx
from test_nfse_nota_real import Duble
from test_nfse_tela import FORM
from test_nfse_tela_emissao import pc  # noqa: F401  (fixture)

from nfse import certificado, registro, tela, trava

FICHA = json.loads((Path(__file__).resolve().parents[1] / "nfse" / "nota_vela_branca.json").read_text(encoding="utf-8"))
CHAVE_DO_PEDIDO = "Solicitação Nota Fiscal (VELA BRANCA) (respostas) | 16/12/2026 10:00:00 | fulano@exemplo.com#0"
NOTA = {**FORM, "hotel": "vela_branca", "checkin": "2026-12-10", "checkout": "2026-12-11", "diarias": "1", "apartamentos": "1",
        "valor_diaria": "212.80", "valor_consumo": "", "valor_estacionamento": "", "valor_despesas": "", "valor_total_diarias": "",
        "descricao_manual": ""}


def _servidor(pc, monkeypatch):  # noqa: F811
    monkeypatch.setattr(trava, "ARQ_LIBERACAO", pc / "producao_liberada.json")
    antes = json.loads((pc / "producao_liberada.json").read_text(encoding="utf-8"))["cnpjs"]
    (pc / "producao_liberada.json").write_text(json.dumps({"cnpjs": antes + [FICHA["prestador_cnpj"]]}), encoding="utf-8")
    fabricar_pfx(pc / "VELA BRANCA.p12", cnpj=FICHA["prestador_cnpj"])
    (pc / "vela_branca.json").write_text(json.dumps({**FICHA, "certificado": "VELA BRANCA.p12"}), encoding="utf-8")
    s = tela.criar_servidor(0, pc / "nota.json", raiz=pc, outros={"vela_branca": pc / "vela_branca.json"})
    tela.ligar_emissao(s, certificado.carregar(str(pc / "hotel.pfx"), SENHA_TESTE))
    tela.ligar_outros(s, pc / "hotel.pfx", [SENHA_TESTE])
    Duble.feitos = []
    return s


def _posts():
    return [m for m, _ in Duble.feitos].count("POST")


def test_o_mesmo_pedido_nao_vira_duas_notas(pc, monkeypatch):  # noqa: F811
    s = _servidor(pc, monkeypatch)
    try:
        primeira = tela.emitir({**NOTA, "pedido_id": CHAVE_DO_PEDIDO}, s)
        assert primeira["emitida"], primeira["relatorio"]
        segunda = tela.emitir({**NOTA, "pedido_id": CHAVE_DO_PEDIDO}, s)
        assert segunda["emitida"] is False and segunda["ja_emitida"] is True and segunda["chave"] == primeira["chave"]
        assert "já virou a nota" in segunda["relatorio"]
        assert _posts() == 1                                   # a segunda nem foi ao governo
    finally:
        s.server_close()


def test_outra_nota_do_mesmo_pedido_ou_outro_pedido_sai(pc, monkeypatch):  # noqa: F811
    s = _servidor(pc, monkeypatch)
    try:
        assert tela.emitir({**NOTA, "pedido_id": CHAVE_DO_PEDIDO}, s)["emitida"]
        assert tela.emitir({**NOTA, "valor_diaria": "99.00", "pedido_id": CHAVE_DO_PEDIDO + "#1"}, s)["emitida"]
        assert tela.emitir({**NOTA, "valor_diaria": "98.00", "pedido_id": "outro pedido"}, s)["emitida"]
        assert _posts() == 3
    finally:
        s.server_close()


def test_nota_cancelada_libera_o_pedido(pc, monkeypatch):  # noqa: F811
    s = _servidor(pc, monkeypatch)
    try:
        chave = tela.emitir({**NOTA, "pedido_id": CHAVE_DO_PEDIDO}, s)["chave"]
        pasta = pc / registro.PASTA_REAL
        (pasta / registro.ARQ_CANCELAMENTO.format(chave=chave)).write_text("{}", encoding="utf-8")
        assert registro.pedido_ja_emitido(CHAVE_DO_PEDIDO, pasta) is None
    finally:
        s.server_close()


def test_sem_identificador_tudo_funciona_como_antes(pc, monkeypatch):  # noqa: F811
    s = _servidor(pc, monkeypatch)
    try:
        assert tela.emitir(NOTA, s)["emitida"]
        assert not (pc / registro.PASTA_REAL / registro.ARQ_PEDIDOS).exists()
    finally:
        s.server_close()


def test_identificador_estranho_ou_enorme_nao_quebra():
    assert registro.id_de_pedido_valido("  a\x00b \n c ") == "a b c"
    assert registro.id_de_pedido_valido("") == ""
    longo = registro.id_de_pedido_valido("x" * 500)
    assert longo.startswith("h:") and len(longo) < 60
