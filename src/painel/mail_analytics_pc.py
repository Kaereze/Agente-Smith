"""Recuperar dias do Mail Analytics a pedido do Painel (João, 03/12/2026: o PC da Camila ficou sem gravar de 26/11 a 01/12).

O Mail Analytics é outro programa, instalado em C:\\MailAnalytics em cada PC. Ele aceita `robo.py --data=AAAA-MM-DD` e, ao gravar,
atualiza a linha do mesmo dia e hotel (rodar de novo não duplica). O Painel do PC do operador só o chama, um dia de cada vez:

- o único programa executado é o robô do próprio Mail Analytics, sem shell, e a única coisa que vem do pedido são as DUAS DATAS,
  conferidas aqui (formato, no passado, no máximo 45 dias atrás, no máximo 10 dias por pedido);
- um pedido de cada vez por PC; a saída vai para o log_execucao.txt do Mail Analytics, como na execução automática;
- o Outlook daquele PC precisa estar aberto (regra do próprio Mail Analytics).
"""
import datetime
import os
import re
import subprocess
import threading
from pathlib import Path

from sistema.log_util import configurar_logging

logger = configurar_logging("mail_analytics_pc")

COMANDO = "mail_dias"                 # "mail_dias 2026-11-26 2026-12-01"
PASTA = Path(r"C:\MailAnalytics")
MAX_DIAS, MAX_ATRAS = 10, 45
LIMITE_POR_DIA_S = 40 * 60
_rodando = threading.Lock()


def datas_do_pedido(comando, hoje=None):
    """'mail_dias A B' -> [datas de A até B]. ValueError com a frase para a tela quando o pedido não vale."""
    hoje = hoje or datetime.date.today()
    m = re.fullmatch(rf"{COMANDO} (\d{{4}}-\d{{2}}-\d{{2}}) (\d{{4}}-\d{{2}}-\d{{2}})", str(comando or "").strip())
    if not m:
        raise ValueError("diga o primeiro e o último dia")
    try:
        ini, fim = datetime.date.fromisoformat(m.group(1)), datetime.date.fromisoformat(m.group(2))
    except ValueError:
        raise ValueError("data que não existe")
    if fim < ini:
        raise ValueError("o último dia é antes do primeiro")
    if fim >= hoje:
        raise ValueError("só dá para recuperar dias que já passaram")
    if (hoje - ini).days > MAX_ATRAS:
        raise ValueError(f"só até {MAX_ATRAS} dias atrás")
    dias = [ini + datetime.timedelta(days=i) for i in range((fim - ini).days + 1)]
    if len(dias) > MAX_DIAS:
        raise ValueError(f"no máximo {MAX_DIAS} dias por vez")
    return dias


def _executar(pasta, dia):
    ambiente = {**os.environ, "PYTHONIOENCODING": "utf-8"}
    with open(pasta / "log_execucao.txt", "a", encoding="utf-8") as saida:
        r = subprocess.run([str(pasta / ".venv" / "Scripts" / "python.exe"), "robo.py", f"--data={dia.isoformat()}"], cwd=str(pasta),
                           stdout=saida, stderr=subprocess.STDOUT, env=ambiente, timeout=LIMITE_POR_DIA_S,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    return r.returncode


def recuperar(comando, pasta=None, executar=_executar, ao_terminar=None, em_segundo_plano=True):
    """Começa a recuperar os dias do pedido -> frase para quem pediu (a execução segue sozinha, um dia por vez)."""
    pasta = Path(pasta or PASTA)
    try:
        dias = datas_do_pedido(comando)
    except ValueError as e:
        return f"não fiz: {e}"
    if not (pasta / "robo.py").exists() or not (pasta / ".venv" / "Scripts" / "python.exe").exists():
        return "não fiz: o Mail Analytics não está instalado em C:\\MailAnalytics neste PC"
    if not _rodando.acquire(blocking=False):
        return "não fiz: já há uma recuperação rodando neste PC"

    def rodar():
        certos, errados = [], []
        try:
            for dia in dias:
                try:
                    (certos if executar(pasta, dia) == 0 else errados).append(dia)
                except Exception as e:
                    logger.warning(f"⚠️ Mail Analytics de {dia:%d/%m}: {e}")
                    errados.append(dia)
        finally:
            _rodando.release()
        texto = f"Mail Analytics: {len(certos)} de {len(dias)} dia(s) rodado(s)"
        if errados:
            texto += " · falhou: " + ", ".join(f"{d:%d/%m}" for d in errados)
        logger.info(texto)
        if ao_terminar:
            ao_terminar(texto)

    if em_segundo_plano:
        threading.Thread(target=rodar, daemon=True).start()
    else:
        rodar()
    return f"comecei a recuperar {len(dias)} dia(s), de {dias[0]:%d/%m} a {dias[-1]:%d/%m} (o Outlook precisa ficar aberto)"
