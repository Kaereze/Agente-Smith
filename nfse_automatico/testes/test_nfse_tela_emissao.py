"""Botão "Emitir agora" da tela (ADR-15): só com certificado carregado, só com o código da página, mesmo caminho do
terminal. Rede trocada por dublê; dados inventados (ADR-05)."""
import io
import json
import threading

import apoio_nfse  # noqa: F401
import pytest
from apoio_nfse import SENHA_TESTE, fabricar_pfx
from test_nfse_nota_real import CHAVE, Duble
from test_nfse_tela import BASE, FORM, _pedir

from nfse import cadastro, certificado, cliente, dps, primeiro_teste, tela, trava

CNPJ = BASE["prestador_cnpj"]


@pytest.fixture
def pc(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(trava, "ARQ_LIBERACAO", tmp_path / "producao_liberada.json")
    (tmp_path / "producao_liberada.json").write_text(json.dumps({"cnpjs": [CNPJ]}), encoding="utf-8")
    cliente.confirmar_sefin(cliente.SEFIN_PRODUCAO)
    (tmp_path / "nota.json").write_text(json.dumps({**BASE, "n_dps": "auto", "dh_emi": "auto", "competencia": "auto"}),
                                        encoding="utf-8")
    fabricar_pfx(tmp_path / "hotel.pfx")
    monkeypatch.setattr(cliente, "Cliente", Duble)
    monkeypatch.setattr("nfse.danfse.gerar_pdf", lambda xml, pdf: pdf.write_bytes(b"%PDF-teste"))
    return tmp_path


@pytest.fixture
def servidor(pc):
    s = tela.criar_servidor(0, pc / "nota.json", raiz=pc)
    tela.ligar_emissao(s, certificado.carregar(str(pc / "hotel.pfx"), SENHA_TESTE))
    t = threading.Thread(target=s.serve_forever, daemon=True)
    t.start()
    yield s
    s.shutdown()
    s.server_close()


def _emitir(servidor, corpo, token):
    porta = servidor.server_address[1]
    import http.client
    c = http.client.HTTPConnection("127.0.0.1", porta, timeout=20)
    cab = {"Host": f"127.0.0.1:{porta}", "Content-Type": "application/json", "Origin": f"http://127.0.0.1:{porta}"}
    if token is not None:
        cab["X-Tela-Token"] = token
    c.request("POST", "/api/emitir", body=json.dumps(corpo).encode(), headers=cab)
    r = c.getresponse()
    return r.status, json.loads(r.read())


def test_emite_com_um_clique_e_entrega_o_pdf(servidor, pc):
    base = json.loads(_pedir(servidor, "GET", "/api/base")[1])
    assert base["emissao"] and base["token"]
    status, r = _emitir(servidor, FORM, base["token"])
    assert status == 200 and r["emitida"] and r["chave"] == CHAVE and r["n_dps"] == 1
    assert "NOTA FISCAL REAL" in r["relatorio"] and SENHA_TESTE not in r["relatorio"]
    assert (pc / "saida_nfse_real" / "notas_emitidas.csv").exists()
    st, pdf = _pedir(servidor, "GET", "/" + r["pdf"])      # o endereço é relativo à página (ela também abre em /nfse/ no Painel)
    assert st == 200 and pdf == b"%PDF-teste"
    assert dps.proximo_n_dps("producao", CNPJ) == 2


def test_sem_o_codigo_da_pagina_ou_de_outro_site_nao_emite(servidor):
    Duble.feitos = []
    assert _emitir(servidor, FORM, None)[0] == 403
    assert _emitir(servidor, FORM, "chute")[0] == 403
    assert _pedir(servidor, "POST", "/api/emitir", FORM, origem="https://site-malicioso.com")[0] == 403
    assert Duble.feitos == []


def test_dados_com_problema_nao_emitem(servidor):
    token = json.loads(_pedir(servidor, "GET", "/api/base")[1])["token"]
    Duble.feitos = []
    _, r = _emitir(servidor, {**FORM, "tomador_doc": "111.444.777-36"}, token)
    assert not r["emitida"] and Duble.feitos == []


def test_sem_pfx_a_tela_nao_mostra_o_botao(pc):
    s = tela.criar_servidor(0, pc / "nota.json", raiz=pc)
    try:
        assert "token" not in tela.base_completa(s) and not s.certs
        assert tela.emitir(FORM, s)["emitida"] is False
    finally:
        s.server_close()


def test_nao_liga_com_certificado_de_outro_hotel_ou_cnpj_nao_liberado(pc):
    s = tela.criar_servidor(0, pc / "nota.json", raiz=pc)
    cert = certificado.carregar(str(pc / "hotel.pfx"), SENHA_TESTE)
    try:
        (pc / "producao_liberada.json").write_text(json.dumps({"cnpjs": []}), encoding="utf-8")
        with pytest.raises(trava.AmbienteProibido):
            tela.ligar_emissao(s, cert)
        outro = pc / "outro.json"
        outro.write_text(json.dumps({**BASE, "prestador_cnpj": "99999999000100"}), encoding="utf-8")
        s.arquivos = {"cecomtur": outro}
        with pytest.raises(trava.AmbienteProibido):
            tela.ligar_emissao(s, cert)
        assert not s.certs
    finally:
        s.server_close()


def test_terminal_e_tela_usam_o_mesmo_caminho():
    assert primeiro_teste.cmd_emitir.__code__.co_names.count("emitir_dados") == 1
    assert "emitir_dados" in tela.emitir.__code__.co_names


def test_painel_liga_com_a_senha_e_a_tela_fecha_quando_a_entrada_fecha(pc, monkeypatch, capsys):
    monkeypatch.setattr(cadastro, "arquivos", lambda: {"cecomtur": pc / "nota.json"})
    entrada = io.BytesIO(f"{SENHA_TESTE}\nchave-do-painel\n".encode())      # depois das 2 linhas a entrada acaba: fecha
    assert tela.servir_pelo_painel(0, str(pc / "hotel.pfx"), entrada) == 0
    resposta = capsys.readouterr().out
    assert json.loads(resposta)["ok"] is True and SENHA_TESTE not in resposta


def test_painel_com_senha_errada_nao_liga_e_nao_repete_a_senha(pc, monkeypatch, capsys):
    monkeypatch.setattr(cadastro, "arquivos", lambda: {"cecomtur": pc / "nota.json"})
    assert tela.servir_pelo_painel(0, str(pc / "hotel.pfx"), io.BytesIO(b"nao-e-esta-senha\nchave\n")) == 1
    resposta = capsys.readouterr().out
    assert json.loads(resposta) == {"ok": False, "erro": "senha errada ou arquivo de certificado inválido"}
