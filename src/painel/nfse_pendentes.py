"""Pedidos de nota do formulário do Cecomtur que ainda não têm NF: a lista "Pendentes" da aba Notas fiscais (ADR-22).

Vem direto da planilha do formulário (a mesma cópia que o Painel já faz para a Central), não do e-mail: as colunas já chegam
separadas (nome, documento, CEP, datas), então o robô não precisa interpretar texto e não lê nada a mais no Outlook.

O que sai daqui é só ajuda para preencher a tela de emissão. Quem confere e quem emite é o João; o valor da nota NUNCA sai
daqui (o formulário só traz um "valor informado" opcional, mostrado como dica; o total vem do print ou digitado por ele).
"""
import datetime
import re
import unicodedata

from painel import app_dados as dados

DIAS_PADRAO = 30
HOTEL_PADRAO = "cecomtur"

# nome da coluna do formulário (sem acento, minúsculo) -> campo da lista; vale a primeira que tiver valor
_COLUNAS = {
    "nome": ("nome tomador", "nome do titular da reserva"),
    "doc": ("documento tomador", "cpf do titular da reserva"),
    "cep": ("cep",),
    "telefone": ("telefone para contato",),
    "checkin": ("check-in da hospedagem",),
    "checkout": ("check-out da hospedagem",),
    "informacoes": ("informacoes necessarias na nota fiscal",),
    "valor_informado": ("valor da nota fiscal",),
    "descricao": ("descricao especifica",),
    "acompanhantes": ("hospedes acompanhantes",),
}


def _sem_acento(texto):
    base = unicodedata.normalize("NFKD", str(texto or ""))
    return "".join(c for c in base if not unicodedata.combining(c)).lower().strip()


def _so_digitos(texto):
    return re.sub(r"\D", "", str(texto or ""))


def configuracao(cfg):
    """(hotel em minúsculas, dias) do config.json -> nfse.pendentes_hotel / nfse.pendentes_dias."""
    nfse = (cfg or {}).get("nfse") or {}
    hotel = _sem_acento(nfse.get("pendentes_hotel") or HOTEL_PADRAO)
    try:
        dias = int(nfse.get("pendentes_dias", DIAS_PADRAO))
    except (TypeError, ValueError):
        dias = DIAS_PADRAO
    return hotel, min(max(dias, 1), 180)


def _campos(pedido):
    por_nome = {}
    for item in pedido.get("campos") or []:
        if len(item) >= 2 and str(item[1]).strip():
            por_nome.setdefault(_sem_acento(item[0]), str(item[1]).strip())
    saida = {}
    for campo, nomes in _COLUNAS.items():
        saida[campo] = next((por_nome[n] for n in nomes if n in por_nome), "")
    return saida


def _do_hotel(pedido, hotel):
    return hotel in _sem_acento(f"{pedido.get('hotel', '')} {pedido.get('aba', '')}")


def montar(fila, cfg, hoje=None):
    """fila = app_dados.montar_fila(...). -> lista dos pedidos do hotel, sem NF, dos últimos dias, do mais novo ao mais velho."""
    hotel, dias = configuracao(cfg)
    hoje = hoje or datetime.date.today()
    corte = (hoje - datetime.timedelta(days=dias)).isoformat()
    saida = []
    for pedido in fila:
        if not _do_hotel(pedido, hotel):
            continue
        if pedido.get("nfs") or pedido.get("situacao") == dados.CONCLUIDA:
            continue
        if pedido.get("data") and pedido["data"] < corte:
            continue
        c = _campos(pedido)
        doc = _so_digitos(c["doc"])
        saida.append({
            "chave": pedido["chave"], "carimbo": pedido.get("carimbo", ""), "data": pedido.get("data", ""),
            "nome": c["nome"], "doc": doc,
            "cep": _so_digitos(c["cep"]), "telefone": _so_digitos(c["telefone"]), "email": pedido.get("email", ""),
            "checkin": c["checkin"], "checkout": c["checkout"], "informacoes": c["informacoes"],
            "descricao": c["descricao"], "acompanhantes": c["acompanhantes"], "valor_informado": c["valor_informado"],
            "partes": int(pedido.get("partes") or 1),
            "em_tratamento": bool(pedido.get("dono")),
        })
    saida.sort(key=lambda p: (p["data"], p["carimbo"]), reverse=True)
    return saida
