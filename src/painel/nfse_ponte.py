"""Ponte para a tela de emissão de NFS-e (projeto NFS-e Automática) dentro da página "Notas fiscais" (12/12/2026, pedido do João).

A tela de emissão roda SÓ no Servidor RA (é lá que ficam o certificado e a senha, digitada pelo João), em 127.0.0.1:<porta>.
O Painel a mostra num quadro em `/nfse/`, e só para o João:
- neste PC (o Servidor RA), o Painel conversa direto com a tela;
- no PC do João, o Painel pergunta ao Painel do Servidor RA pela conversa assinada e cifrada que os PCs já usam (`/rede/nfse`,
  `rede_local`): a tela de emissão nunca fica aberta na rede.

Travas, todas deste módulo ou de quem o chama:
- só o administrador (João, ou o usuário "Servidor RA") no PC dele; modo casa e demonstração NÃO valem (diferente das abas de admin);
- só os endereços da tela de emissão e só GET e POST; só os cabeçalhos Content-Type e X-Tela-Token vão adiante;
- quem atende, no Servidor RA, confere de novo quem pediu e de qual PC.
A frase de confirmação e o clique em "Emitir agora" continuam sendo do João, na tela de emissão.
"""
import base64
import hashlib
import hmac
import http.client
import json
import re
import socket

PORTA_PADRAO = 8780
LIMITE_CORPO = 2 * 1024 * 1024          # o que a tela de emissão manda é pequeno (texto de reserva e formulário)
TEMPO_LOCAL = 150                         # emitir leva até ~90 s no governo; a ponte espera mais que isso
CAMINHOS = tuple(re.compile(p) for p in (r"/", r"/index\.html", r"/api/(?:base|conferir|ler_reserva|preparar|emitir)",
                                         r"/nota/[0-9A-Za-z]{50}\.pdf"))
METODOS = ("GET", "POST")
CABECALHOS_QUE_VAO = ("content-type", "x-tela-token")
NOME_DO_COOKIE = "painel_nfse"


def configuracao(cfg):
    """-> {"servidor_pc": "NOME-DO-PC", "porta": 8780}, ou None se o Painel não tem a tela de emissão configurada."""
    c = (cfg or {}).get("nfse") or {}
    pc = str(c.get("servidor_pc") or "").strip().upper()
    if not pc:
        return None
    try:
        porta = int(c.get("porta") or PORTA_PADRAO)
    except (TypeError, ValueError):
        return None
    return {"servidor_pc": pc, "porta": porta} if 1024 <= porta <= 65535 else None


def hospeda_aqui(cfg, pc=None):
    c = configuracao(cfg)
    return bool(c and c["servidor_pc"] == (pc or socket.gethostname()).upper())


def admins(cfg):
    return list((cfg.get("painel", {}) or {}).get("admins") or ["João"])


def pode_usar(cfg, nome, e_principal, e_pc_admin, bloqueado):
    """Quem vê a tela de emissão: o administrador, no PC dele. `bloqueado` = modo casa ou demonstração (não valem aqui)."""
    return bool(configuracao(cfg)) and not bloqueado and nome in admins(cfg) and bool(e_principal or e_pc_admin)


def pedido_permitido(cfg, quem, pc, pcs):
    """No Servidor RA: o pedido que chegou pela rede veio do administrador e de um PC de administrador?
    `pcs` = linhas da aba PCs_Painel (papel "principal" = PC do João)."""
    admin_pcs = {str(x).upper() for x in (cfg.get("painel", {}) or {}).get("pcs_admin") or []}
    admin_pcs |= {str(p.get("pc", "")).upper() for p in pcs or [] if p.get("papel") == "principal"}
    return quem in admins(cfg) and str(pc or "").upper() in admin_pcs


def caminho_ok(metodo, caminho):
    return metodo in METODOS and any(r.fullmatch(caminho or "") for r in CAMINHOS)


def cookie_esperado(token):
    return hmac.new(str(token).encode(), b"painel-nfse", hashlib.sha256).hexdigest()


def cookie_ok(cabecalho_cookie, token):
    for parte in str(cabecalho_cookie or "").split(";"):
        nome, _, valor = parte.strip().partition("=")
        if nome == NOME_DO_COOKIE and hmac.compare_digest(valor, cookie_esperado(token)):
            return True
    return False


def cabecalhos_permitidos(cabecalhos):
    return {k.lower(): str(v) for k, v in (cabecalhos or {}).items() if k.lower() in CABECALHOS_QUE_VAO}


def _resposta(status, tipo, dados):
    return {"status": status, "tipo": tipo, "corpo_b64": base64.b64encode(dados).decode("ascii")}


def _erro(status, texto):
    return _resposta(status, "application/json; charset=utf-8", json.dumps({"erro": texto}, ensure_ascii=False).encode("utf-8"))


def encaminhar_local(porta, metodo, caminho, corpo, cabecalhos, tempo=TEMPO_LOCAL, conectar=http.client.HTTPConnection):
    """Entrega o pedido à tela de emissão deste PC (127.0.0.1:porta) e devolve {"status", "tipo", "corpo_b64"}."""
    if not caminho_ok(metodo, caminho):
        return _erro(404, "não existe")
    if len(corpo or b"") > LIMITE_CORPO:
        return _erro(413, "pedido grande demais")
    try:
        con = conectar("127.0.0.1", porta, timeout=tempo)
        con.request(metodo, caminho, body=corpo or None, headers=cabecalhos_permitidos(cabecalhos))
        r = con.getresponse()
        dados = r.read()
        return _resposta(r.status, r.getheader("Content-Type") or "application/octet-stream", dados)
    except OSError:
        return _erro(503, "A tela de emissão não está ligada no Servidor RA. Abra abrir_tela_real.cmd lá e digite a senha do certificado.")
    except http.client.HTTPException:
        return _erro(502, "A tela de emissão respondeu de um jeito que não entendi.")


def montar_pedido(metodo, caminho, corpo, cabecalhos, quem, pc):
    """Pedido que o PC do João manda ao Servidor RA (vai dentro do /rede/nfse, assinado e cifrado)."""
    return {"metodo": metodo, "caminho": caminho, "corpo_b64": base64.b64encode(corpo or b"").decode("ascii"),
            "cabecalhos": cabecalhos_permitidos(cabecalhos), "quem": quem, "pc": pc}


def corpo_do_pedido(pedido):
    try:
        return base64.b64decode(str(pedido.get("corpo_b64") or ""), validate=True)
    except ValueError:
        return None


def resposta_de(r):
    """{"status", "tipo", "corpo_b64"} (ou {"erro"}) -> (status, tipo, bytes)."""
    if not isinstance(r, dict) or r.get("erro") or "status" not in r:
        texto = str((r or {}).get("erro") or "sem resposta")[:200] if isinstance(r, dict) else "sem resposta"
        return 502, "application/json; charset=utf-8", json.dumps({"erro": texto}, ensure_ascii=False).encode("utf-8")
    return int(r["status"]), str(r.get("tipo") or "application/octet-stream"), base64.b64decode(r.get("corpo_b64") or "")
