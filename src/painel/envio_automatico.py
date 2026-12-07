"""Envio automático do relatório do dia aos chefes (João, 03/12/2026).

Roda no Painel do PC onde foi ligado (o Servidor RA, que fica sempre ligado) e manda o relatório do DIA ANTERIOR pelo mesmo
caminho do botão "Enviar relatório" (Outlook do PC principal, conta do CECOMTUR). Regras:

- a partir da `hora`, só envia se os 5 agentes têm o dia no Mail Analytics (João, 05/12/2026: incompleto não vai aos gerentes).
  Faltando alguém, fica preso, continua olhando até o fim do dia e o Painel avisa na tela principal o motivo;
- uma vez por dia: o dia já enviado fica guardado, e o pedido leva um identificador fixo (o PC principal não manda de novo);
- falhou (PC principal desligado, por exemplo): tenta de novo a cada 10 min, e o motivo aparece na tela.

O que está ligado, para quem e a última execução ficam só neste PC, em estado/envio_automatico.json.
"""
import datetime
import hashlib
import json
import threading
import time

from emails import enderecos
from painel import relatorio_semana
from sistema import armazem
from sistema.arquivos import salvar_json
from sistema.log_util import configurar_logging

logger = configurar_logging("envio_automatico")

PADRAO = {"ligado": False, "para": [], "hora": "09:00", "limite": "12:00", "tema": "claro", "dia_enviado": "", "ultimo": None}
OLHAR_A_CADA_S = 10 * 60
_trava = threading.Lock()


def _arquivo():
    return armazem.caminho("envio_automatico.json")


def ler(estado):
    """A configuração deste PC (na demonstração fica só na memória, para não mexer no arquivo de verdade)."""
    if getattr(estado, "demo", False):
        return {**PADRAO, **getattr(estado, "_envio_auto", {})}
    try:
        return {**PADRAO, **json.loads(_arquivo().read_text(encoding="utf-8"))}
    except (OSError, ValueError):
        return dict(PADRAO)


def gravar(estado, dados):
    if getattr(estado, "demo", False):
        estado._envio_auto = dados
    else:
        salvar_json(_arquivo(), dados)


def _hora(texto):
    return datetime.datetime.strptime(str(texto), "%H:%M").time()


def mudar(estado, corpo):
    """O que a tela pode mudar: ligado, para, hora, tema. -> {"ok", ...} (com o motivo quando não vale)."""
    with _trava:
        dados = ler(estado)
        if "para" in corpo:
            validos, ruins = enderecos.ler(corpo.get("para"))
            if ruins or not validos:
                return {"ok": False, "motivo": f"Confira o endereço: “{ruins[0]}” não é um e-mail." if ruins else "Escolha para quem enviar."}
            dados["para"] = validos
        if "hora" in corpo:
            try:
                h = _hora(corpo.get("hora"))
            except ValueError:
                return {"ok": False, "motivo": "Hora no formato 09:00."}
            if h >= _hora(dados["limite"]):
                return {"ok": False, "motivo": f"A hora precisa ser antes de {dados['limite']}."}
            dados["hora"] = f"{h:%H:%M}"
        if "tema" in corpo:
            dados["tema"] = "escuro" if corpo.get("tema") == "escuro" else "claro"
        if "ligado" in corpo:
            if corpo.get("ligado") and not dados["para"]:
                return {"ok": False, "motivo": "Antes de ligar, diga para quem enviar (em Ajustar)."}
            dados["ligado"] = bool(corpo.get("ligado"))
        gravar(estado, dados)
    return {"ok": True, **dados}


def id_do_dia(dia, para):
    """Identificador fixo do envio de um dia para um grupo: o PC principal reconhece e não manda duas vezes."""
    return "MA-" + hashlib.sha256(f"{dia}|{','.join(sorted(para))}".encode()).hexdigest()[:32]


def decidir(dados, agora, faltam):
    """-> "enviar" | "esperar" | "" (nada a fazer agora). faltam: agentes sem o dia no Mail Analytics."""
    ontem = (agora.date() - datetime.timedelta(days=1)).isoformat()
    if not dados["ligado"] or not dados["para"] or dados["dia_enviado"] >= ontem or agora.time() < _hora(dados["hora"]):
        return ""
    return "esperar" if faltam else "enviar"


def tick(estado, agora=None):
    """Uma olhada: se for a hora, envia. -> o que fez ("", "esperar", "enviado", "falhou")."""
    agora = agora or datetime.datetime.now()
    dados = ler(estado)
    ontem = (agora.date() - datetime.timedelta(days=1)).isoformat()
    if agora.weekday() == 6:   # domingo: o sábado vai somado ao domingo no relatório de segunda (07/12/2026)
        return ""
    if not dados["ligado"] or dados["dia_enviado"] >= ontem or agora.time() < _hora(dados["hora"]):
        return ""
    rel = estado.relatorio_do_dia_para_envio()
    faltam = relatorio_semana.agentes_faltando(rel)
    acao = decidir(dados, agora, faltam)
    ultimo = {"quando": agora.isoformat(timespec="seconds"), "dia": ontem}
    if acao == "esperar":
        ultimo.update(ok=False, texto=f"falta o Mail Analytics de {', '.join(faltam)}")
        gravar(estado, {**ler(estado), "ultimo": ultimo})
        return "esperar"
    if acao != "enviar":
        return ""
    r = estado.enviar_relatorio_gerencia({"para": ";".join(dados["para"]), "tipo": "dia", "deslocamento": 1, "contra": "semana",
                                          "tema": dados["tema"], "_id": id_do_dia(ontem, dados["para"])}, "envio automático")
    with _trava:
        atual = ler(estado)
        if r.get("ok"):
            atual["dia_enviado"] = ontem
            ultimo.update(ok=True, texto=f"enviado a {r.get('para')} pessoa(s)")
        else:
            ultimo.update(ok=False, texto=f"não saiu: {r.get('motivo', 'sem motivo')}"[:200])
        atual["ultimo"] = ultimo
        gravar(estado, atual)
    logger.info(f"📤 Envio automático do relatório de {ontem}: {ultimo['texto']}")
    return "enviado" if r.get("ok") else "falhou"


def preso(estado, agora=None):
    """Frase para a tela principal quando o relatório de ontem devia ter saído e não saiu; "" se não há o que avisar."""
    agora = agora or datetime.datetime.now()
    dados = ler(estado)
    ontem = agora.date() - datetime.timedelta(days=1)
    ultimo = dados.get("ultimo") or {}
    if not dados["ligado"] or ultimo.get("ok") or ultimo.get("dia") != ontem.isoformat() or dados["dia_enviado"] >= ontem.isoformat():
        return ""
    return f"Relatório de {ontem:%d/%m} preso, não foi enviado: {ultimo.get('texto', 'sem motivo')}"


def iniciar(estado, dormir=time.sleep):
    """Linha de fundo: olha a cada 10 minutos."""
    def rodar():
        dormir(90)   # deixa o Painel recém-ligado carregar a lista de PCs
        while True:
            try:
                tick(estado)
            except Exception:
                logger.exception("envio automático do relatório")
            dormir(OLHAR_A_CADA_S)
    threading.Thread(target=rodar, daemon=True, name="envio-automatico").start()
