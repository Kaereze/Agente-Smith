"""Boa Viagem (Recife) de ponta a ponta: o arquivo REAL do hotel (nfse/nota_boa_viagem.json), um certificado de teste com o CNPJ dele e o
governo trocado por dublê. Dados do hóspede inventados (ADR-05)."""
import json
from pathlib import Path

import apoio_nfse  # noqa: F401
from apoio_nfse import SENHA_TESTE, fabricar_pfx
from test_nfse_nota_real import Duble
from test_nfse_tela import FORM
from test_nfse_tela_emissao import pc  # noqa: F401  (fixture)

from nfse import cadastro, certificado, tela, trava

ARQUIVO = Path(__file__).resolve().parents[1] / "nfse" / "nota_boa_viagem.json"
FICHA = json.loads(ARQUIVO.read_text(encoding="utf-8"))
HOSPEDAGEM = {**FORM, "hotel": "boa_viagem", "checkin": "2026-12-10", "checkout": "2026-12-11", "diarias": "1", "apartamentos": "1",
              "valor_diaria": "238.00", "valor_consumo": "", "valor_estacionamento": "", "valor_despesas": "", "valor_total_diarias": "",
              "descricao_manual": ""}


def _liberar(pc, monkeypatch):  # noqa: F811
    monkeypatch.setattr(trava, "ARQ_LIBERACAO", pc / "producao_liberada.json")
    antes = json.loads((pc / "producao_liberada.json").read_text(encoding="utf-8"))["cnpjs"]
    (pc / "producao_liberada.json").write_text(json.dumps({"cnpjs": antes + [FICHA["prestador_cnpj"]]}), encoding="utf-8")


def test_a_ficha_da_boa_viagem_bate_com_a_nota_808_e_esta_liberada():
    assert FICHA["perfil"] == "producao" and FICHA["nome_hotel"] == "Boa Viagem"
    assert FICHA["email_envio"] == "notafiscal@redeandradeboaviagem.com.br"
    assert (FICHA["prestador_cnpj"], FICHA["prestador_im"], FICHA["cod_municipio"]) == ("57727966000142", "8574294", "2611606")
    assert (FICHA["op_simp_nac"], FICHA["reg_esp_trib"], FICHA["cod_trib_mun"], FICHA["cod_trib_nac"]) == (1, 0, "501", "090101")
    assert (FICHA["p_tot_trib_fed"], FICHA["p_tot_trib_est"], FICHA["p_tot_trib_mun"]) == ("11.33", "0.00", "5.00")
    liberados = json.loads((ARQUIVO.parent / "producao_hoteis.json").read_text(encoding="utf-8"))["cnpjs"]
    assert FICHA["prestador_cnpj"] in liberados


def test_o_hotel_aparece_na_lista_de_hoteis():
    assert cadastro.arquivos()["boa_viagem"] == ARQUIVO


def test_emite_a_nota_da_boa_viagem_com_o_certificado_dele(pc, monkeypatch):  # noqa: F811
    _liberar(pc, monkeypatch)
    fabricar_pfx(pc / "BOA VIAGEM.p12", cnpj=FICHA["prestador_cnpj"])
    (pc / "boa_viagem.json").write_text(json.dumps(FICHA), encoding="utf-8")
    s = tela.criar_servidor(0, pc / "nota.json", raiz=pc, outros={"boa_viagem": pc / "boa_viagem.json"})
    try:
        tela.ligar_emissao(s, certificado.carregar(str(pc / "hotel.pfx"), SENHA_TESTE))
        ligados = tela.ligar_outros(s, pc / "hotel.pfx", [SENHA_TESTE])
        assert [i for i, _ in ligados] == ["boa_viagem"], s.motivos
        Duble.feitos = []
        r = tela.emitir(HOSPEDAGEM, s)
        assert r["emitida"], r["relatorio"]
        assert any(m == "POST" for m, _ in Duble.feitos)
    finally:
        s.server_close()
