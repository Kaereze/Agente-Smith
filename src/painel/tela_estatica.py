"""Arquivos da tela que o servidor entrega do disco: o index.html montado, os assets do React, o ícone.
Saiu de app_servidor.py em 19/12/2026 (auditoria: arquivo grande demais); o comportamento é o mesmo."""
import re
import time

from config import PASTA_PROJETO

PASTA_UI = PASTA_PROJETO / "app_ui"
PASTA_TELA = PASTA_UI / "v2"   # a tela em React, montada por `cd app_react; npm run build` (27/11/2026)

ESTATICOS = {   # lista fechada: nada fora daqui é servido do disco
    "/icone.png": ("icone.png", "image/png"),
    "/favicon.ico": ("icone.ico", "image/x-icon"),
}
TIPOS_V2 = {".js": "text/javascript; charset=utf-8", ".css": "text/css; charset=utf-8", ".woff2": "font/woff2",
            ".png": "image/png", ".svg": "image/svg+xml"}
PAGINAS_DA_TELA = ("/", "/index.html", "/v2", "/v2/", "/v2/index.html")   # /v2/ fica por compatibilidade (atalhos antigos)


def marca_pagina():
    """Marca da versão da tela (data do arquivo mais novo da tela montada): mudou = a janela aberta recarrega sozinha
    (13/10/2026: a tela foi atualizada sem reiniciar o Painel e a janela continuava com a página antiga)."""
    try:
        arquivos = [PASTA_TELA / "index.html", *(PASTA_TELA / "assets").glob("*")]
        return str(int(max(p.stat().st_mtime for p in arquivos if p.is_file())))
    except (OSError, ValueError):
        return ""


def pagina_inteira(tentativas=6):
    """index.html da tela lido inteiro: durante uma atualização o arquivo pode estar sendo regravado (lido pela metade = página quebrada).
    Sem a tela montada (pasta v2 apagada por engano): "" e o servidor responde 503 com o que fazer."""
    html = ""
    for _ in range(tentativas):
        try:
            html = (PASTA_TELA / "index.html").read_text(encoding="utf-8", errors="replace")
        except OSError:
            return ""
        if html.rstrip().endswith("</html>"):
            return html
        time.sleep(0.25)
    return html


def arquivo_da_tela_nova(caminho):
    """Arquivo montado da tela em React (app_ui/v2/assets), só se o nome for simples e o arquivo existir lá dentro.
    Os nomes mudam a cada montagem (ex.: index-ab12.js), por isso a lista é lida na hora, e não guardada como ESTATICOS."""
    achou = re.fullmatch(r"/v2/assets/([A-Za-z0-9_.-]{1,120})", caminho or "")
    if not achou or ".." in achou.group(1):
        return None
    arquivo = PASTA_TELA / "assets" / achou.group(1)
    return arquivo if arquivo.suffix in TIPOS_V2 and arquivo.is_file() else None
