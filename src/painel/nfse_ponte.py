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

from sistema.arquivos import salvar_json

PORTA_PADRAO = 8780
LIMITE_CORPO = 2 * 1024 * 1024          # o que a tela de emissão manda é pequeno (texto de reserva e formulário)
TEMPO_LOCAL = 150                         # emitir leva até ~90 s no governo; a ponte espera mais que isso
CAMINHOS = tuple(re.compile(p) for p in (r"/", r"/index\.html", r"/api/(?:base|conferir|ler_reserva|preparar|emitir|historico|duvida/resolver|ligar_hotel)",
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


def pcs_emitem(cfg):
    """PCs de operadores (não administradores) que também conferem e emitem (João, 17/12/2026: Bernardo e Cristian).
    `nfse.pcs_emitem` no config.json: {"NOME-DO-PC": "Operador"}. Cada PC vale só para o operador ao lado dele."""
    c = ((cfg or {}).get("nfse") or {}).get("pcs_emitem") or {}
    if not isinstance(c, dict):
        return {}
    return {str(pc).strip().upper(): str(quem).strip() for pc, quem in c.items()
            if str(pc).strip() and not str(pc).startswith("_") and str(quem).strip()}


def pode_usar(cfg, nome, e_principal, e_servidor, bloqueado, pc=None):
    """Quem vê a tela de emissão: o administrador, só no PC principal (o do João) ou no Servidor RA (o que hospeda a tela); e o
    operador de um PC listado em `nfse.pcs_emitem`, só nesse PC. Os PCs de `painel.pcs_admin` (ex.: o de casa) têm as abas de
    admin, mas não emitem (João, 14/12/2026). `bloqueado` = modo casa ou demonstração (não valem aqui)."""
    if not configuracao(cfg) or bloqueado:
        return False
    if nome in admins(cfg) and bool(e_principal or e_servidor):
        return True
    return bool(pc) and bool(nome) and pcs_emitem(cfg).get(str(pc).upper()) == nome


def pedido_permitido(cfg, quem, pc, pcs):
    """No Servidor RA: o pedido que chegou pela rede veio do administrador e de um PC de administrador (ou do operador de um
    PC de `nfse.pcs_emitem`)? `pcs` = linhas da aba PCs_Painel (papel "principal" = PC do João)."""
    if not quem or not pc:
        return False
    emitem = {str(p.get("pc", "")).upper() for p in pcs or [] if p.get("papel") == "principal"}
    emitem.add((configuracao(cfg) or {}).get("servidor_pc") or "")
    if quem in admins(cfg) and str(pc).upper() in emitem:
        return True
    return pcs_emitem(cfg).get(str(pc).upper()) == quem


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
PRAZO_PARA_LIGAR = 150   # segundos. Ligar leva ~22 s com o notebook aquecido e passou de 45 s logo depois de reiniciar (22/12/2026): 40 s recusava a senha certa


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


def atualizar_projeto(pasta):
    """Traz do GitHub a versão nova do projeto de NFS-e antes de ligar a tela, para o que muda lá chegar neste PC sem comando
    nenhum. Só avanço simples (nunca sobrescreve o que foi mudado aqui) e nunca pede senha. -> aviso ("" = em dia)."""
    if not os.path.isdir(os.path.join(pasta, ".git")):
        return ""
    ambiente = {**os.environ, "GIT_TERMINAL_PROMPT": "0", "GCM_INTERACTIVE": "never"}
    try:
        r = subprocess.run(["git", "-C", pasta, "pull", "--ff-only", "-q"], env=ambiente, timeout=30, capture_output=True,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        if r.returncode == 0:
            return ""
    except (OSError, subprocess.SubprocessError):
        pass
    return "A tela ligou, mas não consegui atualizar o projeto de NFS-e deste PC: ela está na versão anterior."


def ligar(cfg, senha, senha2=""):
    """Roda o projeto de NFS-e sem janela e entrega a senha pela entrada padrão (nunca pela linha de comando, variável ou
    arquivo). -> (ok, motivo). A senha nunca entra em log nem em mensagem.
    `senha2` (opcional): uma segunda senha, para hotéis cujo certificado tem outra senha (Braz, 17/12/2026); vai pelo mesmo caminho."""
    global _processo, _chave
    if not pode_ligar_aqui(cfg):
        return False, "Este PC não está configurado para ligar a tela de emissão."
    if not senha or "\n" in senha or "\r" in senha:
        return False, "Digite a senha do certificado."
    senha2 = str(senha2 or "")
    if "\n" in senha2 or "\r" in senha2:
        return False, "A segunda senha não pode ter quebra de linha."
    c = configuracao(cfg)
    with _trava:
        if chave_da_tela():
            return True, ""
        if _porta_ocupada(c["porta"]):
            return False, "Já tem uma tela de emissão aberta neste PC (a janela preta). Feche a janela e tente de novo."
        # sem as variáveis do ambiente do Painel: o projeto de NFS-e roda no Python normal do PC, com as bibliotecas dele
        fora = ("__PYVENV_LAUNCHER__", "PYTHONHOME", "PYTHONPATH", "NFSE_CERT_SENHA")
        ambiente = {k: v for k, v in os.environ.items() if k.upper() not in fora}
        aviso = atualizar_projeto(c["pasta"])
        comando = [c.get("python") or shutil.which("python") or "python", "-m", "nfse.tela", "--pelo-painel",
                   "--porta", str(c["porta"]), "--pfx", c["pfx"]]
        if senha2:
            comando += ["--senhas-extras", "1"]
        chave = secrets.token_urlsafe(24)
        try:
            p = subprocess.Popen(comando, cwd=c["pasta"], env=ambiente, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                 stderr=subprocess.DEVNULL, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            p.stdin.write(senha.encode("utf-8") + b"\n" + chave.encode("ascii") + b"\n" + (senha2.encode("utf-8") + b"\n" if senha2 else b""))
            p.stdin.flush()
        except OSError:
            return False, "Não consegui abrir o projeto de NFS-e. Confira a pasta dele no config.local.json."
        linhas = queue.Queue()
        threading.Thread(target=lambda: linhas.put(p.stdout.readline()), daemon=True).start()
        try:
            r = json.loads(linhas.get(timeout=PRAZO_PARA_LIGAR))
        except (queue.Empty, ValueError):
            p.kill()
            return False, f"O projeto de NFS-e demorou mais de {PRAZO_PARA_LIGAR} s para ligar. Espere o Painel terminar de abrir e tente de novo."
        if not r.get("ok"):
            return False, str(r.get("erro") or "não ligou")[:300]
        _processo, _chave = p, chave
        return True, aviso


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


_INVALIDOS_NO_NOME = re.compile(r'[\\/:*?"<>|\x00-\x1f]')
ARQUIVO_DOS_NOMES = "nfse_nomes.json"
PASTA_DAS_COPIAS = "notas"                      # dentro de saida_nfse_real: os PDFs com o nome "NF n - TITULAR - ESTADA"


def numero_da_nfse(chave):
    """O número da NFS-e está dentro da chave de acesso (13 dígitos depois de município, ambiente, tipo e CNPJ). 0 = chave inválida."""
    chave = str(chave or "")
    return int(chave[23:36]) if _CHAVE_DE_NOTA.fullmatch(chave) and chave[23:36].isdigit() else 0


def nome_da_nota(chave, titular, estada):
    """"NF 3110 - NOME DO TITULAR - 410159" (pedido do João, 13/12/2026): número da nota, titular da reserva e nº da estada.
    Tira só o que o Windows não aceita em nome de arquivo. "" se a chave não for de nota."""
    n = numero_da_nfse(chave)
    if not n:
        return ""
    nome = re.sub(r"\s+", " ", _INVALIDOS_NO_NOME.sub(" ", str(titular or ""))).strip().upper()
    partes = [f"NF {n}", nome, re.sub(r"\D", "", str(estada or ""))[:12]]
    return " - ".join(p for p in partes if p)[:150].strip(" .")


def _nomes_guardados(pasta_estado):
    try:
        with open(os.path.join(pasta_estado, ARQUIVO_DOS_NOMES), encoding="utf-8") as f:
            dados = json.load(f)
        return dados if isinstance(dados, dict) else {}
    except (OSError, ValueError):
        return {}


def _gravar_nomes(pasta_estado, dados):
    """Grava os nomes. Arquivo estragado vai para ".estragado" antes: nunca é sobrescrito sem deixar cópia."""
    caminho = os.path.join(pasta_estado, ARQUIVO_DOS_NOMES)
    if os.path.isfile(caminho):
        try:
            with open(caminho, encoding="utf-8") as f:
                json.load(f)
        except ValueError:
            os.replace(caminho, caminho + ".estragado")
    salvar_json(caminho, dados)


def nome_guardado(pasta_estado, chave):
    return str((_nomes_guardados(pasta_estado).get(str(chave)) or {}).get("nome") or "")


def _copia_com_nome(cfg, chave, nome):
    """Se o projeto de NFS-e é deste PC e o PDF existe, deixa uma cópia com o nome certo. -> caminho da cópia ou None."""
    c = configuracao(cfg)
    if not (nome and c and hospeda_aqui(cfg) and c.get("pasta")):
        return None
    origem = os.path.join(c["pasta"], PASTA_NOTAS, f"NFSe_{chave}.pdf")
    if not os.path.isfile(origem):
        return None
    pasta = os.path.join(c["pasta"], PASTA_NOTAS, PASTA_DAS_COPIAS)
    destino = os.path.join(pasta, f"{nome}.pdf")
    try:
        os.makedirs(pasta, exist_ok=True)
        if not os.path.isfile(destino):
            shutil.copyfile(origem, destino)
    except OSError:
        return None
    return destino


def guardar_nome(cfg, pasta_estado, chave, titular, estada, envio=None):
    """Chamado quando a nota sai: guarda o nome ("NF n - TITULAR - ESTADA") e, no PC que emite, já deixa o PDF com esse nome. -> (ok, nome, motivo)."""
    nome = nome_da_nota(chave, titular, estada)
    if not nome:
        return False, "", "Chave de nota inválida."
    dados = _nomes_guardados(pasta_estado)
    para_enviar = {k: str(v)[:400] for k, v in (envio or {}).items() if k in ("para", "email_id", "conta") and v}
    dados[str(chave)] = {**(dados.get(str(chave)) or {}), "nome": nome, **para_enviar}   # aba Enviar: para quem vai a nota
    try:
        _gravar_nomes(pasta_estado, dados)
    except OSError:
        return False, nome, "Não consegui guardar o nome."
    _copia_com_nome(cfg, chave, nome)
    return True, nome, ""


def abrir_pdf(cfg, chave, abrir=None, pasta_estado=""):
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
    arquivo = _copia_com_nome(cfg, chave, nome_guardado(pasta_estado, chave) if pasta_estado else "") or arquivo   # abre o que tem o nome certo
    try:
        (abrir or os.startfile)(arquivo)
    except OSError:
        return False, "Não consegui abrir o PDF."
    return True, ""

def envios(pasta_estado):
    """O que o Painel sabe de cada nota para a aba Enviar: {chave: {"nome", "para", "email_id", "conta", "enviada"}}."""
    return _nomes_guardados(pasta_estado)


def marcar_enviada(pasta_estado, chaves, quando):
    """Anota que o pedido de envio destas notas foi entregue (quando="" tira a marca: o envio falhou). -> True se gravou."""
    dados = _nomes_guardados(pasta_estado)
    for chave in chaves or []:
        if _CHAVE_DE_NOTA.fullmatch(str(chave)):
            nota = {**(dados.get(str(chave)) or {}), "enviada": str(quando)}
            if not quando:
                del nota["enviada"]
            dados[str(chave)] = nota
    try:
        _gravar_nomes(pasta_estado, dados)
    except OSError:
        return False
    return True


def pasta_do_agente(cfg, agente):
    """Pasta do Dropbox onde este agente guarda as notas (config `dropbox_notas.pastas`, %USERPROFILE% expandido).
    Prefere a que já existe; se nenhuma existe, a que tem a pasta-mãe aqui. -> caminho ou None."""
    from painel import notas_dropbox
    candidatas = [os.path.expandvars(str(p)) for p in ((cfg or {}).get("dropbox_notas") or {}).get("pastas") or []
                  if notas_dropbox.agente_da_pasta(p) == agente]
    for p in candidatas:
        if os.path.isdir(p):
            return p
    return next((p for p in candidatas if os.path.isdir(os.path.dirname(p))), None)


def salvar_na_pasta(cfg, pasta_estado, chave, agente, servir, nome_padrao=""):
    """"Baixar": pede o PDF da nota (daqui ou ao Servidor RA, por `servir`) e salva como "NF n - TITULAR - ESTADA.pdf" na pasta do
    agente. Nunca sobrescreve: se o nome já existe, mantém o arquivo que está lá. -> (ok, caminho, motivo)."""
    if not _CHAVE_DE_NOTA.fullmatch(str(chave or "")):
        return False, "", "Chave de nota inválida."
    padrao = re.sub(r'[\\/:*?"<>|\r\n]+', " ", str(nome_padrao or "")).strip()[:150]
    nome = nome_guardado(pasta_estado, chave) or padrao or f"NF {numero_da_nfse(chave)}"
    pasta = pasta_do_agente(cfg, agente)
    if not pasta:
        return False, "", f"Não achei a pasta do Dropbox de {agente or 'este agente'} neste PC. O Dropbox está aberto?"
    status, _tipo, dados = servir("GET", f"/nota/{chave}.pdf", None, {}, agente)
    if status != 200 or not dados.startswith(b"%PDF"):
        return False, "", "Não consegui pegar o PDF. A tela de emissão está ligada?"
    destino = os.path.join(pasta, f"{nome}.pdf")
    try:
        os.makedirs(pasta, exist_ok=True)
        if not os.path.isfile(destino):
            with open(destino + ".tmp", "wb") as f:
                f.write(dados)
            os.replace(destino + ".tmp", destino)
    except OSError:
        return False, "", "Não consegui salvar na pasta do Dropbox."
    return True, destino, ""


def copiar_arquivo_para_area(caminho, executar=None):
    """Deixa o ARQUIVO na área de transferência, como se tivesse sido copiado na pasta: Ctrl+V no e-mail, no WhatsApp ou numa pasta
    anexa/cola o PDF. Só no Windows e na sessão de quem está na tela (a do Painel do João). O caminho vai por variável de ambiente
    (nada de aspas no comando). -> True se o Windows aceitou."""
    if os.name != "nt" or not caminho or not os.path.isfile(caminho):
        return False
    executar = executar or subprocess.run
    try:
        r = executar(["powershell.exe", "-NoProfile", "-NonInteractive", "-STA", "-Command", "Set-Clipboard -LiteralPath $env:PAINEL_ARQUIVO"],
                     env={**os.environ, "PAINEL_ARQUIVO": caminho}, capture_output=True, timeout=20,
                     creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except (OSError, subprocess.SubprocessError):
        return False
    return getattr(r, "returncode", 1) == 0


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
