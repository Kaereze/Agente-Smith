"""Contagem dos e-mails por hora, uma vez por dia, no fim do expediente (ideia do usuário, 07/12/2026).

Não precisa vigiar a caixa o dia inteiro: a partir das 18h (`outlook.hora_da_contagem_por_hora`), quando o pessoal das notas já saiu,
o robô de cada PC de agente lê no Outlook a hora em que cada e-mail do dia chegou (e saiu) e guarda 24 números por dia.
O mesmo vale para o dia anterior que ficou sem contar (PC desligado às 18h): de manhã o Outlook ainda tem tudo.
O dia não acaba às 18h (14/12/2026: a contagem das 18h saía pela metade do Mail Analytics): o que foi contado no próprio dia é
contado de novo depois que o dia terminou, e fica o MAIOR de cada hora (e-mail movido ou apagado nesse meio tempo não some).

- Recebidos: e-mails da Caixa de Entrada do dia (fora as solicitações do robô), pela hora de chegada (ReceivedTime).
- Enviados: Itens Enviados do dia (fora os e-mails do robô), pela hora de envio (SentOn).
- SÓ LEITURA: nada é aberto, respondido, movido nem marcado. Soma todas as caixas do PC (um agente por PC).
- Cada PC publica sua aba HoraAHora_<PC> na Central (uma linha por dia e hora); o Painel soma as dos agentes que trabalharam
  no dia do relatório e desenha o hora a hora do e-mail. Dia que o PC não contou não entra: o e-mail avisa quem faltou.
"""
import datetime
import json
import socket

import ajustes
from sistema import armazem
from sistema.arquivos import salvar_json
from sistema.log_util import configurar_logging

logger = configurar_logging("contagem_horaria")

PREFIXO_ABA = "HoraAHora_"
CAB = ["Data", "Agente", "Hora", "Recebidos", "Enviados", "Contado em"]
HORA_DA_CONTAGEM = ajustes.valor("outlook.hora_da_contagem_por_hora")
MANTER_DIAS = ajustes.valor("limpeza.contagem_painel_dias")
CAMINHO = armazem.caminho("contagem_horaria.json")
REFAZER_DIAS = 10     # quantos dias para trás a contagem feita antes de o dia terminar ainda é refeita


def nome_aba(pc=None):
    return PREFIXO_ABA + (pc or socket.gethostname())


def _do_robo(item):
    return "Código de envio: NF-" in str(getattr(item, "Body", "") or "")[:20000]


def contar_horas(namespace, caixas, dia):
    """Outlook deste PC -> {"recebidos": [24], "enviados": [24]} do dia, somando as caixas pedidas (só lê)."""
    ini = datetime.datetime(dia.year, dia.month, dia.day)
    fim = ini + datetime.timedelta(days=1)
    filtro = lambda campo: f"[{campo}] >= '{ini:%d/%m/%Y %H:%M}' AND [{campo}] < '{fim:%d/%m/%Y %H:%M}'"
    recebidos, enviados = [0] * 24, [0] * 24
    for conta in namespace.Accounts:
        caixa = str(getattr(conta, "SmtpAddress", "") or "").strip().lower()
        if caixa not in caixas:
            continue
        try:
            loja = conta.DeliveryStore
            for item in loja.GetDefaultFolder(6).Items.Restrict(filtro("ReceivedTime")):
                if getattr(item, "Class", 0) == 43 and not _do_robo(item):
                    recebidos[int(item.ReceivedTime.hour)] += 1
            for item in loja.GetDefaultFolder(5).Items.Restrict(filtro("SentOn")):
                if getattr(item, "Class", 0) == 43 and not _do_robo(item):
                    enviados[int(item.SentOn.hour)] += 1
        except Exception as e:
            logger.warning(f"⚠️ Hora a hora: não consegui ler a caixa {caixa} em {dia:%d/%m} ({e})")
    return {"recebidos": recebidos, "enviados": enviados}


class Horaria:
    """Guarda a contagem por hora de cada dia (estado/contagem_horaria.json) e publica na aba HoraAHora_<PC>."""

    def __init__(self, relogio=datetime.datetime.now):
        self.relogio = relogio
        try:
            self.estado = json.load(open(CAMINHO, encoding="utf-8"))
        except (OSError, ValueError):
            self.estado = {}

    def dias_a_contar(self, agora):
        """Hoje, a partir da hora do fechamento (uma vez só); ontem e anteontem, se ninguém contou (PC desligado às 18h); e
        os dias contados antes de terminar (contado no próprio dia), uma vez, depois da meia-noite."""
        hoje = agora.date()
        saida = []
        if agora.hour >= HORA_DA_CONTAGEM and hoje.isoformat() not in self.estado:
            saida.append(hoje)
        for k in range(1, REFAZER_DIAS + 1):
            dia = hoje - datetime.timedelta(days=k)
            reg = self.estado.get(dia.isoformat())
            if (reg is None and k <= 2) or (reg is not None and str(reg.get("contado_em", ""))[:10] <= dia.isoformat()):
                saida.append(dia)
        return saida

    def talvez(self, namespace, caixas_do_pc, agente, backend=None, central=None):
        """Chamado pelo conferente (a cada ~2 min); quase sempre não faz nada. `caixas_do_pc` é uma função que devolve as caixas
        (só é chamada quando há dia para contar). -> True se contou."""
        agora = self.relogio()
        dias = self.dias_a_contar(agora)
        if not dias or not agente:
            return False
        dia = dias[0]   # um dia por volta (a cada ~2 min): não prende o Outlook de quem está usando
        horas = contar_horas(namespace, caixas_do_pc(), dia)
        antes = self.estado.get(dia.isoformat())
        if antes:
            horas = {k: [max(x, y) for x, y in zip(antes[k], horas[k])] for k in ("recebidos", "enviados")}
        self.estado[dia.isoformat()] = {"contado_em": agora.isoformat(timespec="seconds"), **horas}
        logger.info(f"🕒 Hora a hora de {dia:%d/%m}: {sum(horas['recebidos'])} recebido(s) e {sum(horas['enviados'])} enviado(s) nas caixas de {agente}")
        corte = (agora.date() - datetime.timedelta(days=MANTER_DIAS)).isoformat()
        self.estado = {d: v for d, v in self.estado.items() if d >= corte}
        salvar_json(CAMINHO, self.estado)
        if backend and central:
            try:
                backend.substituir_aba(central, nome_aba(), self.linhas(agente))
            except Exception as e:
                logger.warning(f"⚠️ Não consegui publicar o hora a hora ({e})")
        return True

    def linhas(self, agente):
        saida = [CAB]
        for dia in sorted(self.estado, reverse=True):
            reg = self.estado[dia]
            for h in range(24):
                saida.append([dia, agente, h, reg["recebidos"][h], reg["enviados"][h], reg["contado_em"]])
        return saida


def ler_abas(linhas_por_aba):
    """Abas HoraAHora_<PC> -> {agente: {"AAAA-MM-DD": {"recebidos": [24], "enviados": [24]}}}"""
    saida = {}
    for linhas in linhas_por_aba:
        for l in (linhas or [])[1:]:
            if not l or len(l) < 5:
                continue
            try:
                dia = datetime.date.fromisoformat(str(l[0])[:10]).isoformat()
                hora = int(float(str(l[2])))
                if not 0 <= hora < 24:
                    continue
                rec, env = int(float(str(l[3] or 0))), int(float(str(l[4] or 0)))
            except ValueError:
                continue
            reg = saida.setdefault(str(l[1]), {}).setdefault(dia, {"recebidos": [0] * 24, "enviados": [0] * 24})
            reg["recebidos"][hora], reg["enviados"][hora] = rec, env
    return saida


def serie_do_periodo(dados, ini, ate, agentes_por_dia):
    """Soma as horas dos agentes que trabalharam em cada dia de `ini` a `ate` (AAAA-MM-DD).
    agentes_por_dia: {dia: [agentes que contam naquele dia]}.
    -> ({"recebidos": [24], "enviados": [24]}, [agentes que deviam ter contado e não contaram]); ({}, ...) sem nenhuma contagem."""
    rec, env, faltam, achou = [0] * 24, [0] * 24, set(), False
    for dia, agentes in sorted(agentes_por_dia.items()):
        if not ini <= dia <= ate:
            continue
        for a in agentes:
            reg = (dados.get(a) or {}).get(dia)
            if not reg:
                faltam.add(a)
                continue
            achou = True
            rec = [x + y for x, y in zip(rec, reg["recebidos"])]
            env = [x + y for x, y in zip(env, reg["enviados"])]
    return ({"recebidos": rec, "enviados": env} if achou else {}), sorted(faltam)
