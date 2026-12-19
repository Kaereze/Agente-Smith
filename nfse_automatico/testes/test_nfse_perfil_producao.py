"""Perfil "producao": o DPS tem que sair IGUAL ao de uma nota real emitida pelo portal (esquema 1.02, conferida em 10/12/2026).

Só mudam os dados que identificam gente: CNPJ, CPF, nome do hóspede e telefone são inventados (ADR-05).
A série também não é a do portal (70000, faixa do Emissor Web); o teste usa 70000 só para reproduzir o mesmo Id.
"""
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path

import apoio_nfse  # noqa: F401  (põe a raiz do projeto no caminho)
from nfse import dps

XSD = Path(apoio_nfse.RAIZ) / "referencias" / "oficiais" / "xsd_producao_1.02" / "DPS_v1.02.xsd"

ESPERADO = (
    '<DPS xmlns="http://www.sped.fazenda.gov.br/nfse" versao="1.02">'
    '<infDPS Id="DPS' + '4205407' + '2' + '11222333000181' + '70000' + '000000000003060' + '">'
    '<tpAmb>1</tpAmb><dhEmi>2026-12-10T09:53:00-03:00</dhEmi><verAplic>PAINEL-NFSE-0.1</verAplic><serie>70000</serie>'
    '<nDPS>3060</nDPS><dCompet>2026-12-10</dCompet><tpEmit>1</tpEmit><finNFSe>0</finNFSe><cLocEmi>4205407</cLocEmi>'
    '<prest><CNPJ>11222333000181</CNPJ><fone>1199999999</fone><regTrib><opSimpNac>1</opSimpNac><regEspTrib>0</regEspTrib></regTrib></prest>'
    '<toma><CPF>11144477735</CPF><xNome>HOSPEDE FICTICIO DE TESTE</xNome></toma><indDest>0</indDest>'
    '<serv><locPrest><cLocPrestacao>4205407</cLocPrestacao></locPrest><cServ><cTribNac>090101</cTribNac><cNBS>103031100</cNBS>'
    '<xDescServ>DATA DE CHECK-IN : 08/12/2026 DATA DE CHECK-OUT : 09/12/2026 QUANTIDADE DE DIÁRIAS : 1 VALOR DA DIARIA: R$ 143,05 VALOR DO CONSUMO: R$ 13,80</xDescServ>'
    '</cServ></serv><valores><vServPrest><vServ>156.85</vServ></vServPrest><trib><tribMun><tribISSQN>1</tribISSQN><tpRetISSQN>1</tpRetISSQN></tribMun>'
    '<totTrib><pTotTrib><pTotTribFed>11.33</pTotTribFed><pTotTribEst>0.00</pTotTribEst><pTotTribMun>5.00</pTotTribMun></pTotTrib></totTrib></trib></valores>'
    '</infDPS></DPS>'
)


def _dados(**mudancas):
    base = dict(
        prestador_cnpj="11222333000181", cod_municipio="4205407", serie="70000", n_dps=3060,
        dh_emi=datetime(2026, 12, 10, 9, 53, tzinfo=timezone(timedelta(hours=-3))), competencia=date(2026, 12, 10),
        tomador_doc="11144477735", tomador_nome="HOSPEDE FICTICIO DE TESTE",
        descricao=dps.descricao_hospedagem(date(2026, 12, 8), date(2026, 12, 9), 1, "143.05", "13.80"),
        valor=Decimal("156.85"), perfil="producao", prestador_fone="1199999999",
        p_tot_trib_fed=Decimal("11.33"), p_tot_trib_est=Decimal("0.00"), p_tot_trib_mun=Decimal("5.00"),
    )
    base.update(mudancas)
    return dps.DadosDPS(**base)


def test_dps_producao_igual_ao_da_nota_real():
    assert dps.montar_dps(_dados()) == ESPERADO


def test_dps_producao_passa_no_xsd_1_02():
    assert dps.validar_xsd(dps.montar_dps(_dados()), XSD) == []


def test_tp_amb_1_e_barrado_pela_trava():
    import pytest
    from nfse import trava
    with pytest.raises(trava.AmbienteProibido):
        trava.validar_xml_de_teste(dps.montar_dps(_dados()))


def test_descricao_sem_consumo_nao_traz_o_trecho_do_consumo():
    assert "CONSUMO" not in dps.descricao_hospedagem(date(2026, 12, 8), date(2026, 12, 10), 2, "100", "0")


def test_descricao_formata_milhar_em_real():
    assert "R$ 1.234,50" in dps.descricao_hospedagem(date(2026, 12, 8), date(2026, 12, 9), 1, "1234.5")


def test_json_calcula_descricao_e_valor_a_partir_das_datas(tmp_path):
    import json
    arq = tmp_path / "nota.json"
    arq.write_text(json.dumps(dict(
        perfil="producao", prestador_cnpj="11222333000181", cod_municipio="4205407", serie="1", prestador_fone="1199999999",
        p_tot_trib_fed="11.33", p_tot_trib_est="0.00", p_tot_trib_mun="5.00",
        checkin="2026-12-01", checkout="2026-12-04", valor_diaria="250.00", valor_consumo="10.00",
        n_dps="5", dh_emi="2026-12-10T09:53:00-03:00", competencia="2026-12-10")), encoding="utf-8")
    d = dps.de_json(arq)
    assert d.valor == Decimal("760.00")                                   # 3 noites x 250 + 10 de consumo
    assert "QUANTIDADE DE DIÁRIAS : 3" in d.descricao and dps.problemas(d) == []


def test_producao_nao_optante_exige_percentuais_de_tributos():
    achados = dps.problemas(_dados(p_tot_trib_fed=None))
    assert any("p_tot_trib" in a for a in achados)


def test_perfil_teste_continua_igual():
    d = _dados(perfil="teste", p_tot_trib_fed=None, p_tot_trib_est=None, p_tot_trib_mun=None, prestador_fone="", serie="1")
    xml = dps.montar_dps(d)
    assert '<tpAmb>2</tpAmb>' in xml and 'versao="1.01"' in xml and "<IBSCBS>" in xml and "<vTotTrib>" in xml


def _hosp(**campos):
    return dps._hospedagem_do_json(campos)


def test_so_consumo_sem_diarias():
    desc, valor = _hosp(checkin="2026-12-06", checkout="2026-12-09", valor_consumo="45.50")
    assert desc == ("DATA DE CHECK-IN : 06/12/2026 DATA DE CHECK-OUT : 09/12/2026 QUANTIDADE DE DIÁRIAS : 3 "
                    "VALOR DO CONSUMO: R$ 45,50")      # a quantidade fica como informação, sem o valor da diária
    assert str(valor) == "45.50"


def test_so_estacionamento_sem_datas():
    desc, valor = _hosp(valor_estacionamento="60")
    assert desc == "VALOR DO ESTACIONAMENTO: R$ 60,00" and str(valor) == "60.00"


def test_tudo_junto_na_ordem_do_portal():
    desc, valor = _hosp(checkin="2026-12-06", checkout="2026-12-09", valor_diaria="285", valor_consumo="10",
                        valor_estacionamento="30", valor_despesas="5.5")
    assert desc.endswith("QUANTIDADE DE DIÁRIAS : 3 VALOR DA DIARIA: R$ 285,00 VALOR DO CONSUMO: R$ 10,00 "
                         "VALOR DO ESTACIONAMENTO: R$ 30,00 VALOR DAS DESPESAS DE HOSPEDAGEM: R$ 5,50")
    assert str(valor) == "900.50"


def test_diarias_iguais_ao_formato_antigo():
    assert _hosp(checkin="2026-12-08", checkout="2026-12-09", valor_diaria="143.05", valor_consumo="13.80")[0] == \
        dps.descricao_hospedagem(date(2026, 12, 8), date(2026, 12, 9), 1, "143.05", "13.80")


def test_sem_valor_ou_diaria_sem_datas_avisa():
    import pytest
    with pytest.raises(ValueError, match="sem valor"):
        _hosp(checkin="2026-12-06", checkout="2026-12-09")
    with pytest.raises(ValueError, match="quantas diárias"):
        _hosp(valor_diaria="100")
    with pytest.raises(ValueError, match="negativo"):
        _hosp(valor_consumo="-5")
    assert _hosp(descricao="X") is None


def test_dois_apartamentos_mesma_noite():
    desc, valor = _hosp(checkin="2026-12-09", checkout="2026-12-10", valor_diaria="217.35", apartamentos="2", valor_consumo="6.90")
    assert desc == ("DATA DE CHECK-IN : 09/12/2026 DATA DE CHECK-OUT : 10/12/2026 QUANTIDADE DE DIÁRIAS : 1 (2 APT) "
                    "VALOR DA DIARIA: R$ 217,35 VALOR DO CONSUMO: R$ 6,90")
    assert str(valor) == "441.60"
    desc, valor = _hosp(checkin="2026-12-09", checkout="2026-12-10", apartamentos="2", valor_consumo="6.90")
    assert desc.endswith("QUANTIDADE DE DIÁRIAS : 1 (2 APT) VALOR DO CONSUMO: R$ 6,90") and str(valor) == "6.90"


def test_email_do_prestador_entra_entre_o_telefone_e_o_regime_e_passa_no_xsd():
    """A nota real do Rondonópolis (nº 147, 15/12/2026) leva <email> depois de <fone>; sem e-mail a nota fica como era."""
    xml = dps.montar_dps(_dados(prestador_email="contabilidade@exemplo.com.br"))
    assert "<fone>1199999999</fone><email>contabilidade@exemplo.com.br</email><regTrib>" in xml
    assert dps.validar_xsd(xml, XSD) == []
    assert "<email>" not in dps.montar_dps(_dados())


def test_email_do_prestador_invalido_e_barrado():
    erros = dps.problemas(_dados(prestador_email="sem-arroba"))
    assert any("e-mail do prestador" in e for e in erros)


# A descrição da nota real do Rondonópolis (nº 147, 12/12/2026, Emissor Web), letra por letra, com os 3 espaços.
DESCRICAO_REAL_RONDONOPOLIS = ("DATA DE CHECK-IN : 10/12/2026 DATA DE CHECK-OUT : 11/12/2026 QUANTIDADE DE DIÁRIAS : 1   "
                               "DESPESAS DE HOSPEDAGEM: R$ 65,29")


def test_estilo_do_rondonopolis_escreve_a_descricao_igual_a_da_nota_real():
    d = dps.descricao_hospedagem(date(2026, 12, 10), date(2026, 12, 11), 1, "65.29", estilo=dps.ESTILO_DESPESAS)
    assert d == DESCRICAO_REAL_RONDONOPOLIS


def test_estilo_do_rondonopolis_pelo_arquivo_do_hotel_usa_o_total_das_diarias():
    texto, total = dps._hospedagem_do_json({"checkin": "2026-12-10", "checkout": "2026-12-12", "valor_diaria": "65.29",
                                            "apartamentos": "2", "descricao_estilo": "despesas_total"})
    assert total == Decimal("261.16")
    assert texto == ("DATA DE CHECK-IN : 10/12/2026 DATA DE CHECK-OUT : 12/12/2026 QUANTIDADE DE DIÁRIAS : 2 (2 APT)   "
                     "DESPESAS DE HOSPEDAGEM: R$ 261,16")


def test_estilo_do_rondonopolis_mantem_o_consumo_e_sem_estilo_nada_muda():
    com = dps.descricao_hospedagem(date(2026, 12, 10), date(2026, 12, 11), 1, "65.29", "10", estilo=dps.ESTILO_DESPESAS)
    assert com.endswith("DESPESAS DE HOSPEDAGEM: R$ 65,29 VALOR DO CONSUMO: R$ 10,00")
    sem = dps.descricao_hospedagem(date(2026, 12, 10), date(2026, 12, 11), 1, "65.29")
    assert sem.endswith("QUANTIDADE DE DIÁRIAS : 1 VALOR DA DIARIA: R$ 65,29") and "DESPESAS" not in sem
