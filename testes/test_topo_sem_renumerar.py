"""Servidor central: inserir e apagar no topo sem renumerar a aba (incidente de 22/12/2026). Dados inventados."""
import json
import random

import pytest

from servidor_central import armazem as arm
from servidor_central import servidor

P = "PLANILHA"


class Modelo:
    """A aba como uma lista comum: lento e óbvio. Serve de gabarito."""
    def __init__(self, linhas):
        self.l = [list(x) for x in linhas]

    def _ate(self, n):
        while len(self.l) < n:
            self.l.append([])

    def topo(self, novas):
        if len(self.l) >= 2:
            self.l[1:1] = [list(x) for x in novas]
        else:
            self._ate(1)
            self.l += [list(x) for x in novas]
        self._podar()

    def apagar(self, i, f, novas):
        self._ate(i - 1)
        self.l[i - 1:f - 1] = []
        if novas:
            self._ate(i - 1)
            self.l[i - 1:i - 1] = [list(x) for x in novas]
        self._podar()

    def anexar(self, novas):
        self.l += [list(x) for x in novas]
        self._podar()

    def celula(self, n, c, v):
        self._ate(n)
        self.l[n - 1] += [""] * (c + 1 - len(self.l[n - 1]))
        self.l[n - 1][c] = v
        self._podar()

    def _podar(self):
        self.l = [arm._sem_vazios_no_fim(x) for x in self.l]
        while self.l and not self.l[-1]:
            self.l.pop()


@pytest.mark.parametrize("semente", range(12))
def test_milhares_de_operacoes_sorteadas_dao_o_mesmo_que_uma_lista_comum(semente, tmp_path):
    r = random.Random(semente)
    a = arm.Armazem(str(tmp_path / "c.sqlite") if semente % 3 == 0 else ":memory:")
    cab = [["id", "nome"]]
    a.substituir_aba(P, "Log", cab)
    a.substituir_aba(P, "Outra", [["x"], ["não pode mudar"]])
    m, conta = Modelo(cab), 0

    def nova():
        nonlocal conta
        conta += 1
        return r.choice([[f"l{conta}", "a", "b"], [f"l{conta}"], ["", f"l{conta}"], []] if r.random() < .2 else [[f"l{conta}", "x"]])
    for passo in range(300):
        op, fim = r.random(), len(m.l)
        if op < .35:
            novas = [nova() for _ in range(r.randint(1, 4))]
            a.inserir_no_topo(P, "Log", novas)
            m.topo(novas)
        elif op < .55:
            novas = [nova() for _ in range(r.randint(1, 4))]
            a.anexar_linhas(P, "Log", novas)
            m.anexar(novas)
        elif op < .85 and fim:
            i = r.choice([2, 2, r.randint(1, fim), r.randint(1, fim)])
            f = i + r.randint(0, min(6, fim))
            novas = [nova() for _ in range(r.randint(1, 3))] if r.random() < .4 else None
            a.apagar_linhas(P, "Log", i, f, novas)
            m.apagar(i, f, novas)
        elif op < .98:
            n, c = r.randint(1, fim + 3), r.randint(0, 3)
            a.escrever(P, [(f"'Log'!{'ABCD'[c]}{n}", f"v{passo}")])
            m.celula(n, c, f"v{passo}")
        elif op < .99:
            a.normalizar()
        else:
            a.substituir_aba(P, "Log", m.l)
        assert a.ler_abas(P, ["Log"])[0]["Log"] == m.l, (semente, passo)
        de = r.randint(1, len(m.l) + 2)
        assert a.ler_abas(P, ["Log"], {"Log": f"A{de}"})[0]["Log"] == m.l[de - 1:]
        assert json.loads(a.ler_abas_json(P, ["Log"], {"Log": f"A{de}:B"}))[0]["Log"] == [arm._sem_vazios_no_fim(x[:2]) for x in m.l[de - 1:]]
    assert a.ler_abas(P, ["Outra"])[0]["Outra"] == [["x"], ["não pode mudar"]]
    a.normalizar()
    assert a.ler_abas(P, ["Log"])[0]["Log"] == m.l and a._base(a._con, P, "Log") == 0
    a.fechar()


def test_no_topo_mexe_em_poucas_linhas_mesmo_com_a_aba_grande():
    a = arm.Armazem()
    a.substituir_aba(P, "Log", [["cab"]] + [[str(i)] for i in range(5000)])
    antes = a._con.total_changes
    a.inserir_no_topo(P, "Log", [["novo"]])
    a.apagar_linhas(P, "Log", 2, 4)
    assert a._con.total_changes - antes < 20                      # antes: mais de 20 mil
    linhas = a.ler_abas(P, ["Log"])[0]["Log"]
    assert linhas[:3] == [["cab"], ["1"], ["2"]] and len(linhas) == 5000


def test_banco_de_antes_abre_e_segue_igual(tmp_path):
    import sqlite3
    caminho = str(tmp_path / "c.sqlite")
    a = arm.Armazem(caminho)
    a.substituir_aba(P, "Log", [["cab"], ["1"], ["2"]])
    a.fechar()
    db = sqlite3.connect(caminho)
    db.execute("DROP TABLE bases")                                # como o banco está hoje no Servidor RA
    db.commit()
    db.close()
    a = arm.Armazem(caminho)
    a.inserir_no_topo(P, "Log", [["0"]])
    assert a.ler_abas(P, ["Log"])[0]["Log"] == [["cab"], ["0"], ["1"], ["2"]]
    a.fechar()
    a = arm.Armazem(caminho)                                      # e continua certo depois de religar
    assert a.ler_abas(P, ["Log"])[0]["Log"] == [["cab"], ["0"], ["1"], ["2"]]
    a.fechar()


def test_aba_apagada_e_criada_de_novo_comeca_do_zero():
    a = arm.Armazem()
    a.substituir_aba(P, "Log", [["cab"], ["1"], ["2"]])
    a.inserir_no_topo(P, "Log", [["0"]])
    a.apagar_aba(P, "Log")
    a.criar_aba_log(P, "Log", ["cab2"])
    a.anexar_linhas(P, "Log", [["z"]])
    assert a.ler_abas(P, ["Log"])[0]["Log"] == [["cab2"], ["z"]]


def test_rajada_de_conexoes_nao_e_recusada():
    assert servidor._Servidor.request_queue_size >= 64
