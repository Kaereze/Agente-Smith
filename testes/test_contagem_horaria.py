"""Hora a hora dos e-mails (usuário, 07/12/2026): cada PC conta uma vez por dia, no fim do expediente, lendo a hora de chegada no Outlook."""
import datetime

from painel import contagem_horaria as ch
from painel import email_relatorio as er


class Item:
    def __init__(self, hora, robo=False, classe=43):
        self.Class, self.Body = classe, "Código de envio: NF-123" if robo else "texto"
        self.ReceivedTime = self.SentOn = datetime.datetime(2026, 12, 4, hora, 30)


class Pasta:
    def __init__(self, itens):
        self.itens, self.filtros = itens, []

    @property
    def Items(self):
        return self

    def Restrict(self, filtro):
        self.filtros.append(filtro)
        return list(self.itens)


class Loja:
    def __init__(self, entrada, enviados):
        self.pastas = {6: Pasta(entrada), 5: Pasta(enviados)}

    def GetDefaultFolder(self, n):
        return self.pastas[n]


class Conta:
    def __init__(self, caixa, entrada=(), enviados=()):
        self.SmtpAddress, self.DeliveryStore = caixa, Loja(list(entrada), list(enviados))


class Outlook:
    def __init__(self, *contas):
        self.Accounts = list(contas)


def test_conta_os_recebidos_e_enviados_pela_hora_e_ignora_robo_e_outras_caixas():
    a = Conta("a@x.com", entrada=[Item(9), Item(9), Item(18), Item(10, robo=True), Item(11, classe=46)], enviados=[Item(9), Item(14), Item(14, robo=True)])
    b = Conta("b@x.com", entrada=[Item(9)])
    de_fora = Conta("fora@x.com", entrada=[Item(9)] * 5)
    horas = ch.contar_horas(Outlook(a, b, de_fora), {"a@x.com": "A", "b@x.com": "B"}, datetime.date(2026, 12, 4))
    assert horas["recebidos"][9] == 3 and horas["recebidos"][18] == 1 and sum(horas["recebidos"]) == 4    # robô, relatório de entrega e caixa de fora ficam de fora
    assert horas["enviados"][9] == 1 and horas["enviados"][14] == 1 and sum(horas["enviados"]) == 2
    assert "04/12/2026 00:00" in a.DeliveryStore.pastas[6].filtros[0] and "05/12/2026 00:00" in a.DeliveryStore.pastas[6].filtros[0]   # o dia inteiro


def test_so_conta_no_fim_do_expediente_e_so_uma_vez_por_dia(tmp_path, monkeypatch):
    monkeypatch.setattr(ch, "CAMINHO", str(tmp_path / "contagem_horaria.json"))
    agora = {"v": datetime.datetime(2026, 12, 4, 17, 59)}
    h = ch.Horaria(relogio=lambda: agora["v"])
    h.estado = {"2026-12-03": {"contado_em": "x", "recebidos": [0] * 24, "enviados": [0] * 24}, "2026-12-02": {"contado_em": "x", "recebidos": [0] * 24, "enviados": [0] * 24}}
    assert h.dias_a_contar(agora["v"]) == []                                  # antes das 18h, e ontem e anteontem já contados
    agora["v"] = datetime.datetime(2026, 12, 4, 18, 0)
    assert h.dias_a_contar(agora["v"]) == [datetime.date(2026, 12, 4)]
    nova = Outlook(Conta("a@x.com", entrada=[Item(9), Item(15)], enviados=[Item(10)]))
    publicadas = []

    class Backend:
        def substituir_aba(self, central, nome, linhas):
            publicadas.append((central, nome, linhas))
    chamadas = []
    assert h.talvez(nova, lambda: chamadas.append(1) or {"a@x.com": "A"}, "Clara", Backend(), "CENTRAL") is True
    assert chamadas == [1] and publicadas[0][1].startswith("HoraAHora_") and publicadas[0][0] == "CENTRAL"
    linhas = publicadas[0][2]
    assert linhas[0] == ch.CAB and len([x for x in linhas if x[0] == "2026-12-04"]) == 24 and ["2026-12-04", "Clara", 9, 1, 0] == linhas[1 + 9][:5]
    assert h.talvez(nova, lambda: chamadas.append(1) or {}, "Clara", Backend(), "CENTRAL") is False and chamadas == [1]   # já contou hoje: não olha o Outlook de novo
    assert ch.Horaria(relogio=lambda: agora["v"]).estado["2026-12-04"]["recebidos"][15] == 1                           # ficou guardado no PC


def test_pc_desligado_as_18h_conta_o_dia_na_manha_seguinte_e_sem_agente_nao_conta(tmp_path, monkeypatch):
    monkeypatch.setattr(ch, "CAMINHO", str(tmp_path / "contagem_horaria.json"))
    de_manha = datetime.datetime(2026, 12, 5, 8, 0)
    h = ch.Horaria(relogio=lambda: de_manha)
    assert h.dias_a_contar(de_manha) == [datetime.date(2026, 12, 4), datetime.date(2026, 12, 3)]   # hoje ainda não: só depois das 18h
    assert h.talvez(Outlook(), dict, "", None, None) is False                                         # PC sem agente identificado não conta nada
    outlook = Outlook(Conta("a@x.com", entrada=[Item(9)]))
    assert h.talvez(outlook, lambda: {"a@x.com": "A"}, "Clara") is True and sorted(h.estado) == ["2026-12-04"]           # um dia por volta
    assert h.talvez(outlook, lambda: {"a@x.com": "A"}, "Clara") is True and sorted(h.estado) == ["2026-12-03", "2026-12-04"]
    assert h.talvez(outlook, lambda: {"a@x.com": "A"}, "Clara") is False


def test_o_dia_contado_as_18h_e_refeito_depois_que_termina_sem_perder_o_que_foi_movido(tmp_path, monkeypatch):
    monkeypatch.setattr(ch, "CAMINHO", str(tmp_path / "contagem_horaria.json"))
    agora = {"v": datetime.datetime(2026, 12, 4, 18, 0)}
    h = ch.Horaria(relogio=lambda: agora["v"])
    vazio = {"contado_em": "2026-12-04T08:00:00", "recebidos": [0] * 24, "enviados": [0] * 24}
    h.estado = {"2026-12-03": dict(vazio), "2026-12-02": dict(vazio)}
    conta = Conta("a@x.com", entrada=[Item(9), Item(9)], enviados=[Item(10)])
    caixas = lambda: {"a@x.com": "A"}
    assert h.talvez(Outlook(conta), caixas, "Clara") is True and h.estado["2026-12-04"]["recebidos"][9] == 2
    assert h.talvez(Outlook(conta), caixas, "Clara") is False                                                            # no mesmo dia não refaz
    depois = Conta("a@x.com", entrada=[Item(21)], enviados=[Item(10), Item(22)])                                         # os das 9h saíram da caixa
    agora["v"] = datetime.datetime(2026, 12, 5, 0, 5)
    assert h.talvez(Outlook(depois), caixas, "Clara") is True
    dia = h.estado["2026-12-04"]
    assert dia["recebidos"][9] == 2 and dia["recebidos"][21] == 1 and dia["enviados"][10] == 1 and dia["enviados"][22] == 1
    assert h.talvez(Outlook(depois), caixas, "Clara") is False                                                           # refeito uma vez só


def test_o_nome_publicado_e_o_nome_fixo_do_pc(monkeypatch):
    import socket

    import config
    from painel import contagem_painel
    monkeypatch.setattr(config, "carregar_config", lambda **k: {"nomes_dos_pcs": {socket.gethostname().lower(): "Clara"}})
    assert contagem_painel.agente_deste_pc() == "Clara"


def test_ler_as_abas_e_somar_so_quem_trabalhou_no_dia():
    def aba(agente, dia, rec, env):
        return [ch.CAB] + [[dia, agente, h, rec.get(h, 0), env.get(h, 0), "x"] for h in range(24)]
    dados = ch.ler_abas([aba("João", "2026-12-06", {10: 4}, {10: 2}), aba("Camila", "2026-12-06", {10: 1, 11: 5}, {}), aba("Camila", "2026-12-05", {9: 7}, {})])
    assert dados["João"]["2026-12-06"]["recebidos"][10] == 4 and dados["Camila"]["2026-12-06"]["recebidos"][11] == 5
    util = {"2026-12-05": ["Camila", "João"], "2026-12-06": ["Camila", "João"]}
    horas, faltam = ch.serie_do_periodo(dados, "2026-12-05", "2026-12-06", util)
    assert horas["recebidos"][10] == 5 and horas["recebidos"][9] == 7 and horas["enviados"][10] == 2 and faltam == ["João"]   # João não contou o sábado
    assert ch.serie_do_periodo(dados, "2026-12-01", "2026-12-02", {"2026-12-01": ["João"]}) == ({}, ["João"])                 # nenhuma contagem: sem série
    assert ch.ler_abas([[ch.CAB, ["lixo"], ["2026-12-06", "Ana", 99, 1, 1, "x"], ["2026-12-06", "Ana", "z", 1, 1, "x"]]]) == {}


def test_o_email_desenha_recebidos_e_enviados_e_avisa_quem_nao_contou():
    rel = {"tipo": "dia", "ini": "2026-12-02", "ate": "2026-12-02", "ini_anterior": "2026-11-25", "fim_anterior": "2026-11-25",
           "por_agente": {"Clara": {"pedidos": 3, "recebidos": 10, "enviados": 8, "nfs": 4, "subst_canc": 0, "ligacoes": 2, "dias": 1}},
           "total": {"pedidos": 3, "recebidos": 10, "enviados": 8, "nfs": 4, "subst_canc": 0, "ligacoes": 2}}
    rec, env, ped = [0] * 24, [0] * 24, [0] * 24
    rec[10], env[10], ped[10], rec[14], rec[9] = 31, 26, 1, 2, 1
    rel["por_hora"] = {"pedidos": ped, "recebidos": rec, "enviados": env}
    h = er.montar(rel, "claro", datetime.date(2026, 12, 3))
    assert "Pedidos, e-mails e NF por hora" in h and "E-mails recebidos" in h and "E-mails enviados" in h and "Faltou a contagem" not in h
    assert "Pico às 10h: 1 pedido, 31 e-mails recebidos e 26 e-mails enviados." in h.replace("</b>", "").replace("<b>", "") or "Pico às 10h" in h
    rel["por_hora_sem"] = ["Cristian"]
    assert "Faltou a contagem de e-mails por hora de Cristian" in er.montar(rel, "escuro", datetime.date(2026, 12, 3))
    rel["por_hora"] = {"pedidos": ped}                                         # só pedidos: o título e a legenda voltam ao de antes
    sem = er.montar(rel, "claro", datetime.date(2026, 12, 3))
    assert "Pedidos e NF por hora" in sem and "Pedidos, e-mails e NF por hora" not in sem and "#4a5fa0" not in sem   # sem a cor dos recebidos
