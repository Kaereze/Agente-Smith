"""Abre a tela do Painel para mexer no visual em casa (21/12/2026): dados inventados, e a página muda na hora em que o arquivo é salvo.

    EDITAR_TELA_EM_CASA.bat   (dois cliques)   ou   .venv\\Scripts\\python.exe ferramentas\\tela_em_casa.py [aba] [--sem-navegador]

Liga duas coisas, só neste PC: a demonstração do Painel (src/painel/demo.py) na porta 8795 e, na frente dela, a tela em modo de edição
(Vite) na 8796. Abre na aba Notas fiscais ("fila"), com os hóspedes inventados de app_react/src/telas/notas/demo.js e a emissão travada.
Não encosta no Painel que já estiver aberto (8765): outra porta e outra pasta de estado. Sem Google, sem Outlook, sem Servidor RA.
"""
import http.client
import os
import subprocess
import sys
import tempfile
import threading
import time
import webbrowser
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
TELA = RAIZ / "app_react"
VITE = TELA / "node_modules" / "vite" / "bin" / "vite.js"
PORTA_DEMO, PORTA_TELA = 8795, 8796
PASTA = Path(tempfile.gettempdir()) / "painel_tela_em_casa"   # estado e registros da demonstração (só dado inventado)


def responde(porta, caminho="/"):
    """Código da resposta | 0 se não há ninguém na porta."""
    conexao = http.client.HTTPConnection("127.0.0.1", porta, timeout=5)
    try:
        conexao.request("GET", caminho)
        return conexao.getresponse().status
    except (OSError, http.client.HTTPException):
        return 0
    finally:
        conexao.close()


def carregar_painel(pasta=PASTA):
    """O módulo do servidor, já com a porta e as pastas da demonstração. As pastas mudam ANTES do import: cada módulo guarda a sua cópia."""
    sys.path.insert(0, str(RAIZ / "src"))
    import config
    from sistema import log_util
    config.PASTA_ESTADO, config.CAMINHO_MAQUINA = pasta / "estado", pasta / "estado" / "maquina.json"
    config.PASTA_LOGS = log_util.PASTA_LOGS = pasta / "logs"
    import app_servidor
    app_servidor.PORTA = PORTA_DEMO
    return app_servidor


def ligar_tela(endereco, abrir, ligados):
    """Espera a demonstração responder, liga a tela em modo de edição na frente dela e abre o navegador. Nesta ordem: uma aba que ficou
    aberta da outra vez recarrega assim que a tela liga, e já precisa achar a demonstração no ar."""
    while responde(PORTA_DEMO) != 200:
        time.sleep(0.2)
    vite = subprocess.Popen(["node", str(VITE), "--port", str(PORTA_TELA), "--strictPort", "--clearScreen", "false", "--logLevel", "warn"],
                            cwd=TELA, env={**os.environ, "PAINEL_DEMO_PORTA": str(PORTA_DEMO)})
    ligados.append(vite)
    while responde(PORTA_TELA, "/v2/") != 200:
        if vite.poll() is not None:
            print("[ERRO] A tela em modo de edição não ligou (veja a mensagem acima).", flush=True)
            return
        time.sleep(0.2)
    print(f"\n  Tela aberta em {endereco}\n  Salvou um arquivo em app_react\\src? A página muda sozinha.\n"
          "  Para fechar: feche esta janela preta.\n", flush=True)
    abrir(endereco)


def main():
    aba = next((a for a in sys.argv[1:] if not a.startswith("--")), "fila")
    abrir = (lambda endereco: None) if "--sem-navegador" in sys.argv else webbrowser.open
    endereco = f"http://127.0.0.1:{PORTA_TELA}/v2/#{aba}"
    no_ar = {porta: responde(porta, caminho) for porta, caminho in ((PORTA_DEMO, "/"), (PORTA_TELA, "/v2/"))}
    if all(codigo == 200 for codigo in no_ar.values()):   # segundo clique no atalho: já está ligada
        print(f"A tela já estava ligada: {endereco}")
        abrir(endereco)
        return 0
    if any(no_ar.values()):
        print(f"[ERRO] Outro programa está usando a porta {' e a '.join(str(p) for p, codigo in no_ar.items() if codigo)}. Feche-o e tente de novo.")
        return 1
    if not VITE.is_file():
        print("[ERRO] Faltam as peças da tela. Na pasta app_react, rode:  npm ci")
        return 1
    painel, ligados = carregar_painel(), []
    threading.Thread(target=ligar_tela, args=(endereco, abrir, ligados), daemon=True).start()
    sys.argv[1:] = ["--demo", "--sem-janela"]
    try:
        return painel.main()
    except KeyboardInterrupt:
        return 0
    finally:
        for programa in ligados:
            programa.terminate()


if __name__ == "__main__":
    sys.exit(main())
