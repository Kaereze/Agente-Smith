"""Peças do laço de fundo e da subida do Painel: a espera entre leituras, a pausa das etapas lentas, a trava de instância única,
a janela do app e o disparo de cada etapa lenta na sua linha.
Saiu de app_servidor.py em 19/12/2026 (auditoria: arquivo grande demais); o código é o mesmo. O laço em si (`laco`) e o `main`
continuam em app_servidor.py: ele roda como __main__ e importá-lo daqui criaria uma segunda cópia do módulo."""
import os
import subprocess
import threading
import time

import ajustes
from config import PASTA_ESTADO, PASTA_PROJETO
from painel import desempenho
from painel.estado_rede import JANELA_ABERTA_SEGUNDOS
from sistema import armazem
from sistema.log_util import configurar_logging

logger = configurar_logging("app")
ACORDAR_MIN_SEGUNDOS = ajustes.valor("google.reler_no_minimo_segundos")   # novidade do robô relê na hora, mas no máximo 1 vez a cada 12 s (cota do Google: 7/min)
EDGE = [r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"]


def abrir_janela(porta):
    """Abre o app (app_janela.py, pywebview). Sem pywebview instalado, cai pro Edge em modo aplicativo."""
    try:
        import webview  # noqa: F401
        pythonw = PASTA_PROJETO / ".venv" / "Scripts" / "pythonw.exe"
        subprocess.Popen([str(pythonw), str(PASTA_PROJETO / "src" / "app_janela.py")], cwd=str(PASTA_PROJETO))
        return
    except ImportError:
        pass
    edge = next((p for p in EDGE if os.path.exists(p)), None)
    url = f"http://127.0.0.1:{porta}/"
    if edge is None:
        import webbrowser
        return webbrowser.open(url)
    perfil = armazem.caminho("app_edge")   # perfil separado: a janela não se mistura com o Edge do usuário
    subprocess.Popen([edge, f"--app={url}", f"--user-data-dir={perfil}", "--window-size=1440,900",
                      "--no-first-run", "--no-default-browser-check"])


def esperar_proxima_volta(estado, ultimo_uso, em_uso, em_fundo, relogio=time.monotonic, dormir=time.sleep):
    """Espera a próxima leitura da Central: 15 s com a janela aberta, 1 min fechada. Novidade do robô (21/10/2026)
    adianta, com a janela aberta e pelo menos ACORDAR_MIN_SEGUNDOS depois da última leitura. Enquanto espera, olha a
    pasta de notas do Dropbox a cada 10 s. -> "tempo" | "novidade" """
    inicio = relogio()
    while True:
        aberta = relogio() - ultimo_uso[0] < JANELA_ABERTA_SEGUNDOS
        passou = relogio() - inicio
        if passou >= (em_uso if aberta else em_fundo):
            return "tempo"
        if aberta and estado.acordar.is_set() and passou >= ACORDAR_MIN_SEGUNDOS:
            return "novidade"
        try:
            estado.olhar_dropbox()
        except Exception:
            logger.debug("olhar o Dropbox", exc_info=True)
        dormir(1)


def proxima_pausa_da_etapa(espera, pausa, limite, ok):
    """A pausa da próxima volta de `etapa_lenta` (09/12/2026): deu certo, volta pro normal; deu erro, dobra (até
    `limite`) — servidor central lento não vira cada PC batendo nele ainda mais forte, a cada `pausa` segundos."""
    return pausa if ok else min(espera * 2, limite)


def travar_instancia_unica():
    """Um servidor do Painel por PC (21/10/2026). Só olhar a porta deixava brecha: dois abertos quase juntos passavam os
    dois e, no Windows, os dois conseguem abrir a mesma porta. Dois Painéis vivos leem a mesma fila Envios_NF e podiam
    mandar o mesmo e-mail duas vezes. Mesma trava do robô e da janela.
    -> arquivo travado (manter aberto enquanto o processo vive) | None se já há outro."""
    import msvcrt
    os.makedirs(PASTA_ESTADO, exist_ok=True)
    arquivo = open(armazem.caminho("_painel.lock"), "a+b")
    try:
        msvcrt.locking(arquivo.fileno(), msvcrt.LK_NBLCK, 1)
        return arquivo
    except OSError:
        arquivo.close()
        return None


def iniciar_etapa_lenta(estado, nome, trabalho, pausa, pausa_maxima=None):
    """Uma etapa lenta na sua própria linha (09/11/2026, fluidez): antes as 3 rodavam em fila dentro da volta (a volta chegava a
    40-60 s e a novidade esperava). Cada uma já se limita sozinha (NOTAS_EMAILS_SEGUNDOS, fi_minutos, ATIVIDADE_CACHE_SEGUNDOS).

    09/12/2026 (achado: Windows Update + varredura do antivírus deixaram o servidor central lento por horas numa
    madrugada): erro em sequência dobra a pausa a cada volta, até `pausa_maxima` (padrão: 8x a pausa normal) —
    servidor central lento não vira 1 pedido novo a cada `pausa` segundos de CADA PC batendo nele ainda mais
    fraco; volta ao normal na primeira vez que der certo de novo."""
    limite = pausa_maxima or pausa * 8

    def corre():
        espera = pausa
        while True:
            ok = True
            try:
                with desempenho.MEDIDOR.medir(nome, logger=logger):
                    trabalho()
                estado.versao_tela += 1   # a tela busca de novo o que essa etapa trouxe
            except Exception as e:   # a tela segue com o último valor guardado
                logger.warning(f"⚠️ {nome}: {str(e)[:100]}")
                ok = False
            espera = proxima_pausa_da_etapa(espera, pausa, limite, ok)
            time.sleep(espera)
    threading.Thread(target=corre, daemon=True, name=nome).start()
