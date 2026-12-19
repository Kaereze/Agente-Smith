"""Quem está usando este PC: preferências da tela (operador e tema), nome fixo do PC e quem é administrador aqui.
Saiu de app_servidor.py em 19/12/2026 (auditoria: arquivo grande demais); o comportamento é o mesmo."""
import json
import os
import socket
import time

from config import carregar_config, e_principal
from sistema import armazem
from sistema.arquivos import salvar_json

CAMINHO_PREFS = armazem.caminho("app.json")
TEMAS_OK = ("", "light", "dark")
_NOME_FIXO = ["", -1e9]   # [nome, quando foi lido]


def ler_prefs():
    """Preferências DESTE PC (estado/app.json): operador e tema da tela."""
    try:
        return json.load(open(CAMINHO_PREFS, encoding="utf-8"))
    except (FileNotFoundError, ValueError):
        return {}


def salvar_pref(chave, valor):
    salvar_json(CAMINHO_PREFS, {**ler_prefs(), chave: valor})   # junta: trocar o tema não apaga o operador


def nome_fixo_do_pc():
    """Nome do operador que a configuração fixa para ESTE PC (config.json > nomes_dos_pcs), ou "". Vale mais que a detecção pelas
    contas e que a escolha na tela (10/11/2026: o PC da Clara tem caixas de hotéis do Bernardo e era detectado como Bernardo)."""
    agora = time.monotonic()
    if agora - _NOME_FIXO[1] < 30:   # o nome é pedido a cada requisição: relê o arquivo só de 30 em 30 s
        return _NOME_FIXO[0]
    try:
        nomes = carregar_config(exigir_chave=False).get("nomes_dos_pcs") or {}
        nome = str({k.upper(): v for k, v in nomes.items()}.get(socket.gethostname().upper(), "") or "")
    except Exception:
        nome = ""
    _NOME_FIXO[:] = [nome, agora]
    return nome


def nome_do_agente():
    if fixo := nome_fixo_do_pc():
        return fixo
    try:
        nome = json.load(open(CAMINHO_PREFS, encoding="utf-8")).get("agente")
        if nome:
            return nome
    except (FileNotFoundError, ValueError):
        pass
    try:
        import identidade
        if identidade.ler().get("agente"):
            return identidade.ler()["agente"]
    except Exception:
        pass
    return os.environ.get("USERNAME", "?")


def admins_do_painel(cfg):
    return list((cfg.get("painel", {}) or {}).get("admins") or ["João"])


def pc_de_admin(cfg):
    """PC extra do administrador (ex.: o de casa, que não é o principal): lista `painel.pcs_admin` no config.json, pelo nome do computador.
    Só dá as abas de admin ao João ali; NÃO faz o PC copiar, enviar nem rodar o robô (isso é o papel "principal")."""
    return socket.gethostname().upper() in {str(x).upper() for x in (cfg.get("painel", {}) or {}).get("pcs_admin") or []}


def operadores_deste_pc(cfg, liberado=False):
    """Operadores que este PC pode escolher (22/10/2026): o administrador (João) só no PC dele; nos outros PCs ele não
    aparece nem é aceito. liberado: modo casa e demonstração (só leitura / dados fictícios)."""
    todos = [k for k in cfg.get("agentes", {}) if not str(k).startswith("_")]
    if liberado or e_principal(cfg) or pc_de_admin(cfg):
        return todos
    return [k for k in todos if k not in admins_do_painel(cfg)]


def e_admin_aqui(cfg, nome, liberado=False):
    """Só o João, e só no PC dele — o principal ou um PC listado em painel.pcs_admin (os outros PCs não ganham as opções de admin trocando de usuário)."""
    return bool(liberado) or (nome in admins_do_painel(cfg) and (e_principal(cfg) or pc_de_admin(cfg)))
