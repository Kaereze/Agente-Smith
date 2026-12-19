"""Emissão da nota REAL (ADR-14): as travas que vêm antes da senha, a frase própria e onde tudo fica guardado.

Nada sai pela rede: o cliente HTTP é trocado por um dublê. Dados inventados (ADR-05).
"""
import json

import apoio_nfse  # noqa: F401
import pytest
from apoio_nfse import SENHA_TESTE, fabricar_pfx

from nfse import cliente, dps, primeiro_teste, trava

CNPJ = "11222333000181"
BASE = cliente.SEFIN_PRODUCAO_CANDIDATOS[0]
CHAVE = "4" * 45 + "ABCD5"      # a chave real tem letras no fim (nota de 10/12/2026)

NOTA = {
    "perfil": "producao", "prestador_cnpj": CNPJ, "prestador_fone": "1199999999", "cod_municipio": "4205407",
    "serie": "1", "cod_trib_nac": "090101", "nbs": "103031100", "op_simp_nac": 1, "reg_esp_trib": 0,
    "p_tot_trib_fed": "11.33", "p_tot_trib_est": "0.00", "p_tot_trib_mun": "5.00",
    "checkin": "2026-12-08", "checkout": "2026-12-09", "diarias": "auto", "valor_diaria": "143.05", "valor_consumo": "0",
    "tomador_doc": "11144477735", "tomador_nome": "HOSPEDE FICTICIO DE TESTE",
    "n_dps": "auto", "dh_emi": "auto", "competencia": "auto",
}


@pytest.fixture
def pc(tmp_path, monkeypatch):
    fabricar_pfx(tmp_path / "hotel.pfx")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("NFSE_CERT_SENHA", SENHA_TESTE)
    monkeypatch.setattr(trava, "ARQ_LIBERACAO", tmp_path / "producao_liberada.json")
    (tmp_path / "nota.json").write_text(json.dumps(NOTA), encoding="utf-8")
    return tmp_path


def _liberar(pc):
    (pc / "producao_liberada.json").write_text(json.dumps({"cnpjs": [CNPJ]}), encoding="utf-8")


def _confirmar_sefin():
    cliente.confirmar_sefin(BASE)


class Duble:
    """Faz o papel do Cliente: guarda o que seria enviado e devolve respostas prontas."""
    feitos = []

    def __init__(self, cert=None, ambiente="teste", **_):
        assert ambiente == "producao"
        self.ambiente = ambiente

    def consultar(self, metodo, url):
        trava.validar_url(url, self.ambiente)
        Duble.feitos.append((metodo, url))
        return cliente.Resposta(404, '{"erro":[{"codigo":"E2404"}]}', {"erro": [{"codigo": "E2404"}]})

    def enviar(self, url, corpo):
        trava.validar_url(url, self.ambiente)
        Duble.feitos.append(("POST", url))
        nfse = cliente.compactar("<NFSe><infNFSe><x>1</x></infNFSe></NFSe>")
        corpo_r = {"tipoAmbiente": 1, "chaveAcesso": CHAVE, "nfseXmlGZipB64": nfse}
        return cliente.Resposta(201, json.dumps(corpo_r), corpo_r)


def _emitir(pc, frase, monkeypatch):
    Duble.feitos = []
    monkeypatch.setattr(cliente, "Cliente", Duble)
    monkeypatch.setattr("builtins.input", lambda *_: frase)
    return primeiro_teste.main(["emitir", "--pfx", str(pc / "hotel.pfx"), "--dados", str(pc / "nota.json")])


def test_cnpj_nao_liberado_para_antes_de_pedir_a_senha(pc, monkeypatch, capsys):
    monkeypatch.setattr(primeiro_teste, "_abrir_certificado", lambda a: pytest.fail("não podia pedir o certificado"))
    assert primeiro_teste.main(["emitir", "--pfx", "x", "--dados", str(pc / "nota.json")]) == 1
    assert "RECUSADO" in capsys.readouterr().out and not (pc / "saida_nfse_real" / "notas_emitidas.csv").exists()


def test_sem_conexao_confirmada_nao_emite(pc, monkeypatch, capsys):
    _liberar(pc)
    monkeypatch.setattr(primeiro_teste, "_abrir_certificado", lambda a: pytest.fail("não podia pedir o certificado"))
    assert primeiro_teste.main(["emitir", "--pfx", "x", "--dados", str(pc / "nota.json")]) == 1
    assert "conexao --producao" in capsys.readouterr().out


def test_frase_de_teste_nao_serve_para_nota_real(pc, monkeypatch, capsys):
    _liberar(pc)
    _confirmar_sefin()
    assert _emitir(pc, "EMITIR TESTE", monkeypatch) == 0
    saida = capsys.readouterr().out
    assert "NOTA FISCAL REAL" in saida and "EMITIR NOTA REAL" in saida and "Nada foi enviado" in saida
    assert Duble.feitos == []
    assert dps.proximo_n_dps("producao", CNPJ) == 1           # número não foi gasto


def test_emissao_real_guarda_tudo_em_saida_nfse_real(pc, monkeypatch, capsys):
    _liberar(pc)
    _confirmar_sefin()
    monkeypatch.setattr("nfse.danfse.gerar_pdf", lambda xml, pdf: pdf.write_bytes(b"%PDF"))
    assert _emitir(pc, "EMITIR NOTA REAL", monkeypatch) == 0
    assert [m for m, _ in Duble.feitos] == ["GET", "POST"]
    assert all(u.startswith(BASE) for _, u in Duble.feitos)
    real = pc / "saida_nfse_real"
    assert (real / "1_dps_enviado.xml").exists() and (real / "1_resposta_emissao.json").exists()
    assert (real / f"NFSe_{CHAVE}.xml").exists() and (real / f"NFSe_{CHAVE}.pdf").exists()
    linhas = (real / "notas_emitidas.csv").read_text(encoding="utf-8-sig").splitlines()
    assert len(linhas) == 2 and "HOSPEDE FICTICIO DE TESTE" in linhas[1] and "143,05" in linhas[1]
    assert "<tpAmb>1</tpAmb>" in (real / "1_dps_enviado.xml").read_text(encoding="utf-8")
    assert dps.proximo_n_dps("producao", CNPJ) == 2
    assert not (pc / "saida_nfse_teste").exists()        # nada da nota real cai na pasta de teste


def test_trava_de_teste_continua_recusando_producao():
    with pytest.raises(trava.AmbienteProibido):
        trava.validar_url(BASE + "/nfse")
    with pytest.raises(trava.AmbienteProibido):
        trava.validar_url("https://sefin.producaorestrita.nfse.gov.br/SefinNacional/nfse", "producao")
    with pytest.raises(trava.AmbienteProibido):
        trava.validar_resposta({"tipoAmbiente": 2}, 201, "producao")
    with pytest.raises(trava.AmbienteProibido):
        trava.validar_resposta({"tipoAmbiente": 1}, 201, "teste")
    with pytest.raises(trava.AmbienteProibido):
        trava.validar_xml("<DPS><tpAmb>2</tpAmb></DPS>", "producao")


def test_liberacao_vazia_ou_quebrada_nao_libera(tmp_path):
    arq = tmp_path / "lib.json"
    with pytest.raises(trava.AmbienteProibido):
        trava.exigir_cnpj_liberado(CNPJ, arq)
    arq.write_text("{quebrado", encoding="utf-8")
    with pytest.raises(trava.AmbienteProibido):
        trava.exigir_cnpj_liberado(CNPJ, arq)
    arq.write_text(json.dumps({"cnpjs": ["11.222.333/0001-81"]}), encoding="utf-8")
    assert trava.exigir_cnpj_liberado(CNPJ, arq) == CNPJ


def test_sefin_producao_so_aceita_endereco_confirmado(pc):
    with pytest.raises(trava.AmbienteProibido):
        cliente.sefin("producao")
    with pytest.raises(trava.AmbienteProibido):
        cliente.confirmar_sefin("https://sefin.nfse.gov.br/outra-coisa")
    _confirmar_sefin()
    assert cliente.sefin("producao") == BASE


def test_conexao_producao_confirma_o_primeiro_endereco_que_responde_como_api(pc, monkeypatch, capsys):
    _liberar(pc)
    Duble.feitos = []
    monkeypatch.setattr(cliente, "Cliente", Duble)
    assert primeiro_teste.main(["conexao", "--producao", "--pfx", str(pc / "hotel.pfx")]) == 0
    assert cliente.sefin("producao") == BASE and len(Duble.feitos) == 1
    assert "CONFIRMADO" in capsys.readouterr().out


def test_cancelar_nota_real_pede_a_frase_propria_e_passa_no_xsd_1_02(pc, monkeypatch, capsys):
    _liberar(pc)
    _confirmar_sefin()
    Duble.feitos = []
    monkeypatch.setattr(cliente, "Cliente", Duble)
    monkeypatch.setattr("builtins.input", lambda *_: "CANCELAR TESTE")
    assert primeiro_teste.main(["cancelar", "--producao", "--pfx", str(pc / "hotel.pfx"), "--chave", CHAVE,
                                "--motivo", "Erro na emissao da nota de teste"]) == 0
    saida = capsys.readouterr().out
    assert "CANCELAR NOTA REAL" in saida and "Nada foi enviado" in saida and Duble.feitos == []
    pedido = (pc / "saida_nfse_real" / f"{CHAVE}_pedido_cancelamento.xml").read_text(encoding="utf-8")
    assert "<tpAmb>1</tpAmb>" in pedido and 'versao="1.02"' in pedido


def test_conexao_descobre_que_o_v2_quer_o_id_sem_dps(pc, monkeypatch, capsys):
    """O que aconteceu em 10/12/2026: /v2 respondeu E2400 ao Id com "DPS" na frente."""
    _liberar(pc)
    pedidos = []

    class V2(Duble):
        def consultar(self, metodo, url):
            pedidos.append(url)
            if "/dps/DPS" in url:
                t = '{"erro":[{"codigo":"E2400","descricao":"Identificador mal formado."}]}'
                return cliente.Resposta(400, t, json.loads(t))
            return super().consultar(metodo, url)

    monkeypatch.setattr(cliente, "Cliente", V2)
    assert primeiro_teste.main(["conexao", "--producao", "--pfx", str(pc / "hotel.pfx")]) == 0
    assert len(pedidos) == 2 and all(u.startswith("https://sefin.nfse.gov.br/v2/dps/") for u in pedidos)
    assert cliente.id_para_consulta("DPS" + "1" * 42, "producao") == "1" * 42
    assert cliente.id_para_consulta("DPS" + "1" * 42, "teste") == "DPS" + "1" * 42


def test_confirmacao_antiga_do_sefin_1_01_nao_vale(pc):
    (pc / "saida_nfse_real").mkdir()
    (pc / "saida_nfse_real" / "sefin_confirmado.txt").write_text("https://sefin.nfse.gov.br/SefinNacional", encoding="utf-8")
    with pytest.raises(trava.AmbienteProibido):
        cliente.sefin("producao")


def test_apis_baixa_o_swagger_achado_no_script_da_pagina(pc, monkeypatch, capsys):
    paginas = {
        "https://sefin.nfse.gov.br/v2/docs/index": '<script src="./swagger-initializer.js"></script>',
        "https://sefin.nfse.gov.br/v2/docs/swagger-initializer.js": 'SwaggerUIBundle({url: "/v2/docs/v1/swagger.json"})',
        "https://sefin.nfse.gov.br/v2/docs/v1/swagger.json":
            '{"openapi":"3.0.1","info":{"title":"Sefin","version":"1.02"},"paths":{"/nfse":{"post":{"summary":"Emite"}}}}',
    }

    class Docs(Duble):
        def consultar(self, metodo, url):
            trava.validar_url(url, self.ambiente)
            t = paginas.get(url)
            if t is None:
                return cliente.Resposta(404, "", None)
            try:
                j = json.loads(t)
            except ValueError:
                j = None
            return cliente.Resposta(200, t, j)

    monkeypatch.setattr(cliente, "Cliente", Docs)
    assert primeiro_teste.main(["apis", "--pfx", str(pc / "hotel.pfx")]) == 0
    pasta = pc / "referencias" / "oficiais" / "apis_producao"
    assert json.loads((pasta / "sefin_v2_1.02.json").read_text(encoding="utf-8"))["info"]["version"] == "1.02"
    assert "`POST /nfse`: Emite" in (pasta / "RESUMO.md").read_text(encoding="utf-8")


def test_apis_acha_o_swagger_do_sefin_sem_json_no_nome(pc, monkeypatch):
    """Como é a página real do Sefin v2 (10/12/2026): initTry({openApi: '.../swagger/docs/v1'})."""
    paginas = {
        "https://sefin.nfse.gov.br/v2/docs/index": "<script>initTry({openApi: 'https://sefin.nfse.gov.br/v2//swagger/docs/v1'})</script>",
        "https://sefin.nfse.gov.br/v2//swagger/docs/v1": '{"swagger":"2.0","info":{"title":"Sefin","version":"v1"},"paths":{"/nfse":{"post":{}}}}',
    }

    class Docs(Duble):
        def consultar(self, metodo, url):
            t = paginas.get(url)
            if t is None:
                return cliente.Resposta(404, "", None)
            return cliente.Resposta(200, t, json.loads(t) if t.startswith("{") else None)

    monkeypatch.setattr(cliente, "Cliente", Docs)
    assert primeiro_teste.main(["apis", "--pfx", str(pc / "hotel.pfx")]) == 0
    assert (pc / "referencias" / "oficiais" / "apis_producao" / "sefin_v2_1.02.json").exists()


def _nota_que_ocupa(doc, valor):
    return ("<NFSe><infNFSe><verAplic>OutroSistema_2.0</verAplic><nNFSe>77</nNFSe><dhProc>2026-01-05T10:00:00-03:00</dhProc>"
            f"<DPS><infDPS><serie>1</serie><nDPS>1</nDPS><toma><CPF>{doc}</CPF><xNome>FULANO DE TESTE</xNome></toma>"
            f"<serv><cServ><xDescServ>HOSPEDAGEM</xDescServ></cServ></serv><valores><vServPrest><vServ>{valor}</vServ></vServPrest></valores>"
            "</infDPS></DPS></infNFSe></NFSe>")


def _numero_1_ocupado(nfse_xml):
    class JaExiste(Duble):
        def consultar(self, metodo, url):
            Duble.feitos.append((metodo, url))
            if "/dps/" in url and not url.endswith("000000000000001"):
                return cliente.Resposta(404, '{"erro":[{"codigo":"E2404"}]}', {"erro": [{"codigo": "E2404"}]})
            c = {"tipoAmbiente": 1, "chaveAcesso": "5" * 50}
            if "/dps/" not in url:
                c["nfseXmlGZipB64"] = cliente.compactar(nfse_xml)
            return cliente.Resposta(200, json.dumps(c), c)
    return JaExiste


def test_numero_usado_por_outra_nota_pula_para_o_proximo(pc, monkeypatch, capsys):
    _liberar(pc)
    _confirmar_sefin()
    monkeypatch.setattr("nfse.danfse.gerar_pdf", lambda xml, pdf: pdf.write_bytes(b"%PDF"))
    Duble.feitos = []
    monkeypatch.setattr(cliente, "Cliente", _numero_1_ocupado(_nota_que_ocupa("52998224725", "1851.32")))
    monkeypatch.setattr("builtins.input", lambda *_: "EMITIR NOTA REAL")
    assert primeiro_teste.main(["emitir", "--pfx", str(pc / "hotel.pfx"), "--dados", str(pc / "nota.json")]) == 0
    saida = capsys.readouterr().out
    assert "JÁ virou nota" in saida and "OutroSistema_2.0" in saida and "Nota nº 77" in saida and "uso o nº 2" in saida
    assert [m for m, _ in Duble.feitos] == ["GET", "GET", "GET", "POST"]
    real = pc / "saida_nfse_real"
    assert "<nDPS>2</nDPS>" in (real / "2_dps_enviado.xml").read_text(encoding="utf-8")
    assert dps.proximo_n_dps("producao", CNPJ) == 3


def test_numero_usado_pela_mesma_nota_nao_envia(pc, monkeypatch, capsys):
    _liberar(pc)
    _confirmar_sefin()
    Duble.feitos = []
    monkeypatch.setattr(cliente, "Cliente", _numero_1_ocupado(_nota_que_ocupa("11144477735", "143.05")))
    monkeypatch.setattr("builtins.input", lambda *_: "EMITIR NOTA REAL")
    assert primeiro_teste.main(["emitir", "--pfx", str(pc / "hotel.pfx"), "--dados", str(pc / "nota.json")]) == 1
    assert "Pode ser ESTA mesma nota" in capsys.readouterr().out
    assert all(m == "GET" for m, _ in Duble.feitos) and dps.proximo_n_dps("producao", CNPJ) == 1


def test_contador_e_separado_por_hotel_e_parte_do_antigo(pc):
    dps.ARQ_CONTADOR_PRODUCAO.parent.mkdir(exist_ok=True)
    dps.ARQ_CONTADOR_PRODUCAO.write_text("88")                      # arquivo único de antes
    assert dps.proximo_n_dps("producao", "111") == 89               # hotel sem contador próprio parte do antigo
    dps.registrar_n_dps(150, "producao", "111")
    assert dps.proximo_n_dps("producao", "111") == 151
    assert dps.proximo_n_dps("producao", "222") == 89               # outro hotel não é afetado
    assert dps.proximo_n_dps("producao") == 89                      # nem o arquivo antigo


def test_muitos_numeros_ocupados_sao_pulados_rapido_e_so_com_consultas(pc, monkeypatch, capsys):
    import time
    _liberar(pc)
    _confirmar_sefin()
    monkeypatch.setattr("nfse.danfse.gerar_pdf", lambda xml, pdf: pdf.write_bytes(b"%PDF"))
    Duble.feitos = []
    base = _numero_1_ocupado(_nota_que_ocupa("52998224725", "1851.32"))

    class Ocupa(base):
        def consultar(self, metodo, url):
            if "/dps/" in url and 1 < int(url[-15:]) <= 120:
                Duble.feitos.append((metodo, url))
                c = {"tipoAmbiente": 1, "chaveAcesso": "5" * 50}
                return cliente.Resposta(200, json.dumps(c), c)
            return super().consultar(metodo, url)

    monkeypatch.setattr(cliente, "Cliente", Ocupa)
    monkeypatch.setattr("builtins.input", lambda *_: "EMITIR NOTA REAL")
    t = time.time()
    assert primeiro_teste.main(["emitir", "--pfx", str(pc / "hotel.pfx"), "--dados", str(pc / "nota.json")]) == 0
    assert time.time() - t < 5
    assert [m for m, _ in Duble.feitos].count("POST") == 1 and len(Duble.feitos) < 30   # ~15 consultas, não 120
    assert dps.proximo_n_dps("producao", CNPJ) == 122


def test_resposta_incerta_no_envio_nao_reaproveita_o_numero(pc, monkeypatch, capsys):
    """Fase 'emitindo incerto': a rede cai DEPOIS de enviar. Não se sabe se a nota saiu: avisa para consultar, registra
    'SEM RESPOSTA: CONSULTAR' e o número fica gasto (o próximo pedido nunca usa o mesmo)."""
    _liberar(pc)
    _confirmar_sefin()

    class Cai(Duble):
        def enviar(self, url, corpo):
            Duble.feitos.append(("POST", url))
            raise cliente.ErroRede("conexão caiu")

    Duble.feitos = []
    monkeypatch.setattr(cliente, "Cliente", Cai)
    monkeypatch.setattr("builtins.input", lambda *_: "EMITIR NOTA REAL")
    assert primeiro_teste.main(["emitir", "--pfx", str(pc / "hotel.pfx"), "--dados", str(pc / "nota.json")]) == 1
    saida = capsys.readouterr().out
    assert "NÃO sei se a nota foi criada" in saida and "consultar" in saida
    assert dps.proximo_n_dps("producao", CNPJ) == 2          # o 1 está gasto: nunca reenviar o mesmo número às cegas
    assert [m for m, _ in Duble.feitos].count("POST") == 1
