"""Cruza o que foi PAGO (lançamentos em CRÉDITOS/ADIANTAMENTOS) com os itens da reserva (diária, consumo, estacionamento...).

Regra do João (prompt Painel Fiscal, 3.8): o valor de cada item vem dos lançamentos da reserva, nunca dos pagamentos. Os pagamentos só
servem para conferir e para dizer como os itens se agrupam (ex.: pagamentos de 130 e 20 para diária 110 + estacionamento 20 + consumo 20).
Quando mais de um agrupamento fecha, NÃO se escolhe sozinho: devolve todos e a pessoa decide. Nunca mexe no valor de um item.
"""
from decimal import Decimal

MAX_ITENS = 8   # acima disso a conta não vale a pena (e a reserva é estranha): devolve "nao_calculado"


def _centavos(v):
    return int((Decimal(str(v)) * 100).to_integral_value())


def _reais(c):
    return f"{c // 100},{c % 100:02d}"


def conciliar(itens, pagamentos):
    """itens: {"diaria": Decimal, "consumo": ..., ...} (só os > 0 contam); pagamentos: lista de valores.
    -> {"estado": "fecha"|"ambiguo"|"nao_fecha"|"nao_calculado"|"sem_pagamento", "diferenca": "centavos (itens - pagos) em texto",
        "combinacoes": [[{"valor": "130,00", "itens": ["diaria", "estacionamento"]}, ...], ...]}"""
    it = sorted((nome, _centavos(v)) for nome, v in itens.items() if v and _centavos(v) > 0)
    pags = sorted(_centavos(p) for p in pagamentos if p and _centavos(p) > 0)
    total_it, total_pg = sum(c for _, c in it), sum(pags)
    saida = {"estado": "", "diferenca": _reais(abs(total_it - total_pg)) if total_it != total_pg else "0,00", "combinacoes": []}
    if not pags:
        saida["estado"] = "sem_pagamento"
        return saida
    if len(it) > MAX_ITENS or len(pags) > MAX_ITENS:
        saida["estado"] = "nao_calculado"
        return saida
    if total_it != total_pg:
        saida["estado"] = "nao_fecha"
        return saida
    achadas = set()

    def distribuir(restantes, i, atual):
        if i == len(pags):
            if not restantes:
                achadas.add(tuple(sorted((pags[k], tuple(sorted(atual[k]))) for k in range(len(pags)))))
            return
        nomes = list(restantes)
        for mascara in range(1, 1 << len(nomes)):
            escolha = [nomes[b] for b in range(len(nomes)) if mascara >> b & 1]
            if sum(restantes[n] for n in escolha) == pags[i]:
                atual.append(escolha)
                distribuir({n: c for n, c in restantes.items() if n not in escolha}, i + 1, atual)
                atual.pop()

    distribuir(dict(it), 0, [])
    saida["combinacoes"] = [[{"valor": _reais(v), "itens": list(nomes)} for v, nomes in comb] for comb in sorted(achadas)]
    saida["estado"] = "fecha" if len(achadas) == 1 else "ambiguo" if achadas else "nao_fecha"
    return saida
