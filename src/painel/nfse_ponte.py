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

Sem janela preta (12/12/2026, ADR-17): com `nfse.pasta` e `nfse.pfx` no config.local.json do PC que hospeda, a própria aba pede a
senha do certificado e o Painel liga o projeto de NFS-e por trás. A senha vai direto para o processo da tela, só em memória.
"""
import base64
import hashlib
import hmac
import http.client
import json
import os
import queue
import re
import secrets
import shutil
import socket
import subprocess
import threading

PORTA_PADRAO = 8780
LIMITE_CORPO = 2 * 1024 * 1024          # o que a tela de emissão manda é pequeno (texto de reserva e formulário)
TEMPO_LOCAL = 150                         # emitir leva até ~90 s no governo; a ponte espera mais que isso
CAMINHOS = tuple(re.compile(p) for p in (r"/", r"/index\.html", r"/api/(?:base|conferir|ler_reserva|preparar|emitir|historico)",
                                         r"/nota/[0-9A-Za-z]{50}\.pdf"))
METODOS = ("GET", "POST")
CABECALHOS_QUE_VAO = ("content-type", "x-tela-token")
NOME_DO_COOKIE = "painel_nfse"
PASTA_NOTAS = "saida_nfse_real"                # onde o projeto de NFS-e guarda as notas reais
_CHAVE_DE_NOTA = re.compile(r"[0-9A-Za-z]{50}")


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
    if not 1024 <= porta <= 65535:
        return None
    achado = {"servidor_pc": pc, "porta": porta}
    for chave in ("pasta", "pfx", "python"):            # só para ligar a tela daqui (config.local.json)
        if str(c.get(chave) or "").strip():
            achado[chave] = os.path.expandvars(str(c[chave]).strip())
    return achado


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
        vao = cabecalhos_permitidos(cabecalhos)
        if chave := chave_da_tela():                     # tela ligada pelo Painel: só atende quem tem a chave
            vao["X-Painel-Chave"] = chave
        con.request(metodo, caminho, body=corpo or None, headers=vao)
        r = con.getresponse()
        dados = r.read()
        return _resposta(r.status, r.getheader("Content-Type") or "application/octet-stream", dados)
    except OSError:
        return _erro(503, "A tela de emissão não está ligada.")
    except http.client.HTTPException:
        return _erro(502, "A tela de emissão respondeu de um jeito que não entendi.")


# ---------------------------------------------------------------- ligar a tela sem janela (ADR-17)
_processo, _chave, _trava = None, "", threading.Lock()
PRAZO_PARA_LIGAR = 40


def pode_ligar_aqui(cfg):
    """A aba mostra o campo de senha: a tela é deste PC e a configuração diz onde estão o projeto e o certificado."""
    c = configuracao(cfg)
    return bool(c and hospeda_aqui(cfg) and c.get("pasta") and c.get("pfx"))


def chave_da_tela():
    return _chave if _processo and _processo.poll() is None else ""


def _porta_ocupada(porta):
    try:
        with socket.create_connection(("127.0.0.1", porta), timeout=1):
            return True
    except OSError:
        return False


def ligar(cfg, senha):
    """Roda o projeto de NFS-e sem janela e entrega a senha pela entrada padrão (nunca pela linha de comando, variável ou
    arquivo). -> (ok, motivo). A senha nunca entra em log nem em mensagem."""
    global _processo, _chave
    if not pode_ligar_aqui(cfg):
        return False, "Este PC não está configurado para ligar a tela de emissão."
    if not senha or "\n" in senha or "\r" in senha:
        return False, "Digite a senha do certificado."
    c = configuracao(cfg)
    with _trava:
        if chave_da_tela():
            return True, ""
        if _porta_ocupada(c["porta"]):
            return False, "Já tem uma tela de emissão aberta neste PC (a janela preta). Feche a janela e tente de novo."
        # sem as variáveis do ambiente do Painel: o projeto de NFS-e roda no Python normal do PC, com as bibliotecas dele
        fora = ("__PYVENV_LAUNCHER__", "PYTHONHOME", "PYTHONPATH", "NFSE_CERT_SENHA")
        ambiente = {k: v for k, v in os.environ.items() if k.upper() not in fora}
        comando = [c.get("python") or shutil.which("python") or "python", "-m", "nfse.tela", "--pelo-painel",
                   "--porta", str(c["porta"]), "--pfx", c["pfx"]]
        chave = secrets.token_urlsafe(24)
        try:
            p = subprocess.Popen(comando, cwd=c["pasta"], env=ambiente, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                 stderr=subprocess.DEVNULL, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            p.stdin.write(senha.encode("utf-8") + b"\n" + chave.encode("ascii") + b"\n")
            p.stdin.flush()
        except OSError:
            return False, "Não consegui abrir o projeto de NFS-e. Confira a pasta dele no config.local.json."
        linhas = queue.Queue()
        threading.Thread(target=lambda: linhas.put(p.stdout.readline()), daemon=True).start()
        try:
            r = json.loads(linhas.get(timeout=PRAZO_PARA_LIGAR))
        except (queue.Empty, ValueError):
            p.kill()
            return False, "O projeto de NFS-e não respondeu ao ligar."
        if not r.get("ok"):
            return False, str(r.get("erro") or "não ligou")[:300]
        _processo, _chave = p, chave
        return True, ""


def desligar():
    """Fecha a entrada da tela ligada pelo Painel: ela termina sozinha (esperando uma emissão em andamento acabar)."""
    global _processo, _chave
    with _trava:
        p, _processo, _chave = _processo, None, ""
    if p:
        try:
            p.stdin.close()
            p.wait(timeout=5)
        except (OSError, subprocess.TimeoutExpired):
            pass


def abrir_pdf(cfg, chave, abrir=None):
    """Abre o PDF de uma nota no programa de PDF deste PC (a janela do Painel não abre outra janela). Só quando o projeto de
    NFS-e é deste PC; o nome do arquivo sai da chave conferida, nunca de um caminho vindo da tela. -> (ok, motivo)."""
    if not _CHAVE_DE_NOTA.fullmatch(str(chave or "")):
        return False, "Chave de nota inválida."
    c = configuracao(cfg)
    if not (c and hospeda_aqui(cfg) and c.get("pasta")):
        return False, "O PDF está no PC que emite."
    arquivo = os.path.join(c["pasta"], PASTA_NOTAS, f"NFSe_{chave}.pdf")
    if not os.path.isfile(arquivo):
        return False, "PDF não encontrado."
    try:
        (abrir or os.startfile)(arquivo)
    except OSError:
        return False, "Não consegui abrir o PDF."
    return True, ""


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
