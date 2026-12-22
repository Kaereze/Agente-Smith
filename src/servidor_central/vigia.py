"""Vigia do servidor central (30/11/2026).

Travado, o programa continuava "no ar": a porta abria, mas nada que usasse o banco respondia, os pedidos de envio ficavam
parados por quase uma hora e a tarefa do Windows só religa o que FECHOU. Aqui um fio pede a trava do banco de tempos em
tempos; se ela não sai dentro do limite (banco preso ou programa sem processador), o `faulthandler` grava onde cada fio
está (para achar a causa) e encerra o programa, mesmo com o Python parado. Quem liga de novo é o
`ferramentas/rodar_servidor_central.py`.

09/12/2026 (achado da noite de 08→09/12, ver diário do Segundo Cérebro): o Windows reiniciou o Servidor RA duas vezes
(atualização) e, 12 min depois, o Windows Defender disparou uma varredura completa (fora do horário de costume) — o
notebook tem só 7,7 GB de RAM, e com tudo competindo por disco/processador, cada pedido ao servidor central ficava
ocasionalmente lento o bastante para estourar o tempo limite de quem pedia (nos PCs dos agentes), sem nunca chegar aos
120 s que este vigia considera "travado de verdade". O WAL do banco (que só cresce se não for devolvido ao arquivo
principal) estava com 20 MB depois de só 9 dias — toda leitura um pouco mais pesada do que precisava. Esta mesma
rodada, que já pede a trava a cada passo, também devolve o WAL de tempos em tempos (`Armazem.checkpoint`, PASSIVE:
nunca espera ninguém, só não termina se tiver leitor naquele instante — tenta de novo na próxima).

22/12/2026: 12 quedas em 55 min. Os registros mostraram quem segurava a trava: a leitura das abas grandes, uma por vez, com mais de
100 pedidos na fila. A leitura saiu da trava (ver o começo de armazem.py); aqui só mudou o nome do que se confere.
"""
import datetime
import faulthandler
import threading
import time

LIMITE = 120   # segundos sem conseguir a trava do banco para considerar travado
PASSO = 15     # de quanto em quanto tempo confere
CHECKPOINT_A_CADA = 600   # segundos entre uma devolução do WAL e outra (10 min: não pesa, e o WAL não cresce à toa)


def vigiar(armazem, registro, limite=LIMITE, passo=PASSO, parar=None, checkpoint_a_cada=CHECKPOINT_A_CADA, relogio=time.monotonic):
    parar = parar or threading.Event()
    proximo_checkpoint = relogio() + checkpoint_a_cada
    try:
        while not parar.is_set():
            faulthandler.dump_traceback_later(limite, exit=True, file=registro)   # cada volta recomeça a contagem
            armazem.conferir_trava()                                              # precisa da trava de quem grava e de uma vez na fila de leitura
            if relogio() >= proximo_checkpoint:
                proximo_checkpoint = relogio() + checkpoint_a_cada
                try:
                    armazem.checkpoint()
                except Exception as e:   # nunca derruba o vigia por causa disto; o próximo passo tenta de novo
                    registro.write(f"{datetime.datetime.now():%Y-%m-%d %H:%M:%S} checkpoint do WAL falhou: {e}\n")
                    registro.flush()
            parar.wait(passo)
    finally:
        faulthandler.cancel_dump_traceback_later()


def iniciar(armazem, caminho, **opcoes):
    """Liga o vigia; o que ele achar vai para o arquivo `caminho` (só horários e linhas do código, nenhum dado)."""
    registro = open(caminho, "a", encoding="utf-8")   # fica aberto: o faulthandler escreve nele na hora do travamento
    registro.write(f"{datetime.datetime.now():%Y-%m-%d %H:%M:%S} vigia ligado\n")
    registro.flush()
    fio = threading.Thread(target=vigiar, args=(armazem, registro), kwargs=opcoes, daemon=True, name="vigia_servidor")
    fio.start()
    return fio
