"""Aba Enviar das Notas fiscais: em qual conversa do hóspede a nota vai como RESPOSTA (pedido do João, 14/12/2026).

A nota não pode sair como e-mail novo: depois a equipe pesquisa o hóspede para ver as tratativas e ela precisa estar junto.
Aqui só se escolhe e ordena o que a pesquisa achou; quem confere a escolha e envia é o João."""
import re

_PREFIXOS = re.compile(r"^\s*((re|res|enc|fw|fwd)\s*:\s*)+", re.I)


def assunto_base(assunto):
    """O assunto sem RE:/RES:/ENC:, o mesmo para todos os e-mails de uma conversa."""
    return " ".join(_PREFIXOS.sub("", str(assunto or "")).split()).casefold()


def _da_cecomtur(e):
    return "cecomtur" in f"{e.get('caixa', '')} {e.get('hotel', '')}".lower()


def _com_o_hospede(e, para):
    """O hóspede mandou ou recebeu este e-mail (citar o endereço no texto não conta)."""
    if not para:
        return False
    return str(e.get("de", "")).strip().lower() == para or para in re.split(r"[;,\s]+", str(e.get("para", "")).lower())


def escolher(achados, guardado=None, para=""):
    """achados: o que a pesquisa trouxe; guardado: o e-mail do pedido, se ainda está na lista. Só caixas da Cecomtur.
    -> {"lista": [...], mais novos primeiro, "sugerido": id ou ""}"""
    para = str(para or "").strip().lower()
    vistos = {}
    for e in ([guardado] if guardado else []) + list(achados or []):
        if e and e.get("id") and e.get("pasta") != "excluido" and _da_cecomtur(e):
            vistos.setdefault(e["id"], e)
    lista = sorted(vistos.values(), key=lambda e: str(e.get("quando", "")), reverse=True)
    diretos = [e for e in lista if _com_o_hospede(e, para)]
    pedido = vistos.get(guardado.get("id")) if guardado else None
    sugerido = None
    if pedido and pedido in diretos:   # a conversa do pedido: o e-mail mais novo dela já leva os anteriores embaixo
        sugerido = next(e for e in diretos if assunto_base(e.get("assunto")) == assunto_base(pedido.get("assunto")))
    elif diretos:
        sugerido = diretos[0]
    elif pedido:   # formulário do Emissor sem conversa direta com o hóspede: responde dentro do e-mail do pedido
        sugerido = pedido
    campos = ("id", "entry", "pasta", "caixa", "hotel", "de", "nome", "para", "assunto", "quando", "previa", "pc")
    saida = [{**{k: e.get(k, "") for k in campos}, "do_hospede": e in diretos} for e in lista[:30]]
    return {"lista": saida, "sugerido": sugerido["id"] if sugerido else ""}
