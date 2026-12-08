"""Relatório da Gerência sem espera (07/12/2026, auditoria): o clique nunca espera o Google. Planilha de mentira, sem rede."""
import threading
import time

from painel import relatorio_semana as rs


class PlanilhaLenta:
    def __init__(self):
        self.leituras = 0
        self.liberar = threading.Event()

    def ler_abas(self, planilha, nomes, faixas=None):
        self.leituras += 1
        self.liberar.wait(5)
        return {"Agente_Joao": [["Data", "Hotel", "Emails Recebidos"], ["07/12/2026", "BAHIA", "3"]]}, {}


def _zerar(monkeypatch):
    monkeypatch.setitem(rs._CACHE, "em", -1e9)
    monkeypatch.setitem(rs._CACHE, "dados", None)


def test_cópia_vencida_responde_na_hora_e_relê_por_trás(monkeypatch):
    _zerar(monkeypatch)
    p = PlanilhaLenta()
    p.liberar.set()
    rs.aquecer(p)                                          # a linha do servidor deixa pronto
    assert p.leituras == 1 and not rs.vencido()
    monkeypatch.setitem(rs._CACHE, "em", time.monotonic() - rs.CACHE_SEGUNDOS - 1)   # venceu
    p.liberar.clear()
    inicio = time.monotonic()
    dados = rs.ler_sem_esperar(p)                          # o clique: devolve o que tem, na hora
    assert time.monotonic() - inicio < 0.5 and dados["João"][0]["recebidos"] == 3
    assert rs.reler_por_tras(p) is False                   # já tem uma releitura correndo: não abre outra
    p.liberar.set()
    for _ in range(50):
        if not rs._RELENDO.locked():
            break
        time.sleep(0.05)
    assert p.leituras == 2 and not rs.vencido()


def test_aquecer_não_lê_de_novo_com_a_cópia_em_dia(monkeypatch):
    _zerar(monkeypatch)
    p = PlanilhaLenta()
    p.liberar.set()
    rs.aquecer(p)
    rs.aquecer(p)
    assert p.leituras == 1
