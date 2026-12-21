"""Vela Branca, Terra Brasil, São Francisco, Comfort, Jangadeiro, Casa Blanca e Braz (ADR-19): ficha REAL de cada um, certificado de teste com o CNPJ
dele e governo trocado por dublê. Dados do hóspede inventados (ADR-05)."""
import json
from pathlib import Path

import apoio_nfse  # noqa: F401
import pytest
from apoio_nfse import SENHA_TESTE, fabricar_pfx
from test_nfse_nota_real import Duble
from test_nfse_tela import FORM
from test_nfse_tela_emissao import pc  # noqa: F401  (fixture)

from nfse import cadastro, certificado, tela, trava

PASTA = Path(__file__).resolve().parents[1] / "nfse"
LIBERADOS = ["vela_branca", "terra_brasil", "sao_francisco", "comfort", "jangadeiro", "casa_blanca", "braz"]
DA_PLANILHA = ["lagoa", "palmas", "jeri", "coimbra"]   # ADR-20: liberados sem nota real para copiar
DA_PLANILHA += ["aquarius", "aracaju", "atlantico", "baia_dos_corais", "barravento", "bello_mare", "biton", "calamarina", "campo_grande", "canada", "criciuma", "cwb", "frota", "galeao", "guaira", "gv_center", "ideal", "lapa", "lg_inn", "maua_express", "mercado", "mirante", "navegantes_bps", "onda_mar", "palace", "pampulha", "piratininga", "porto_center", "porto_mar", "porto_praia", "real", "renascenca", "rio_branco", "royal", "royal_criciuma", "san_martin", "slz", "vernon"]   # ADR-21 (Costa Norte, Center Premium, Navegantes e TM ficaram em teste)


def _ficha(id_):
    return json.loads((PASTA / f"nota_{id_}.json").read_text(encoding="utf-8"))


def _hospedagem(id_):
    return {**FORM, "hotel": id_, "checkin": "2026-12-10", "checkout": "2026-12-11", "diarias": "1", "apartamentos": "1",
            "valor_diaria": "212.80", "valor_consumo": "", "valor_estacionamento": "", "valor_despesas": "", "valor_total_diarias": "",
            "descricao_manual": ""}


@pytest.mark.parametrize("id_", LIBERADOS + DA_PLANILHA)
def test_a_ficha_esta_pronta_para_nota_real_e_o_hotel_aparece_na_lista(id_):
    f = _ficha(id_)
    assert f["perfil"] == "producao" and f["email_envio"].startswith("notafiscal@")
    assert f["serie"] == "1" and f["cod_trib_nac"] == "090101" and f["nbs"] == "103031100" and f["c_class_trib"] == ""
    liberados = json.loads((PASTA / "producao_hoteis.json").read_text(encoding="utf-8"))["cnpjs"]
    assert f["prestador_cnpj"] in liberados
    assert cadastro.arquivos()[id_] == PASTA / f"nota_{id_}.json"


def test_dados_tirados_das_notas_reais():
    vb, tb, sf, cf, jg, cb, bz = (_ficha(i) for i in LIBERADOS)
    assert (vb["prestador_cnpj"], vb["prestador_im"], vb["cod_municipio"], vb["cod_trib_mun"], vb["op_simp_nac"]) == ("52959925000168", "8197830", "2611606", "501", 1)
    assert (tb["prestador_cnpj"], tb["cod_municipio"], tb["cod_trib_mun"], tb["op_simp_nac"], tb["reg_ap_trib_sn"], tb["p_tot_trib_sn"], tb["descricao_estilo"]) == (
        "59972188000182", "2925303", "", 3, 1, "2.00", "despesas_total")
    assert (sf["prestador_cnpj"], sf["cod_municipio"], sf["cod_trib_mun"], sf["op_simp_nac"]) == ("52830017000170", "4106902", "", 1)
    assert (cf["prestador_cnpj"], cf["cod_municipio"], cf["cod_trib_mun"], cf["op_simp_nac"]) == ("43792121000126", "2408102", "", 1)
    assert (jg["prestador_cnpj"], jg["cod_municipio"], jg["cod_trib_mun"], jg["op_simp_nac"], jg["p_tot_trib_sn"]) == ("59960995000185", "2800308", "", 3, "2.00")
    assert (cb["prestador_cnpj"], cb["prestador_im"], cb["cod_municipio"], cb["cod_trib_mun"]) == ("53440771000166", "", "2304400", "001")   # sem IM: o governo recusou com E0120 em 19/12/2026
    assert (bz["prestador_cnpj"], bz["prestador_im"], bz["cod_municipio"], bz["cod_trib_mun"], bz["op_simp_nac"]) == ("39265789000148", "8883583", "4106902", "", 1)
    for f in (vb, sf, cf, bz):
        assert (f["p_tot_trib_fed"], f["p_tot_trib_est"], f["p_tot_trib_mun"]) == ("11.33", "0.00", "5.00")


@pytest.mark.parametrize("id_", LIBERADOS + DA_PLANILHA)
def test_emite_a_nota_com_o_certificado_do_hotel(id_, pc, monkeypatch):  # noqa: F811
    f = _ficha(id_)
    monkeypatch.setattr(trava, "ARQ_LIBERACAO", pc / "producao_liberada.json")
    antes = json.loads((pc / "producao_liberada.json").read_text(encoding="utf-8"))["cnpjs"]
    (pc / "producao_liberada.json").write_text(json.dumps({"cnpjs": antes + [f["prestador_cnpj"]]}), encoding="utf-8")
    fabricar_pfx(pc / f["certificado"].replace(".pfx", ".p12"), cnpj=f["prestador_cnpj"])
    (pc / f"{id_}.json").write_text(json.dumps({**f, "certificado": f["certificado"].replace(".pfx", ".p12")}), encoding="utf-8")
    s = tela.criar_servidor(0, pc / "nota.json", raiz=pc, outros={id_: pc / f"{id_}.json"})
    try:
        tela.ligar_emissao(s, certificado.carregar(str(pc / "hotel.pfx"), SENHA_TESTE))
        ligados = tela.ligar_outros(s, pc / "hotel.pfx", [SENHA_TESTE])
        assert [i for i, _ in ligados] == [id_], s.motivos
        Duble.feitos = []
        r = tela.emitir(_hospedagem(id_), s)
        assert r["emitida"], r["relatorio"]
        assert any(m == "POST" for m, _ in Duble.feitos)
    finally:
        s.server_close()


def test_braz_escreve_a_descricao_como_na_nota_real_674():
    """Nota real 674 (16/12/2026): sem espaço antes dos dois pontos, diárias com 2 dígitos, "VALOR DE DIARIA: R$175,57"."""
    from nfse import dps
    d = dps.de_dict({**_ficha("braz"), "tomador_doc": "11144477735", "tomador_nome": "HOSPEDE FICTICIO", "n_dps": "643",
                     "checkin": "2026-12-15", "checkout": "2026-12-16", "diarias": "1", "apartamentos": "1", "valor_diaria": "175.57",
                     "dh_emi": "2026-12-16T10:22:00-03:00", "competencia": "2026-12-16"})
    assert d.descricao == "DATA DE CHECK-IN: 15/12/2026 DATA DE CHECK-OUT: 16/12/2026 QUANTIDADE DE DIÁRIAS: 01 VALOR DE DIARIA: R$175,57"
    assert str(d.valor) == "175.57"
    # texto escrito à mão na tela também sai no estilo; os outros hotéis continuam como sempre
    assert dps.no_estilo_do_hotel("DATA DE CHECK-IN : 01/12/2026 QUANTIDADE DE DIÁRIAS : 3 VALOR DO CONSUMO: R$ 10,00", "braz") == \
        "DATA DE CHECK-IN: 01/12/2026 QUANTIDADE DE DIÁRIAS: 03 VALOR DO CONSUMO: R$10,00"
    assert dps.no_estilo_do_hotel("QUANTIDADE DE DIÁRIAS : 3 VALOR DA DIARIA: R$ 10,00", "") == "QUANTIDADE DE DIÁRIAS : 3 VALOR DA DIARIA: R$ 10,00"
    assert _ficha("sao_francisco").get("descricao_estilo", "") == ""


def test_a_aba_cecomtur_e_o_hotel_de_florianopolis():
    """A aba padrão (onde caem os pedidos do formulário do Cecomtur) é o hotel de verdade, não o antigo piloto de teste."""
    ficha = cadastro.ficha(cadastro.arquivos()[cadastro.PADRAO])
    assert ficha["cod_municipio"] == "4205407" and ficha["certificado"] == "CECOMTUR - RF.pfx"
    assert "rf_cecom" not in cadastro.arquivos()
