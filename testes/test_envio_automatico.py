"""Envio automático do relatório do dia: quando envia, quando espera e que nunca manda o mesmo dia duas vezes. Nada sai de verdade."""
import datetime
import re

from emails import envio_relatorio
from painel import envio_automatico as ea

PARA = ["financeiro@exemplo.com.br", "financeiro1@exemplo.com.br"]


class Estado:
    demo = True   # configuração só na memória

    def __init__(self, faltam=(), resposta=None):
        self.faltam, self.resposta, self.enviados = list(faltam), resposta or {"ok": True, "para": 2}, []

    def relatorio_do_dia_para_envio(self):
        return {"sem_dados": self.faltam, "por_agente": {a: {} for a in ("João", "Clara", "Camila")}}

    def enviar_relatorio_gerencia(self, corpo, quem):
        self.enviados.append(corpo)
        return self.resposta


def ligado(estado, **extra):
    assert ea.mudar(estado, {"para": ";".join(PARA), "ligado": True, **extra})["ok"]
    return estado


def as_(h, m=0, dia=4):
    return datetime.datetime(2026, 12, dia, h, m)


def test_envia_uma_vez_o_dia_anterior_depois_da_hora():
    e = ligado(Estado())
    assert ea.tick(e, as_(8, 59)) == "" and not e.enviados
    assert ea.tick(e, as_(9, 1)) == "enviado"
    p = e.enviados[0]
    assert p["tipo"] == "dia" and p["deslocamento"] == 1 and p["tema"] == "claro" and re.fullmatch(envio_relatorio.ID_PEDIDO, p["_id"])
    assert ea.ler(e)["dia_enviado"] == "2026-12-03" and "enviado a 2" in ea.ler(e)["ultimo"]["texto"]
    assert ea.tick(e, as_(15)) == "" and len(e.enviados) == 1                          # não repete no mesmo dia
    assert ea.tick(e, as_(9, 1, dia=5)) == "enviado" and e.enviados[1]["_id"] != p["_id"]


def test_faltando_agente_espera_ate_o_limite_e_sem_ninguem_nao_envia():
    e = ligado(Estado(faltam=["Camila"]))
    assert ea.tick(e, as_(9, 30)) == "esperar" and "Camila" in ea.ler(e)["ultimo"]["texto"] and not e.enviados
    assert ea.tick(e, as_(12, 5)) == "enviado" and "sem Camila" in ea.ler(e)["ultimo"]["texto"]
    ninguem = ligado(Estado(faltam=["João", "Clara", "Camila"]))
    assert ea.tick(ninguem, as_(18)) == "esperar" and not ninguem.enviados


def test_falha_aparece_na_tela_e_tenta_de_novo():
    e = ligado(Estado(resposta={"ok": False, "motivo": "O PC principal não está ligado"}))
    assert ea.tick(e, as_(9, 5)) == "falhou" and "principal" in ea.ler(e)["ultimo"]["texto"] and not ea.ler(e)["dia_enviado"]
    e.resposta = {"ok": True, "para": 2}
    assert ea.tick(e, as_(9, 15)) == "enviado" and e.enviados[0]["_id"] == e.enviados[1]["_id"]


def test_desligado_nao_envia_e_so_liga_com_destinatario_valido():
    e = Estado()
    assert not ea.mudar(e, {"ligado": True})["ok"] and ea.tick(e, as_(10)) == "" and not e.enviados
    assert "financeiro" in ea.mudar(e, {"para": "financeiro"})["motivo"]
    assert not ea.mudar(e, {"hora": "13:00"})["ok"] and not ea.mudar(e, {"hora": "x"})["ok"]
    ligado(e)
    ea.mudar(e, {"ligado": False})
    assert ea.tick(e, as_(10)) == "" and not e.enviados


def test_fora_da_demonstracao_grava_no_arquivo_do_catalogo(monkeypatch, tmp_path):
    """03/12/2026: o arquivo não estava no catálogo do armazém e o envio automático quebrava só no Painel de verdade."""
    assert ea._arquivo().name == "envio_automatico.json"                # nome declarado no catálogo (senão dá erro aqui)
    monkeypatch.setattr(ea, "_arquivo", lambda: tmp_path / "envio_automatico.json")

    class Real:
        demo = False
    assert ea.mudar(Real(), {"para": PARA[0], "ligado": True})["ok"]
    assert ea.ler(Real())["ligado"] and (tmp_path / "envio_automatico.json").exists()
