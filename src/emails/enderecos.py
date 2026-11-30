"""Endereços escritos à mão no Para e no Cc (30/11/2026).

O Outlook recusa "a@x.com b@y.com" ("O Outlook não reconhece um ou mais nomes") e o envio falhava só no PC dono, depois de a
pessoa já ter saído da tela. Aqui o texto vira a lista separada por ";" antes de entrar na fila, e o que não é e-mail é
apontado na hora. As mesmas regras valem na tela: app_react/src/dados/enderecos.js (test_enderecos.py confere as duas).
"""
import re

_EMAIL = re.compile(r"""^[^@\s<>,;:"()\[\]]+@[^@\s<>,;:"()\[\]]+\.[^@\s<>,;:"()\[\]]+$""")
_ROTULO = re.compile(r"^[^@:]*:")   # "mailto:", "E-mail:" colados no começo do endereço


def ler(texto):
    """-> (endereços na ordem, sem repetir; pedaços que não são e-mail). Aceita espaço, vírgula, ponto e vírgula e
    "Nome <a@x.com>" (o nome sai, fica o endereço)."""
    validos, invalidos, nome, vistos = [], [], [], set()
    marcado = re.sub(r"<\s*([^<>]*?)\s*>", r" <\1> ", str(texto or ""))
    for pedaco in re.split(r"[;,\s]+", marcado):
        if not pedaco:
            continue
        entre_sinais = pedaco.startswith("<")
        limpo = _ROTULO.sub("", pedaco.strip("<>\"'")).strip("<>\"'").rstrip(".")
        if not entre_sinais and "@" not in pedaco:
            if limpo:
                nome.append(pedaco)   # pode ser o nome antes de <a@x.com>
            continue
        if not entre_sinais:
            invalidos += nome
        nome = []
        if _EMAIL.match(limpo):
            if limpo.lower() not in vistos:
                vistos.add(limpo.lower())
                validos.append(limpo)
        else:
            invalidos.append(pedaco.strip("<>"))
    return validos, invalidos + nome


def juntar(validos):
    return ";".join(validos)


def arrumar(texto):
    """Para o PC dono, na hora de entregar ao Outlook: o texto arrumado, ou o original se houver algo estranho
    (aí o Outlook recusa e a falha aparece, em vez de um destinatário sumir calado)."""
    validos, invalidos = ler(texto)
    return juntar(validos) if validos and not invalidos else str(texto or "")
