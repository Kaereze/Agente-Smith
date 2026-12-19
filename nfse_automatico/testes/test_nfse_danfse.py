"""DANFSe em PDF a partir de uma NFS-e INVENTADA (ADR-05: nada de dado real)."""
import pytest

from nfse import danfse

CHAVE = "26116062" + "5" + "11222333000181" + "00" + "0000000000042" + "6" + "11" + "04907716" + "0"
XML = f"""<?xml version="1.0" encoding="utf-8"?>
<NFSe versao="1.01" xmlns="http://www.sped.fazenda.gov.br/nfse"><infNFSe Id="NFS{CHAVE}">
<xLocEmi>Recife</xLocEmi><xLocPrestacao>Recife</xLocPrestacao><nNFSe>7</nNFSe><xLocIncid>Recife</xLocIncid>
<xTribNac>Hospedagem</xTribNac><ambGer>2</ambGer><cStat>100</cStat><dhProc>2026-11-09T16:31:36-03:00</dhProc>
<emit><CNPJ>11222333000181</CNPJ><IM>123</IM><xNome>HOTEL EXEMPLO LTDA</xNome>
<enderNac><xLgr>RUA A</xLgr><nro>1</nro><xBairro>CENTRO</xBairro><cMun>2611606</cMun><UF>PE</UF><CEP>50000000</CEP></enderNac></emit>
<valores><vBC>750.00</vBC><pAliqAplic>5.00</pAliqAplic><vISSQN>37.50</vISSQN><vLiq>750.00</vLiq></valores>
<DPS><infDPS Id="DPS1"><tpAmb>2</tpAmb><dhEmi>2026-11-09T16:29:37-03:00</dhEmi><serie>1</serie><nDPS>5</nDPS><dCompet>2026-11-09</dCompet>
<tpEmit>1</tpEmit><finNFSe>0</finNFSe><prest><regTrib><opSimpNac>1</opSimpNac></regTrib></prest>
{{TOMADOR}}
<serv><cServ><cTribNac>090101</cTribNac><cTribMun>501</cTribMun><cNBS>103031100</cNBS><xDescServ>HOSPEDAGEM TESTE</xDescServ></cServ></serv>
<valores><vServPrest><vServ>750.00</vServ></vServPrest><trib><tribMun><tribISSQN>1</tribISSQN><tpRetISSQN>1</tpRetISSQN></tribMun></trib></valores>
</infDPS></DPS></infNFSe></NFSe>"""
TOMADOR = "<toma><CPF>11144477735</CPF><xNome>MARCOS EXEMPLO</xNome></toma>"


def _xml(tmp_path, tomador=""):
    caminho = tmp_path / "nota.xml"
    caminho.write_text(XML.replace("{TOMADOR}", tomador), encoding="utf-8")
    return caminho


def test_le_os_campos_do_xml(tmp_path):
    d = danfse.dados_da_nfse(_xml(tmp_path, TOMADOR))
    assert d["n_nfse"] == "7" and d["prest"]["doc"] == "11.222.333/0001-81" and d["v_serv"] == "R$ 750,00"
    assert d["tomador"] and d["toma"]["doc"] == "111.444.777-35" and d["aliq_issqn"] == "5,00 %"
    assert d["nbs"] == "1.0303.11.00" and d["c_trib"] == "09.01.01 / 501" and d["prest"]["fone"] == "-"
    assert d["amb"] == "2" and d["chave"] == CHAVE


def test_gera_pdf_de_uma_pagina_com_e_sem_tomador(tmp_path):
    for tomador in (TOMADOR, ""):
        pdf = tmp_path / "danfse.pdf"
        danfse.gerar_pdf(_xml(tmp_path, tomador), pdf)
        dados = pdf.read_bytes()
        assert dados.startswith(b"%PDF") and dados.count(b"/Type /Page\n") + dados.count(b"/Type /Page ") >= 1


def test_dados_do_hotel_para_a_previa_nao_levam_nada_do_hospede(tmp_path):
    d = danfse.dados_do_hotel(_xml(tmp_path, TOMADOR))
    assert d["cnpj"] == "11222333000181" and d["nome"] == "HOTEL EXEMPLO LTDA" and d["aliq_issqn"] == "5.00"
    assert d["mun"] == "Recife / PE" and d["end"] == "RUA A, 1, CENTRO" and d["x_trib_nac"] == "Hospedagem" and d["cod_trib_nac"] == "090101"
    tudo = " ".join(d.values())
    assert "MARCOS" not in tudo and "111444" not in tudo and "111.444" not in tudo and "750" not in tudo


def test_formatos_como_no_danfse_oficial():
    assert danfse._fone("4898184588") == "(48) 9818-4588" and danfse._fone("48998184588") == "(48) 99818-4588"
    assert danfse._ibge("4205407") == "42.05407" and danfse._cep("88010530") == "88.010-530"
    assert danfse._mun_uf("4207007") == "Içara / SC" and danfse._pct("2.5") == "2,50 %"


def test_sem_ibs_cbs_mostra_traco_e_xml_de_producao(tmp_path):
    prod = XML.replace("<ambGer>2</ambGer>", "<ambGer>2</ambGer>").replace("<tpAmb>2</tpAmb>", "<tpAmb>1</tpAmb>")
    caminho = tmp_path / "prod.xml"
    caminho.write_text(prod.replace("{TOMADOR}", ""), encoding="utf-8")
    d = danfse.dados_da_nfse(caminho)
    assert d["amb"] == "1" and not d["tomador"] and d["ibs"] is False and d["cst_class"] == "- / -"
    assert d["destinatario"].endswith("NÃO IDENTIFICADO NA NFS-e") and d["total_ibscbs"] == "R$ 0,00"


def test_xml_que_nao_e_nfse_e_recusado(tmp_path):
    ruim = tmp_path / "x.xml"
    ruim.write_text("<a/>", encoding="utf-8")
    with pytest.raises(ValueError):
        danfse.dados_da_nfse(ruim)
