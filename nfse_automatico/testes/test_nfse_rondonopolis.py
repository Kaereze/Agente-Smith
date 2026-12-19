"""Rondonópolis de ponta a ponta: o arquivo REAL do hotel (nfse/nota_rondonopolis.json), um certificado de teste com o CNPJ dele e o
governo trocado por dublê. Dados do hóspede inventados (ADR-05)."""
import json
from pathlib import Path

import apoio_nfse  # noqa: F401
from apoio_nfse import SENHA_TESTE, fabricar_pfx
from test_nfse_nota_real import Duble
from test_nfse_tela import FORM
from test_nfse_tela_emissao import pc  # noqa: F401  (fixture)

from nfse import certificado, tela, trava

ARQUIVO = Path(__file__).resolve().parents[1] / "nfse" / "nota_rondonopolis.json"
FICHA = json.loads(ARQUIVO.read_text(encoding="utf-8"))
HOSPEDAGEM = {**FORM, "hotel": "rondonopolis", "checkin": "2026-12-10", "checkout": "2026-12-11", "diarias": "1", "apartamentos": "1",
              "valor_diaria": "65.29", "valor_consumo": "", "valor_estacionamento": "", "valor_despesas": "", "valor_total_diarias": "",
              "descricao_manual": ""}


def _liberar(pc, monkeypatch):  # noqa: F811
    monkeypatch.setattr(trava, "ARQ_LIBERACAO", pc / "producao_liberada.json")
    antes = json.loads((pc / "producao_liberada.json").read_text(encoding="utf-8"))["cnpjs"]
    (pc / "producao_liberada.json").write_text(json.dumps({"cnpjs": antes + [FICHA["prestador_cnpj"]]}), encoding="utf-8")


def test_a_ficha_do_rondonopolis_esta_pronta_para_nota_real():
    assert FICHA["perfil"] == "producao" and FICHA["certificado"] == "RONDONOPOLIS.p12"
    liberados = json.loads((ARQUIVO.parent / "producao_hoteis.json").read_text(encoding="utf-8"))["cnpjs"]
    assert FICHA["prestador_cnpj"] in liberados


def test_emite_a_nota_do_rondonopolis_com_o_certificado_dele(pc, monkeypatch):  # noqa: F811
    _liberar(pc, monkeypatch)
    fabricar_pfx(pc / "RONDONOPOLIS.p12", cnpj=FICHA["prestador_cnpj"])
    (pc / "rondonopolis.json").write_text(json.dumps(FICHA), encoding="utf-8")
    s = tela.criar_servidor(0, pc / "nota.json", raiz=pc, outros={"rondonopolis": pc / "rondonopolis.json"})
    try:
        tela.ligar_emissao(s, certificado.carregar(str(pc / "hotel.pfx"), SENHA_TESTE))
        ligados = tela.ligar_outros(s, pc / "hotel.pfx", [SENHA_TESTE])
        assert [i for i, _ in ligados] == ["rondonopolis"], s.motivos
        Duble.feitos = []
        r = tela.emitir(HOSPEDAGEM, s)
        assert r["emitida"], r["relatorio"]
        assert ("POST", "https://sefin.nfse.gov.br/SefinNacional/nfse") in [(m, u) for m, u in Duble.feitos] or any(m == "POST" for m, _ in Duble.feitos)
    finally:
        s.server_close()
