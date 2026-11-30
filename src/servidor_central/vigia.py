"""Vigia do servidor central (30/11/2026).

Travado, o programa continuava "no ar": a porta abria, mas nada que usasse o banco respondia, os pedidos de envio ficavam
parados por quase uma hora e a tarefa do Windows só religa o que FECHOU. Aqui um fio pede a trava do banco de tempos em
tempos; se ela não sai dentro do limite (banco preso ou programa sem processador), o `faulthandler` grava onde cada fio
está (para achar a causa) e encerra o programa, mesmo com o Python parado. Quem liga de novo é o
`ferramentas/rodar_servidor_central.py`.
"""
import datetime
import faulthandler
import threading

LIMITE = 120   # segundos sem conseguir a trava do banco para considerar travado
PASSO = 15     # de quanto em quanto tempo confere


def vigiar(armazem, registro, limite=LIMITE, passo=PASSO, parar=None):
    parar = parar or threading.Event()
    try:
        while not parar.is_set():
            faulthandler.dump_traceback_later(limite, exit=True, file=registro)   # cada volta recomeça a contagem
            armazem.planilhas()                                                   # precisa da trava do banco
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
