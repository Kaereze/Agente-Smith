"""Cruzamento de pagamentos com itens (nfse/conciliacao.py): nunca escolhe sozinho quando há mais de um agrupamento. Valores inventados."""
import apoio_nfse  # noqa: F401
from decimal import Decimal as D

from nfse.conciliacao import conciliar

ITENS = {"diaria": D("110"), "estacionamento": D("20"), "consumo": D("20")}


def _grupos(c):
    return [{(g["valor"], tuple(g["itens"])) for g in comb} for comb in c["combinacoes"]]


def test_110_20_20_com_pagamentos_130_e_20_tem_duas_combinacoes_e_nao_escolhe():
    c = conciliar(ITENS, [D("130"), D("20")])
    assert c["estado"] == "ambiguo" and c["diferenca"] == "0,00"
    assert len(c["combinacoes"]) == 2
    assert {("130,00", ("diaria", "estacionamento")), ("20,00", ("consumo",))} in _grupos(c)
    assert {("130,00", ("consumo", "diaria")), ("20,00", ("estacionamento",))} in _grupos(c)


def test_pagamento_unico_150_fecha_com_tudo_junto():
    c = conciliar(ITENS, [D("150")])
    assert c["estado"] == "fecha" and _grupos(c) == [{("150,00", ("consumo", "diaria", "estacionamento"))}]


def test_tres_pagamentos_separados_fecham():
    c = conciliar(ITENS, [D("110"), D("20"), D("20")])
    assert c["estado"] == "fecha"   # os dois de 20 são intercambiáveis: um agrupamento só


def test_valores_diferentes_nao_tem_ambiguidade():
    c = conciliar({"diaria": D("110"), "estacionamento": D("20"), "consumo": D("25")}, [D("130"), D("25")])
    assert c["estado"] == "fecha" and _grupos(c) == [{("130,00", ("diaria", "estacionamento")), ("25,00", ("consumo",))}]


def test_late_checkout_80_e_taxa_pet():
    c = conciliar({"diaria": D("110"), "late_checkout": D("80"), "taxa_pet": D("30")}, [D("190"), D("30")])
    assert c["estado"] == "fecha" and _grupos(c) == [{("190,00", ("diaria", "late_checkout")), ("30,00", ("taxa_pet",))}]


def test_soma_diferente_diz_a_diferenca_e_nao_inventa_agrupamento():
    c = conciliar(ITENS, [D("130")])
    assert c["estado"] == "nao_fecha" and c["diferenca"] == "20,00" and c["combinacoes"] == []


def test_sem_pagamento_e_item_zerado_ignorado():
    assert conciliar(ITENS, [])["estado"] == "sem_pagamento"
    assert conciliar({"diaria": D("110"), "consumo": D("0")}, [D("110")])["estado"] == "fecha"


def test_nao_altera_o_valor_dos_itens():
    itens = dict(ITENS)
    conciliar(itens, [D("130"), D("20")])
    assert itens == ITENS
