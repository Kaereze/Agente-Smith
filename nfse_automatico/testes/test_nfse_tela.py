"""Tela de conferência (localhost): só confere, só aceita pedidos do próprio PC e não troca os dados do hotel. Dados inventados."""
import http.client
import json
import re
import threading
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace

import apoio_nfse  # noqa: F401
import pytest

from nfse import dps, registro, tela

BASE = {
    "perfil": "producao", "prestador_cnpj": "11222333000181", "prestador_fone": "1199999999", "cod_municipio": "4205407",
    "serie": "1", "cod_trib_nac": "090101", "nbs": "103031100", "op_simp_nac": 1, "reg_esp_trib": 0,
    "p_tot_trib_fed": "11.33", "p_tot_trib_est": "0.00", "p_tot_trib_mun": "5.00",
    "n_dps": "7", "dh_emi": "2026-12-10T09:53:00-03:00", "competencia": "2026-12-10",
}
FORM = {"tomador_doc": "111.444.777-35", "tomador_nome": "HOSPEDE FICTICIO", "checkin": "2026-12-08", "checkout": "2026-12-09",
        "diarias": "auto", "valor_diaria": "143.05", "valor_consumo": "13.80"}


@pytest.fixture
def base(tmp_path):
    arq = tmp_path / "nota.json"
    arq.write_text(json.dumps(BASE), encoding="utf-8")
    return arq


@pytest.fixture
def servidor(base, tmp_path):
    s = tela.criar_servidor(0, base, raiz=tmp_path)
    t = threading.Thread(target=s.serve_forever, daemon=True)
    t.start()
    yield s
    s.shutdown()
    s.server_close()


def _pedir(servidor, metodo, caminho, corpo=None, host=None, origem=None):
    porta = servidor.server_address[1]
    c = http.client.HTTPConnection("127.0.0.1", porta, timeout=10)
    cab = {"Host": host or f"127.0.0.1:{porta}"}
    dados = None
    if corpo is not None:
        dados = json.dumps(corpo).encode()
        cab["Content-Type"] = "application/json"
    if origem:
        cab["Origin"] = origem
    c.request(metodo, caminho, body=dados, headers=cab)
    r = c.getresponse()
    return r.status, r.read()


def test_conferir_monta_dps_valido_igual_ao_robo(base):
    r = tela.conferir(FORM, base)
    assert r["ok"], r
    assert r["valor"] == "156.85" and "VALOR DO CONSUMO: R$ 13,80" in r["descricao"]
    assert "<CPF>11144477735</CPF>" in r["xml"] and r["xsd"] == "DPS_v1.02.xsd"


def test_rascunho_editado_a_mao_vale_como_descricao(base):
    # só consumo, digitado no rascunho a partir do comprovante recebido por e-mail: a descrição é a escrita à mão
    manual = "DATA DE CHECK-IN : 08/12/2026 DATA DE CHECK-OUT : 09/12/2026 QUANTIDADE DE DIÁRIAS : 1 VALOR DO CONSUMO: R$ 13,80"
    r = tela.conferir({**FORM, "valor_diaria": "", "descricao_manual": manual}, base)
    assert r["ok"], r
    assert r["descricao"] == manual and r["valor"] == "13.80"


def test_sem_texto_manual_a_descricao_segue_os_campos(base):
    r = tela.conferir({**FORM, "descricao_manual": "  "}, base)
    assert r["ok"] and "VALOR DA DIARIA: R$ 143,05" in r["descricao"]


def test_rotulo_sem_valor_no_rascunho_barra_a_nota(base):
    manual = "DATA DE CHECK-IN : 08/12/2026 DATA DE CHECK-OUT : 09/12/2026 QUANTIDADE DE DIÁRIAS : 1 VALOR DO CONSUMO:"
    r = tela.conferir({**FORM, "descricao_manual": manual}, base)
    assert not r["ok"] and any("VALOR DO CONSUMO:" in p and "sem valor" in p for p in r["problemas"])
    meio = "VALOR DO CONSUMO: VALOR DO ESTACIONAMENTO: R$ 25,00 QUANTIDADE DE DIÁRIAS : 1"
    r2 = tela.conferir({**FORM, "descricao_manual": meio}, base)
    assert not r2["ok"] and len([p for p in r2["problemas"] if "sem valor" in p]) == 1


def test_valor_sem_cifrao_no_rascunho_barra_a_nota(base):
    r = tela.conferir({**FORM, "descricao_manual": "QUANTIDADE DE DIÁRIAS : 1 VALOR DO CONSUMO: 12"}, base)
    assert not r["ok"] and any("sem R$" in p for p in r["problemas"])
    ok = tela.conferir({**FORM, "descricao_manual": "HOSPEDAGEM DO GRUPO QUANTIDADE DE DIÁRIAS : 1 VALOR DO CONSUMO: R$ 12,00"}, base)
    assert ok["ok"], ok


def test_formulario_nao_troca_dados_do_hotel(base):
    r = tela.conferir({**FORM, "prestador_cnpj": "99999999000100", "perfil": "teste", "p_tot_trib_fed": "0"}, base)
    assert "<CNPJ>11222333000181</CNPJ>" in r["xml"] and "<pTotTribFed>11.33</pTotTribFed>" in r["xml"] and r["perfil"] == "producao"


def test_endereco_do_tomador_entra_no_xml_e_passa_no_xsd(base):
    end = {"tomador_cep": "88010-530", "tomador_cmun": "4205407", "tomador_logradouro": "RUA EXEMPLO", "tomador_numero": "10",
           "tomador_bairro": "CENTRO"}
    r = tela.conferir({**FORM, **end}, base)
    assert r["ok"], r
    assert ("<toma><CPF>11144477735</CPF><xNome>HOSPEDE FICTICIO</xNome><end><endNac><cMun>4205407</cMun><CEP>88010530</CEP></endNac>"
            "<xLgr>RUA EXEMPLO</xLgr><nro>10</nro><xBairro>CENTRO</xBairro></end></toma>") in r["xml"]


def test_endereco_incompleto_avisa(base):
    r = tela.conferir({**FORM, "tomador_cep": "88010530"}, base)
    assert not r["ok"] and any("município" in p for p in r["problemas"]) and any("logradouro" in p for p in r["problemas"])


def test_cpf_invalido_e_diaria_sem_datas_avisam(base):
    assert not tela.conferir({**FORM, "tomador_doc": "123.456.789-00"}, base)["ok"]
    empresa = {**FORM, "tomador_doc": "11.222.333/0001-81", "tomador_nome": "EMPRESA FICTICIA LTDA"}
    assert tela.ENDERECO_DE_CNPJ in tela.conferir(empresa, base)["problemas"]                 # CNPJ sem endereço não passa
    end = {"tomador_cep": "88010-530", "tomador_cmun": "4205407", "tomador_logradouro": "RUA EXEMPLO", "tomador_numero": "10", "tomador_bairro": "CENTRO"}
    assert tela.conferir({**empresa, **end}, base)["ok"]
    r = tela.conferir({**FORM, "checkin": ""}, base)
    assert not r["ok"] and "quantas diárias" in r["problemas"][0]
    assert tela.conferir({**FORM, "checkin": "", "diarias": "1"}, base)["ok"]          # com o número de diárias, passa


def test_total_de_diarias_da_reserva_vale_quando_a_divisao_tem_centavo(base):
    form = {**FORM, "checkin": "2026-12-08", "checkout": "2026-12-10", "diarias": "2", "valor_diaria": "172.13",
            "valor_consumo": "", "valor_total_diarias": "344.25"}
    r = tela.conferir(form, base)
    assert r["ok"], r
    assert r["valor"] == "344.25" and "QUANTIDADE DE DIÁRIAS : 2 VALOR DA DIARIA: R$ 172,13" in r["descricao"]
    # total da reserva longe demais da conta (mais de 1 centavo por noite): ignora e usa noites × diária
    assert tela.conferir({**form, "valor_total_diarias": "300.00"}, base)["valor"] == "344.26"


def test_valor_errado_nao_derruba_a_tela(base):
    r = tela.conferir({**FORM, "valor_diaria": "abc"}, base)
    assert not r["ok"] and r["problemas"]


def test_pagina_e_base_pelo_servidor(servidor):
    status, corpo = _pedir(servidor, "GET", "/")
    assert status == 200 and b"Confer" in corpo
    status, corpo = _pedir(servidor, "GET", "/api/base")
    b = json.loads(corpo)
    assert status == 200 and b["perfil"] == "producao" and "Florian" in b["municipio"] and "tomador_doc" not in b


def _nfse(cnpj, nome):
    return ('<NFSe xmlns="http://www.sped.fazenda.gov.br/nfse"><infNFSe Id="NFS1"><xTribNac>Hospedagem</xTribNac>'
            f'<emit><CNPJ>{cnpj}</CNPJ><xNome>{nome}</xNome><enderNac><xLgr>RUA A</xLgr><nro>1</nro><xBairro>CENTRO</xBairro>'
            '<cMun>4205407</cMun><UF>SC</UF><CEP>88000000</CEP></enderNac></emit><valores><pAliqAplic>5.00</pAliqAplic></valores>'
            '<DPS><infDPS><toma><CPF>11144477735</CPF><xNome>HOSPEDE FICTICIO</xNome></toma></infDPS></DPS></infNFSe></NFSe>')


def test_base_leva_o_hotel_como_esta_na_ultima_nota_sem_o_hospede(servidor, tmp_path):
    assert json.loads(_pedir(servidor, "GET", "/api/base")[1])["ultima_nota"] is None          # nenhuma nota ainda
    pasta = tmp_path / "saida_nfse_real"
    pasta.mkdir()
    (pasta / "7_dps_enviado.xml").write_text("<DPS><infDPS/></DPS>", encoding="utf-8")          # não é NFS-e: pulada
    (pasta / "quebrado.xml").write_text("<NFSe", encoding="utf-8")
    (pasta / "NFSe_outro.xml").write_text(_nfse("99999999000190", "OUTRO HOTEL"), encoding="utf-8")
    (pasta / "NFSe_nosso.xml").write_text(_nfse("11222333000181", "HOTEL EXEMPLO LTDA"), encoding="utf-8")
    corpo = _pedir(servidor, "GET", "/api/base")[1]
    hotel = json.loads(corpo)["ultima_nota"]
    assert hotel["nome"] == "HOTEL EXEMPLO LTDA" and hotel["aliq_issqn"] == "5.00" and hotel["end"] == "RUA A, 1, CENTRO"
    assert b"HOSPEDE" not in corpo and b"111444" not in corpo


def test_post_conferir_pelo_servidor(servidor):
    status, corpo = _pedir(servidor, "POST", "/api/conferir", FORM)
    assert status == 200 and json.loads(corpo)["ok"]


def test_recusa_host_e_origem_de_fora(servidor):
    assert _pedir(servidor, "GET", "/", host="site-malicioso.com")[0] == 403
    assert _pedir(servidor, "POST", "/api/conferir", FORM, origem="https://site-malicioso.com")[0] == 403


def test_tela_nunca_grava_nem_avanca_o_contador(base, tmp_path, monkeypatch):
    monkeypatch.setattr(dps, "ARQ_CONTADOR", tmp_path / "contador.txt")
    monkeypatch.setattr(dps, "ARQ_CONTADOR_PRODUCAO", tmp_path / "contador_real.txt")
    tela.conferir({**FORM}, base)
    tela.preparar({**FORM}, base, raiz=tmp_path)
    assert not (tmp_path / "contador.txt").exists() and not (tmp_path / "contador_real.txt").exists()
    assert json.loads(base.read_text(encoding="utf-8")) == BASE


def test_ler_reserva_pelo_servidor(servidor):
    from test_nfse_reserva import TEXTO
    status, corpo = _pedir(servidor, "POST", "/api/ler_reserva", {"texto": TEXTO})
    r = json.loads(corpo)
    assert status == 200 and r["referencia"] == "FULANO DE TAL SILVA - 123456" and r["checkout"] == "2026-12-09"


def test_preparar_grava_a_nota_real_pronta_para_o_comando(base, tmp_path):
    r = tela.preparar({**FORM, "referencia": "HOSPEDE FICTICIO - 123456", "prestador_cnpj": "99999999000100"}, base, raiz=tmp_path)
    assert r["preparado"] and r["frase"] == "EMITIR NOTA REAL" and "proxima_nota.json" in r["comando"]
    salvo = json.loads((tmp_path / "saida_nfse_real" / "proxima_nota.json").read_text(encoding="utf-8"))
    assert salvo["prestador_cnpj"] == BASE["prestador_cnpj"]           # a tela não troca o hotel
    assert salvo["n_dps"] == salvo["dh_emi"] == salvo["competencia"] == "auto"
    assert salvo["tomador_nome"] == "HOSPEDE FICTICIO" and salvo["_referencia"] == "HOSPEDE FICTICIO - 123456"
    assert dps.problemas(dps.de_dict({**salvo, "n_dps": "5"})) == []


def test_preparar_com_erro_nao_grava_nada(base, tmp_path):
    r = tela.preparar({**FORM, "tomador_doc": "111.444.777-36"}, base, raiz=tmp_path)
    assert not r["preparado"] and not (tmp_path / "saida_nfse_real").exists()


def test_preparar_pelo_servidor_respeita_a_origem(servidor, tmp_path):
    assert _pedir(servidor, "POST", "/api/preparar", FORM, origem="https://site-malicioso.com")[0] == 403
    status, corpo = _pedir(servidor, "POST", "/api/preparar", FORM)
    assert status == 200 and json.loads(corpo)["preparado"]
    assert (tmp_path / "saida_nfse_real" / "proxima_nota.json").exists()


def test_nota_so_de_estacionamento_sai_valida_e_com_aviso(base):
    form = {"tomador_doc": FORM["tomador_doc"], "tomador_nome": FORM["tomador_nome"], "checkin": "", "checkout": "",
            "valor_diaria": "", "valor_consumo": "", "valor_estacionamento": "60.00"}
    r = tela.conferir(form, base)
    assert r["ok"] and r["valor"] == "60.00" and r["descricao"] == "VALOR DO ESTACIONAMENTO: R$ 60,00"
    assert any("11.01" in a for a in r["avisos"])


def test_nota_sem_nada_para_cobrar_avisa(base):
    r = tela.conferir({**FORM, "valor_diaria": "", "valor_consumo": ""}, base)
    assert not r["ok"] and "sem valor" in r["problemas"][0]


def test_dois_apartamentos_so_consumo_como_o_rascunho_do_joao(base):
    form = {**FORM, "checkin": "2026-12-09", "checkout": "2026-12-10", "diarias": "1", "apartamentos": "2",
            "valor_diaria": "", "valor_consumo": "6.90"}
    r = tela.conferir(form, base)
    assert r["ok"] and r["valor"] == "6.90"
    assert r["descricao"] == ("DATA DE CHECK-IN : 09/12/2026 DATA DE CHECK-OUT : 10/12/2026 QUANTIDADE DE DIÁRIAS : 1 (2 APT) "
                              "VALOR DO CONSUMO: R$ 6,90")


def test_enderecos_da_tela_sao_relativos_para_funcionar_dentro_do_painel():
    """O Painel mostra a tela em /nfse/: endereço começando com "/" iria para o Painel, não para a tela (12/12/2026)."""
    raiz = Path(__file__).resolve().parent.parent / "nfse"
    pagina = (raiz / "tela" / "index.html").read_text(encoding="utf-8")
    assert not re.findall(r"""["'`]/(?:api|nota)/""", pagina)
    assert not re.findall(r"""f?["']/nota/\{""", (raiz / "tela.py").read_text(encoding="utf-8"))


def test_ligada_pelo_painel_so_quem_tem_a_chave_conversa_com_ela():
    servidor = tela.criar_servidor(0)
    servidor.chave_do_painel = "chave-do-painel"
    threading.Thread(target=servidor.serve_forever, daemon=True).start()
    try:
        porta = servidor.server_address[1]
        for chave, esperado in ((None, 403), ("outra", 403), ("chave-do-painel", 200)):
            c = http.client.HTTPConnection("127.0.0.1", porta, timeout=10)
            c.request("GET", "/", headers={"Host": f"127.0.0.1:{porta}", **({"X-Painel-Chave": chave} if chave else {})})
            assert c.getresponse().status == esperado, chave
    finally:
        servidor.shutdown()
        servidor.server_close()


def _anotar(monkeypatch, pasta, n_dps, chave, nome, doc, valor):
    """Uma linha na lista de notas reais pelo MESMO código que a emissão usa (dados inventados, ADR-05)."""
    monkeypatch.setattr(registro, "PASTA_REAL", pasta)
    dados = SimpleNamespace(n_dps=n_dps, tomador_nome=nome, tomador_doc=doc, valor=Decimal(valor))
    registro.registrar_nota_real(dados, f"DPS{n_dps}", chave, ["SEM RESPOSTA: CONSULTAR"] if not chave else [])


def test_historico_vem_da_lista_de_notas(monkeypatch, tmp_path):
    pasta = tmp_path / "saida_nfse_real"
    assert registro.historico(pasta) == []                                   # nunca emitiu: lista vazia, não é erro
    a, b = "A" * 50, "B" * 50
    _anotar(monkeypatch, pasta, 1, a, "FULANO DE TESTE", "111.444.777-35", "143.05")
    _anotar(monkeypatch, pasta, 2, b, "EMPRESA; DE TESTE", "11.222.333/0001-81", "13.80")
    _anotar(monkeypatch, pasta, 3, "", "FULANO DE TESTE", "111.444.777-35", "1234.50")
    (pasta / f"NFSe_{a}.xml").write_text("<x><nNFSe>77</nNFSe><xDescServ>CONSUMO &amp; DIÁRIAS</xDescServ></x>", encoding="utf-8")
    (pasta / f"NFSe_{a}.pdf").write_bytes(b"%PDF")
    (pasta / f"{a}_resposta_cancelamento.json").write_text('{"erros": [{"codigo": "E1"}]}', encoding="utf-8")   # recusado
    (pasta / f"{b}_resposta_cancelamento.json").write_text('{"eventoXmlGZipB64": "x"}', encoding="utf-8")

    notas = registro.historico(pasta)

    assert [n["n_dps"] for n in notas] == ["3", "2", "1"]                # a mais nova primeiro
    assert [n["situacao"] for n in notas] == ["consultar", "cancelada", "emitida"]
    assert notas[0]["valor"] == "1234,50" and notas[0]["chave"] == "" and notas[0]["pdf"] is False
    assert notas[1]["tomador"] == "EMPRESA; DE TESTE"
    assert (notas[2]["n_nfse"], notas[2]["descricao"], notas[2]["pdf"]) == ("77", "CONSUMO & DIÁRIAS", True)


def test_historico_nao_usa_chave_estranha_como_nome_de_arquivo(tmp_path):
    (tmp_path / "notas_emitidas.csv").write_text("emitida_em;n_dps;id_dps;chave_acesso;tomador;documento;valor;arquivos\n"
                                                 "2026-12-13T10:00:00-03:00;1;D;..\\..\\x;N;;1,00;\n", encoding="utf-8-sig")
    nota = registro.historico(tmp_path)[0]
    assert nota["chave"] == "" and nota["situacao"] == "consultar" and nota["pdf"] is False


def test_historico_pelo_servidor_exige_o_codigo_da_pagina(base, tmp_path, monkeypatch):
    s = tela.criar_servidor(0, arquivo_base=base, raiz=tmp_path)
    t = threading.Thread(target=s.serve_forever, daemon=True)
    t.start()
    try:
        monkeypatch.setattr(registro, "PASTA_REAL", Path("saida_nfse_real"))
        porta = s.server_address[1]

        def pedir(codigo):
            con = http.client.HTTPConnection("127.0.0.1", porta, timeout=5)
            con.request("GET", "/api/historico", headers={"X-Tela-Token": codigo} if codigo else {})
            r = con.getresponse()
            return r.status, json.loads(r.read())

        assert pedir("")[0] == 403 and pedir("errado")[0] == 403
        assert pedir(s.token) == (200, {"notas": []})
    finally:
        s.shutdown()
        s.server_close()
