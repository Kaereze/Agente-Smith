"""Tela de emissão de NFS-e dentro do Painel (12/12/2026): só o administrador, no PC dele. Tela, certificado e dados INVENTADOS."""
import datetime
import http.client
import json
import os
import socket
import sys
import threading
import urllib.error
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

import app_servidor
from painel import identidade_pc
from painel import nfse_ponte
from painel.estado_rede import RedeMixin

PC = socket.gethostname().upper()
CHAVE = "1" * 50


def _cfg(porta=8780, servidor=None, admins=("João",), pcs_admin=None):
    return {"painel": {"admins": list(admins), "pcs_admin": list(pcs_admin if pcs_admin is not None else [PC])},
            "nfse": {"servidor_pc": servidor or PC, "porta": porta}}


class TelaFalsa(BaseHTTPRequestHandler):
    """Imita a tela de emissão: devolve o que recebeu, para vermos o que a ponte deixa passar."""
    recebidos = []

    def log_message(self, *_):
        pass

    def _responder(self, tipo, corpo, codigo=200):
        self.send_response(codigo)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(corpo)))
        self.end_headers()
        self.wfile.write(corpo)

    def do_GET(self):
        TelaFalsa.recebidos.append(("GET", self.path, dict(self.headers.items()), b""))
        if self.path == "/":
            return self._responder("text/html; charset=utf-8", b"<html>tela de emissao</html>")
        if self.path == f"/nota/{CHAVE}.pdf":
            return self._responder("application/pdf", b"%PDF-1.4\n\xff\xfe\x00\x01binario")
        self._responder("application/json", b"{}", 404)

    def do_POST(self):
        corpo = self.rfile.read(int(self.headers.get("Content-Length") or 0))
        TelaFalsa.recebidos.append(("POST", self.path, dict(self.headers.items()), corpo))
        self._responder("application/json", json.dumps({"ok": True, "eco": corpo.decode("utf-8")}).encode("utf-8"))


@pytest.fixture
def tela():
    TelaFalsa.recebidos.clear()
    srv = ThreadingHTTPServer(("127.0.0.1", 0), TelaFalsa)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield srv.server_address[1]
    srv.shutdown()
    srv.server_close()


def test_so_funciona_com_a_tela_configurada_e_diz_onde_ela_roda():
    assert nfse_ponte.configuracao({}) is None and nfse_ponte.configuracao({"nfse": {"servidor_pc": ""}}) is None
    assert nfse_ponte.configuracao({"nfse": {"servidor_pc": "pc-ra", "porta": "80"}}) is None          # porta de sistema: recusa
    assert nfse_ponte.configuracao({"nfse": {"servidor_pc": "pc-ra"}}) == {"servidor_pc": "PC-RA", "porta": 8780}
    assert nfse_ponte.hospeda_aqui(_cfg()) and not nfse_ponte.hospeda_aqui(_cfg(servidor="OUTRO-PC"))


@pytest.mark.parametrize("nome,principal,servidor,bloqueado,esperado", [
    ("João", True, False, False, True),           # o PC do João
    ("Servidor RA", False, True, False, False),   # só quem está em painel.admins (neste teste, só o João)
    ("João", False, True, False, True),           # o Servidor RA, que hospeda a tela
    ("João", False, False, False, False),         # o nome do João num PC que não é dele
    ("Clara", True, True, False, False),          # outro agente, mesmo no PC principal
    ("João", True, True, True, False),            # modo casa ou demonstração (que liberam as abas de admin) NÃO liberam a emissão
])
def test_quem_ve_a_tela_de_emissao(nome, principal, servidor, bloqueado, esperado):
    assert nfse_ponte.pode_usar(_cfg(), nome, principal, servidor, bloqueado) is esperado


def test_sem_configuracao_ninguem_ve():
    assert not nfse_ponte.pode_usar({"painel": {"admins": ["João"]}}, "João", True, True, False)


def test_usuario_servidor_ra_tambem_vale_quando_esta_na_lista_de_administradores():
    assert nfse_ponte.pode_usar(_cfg(admins=("João", "Servidor RA")), "Servidor RA", False, True, False)


def test_no_servidor_ra_o_pedido_da_rede_so_vale_do_joao_no_pc_principal_ou_no_proprio_servidor():
    pcs = [{"pc": "DESKTOP-DO-JOAO", "papel": "principal"}, {"pc": "DESKTOP-DA-CLARA", "papel": ""}]
    cfg = _cfg(pcs_admin=["PC-DE-CASA"])
    assert nfse_ponte.pedido_permitido(cfg, "João", "DESKTOP-DO-JOAO", pcs)
    assert nfse_ponte.pedido_permitido(cfg, "João", cfg["nfse"]["servidor_pc"].lower(), pcs)
    assert not nfse_ponte.pedido_permitido(cfg, "João", "pc-de-casa", pcs)         # tem as abas de admin, mas não emite
    assert not nfse_ponte.pedido_permitido(cfg, "João", "DESKTOP-DA-CLARA", pcs)      # PC sem permissão de emitir
    assert not nfse_ponte.pedido_permitido(cfg, "Clara", "DESKTOP-DO-JOAO", pcs)      # outro usuário, mesmo no PC dele
    assert not nfse_ponte.pedido_permitido(cfg, None, None, pcs)


def _cfg_operadores():
    cfg = _cfg(pcs_admin=[])
    cfg["nfse"]["pcs_emitem"] = {"desktop-do-bernardo": "Bernardo", "DESKTOP-DO-CRISTIAN": "Cristian"}
    return cfg


@pytest.mark.parametrize("nome,pc,esperado", [
    ("Bernardo", "DESKTOP-DO-BERNARDO", True),     # o operador no PC dele
    ("Cristian", "desktop-do-cristian", True),
    ("Bernardo", "DESKTOP-DO-CRISTIAN", False),    # PC de um com o nome do outro
    ("Cristian", "DESKTOP-DO-BERNARDO", False),
    ("Clara", "DESKTOP-DO-BERNARDO", False),       # outro operador no PC liberado
    ("Bernardo", "DESKTOP-DA-CLARA", False),       # PC que não está na lista
    ("Bernardo", None, False),
])
def test_operadores_liberados_emitem_so_no_proprio_pc(nome, pc, esperado):
    cfg = _cfg_operadores()
    assert nfse_ponte.pode_usar(cfg, nome, False, False, False, pc) is esperado
    assert nfse_ponte.pedido_permitido(cfg, nome, pc, []) is esperado
    assert not nfse_ponte.pode_usar(cfg, nome, False, False, True, pc)        # modo casa/demonstração: nunca


def test_sem_pcs_emitem_nada_muda_e_lista_torta_nao_derruba():
    assert nfse_ponte.pcs_emitem(_cfg()) == {}
    assert nfse_ponte.pcs_emitem({"nfse": {"pcs_emitem": ["DESKTOP-X"]}}) == {}
    assert nfse_ponte.pcs_emitem({"nfse": {"pcs_emitem": {"": "A", "PC": ""}}}) == {}
    assert not nfse_ponte.pode_usar(_cfg(), "Bernardo", False, False, False, "DESKTOP-DO-BERNARDO")


def test_config_do_projeto_libera_bernardo_e_cristian():
    cfg = json.loads((Path(__file__).resolve().parent.parent / "config.json").read_text(encoding="utf-8"))
    assert nfse_ponte.pcs_emitem(cfg) == {"DESKTOP-DF2300B": "Bernardo", "DESKTOP-0EP6A0T": "Cristian",
                                       "DESKTOP-FA8HRTN": "Clara", "DESKTOP-9IHBG3A": "Camila"}   # Clara e Camila: ADR-21
    assert nfse_ponte.pode_usar(cfg, "Bernardo", False, False, False, "DESKTOP-DF2300B")
    assert nfse_ponte.pode_usar(cfg, "Clara", False, False, False, "DESKTOP-FA8HRTN")
    assert not nfse_ponte.pode_usar(cfg, "Camila", False, False, False, "DESKTOP-FA8HRTN")   # cada PC só para o seu operador


def test_so_os_enderecos_e_metodos_da_tela_de_emissao():
    assert nfse_ponte.caminho_ok("GET", "/") and nfse_ponte.caminho_ok("POST", "/api/emitir") and nfse_ponte.caminho_ok("GET", f"/nota/{CHAVE}.pdf")
    for metodo, caminho in (("DELETE", "/"), ("PUT", "/api/emitir"), ("GET", "/api/emitir/../../x"), ("GET", "/nota/../x.pdf"),
                            ("GET", "/api/outra"), ("GET", "/etc/passwd"), ("GET", "/nota/curta.pdf"), ("GET", "")):
        assert not nfse_ponte.caminho_ok(metodo, caminho), (metodo, caminho)


def test_cookie_so_vale_com_o_token_da_sessao():
    cookie = f"{nfse_ponte.NOME_DO_COOKIE}={nfse_ponte.cookie_esperado('tok')}"
    assert nfse_ponte.cookie_ok(f"outro=1; {cookie}", "tok")
    assert not nfse_ponte.cookie_ok(cookie, "outro-token") and not nfse_ponte.cookie_ok("", "tok") and not nfse_ponte.cookie_ok(None, "tok")


def test_ponte_entrega_a_pagina_o_pdf_binario_e_so_leva_os_cabecalhos_permitidos(tela):
    r = nfse_ponte.encaminhar_local(tela, "GET", "/", b"", {"Cookie": "painel_nfse=segredo", "X-Token": "do-painel"})
    assert r["status"] == 200 and nfse_ponte.resposta_de(r)[2] == b"<html>tela de emissao</html>"
    assert "cookie" not in {k.lower() for k in TelaFalsa.recebidos[-1][2]} and "x-token" not in {k.lower() for k in TelaFalsa.recebidos[-1][2]}
    pdf = nfse_ponte.resposta_de(nfse_ponte.encaminhar_local(tela, "GET", f"/nota/{CHAVE}.pdf", b"", {}))
    assert pdf[0] == 200 and pdf[1] == "application/pdf" and pdf[2].endswith(b"\xff\xfe\x00\x01binario")
    corpo = json.dumps({"valor": "10,00"}).encode()
    r = nfse_ponte.encaminhar_local(tela, "POST", "/api/emitir", corpo, {"Content-Type": "application/json", "X-Tela-Token": "abc", "Cookie": "x"})
    enviado = {k.lower(): v for k, v in TelaFalsa.recebidos[-1][2].items()}
    assert enviado["x-tela-token"] == "abc" and enviado["content-type"] == "application/json" and "cookie" not in enviado
    assert TelaFalsa.recebidos[-1][3] == corpo and r["status"] == 200


def test_ponte_recusa_o_que_nao_e_da_tela_sem_chamar_a_tela(tela):
    for metodo, caminho in (("GET", "/api/outra"), ("DELETE", "/"), ("GET", "/nota/../x")):
        assert nfse_ponte.encaminhar_local(tela, metodo, caminho, b"", {})["status"] == 404
    assert nfse_ponte.encaminhar_local(tela, "POST", "/api/emitir", b"x" * (nfse_ponte.LIMITE_CORPO + 1), {})["status"] == 413
    assert TelaFalsa.recebidos == []


def test_tela_desligada_vira_aviso_claro_e_nao_erro_feio():
    with socket.socket() as s:                       # uma porta livre: ninguém atende nela
        s.bind(("127.0.0.1", 0))
        livre = s.getsockname()[1]
    status, _, dados = nfse_ponte.resposta_de(nfse_ponte.encaminhar_local(livre, "GET", "/", b"", {}))
    assert status == 503 and "não está ligada" in json.loads(dados)["erro"]


# ---------------------------------------------------------------- Painel do Servidor RA e Painel do João

class EstadoFalso(RedeMixin):
    def __init__(self, cfg, pcs=(), segredo=b"s", demo=False):
        self.cfg, self._pcs, self.segredo, self.demo, self.so_ver = cfg, list(pcs), segredo, demo, False

    def pcs(self):
        return self._pcs


def test_servidor_ra_atende_o_pedido_do_painel_do_joao_e_confere_de_novo_quem_pediu(tela):
    cfg = _cfg(porta=tela)
    pcs = [{"pc": "DESKTOP-DO-JOAO", "papel": "principal"}]
    e = EstadoFalso(cfg, pcs)
    pedido = nfse_ponte.montar_pedido("POST", "/api/conferir", b'{"a": 1}', {"X-Tela-Token": "t", "Cookie": "x"}, "João", "DESKTOP-DO-JOAO")
    r = e.rede_nfse(pedido)
    assert r["status"] == 200 and TelaFalsa.recebidos[-1][3] == b'{"a": 1}'
    for quem, pc in (("Clara", "DESKTOP-DO-JOAO"), ("João", "DESKTOP-DA-CLARA"), (None, None)):
        with pytest.raises(PermissionError):
            e.rede_nfse({**pedido, "quem": quem, "pc": pc})
    with pytest.raises(PermissionError):                       # PC que não hospeda a tela
        EstadoFalso(_cfg(porta=tela, servidor="OUTRO-PC"), pcs).rede_nfse(pedido)
    with pytest.raises(PermissionError):                       # demonstração e modo casa nunca emitem
        EstadoFalso(cfg, pcs, demo=True).rede_nfse(pedido)
    with pytest.raises(PermissionError):
        e.rede_nfse({**pedido, "corpo_b64": "isto não é base64!"})


def test_operador_liga_a_tela_pelo_servidor_ra_e_a_senha_so_viaja_no_pedido_cifrado(monkeypatch, caplog):
    senha = "senha-inventada-123"
    # no PC do Bernardo: manda o pedido ao Servidor RA (a senha só dentro do pedido da rede)
    cfg_b = _cfg(servidor="SERVIDOR-RA", pcs_admin=[])
    cfg_b["nfse"]["pcs_emitem"] = {PC: "Bernardo"}
    e = EstadoFalso(cfg_b, [{"pc": "SERVIDOR-RA", "rede": "10.0.0.5:8766"}])
    chamadas = []
    monkeypatch.setattr("painel.estado_rede.rede_local.perguntar",
                        lambda segredo, endereco, acao, pedido, tempo=0: chamadas.append((endereco, acao, pedido)) or {"ok": True, "motivo": ""})
    # o nome do PC pode ter letra minúscula (o do GitHub tem): vai como é, e o Servidor RA compara sem ligar para isso
    monkeypatch.setattr(socket, "gethostname", lambda: PC.lower())
    assert e.nfse_ligar_pelo_servidor("Bernardo", senha) == (True, "")
    assert chamadas[0][1] == "nfse_ligar" and chamadas[0][2]["senha"] == senha and chamadas[0][2]["pc"].upper() == PC
    assert e.nfse_ligar_pelo_servidor("Bernardo", senha, sair=True) == (True, "") and chamadas[1][2]["senha"] == ""
    # no Servidor RA: confere quem pede e liga; recusa PC trocado, demonstração e PC que não hospeda a tela
    ligou = []
    monkeypatch.setattr(nfse_ponte, "ligar", lambda cfg, s, s2="": ligou.append(s) or (True, ""))
    monkeypatch.setattr(nfse_ponte, "desligar", lambda: ligou.append("desligou"))
    cfg_s = _cfg(pcs_admin=[])
    cfg_s["nfse"]["pcs_emitem"] = {"DESKTOP-DO-BERNARDO": "Bernardo"}
    s = EstadoFalso(cfg_s)
    caplog.set_level("DEBUG")
    assert s.rede_nfse_ligar({"quem": "Bernardo", "pc": "desktop-do-bernardo", "senha": senha}) == {"ok": True, "motivo": ""}
    assert ligou == [senha]
    assert s.rede_nfse_ligar({"quem": "Bernardo", "pc": "desktop-do-bernardo", "sair": True})["ok"] and ligou[-1] == "desligou"
    assert senha not in caplog.text
    for quem, pc in (("Cristian", "DESKTOP-DO-BERNARDO"), ("Bernardo", "DESKTOP-DA-CLARA"), (None, None)):
        with pytest.raises(PermissionError):
            s.rede_nfse_ligar({"quem": quem, "pc": pc, "senha": senha})
    with pytest.raises(PermissionError):
        EstadoFalso(cfg_s, demo=True).rede_nfse_ligar({"quem": "Bernardo", "pc": "DESKTOP-DO-BERNARDO", "senha": senha})
    with pytest.raises(PermissionError):
        EstadoFalso(_cfg(servidor="OUTRO-PC")).rede_nfse_ligar({"quem": "Bernardo", "pc": "DESKTOP-DO-BERNARDO", "senha": senha})
    assert ligou.count(senha) == 1


def test_painel_do_joao_pergunta_ao_servidor_ra_pela_rede_assinada(monkeypatch):
    cfg = _cfg(servidor="SERVIDOR-RA")
    e = EstadoFalso(cfg, [{"pc": "SERVIDOR-RA", "rede": "10.0.0.5:8766"}])
    chamadas = []

    def perguntar(segredo, endereco, acao, pedido, tempo=0):
        chamadas.append((endereco, acao, pedido, tempo))
        return {"status": 200, "tipo": "text/html", "corpo_b64": "b2k="}

    monkeypatch.setattr("painel.estado_rede.rede_local.perguntar", perguntar)
    status, tipo, dados = e.nfse_servir("GET", "/", b"", {"Cookie": "x"}, "João")
    assert (status, tipo, dados) == (200, "text/html", b"oi")
    endereco, acao, pedido, tempo = chamadas[0]
    assert (endereco, acao) == ("10.0.0.5:8766", "nfse") and pedido["quem"] == "João" and pedido["cabecalhos"] == {} and tempo > 150


def test_painel_do_joao_explica_quando_o_servidor_ra_nao_responde(monkeypatch):
    def cair(*a, **k):
        raise urllib.error.URLError("sem rede")

    monkeypatch.setattr("painel.estado_rede.rede_local.perguntar", cair)
    assert EstadoFalso(_cfg(servidor="SERVIDOR-RA"), []).nfse_servir("GET", "/", b"", {}, "João")[0] == 502         # PC não aparece na lista
    e = EstadoFalso(_cfg(servidor="SERVIDOR-RA"), [{"pc": "SERVIDOR-RA", "rede": "10.0.0.5:8766"}])
    status, _, dados = e.nfse_servir("GET", "/", b"", {}, "João")
    assert status == 502 and "Servidor RA" in json.loads(dados)["erro"]


# ---------------------------------------------------------------- as rotas /nfse/ do Painel (cookie, Host, Origin, quem pode)

def _painel(monkeypatch, tela_porta, nome="João", principal=True, so_ver=False, servidor=None):
    cfg = _cfg(porta=tela_porta, servidor=servidor)
    estado = EstadoFalso(cfg)
    estado.so_ver = so_ver
    estado.marca_tela = lambda: "v1"
    estado.atualizar = lambda: None
    monkeypatch.setattr(app_servidor, "nome_do_agente", lambda: nome)
    monkeypatch.setattr(app_servidor, "e_principal", lambda _cfg: principal)
    monkeypatch.setattr(identidade_pc, "pc_de_admin", lambda _cfg: False)
    monkeypatch.setattr(identidade_pc, "e_principal", lambda _cfg: principal)
    srv = ThreadingHTTPServer(("127.0.0.1", 0), app_servidor.criar_handler(estado, cfg, "token-de-teste", [0]))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, srv.server_address[1]


def _pedir(porta, metodo, caminho, corpo=None, cab=None):
    c = http.client.HTTPConnection("127.0.0.1", porta, timeout=15)
    c.request(metodo, caminho, body=corpo, headers={"Host": f"127.0.0.1:{app_servidor.PORTA}", **(cab or {})})
    r = c.getresponse()
    return r.status, r.read(), r


def _cookie(porta):
    status, _, r = _pedir(porta, "POST", "/api/nfse/sessao", b"{}", {"X-Token": "token-de-teste", "Content-Type": "application/json"})
    sc = r.getheader("Set-Cookie") or ""
    return status, sc, sc.split(";")[0]


def test_joao_abre_a_tela_pelo_painel_com_o_cookie_da_sessao(monkeypatch, tela):
    srv, porta = _painel(monkeypatch, tela)
    try:
        status, set_cookie, cookie = _cookie(porta)
        assert status == 200 and "HttpOnly" in set_cookie and "SameSite=Strict" in set_cookie and "Path=/nfse" in set_cookie
        assert _pedir(porta, "GET", "/nfse")[0] == 301
        status, corpo, r = _pedir(porta, "GET", "/nfse/", cab={"Cookie": cookie})
        assert status == 200 and corpo == b"<html>tela de emissao</html>" and r.getheader("X-Frame-Options") == "SAMEORIGIN"
        status, corpo, _ = _pedir(porta, "POST", "/nfse/api/emitir", b'{"v": 1}', {"Cookie": cookie, "Content-Type": "application/json",
                                                                                   "Origin": f"http://127.0.0.1:{app_servidor.PORTA}"})
        assert status == 200 and json.loads(corpo)["ok"] is True
    finally:
        srv.shutdown()
        srv.server_close()


def test_sem_cookie_origem_de_outro_site_ou_outro_host_a_tela_nao_abre(monkeypatch, tela):
    srv, porta = _painel(monkeypatch, tela)
    try:
        _, _, cookie = _cookie(porta)
        assert _pedir(porta, "GET", "/nfse/")[0] == 403
        assert _pedir(porta, "GET", "/nfse/", cab={"Cookie": "painel_nfse=errado"})[0] == 403
        # sem corpo: o servidor recusa pelo cabeçalho e não lê nada (com corpo sobrando o Windows às vezes derruba a resposta)
        assert _pedir(porta, "POST", "/nfse/api/emitir", None, {"Cookie": cookie, "Origin": "http://site-de-fora.com"})[0] == 403
        c = http.client.HTTPConnection("127.0.0.1", porta, timeout=10)
        c.request("GET", "/nfse/", headers={"Host": "painel.exemplo.com", "Cookie": cookie})
        assert c.getresponse().status == 403
        assert TelaFalsa.recebidos == []
    finally:
        srv.shutdown()
        srv.server_close()


@pytest.mark.parametrize("nome,principal,so_ver", [("Clara", True, False), ("João", False, False), ("João", True, True)])
def test_quem_nao_e_o_joao_no_pc_dele_nem_o_modo_casa_vê_a_tela_ou_ganha_cookie(monkeypatch, tela, nome, principal, so_ver):
    srv, porta = _painel(monkeypatch, tela, nome=nome, principal=principal, so_ver=so_ver, servidor=None if principal else "OUTRO-PC")   # nem principal, nem o Servidor RA
    try:
        assert "painel_nfse" not in _cookie(porta)[1] and _pedir(porta, "GET", "/nfse/")[0] == 404          # sem cookie nem tela
        assert _pedir(porta, "POST", "/nfse/api/emitir", None)[0] == 404
        assert TelaFalsa.recebidos == []
    finally:
        srv.shutdown()
        srv.server_close()


# ---------------------------------------------------------------- ligar a tela sem janela, com a senha digitada na aba (ADR-17)

TELA_DE_MENTIRA = '''
import json, sys, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
porta = int(sys.argv[sys.argv.index("--porta") + 1])
senha, chave = sys.stdin.buffer.readline().strip(), sys.stdin.buffer.readline().strip().decode()
if senha != b"senha-certa":
    print(json.dumps({"ok": False, "erro": "senha errada"}), flush=True)
    sys.exit(1)
class T(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass
    def do_GET(self):
        self.send_response(200 if self.headers.get("X-Painel-Chave") == chave else 403)
        self.send_header("Content-Length", "0")
        self.end_headers()
servidor = ThreadingHTTPServer(("127.0.0.1", porta), T)
print(json.dumps({"ok": True}), flush=True)
threading.Thread(target=lambda: (sys.stdin.buffer.read(), servidor.shutdown()), daemon=True).start()
servidor.serve_forever()
'''


def _porta_livre():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    porta = s.getsockname()[1]
    s.close()
    return porta


def _cfg_para_ligar(tmp_path, porta):
    (tmp_path / "nfse").mkdir()
    (tmp_path / "nfse" / "__init__.py").write_text("", encoding="utf-8")
    (tmp_path / "nfse" / "tela.py").write_text(TELA_DE_MENTIRA, encoding="utf-8")
    cfg = _cfg(porta=porta, servidor=socket.gethostname().upper())
    cfg["nfse"].update(pasta=str(tmp_path), pfx="hotel.pfx", python=sys.executable)
    return cfg


def test_a_senha_da_aba_liga_a_tela_e_sair_desliga(tmp_path):
    porta = _porta_livre()
    cfg = _cfg_para_ligar(tmp_path, porta)
    assert nfse_ponte.pode_ligar_aqui(cfg)
    try:
        assert nfse_ponte.ligar(cfg, "senha-errada") == (False, "senha errada") and not nfse_ponte.chave_da_tela()
        assert nfse_ponte.ligar(cfg, "") == (False, "Digite a senha do certificado.")
        assert nfse_ponte.ligar(cfg, "senha-certa") == (True, "")
        assert nfse_ponte.encaminhar_local(porta, "GET", "/", b"", {})["status"] == 200      # o Painel manda a chave
        c = http.client.HTTPConnection("127.0.0.1", porta, timeout=10)                       # outro programa do PC, sem ela
        c.request("GET", "/")
        assert c.getresponse().status == 403
    finally:
        processo = nfse_ponte._processo
        nfse_ponte.desligar()
    assert processo.poll() is not None and not nfse_ponte.chave_da_tela()


def test_janela_preta_ja_aberta_na_porta_pede_para_fechar(tmp_path):
    ocupada = socket.socket()
    ocupada.bind(("127.0.0.1", 0))
    ocupada.listen()
    try:
        ok, motivo = nfse_ponte.ligar(_cfg_para_ligar(tmp_path, ocupada.getsockname()[1]), "senha-certa")
        assert not ok and "janela preta" in motivo
    finally:
        ocupada.close()


def test_sem_pasta_e_certificado_configurados_a_aba_nao_pede_senha():
    assert not nfse_ponte.pode_ligar_aqui(_cfg(servidor=socket.gethostname().upper()))
    assert nfse_ponte.ligar(_cfg(), "qualquer")[0] is False


def test_as_rotas_de_ligar_exigem_a_senha_da_sessao_e_o_joao_no_pc_dele(monkeypatch, tela):
    pedidos = []
    monkeypatch.setattr(app_servidor.nfse_ponte, "ligar", lambda _cfg, senha, senha2="": pedidos.append(senha) or (True, ""))
    cab = {"X-Token": "token-de-teste", "Content-Type": "application/json"}
    srv, porta = _painel(monkeypatch, tela)
    try:
        status, corpo, _ = _pedir(porta, "POST", "/api/nfse/entrar", b'{"senha": "s3"}', cab)
        assert status == 200 and json.loads(corpo) == {"ok": True, "motivo": ""} and pedidos == ["s3"]
        assert _pedir(porta, "POST", "/api/nfse/entrar", None, {"X-Token": "outro"})[0] == 403
    finally:
        srv.shutdown()
        srv.server_close()
    srv, porta = _painel(monkeypatch, tela, nome="Clara")
    try:
        assert _pedir(porta, "POST", "/api/nfse/entrar", b"{}", cab)[0] == 403 and pedidos == ["s3"]
    finally:
        srv.shutdown()
        srv.server_close()


# ---------------------------------------------------------------- tela nativa: histórico pela ponte e PDF no programa do PC (13/12/2026)

def test_o_historico_passa_pela_ponte_com_o_codigo_da_pagina(tela):
    assert nfse_ponte.caminho_ok("GET", "/api/historico")
    nfse_ponte.encaminhar_local(tela, "GET", "/api/historico", b"", {"X-Tela-Token": "abc", "Cookie": "x"})
    _, caminho, cab, _ = TelaFalsa.recebidos[-1]
    cab = {k.lower(): v for k, v in cab.items()}
    assert caminho == "/api/historico" and cab["x-tela-token"] == "abc" and "cookie" not in cab


def test_abre_o_pdf_da_nota_so_pela_chave_e_so_neste_pc(tmp_path):
    abertos = []
    cfg = _cfg()
    cfg["nfse"]["pasta"] = str(tmp_path)
    pasta = tmp_path / nfse_ponte.PASTA_NOTAS
    pasta.mkdir()
    (pasta / f"NFSe_{CHAVE}.pdf").write_bytes(b"%PDF")
    assert nfse_ponte.abrir_pdf(cfg, CHAVE, abertos.append) == (True, "") and abertos == [str(pasta / f"NFSe_{CHAVE}.pdf")]
    for ruim in ("", "1" * 49, "..\\..\\x", "../" + "1" * 47, f"{CHAVE}.pdf", None):
        assert nfse_ponte.abrir_pdf(cfg, ruim, abertos.append)[0] is False, ruim
    assert nfse_ponte.abrir_pdf(cfg, "2" * 50, abertos.append) == (False, "PDF não encontrado.")
    outro = _cfg(servidor="OUTRO-PC")
    outro["nfse"]["pasta"] = str(tmp_path)
    assert nfse_ponte.abrir_pdf(outro, CHAVE, abertos.append)[0] is False and len(abertos) == 1


def test_rota_de_abrir_o_pdf_exige_a_sessao_e_o_joao_no_pc_dele(monkeypatch, tela):
    pedidos = []
    monkeypatch.setattr(app_servidor.nfse_ponte, "abrir_pdf", lambda _cfg, chave, **_k: pedidos.append(chave) or (True, ""))
    cab = {"X-Token": "token-de-teste", "Content-Type": "application/json"}
    corpo = json.dumps({"chave": CHAVE}).encode()
    srv, porta = _painel(monkeypatch, tela)
    try:
        status, resposta, _ = _pedir(porta, "POST", "/api/nfse/abrir_pdf", corpo, cab)
        assert status == 200 and json.loads(resposta)["ok"] is True and pedidos == [CHAVE]
        assert _pedir(porta, "POST", "/api/nfse/abrir_pdf", None, {"X-Token": "outro"})[0] == 403
    finally:
        srv.shutdown()
        srv.server_close()
    srv, porta = _painel(monkeypatch, tela, nome="Clara")
    try:
        assert _pedir(porta, "POST", "/api/nfse/abrir_pdf", corpo, cab)[0] == 403 and pedidos == [CHAVE]
    finally:
        srv.shutdown()
        srv.server_close()


def test_rota_dos_pendentes_so_para_o_joao_no_pc_dele_e_so_do_cecomtur(monkeypatch, tela):
    """ADR-22: a lista de pedidos do formulário não aparece para outro usuário nem sem o token do Painel."""
    pedido = {"chave": "k1", "hotel": "Cecomtur", "aba": "Solicitação Nota Fiscal (Cecomtur) (respostas)", "data": datetime.date.today().isoformat(),
              "carimbo": "01/01/2026 10:00:00", "email": "maria@exemplo.com.br", "nfs": [], "situacao": "aguardando_envio", "partes": 1, "dono": "",
              "campos": [("Nome Tomador", "Maria Exemplo"), ("Documento Tomador", "111.444.777-35")]}
    outro = {**pedido, "chave": "k2", "hotel": "Outro Hotel", "aba": "Solicitação Nota Fiscal (Outro Hotel) (respostas)"}
    monkeypatch.setattr(EstadoFalso, "fila", lambda self, dias=None: [pedido, outro], raising=False)
    email = {"pasta": "entrada", "hotel": "CECOMTUR", "classes": ["formulario"], "pc": "DESKTOP-DO-JOAO", "lido": False,
             "quando": f"{datetime.date.today().isoformat()}T10:07:00", "previa": "Enviado por: maria@exemplo.com.br <mailto:maria@exemplo.com.br>"}
    monkeypatch.setattr(EstadoFalso, "lista_correio", lambda self: {"emails": [email]}, raising=False)
    cab = {"X-Token": "token-de-teste", "Content-Type": "application/json"}
    srv, porta = _painel(monkeypatch, tela)
    try:
        status, resposta, _ = _pedir(porta, "POST", "/api/nfse/pendentes", b"{}", cab)
        corpo = json.loads(resposta)
        assert status == 200 and [p["chave"] for p in corpo["pendentes"]] == ["k1"] and corpo["pendentes"][0]["doc"] == "11144477735"
        assert corpo["emails"] == 1 and corpo["sem_pedido"] == 0
        assert _pedir(porta, "POST", "/api/nfse/pendentes", None, {"X-Token": "outro"})[0] == 403
    finally:
        srv.shutdown()
        srv.server_close()
    srv, porta = _painel(monkeypatch, tela, nome="Clara")
    try:
        assert _pedir(porta, "POST", "/api/nfse/pendentes", None, cab)[0] == 403
    finally:
        srv.shutdown()
        srv.server_close()


def test_nome_do_pdf_e_numero_titular_estada(tmp_path):
    chave = "42054072221391113000135" + "0000000003110" + "26" + "1" + "19895532130"
    assert len(chave) == 50 and nfse_ponte.numero_da_nfse(chave) == 3110
    assert nfse_ponte.nome_da_nota(chave, "Maria  de/Exemplo", "432 156") == "NF 3110 - MARIA DE EXEMPLO - 432156"
    assert nfse_ponte.nome_da_nota(chave, "", "") == "NF 3110"
    assert nfse_ponte.nome_da_nota("curta", "A", "1") == ""
    pasta = tmp_path / "estado"
    ok, nome, _ = nfse_ponte.guardar_nome({}, str(pasta), chave, "Maria de Exemplo", "432156")
    assert ok and nfse_ponte.nome_guardado(str(pasta), chave) == nome == "NF 3110 - MARIA DE EXEMPLO - 432156"
    assert not nfse_ponte.guardar_nome({}, str(pasta), "x", "A", "1")[0]


def test_pdf_ganha_copia_com_o_nome_certo_no_pc_que_emite(tmp_path):
    chave = "42054072221391113000135" + "0000000003110" + "26" + "1" + "19895532130"
    notas = tmp_path / "projeto" / nfse_ponte.PASTA_NOTAS
    notas.mkdir(parents=True)
    (notas / f"NFSe_{chave}.pdf").write_bytes(b"%PDF-1.4 teste")
    cfg = {"nfse": {"servidor_pc": PC, "pasta": str(tmp_path / "projeto")}}
    ok, nome, _ = nfse_ponte.guardar_nome(cfg, str(tmp_path / "estado"), chave, "Maria de Exemplo", "432156")
    copia = notas / nfse_ponte.PASTA_DAS_COPIAS / f"{nome}.pdf"
    assert ok and copia.read_bytes() == b"%PDF-1.4 teste"
    abertos = []
    assert nfse_ponte.abrir_pdf(cfg, chave, abrir=abertos.append, pasta_estado=str(tmp_path / "estado")) == (True, "")
    assert abertos == [str(copia)]


def test_baixar_salva_na_pasta_do_agente_sem_sobrescrever(tmp_path):
    chave = "26" + "1" + "19895532130" + "0" * 37
    chave = chave[:23] + "0000000003110" + chave[36:50] if len(chave) >= 50 else chave
    dropbox = tmp_path / "PC 1 - JOÃO" / "2026 - JOÃO"
    dropbox.mkdir(parents=True)
    cfg = {"dropbox_notas": {"pastas": [str(dropbox)]}}
    estado = tmp_path / "estado"
    nfse_ponte.guardar_nome(cfg, str(estado), chave, "Fulano de Tal", "410159")
    servir = lambda *_a: (200, "application/pdf", b"%PDF-1.4 novo")
    ok, caminho, _ = nfse_ponte.salvar_na_pasta(cfg, str(estado), chave, "João", servir)
    assert ok and caminho.endswith("NF 3110 - FULANO DE TAL - 410159.pdf") and os.path.isfile(caminho)
    open(caminho, "wb").write(b"%PDF-1.4 antigo")
    nfse_ponte.salvar_na_pasta(cfg, str(estado), chave, "João", servir)
    assert open(caminho, "rb").read() == b"%PDF-1.4 antigo"
    assert not nfse_ponte.salvar_na_pasta(cfg, str(estado), chave, "Clara", servir)[0]
    assert not nfse_ponte.salvar_na_pasta(cfg, str(estado), chave, "João", lambda *_a: (503, "", b"x"))[0]


def test_envio_guardado_junto_com_o_nome_e_marcado_como_enviado(tmp_path):
    chave = "1" * 50
    nfse_ponte.guardar_nome({}, str(tmp_path), chave, "Fulano", "410159", {"para": "h@exemplo.com", "email_id": "abc", "outro": "x"})
    nfse_ponte.guardar_nome({}, str(tmp_path), chave, "Fulano de Tal", "410159")   # o Baixar renomeia sem perder o e-mail
    d = nfse_ponte.envios(str(tmp_path))[chave]
    assert d["para"] == "h@exemplo.com" and d["email_id"] == "abc" and "outro" not in d and "FULANO DE TAL" in d["nome"]
    assert nfse_ponte.marcar_enviada(str(tmp_path), [chave, "lixo"], "2026-12-13T15:00:00")
    assert nfse_ponte.envios(str(tmp_path))[chave]["enviada"].startswith("2026-12-13") and "lixo" not in nfse_ponte.envios(str(tmp_path))


def test_envio_que_falhou_tira_a_marca_de_enviada(tmp_path):
    chave = "2" * 50
    nfse_ponte.marcar_enviada(str(tmp_path), [chave], "2026-12-13T15:00:00")
    nfse_ponte.marcar_enviada(str(tmp_path), [chave], "")
    assert "enviada" not in nfse_ponte.envios(str(tmp_path))[chave]


def test_atualiza_o_projeto_antes_de_ligar_e_avisa_quando_nao_da(tmp_path, monkeypatch):
    assert nfse_ponte.atualizar_projeto(str(tmp_path)) == ""                 # pasta sem git: não faz nada
    (tmp_path / ".git").mkdir()
    chamadas = []

    def rodar(comando, **opcoes):
        chamadas.append((comando, opcoes["env"]["GIT_TERMINAL_PROMPT"]))
        return type("R", (), {"returncode": len(chamadas) - 1})()
    monkeypatch.setattr(nfse_ponte.subprocess, "run", rodar)
    assert nfse_ponte.atualizar_projeto(str(tmp_path)) == ""
    assert "não consegui atualizar" in nfse_ponte.atualizar_projeto(str(tmp_path))
    assert chamadas[0] == (["git", "-C", str(tmp_path), "pull", "--ff-only", "-q"], "0")


def test_arquivo_de_nomes_estragado_vai_para_o_lado_antes_de_gravar(tmp_path):
    arq = tmp_path / nfse_ponte.ARQUIVO_DOS_NOMES
    arq.write_text("{ metade de um arquivo", encoding="utf-8")
    chave = "1" * 50
    assert nfse_ponte.marcar_enviada(str(tmp_path), [chave], "2026-12-14T10:00")
    assert (tmp_path / (nfse_ponte.ARQUIVO_DOS_NOMES + ".estragado")).read_text(encoding="utf-8") == "{ metade de um arquivo"
    assert nfse_ponte.envios(str(tmp_path))[chave]["enviada"] == "2026-12-14T10:00"


def test_ponte_deixa_passar_so_a_rota_de_resolver_duvida_e_so_por_post_exato():
    assert nfse_ponte.caminho_ok("POST", "/api/duvida/resolver")
    assert nfse_ponte.caminho_ok("POST", "/api/ligar_hotel") and not nfse_ponte.caminho_ok("POST", "/api/ligar_hotel/x")
    assert not nfse_ponte.caminho_ok("POST", "/api/duvida/resolver/x") and not nfse_ponte.caminho_ok("POST", "/api/duvida")
    assert not nfse_ponte.caminho_ok("DELETE", "/api/duvida/resolver")


def test_copiar_arquivo_para_a_area_de_transferencia_usa_o_windows_e_so_com_arquivo_que_existe(tmp_path):
    arquivo = tmp_path / "NF 510 - MARIA EXEMPLO - 26700.pdf"
    arquivo.write_bytes(b"%PDF-1.4")
    chamadas = []

    def falso(comando, **opcoes):
        chamadas.append((comando, opcoes["env"]["PAINEL_ARQUIVO"]))
        return type("R", (), {"returncode": 0})()
    assert nfse_ponte.copiar_arquivo_para_area(str(arquivo), executar=falso) is True
    assert "Set-Clipboard" in chamadas[0][0][-1] and chamadas[0][1] == str(arquivo)   # o caminho vai por variável, não dentro do comando
    assert nfse_ponte.copiar_arquivo_para_area(str(tmp_path / "nao_existe.pdf"), executar=falso) is False
    assert nfse_ponte.copiar_arquivo_para_area("", executar=falso) is False and len(chamadas) == 1
    assert nfse_ponte.copiar_arquivo_para_area(str(arquivo), executar=lambda *a, **k: type("R", (), {"returncode": 1})()) is False


def test_segunda_senha_vai_so_pela_entrada_padrao_e_so_quando_digitada(monkeypatch, tmp_path):
    """Braz (17/12/2026): certificado com outra senha. A segunda senha segue pela entrada, depois da chave, e liga --senhas-extras."""
    import io

    cfg = _cfg(pcs_admin=[])
    cfg["nfse"].update(pasta=str(tmp_path), pfx="hotel.pfx", python="python-falso")
    monkeypatch.setattr(nfse_ponte, "_porta_ocupada", lambda porta: False)
    monkeypatch.setattr(nfse_ponte, "atualizar_projeto", lambda pasta: "")
    monkeypatch.setattr(nfse_ponte, "_processo", None)

    class Falso:
        def __init__(self, comando, **_):
            Falso.comando = comando
            self.stdin = io.BytesIO()
            self.stdin.close = lambda: None
            Falso.entrada = self.stdin
            self.stdout = io.StringIO('{"ok": true}\n')

        def poll(self):
            return None

        def kill(self):
            pass

        def wait(self, timeout=None):
            pass

    monkeypatch.setattr(nfse_ponte.subprocess, "Popen", Falso)
    assert nfse_ponte.ligar(cfg, "primeira-inventada", "segunda-inventada") == (True, "")
    assert Falso.comando[-2:] == ["--senhas-extras", "1"] and not any("inventada" in a for a in Falso.comando)
    linhas = Falso.entrada.getvalue().split(b"\n")
    assert linhas[0] == b"primeira-inventada" and linhas[2] == b"segunda-inventada"
    nfse_ponte.desligar()
    monkeypatch.setattr(nfse_ponte, "_processo", None)
    nfse_ponte._chave = ""
    assert nfse_ponte.ligar(cfg, "so-uma-inventada") == (True, "")
    assert "--senhas-extras" not in Falso.comando and Falso.entrada.getvalue().count(b"\n") == 2
    assert nfse_ponte.ligar(cfg, "a", "b\nc") == (False, "A segunda senha não pode ter quebra de linha.")


def test_prazo_para_ligar_a_tela_aguenta_o_notebook_frio_depois_de_reiniciar():
    """22/12/2026: ligar levou 45 s logo depois do reinício (22 s com tudo quente) e o prazo de 40 s recusava a senha certa."""
    assert nfse_ponte.PRAZO_PARA_LIGAR >= 120
