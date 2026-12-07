"""O e-mail gráfico da Gerência (claro e escuro): só tabelas, agente sem dados não vira zero, nomes escapados.
Refeito em 07/12/2026: resumo em 5 cartões, hora a hora, pontos de atenção e tabela por agente."""
import datetime
import re

from painel import email_relatorio as er
from painel import notas_dropbox, relatorio_semana

HOJE = datetime.date(2026, 12, 3)   # o relatório é do dia 02/12: "ontem"


def rel(**extra):
    agente = {"pedidos": 3, "recebidos": 10, "enviados": 8, "nfs": 4, "subst_canc": 1, "ligacoes": 2, "dias": 1}
    base = {"tipo": "dia", "ini": "2026-12-02", "ate": "2026-12-02", "ini_anterior": "2026-11-25", "fim_anterior": "2026-11-25",
            "por_agente": {"Clara": dict(agente), "João": dict(agente, recebidos=20, nfs=6)},
            "anterior": {"Clara": dict(agente, nfs=2), "João": dict(agente, nfs=6)},
            "total": {"pedidos": 6, "recebidos": 30, "enviados": 16, "nfs": 10, "subst_canc": 2, "ligacoes": 4},
            "total_anterior": {"pedidos": 12, "recebidos": 20, "enviados": 16, "nfs": 8, "subst_canc": 0, "ligacoes": 4},
            "nf_dropbox": {"disponivel": True, "por_agente": {"Clara": {"total": 3, "anterior": 1}, "João": {"total": 9, "anterior": 9}}, "total": 12, "total_anterior": 10}}
    base.update(extra)
    return base


def texto(h):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", h))


def test_as_duas_versoes_saem_com_resumo_atencao_e_tabela_por_agente():
    claro, escuro = er.montar(rel(), "claro", HOJE), er.montar(rel(), "escuro", HOJE)
    for h in (claro, escuro):
        assert "Como foi o dia de ontem?" in h and "O dia em números" in h and "Pontos de atenção" in h and "Quanto cada agente fez" in h
        assert h.index('id="s-res"') < h.index('id="s-atn"') < h.index('id="s-ag"')   # a ordem pedida pelo João
        assert "Equipe" in h and "NF EMITIDAS" in h and "NF X QUARTA PASSADA" in h and "2 de 2 agentes conferidos" in h
        t = texto(h)
        assert "Pedidos pelo formulário" in t and "E-mails enviados" in t and "NF emitidas" in t and "Ligações" in t and "Substituições ou cancelamentos" in t
        assert "75%" in h and "▲ +2 (200%)" in h and "= igual" in h          # João: 9 das 12 NF; Clara 3 contra 1
        assert "comparado com a quarta passada" in t and "eram 12" in t and "eram 10" in t
        assert "<script" not in h and "display:grid" not in h and "display:flex" not in h   # o Outlook não entende
        assert "http" not in h and "mailto" not in h and "<a " not in h   # o e-mail não leva link nenhum (sem atalhos, sem "↑ topo")
    assert er.TEMAS["claro"]["cartao"] in claro and er.TEMAS["escuro"]["cartao"] in escuro
    assert er.montar(rel(), "qualquer", HOJE) == claro


def test_nomes_sao_escapados():
    r = rel()
    r["por_agente"]["A&B <X>"] = dict(r["por_agente"]["Clara"])
    h = er.montar(r, "claro", HOJE)
    assert "A&amp;B &lt;X&gt;" in h and "<X>" not in h


def test_agente_sem_dados_aparece_como_sem_dados_e_nao_compara_o_mail_analytics():
    r = rel()
    r["por_agente"]["Clara"] = {"pedidos": 3, "recebidos": 0, "enviados": 0, "nfs": 0, "dias": 0}
    h = er.montar(r, "claro", HOJE)
    assert er.sem_dados(r) == ["Clara"]
    assert "sem dados no Mail Analytics" in h and "Incompleto" in h and "sem comparação: falta o Mail Analytics de Clara" in texto(h)
    assert "1 de 2 agentes conferidos" in h
    assert "eram 20" not in h and "eram 12" in h                          # pedidos (do Painel) continuam comparados
    primeiro = er.pontos_de_atencao(r, HOJE)[0]
    assert primeiro["nivel"] == "verm" and "Clara" in primeiro["titulo"]


def test_sem_dropbox_usa_a_nf_do_mail_analytics_e_periodo_longo_tem_rotulo_proprio():
    h = er.montar(rel(nf_dropbox={"disponivel": False}, tipo="mes", ini="2026-12-01", ate="2026-12-02", ini_anterior="2026-11-01", fim_anterior="2026-11-02"), "claro", HOJE)
    t = texto(h)
    assert "RELATÓRIO DO MÊS · 01/12 A 02/12" in h and "Como foi o mês?" in t and "comparado com o mês anterior" in t
    assert er.montar({"tipo": "semana", "ini": "2026-11-30", "ate": "2026-12-02"}, "claro", HOJE)   # relatório vazio não quebra


def test_os_nomes_do_periodo_em_linguagem_simples():
    def t(ini, ant, **kw):
        return er._textos({"tipo": "dia", "ini": ini, "ini_anterior": ant, **kw}, datetime.date(2026, 12, 7))
    sexta = t("2026-12-04", "2026-11-27")
    assert sexta["antes"] == "sexta passada" and sexta["contra"] == "a sexta passada" and sexta["agora"] == "Sex 04/12" and sexta["titulo"] == "Como foi o dia?"
    assert t("2026-12-05", "2026-11-28")["contra"] == "o sábado passado"
    assert t("2026-12-06", "2026-11-29")["agora"] == "Ontem" and t("2026-12-06", "2026-11-29")["titulo"] == "Como foi o dia de ontem?"
    assert t("2026-12-04", "2026-12-03")["antes"] == "dia anterior"
    fim = t("2026-12-05", "2026-11-28", bloco=True)
    assert fim["titulo"] == "Como foi o fim de semana?" and fim["contra"] == "o fim de semana anterior"


def test_a_regra_do_semaforo_e_as_palavras_da_comparacao():
    def i(k, v, a):
        return {"k": k, "nome": k, "v": v, "a": a}
    assert er.nivel(i("lig", 32, 3)) == "verm" and er.veredito(i("lig", 32, 3)) == "▲ 10,7 vezes mais"
    assert er.nivel(i("rec", 169, 343)) == "verm" and er.veredito(i("rec", 169, 343)) == "▼ Caiu 51%"
    assert er.nivel(i("nf", 125, 157)) == "amb" and er.veredito(i("nf", 125, 157)) == "▼ Caiu 20%"
    assert er.nivel(i("nf", 150, 157)) == "ok" and er.nivel(i("nf", 5, 5)) == "ok" and er.veredito(i("nf", 5, 5)) == "＝ Igual"
    assert er.nivel(i("sub", 0, 1)) == "ok" and er.veredito(i("sub", 0, 1)) == "Nenhuma"
    assert er.nivel(i("sub", 1, 0)) == "amb"                              # qualquer substituição ou cancelamento merece um olhar
    assert er.nivel(i("lig", 3, None)) == "sem" and er.veredito(i("lig", 3, None)) == "sem comparação"
    assert er.veredito(i("lig", 0, 4)) == "▼ Zerou" and er.veredito(i("lig", 4, 0)) == "▲ +4"


def test_o_check_up_traz_quem_atendeu_e_a_maior_queda_de_nf():
    r = rel()
    r["total"].update(ligacoes=32, recebidos=169)
    r["total_anterior"].update(ligacoes=3, recebidos=343)
    r["por_agente"]["Clara"]["ligacoes"], r["por_agente"]["João"]["ligacoes"] = 25, 7
    r["nf_dropbox"]["por_agente"]["João"] = {"total": 3, "anterior": 9}
    r["nf_dropbox"].update(total=6, total_anterior=10)
    pontos = er.pontos_de_atencao(r, HOJE)
    lig = next(p for p in pontos if p["titulo"].startswith("Ligações"))
    assert lig["nivel"] == "verm" and "Clara 25, João 7" in lig["detalhe"] and lig["regra"] == "Regra: variação de 50% ou mais"
    nf = next(p for p in pontos if p["titulo"].startswith("NF emitidas"))
    assert nf["nivel"] == "amb" and "A maior queda foi a de João: 3 NF contra 9." in nf["detalhe"]
    niveis = [p["nivel"] for p in pontos]
    assert niveis.index("verm") < niveis.index("amb")                      # o urgente vem antes
    h = er.montar(r, "claro", HOJE)
    assert "▲ 10,7 vezes mais" in h and "Olhar agora" in h and "Para começar o dia" in h and "Novas regras de atenção entram aqui" in h


def test_substituicao_aparece_no_check_up_e_agente_que_ficou_sem_nf_tambem():
    r = rel()
    r["nf_dropbox"]["por_agente"]["Clara"] = {"total": 0, "anterior": 4}
    r["nf_dropbox"].update(total=9, total_anterior=13)
    pontos = er.pontos_de_atencao(r, HOJE)
    assert any(p["regra"] == "Regra: agente que tinha NF e ficou sem" and "Clara" in p["titulo"] for p in pontos)
    sub = next(p for p in pontos if p["titulo"].startswith("Substituições"))
    assert sub["nivel"] == "amb" and "Quem: " in sub["detalhe"]


def test_hora_a_hora_so_aparece_com_dado_e_mostra_o_pico():
    sem = er.montar(rel(), "claro", HOJE)
    assert "Pedidos e NF por hora" not in sem
    pedidos, nf = [0] * 24, [0] * 24
    pedidos[10], pedidos[14], nf[10], nf[11] = 21, 9, 16, 4
    h = er.montar(rel(por_hora={"pedidos": pedidos, "nf": nf}), "claro", HOJE)
    t = texto(h)
    assert "Pedidos e NF por hora" in t and "Pico às 10h: 21 pedidos e 16 NF." in t and "pico" in h
    assert "08h" in t and "18h" in t and "07h" not in t                    # pelo menos das 08h às 18h
    assert "Mais calmo às" in t
    pedidos2, nf2 = [0] * 24, [0] * 24                                    # o pico conta pedidos e NF juntos; "1 pedido" no singular
    pedidos2[12], nf2[12], pedidos2[11], nf2[11] = 15, 18, 1, 41
    t2 = texto(er.montar(rel(por_hora={"pedidos": pedidos2, "nf": nf2}), "claro", HOJE))
    assert "Pico às 11h: 1 pedido e 41 NF." in t2 and "Mais calmo às 08h: 0 pedidos e 0 NF." in t2
    pedidos[6] = 3                                                         # um pedido às 06h: o gráfico abre mais cedo
    assert "06h" in texto(er.montar(rel(por_hora={"pedidos": pedidos}), "claro", HOJE))
    assert "somando sábado e domingo" in texto(er.montar(rel(bloco=True, por_hora={"pedidos": pedidos}), "claro", HOJE))
    assert "Pedidos e NF por hora" not in er.montar(rel(por_hora={"pedidos": [0] * 24}), "claro", HOJE)   # tudo zero = sem gráfico


def test_a_hora_das_notas_do_dropbox_e_a_do_carimbo_dos_pedidos():
    def salvo(dia, hora):
        return datetime.datetime(2026, 12, dia, hora, 15).timestamp()
    pasta = "C:\\Dropbox\\PC 1 - JOÃO\\2026 - JOÃO"
    arquivos = [("NF 1 - A.pdf", salvo(4, 10)), ("NF 2 - B.pdf", salvo(4, 10)), ("NF 3 - C.pdf", salvo(4, 15)), ("NF 4 - D.pdf", salvo(1, 9)), ("foto.png", salvo(4, 10))]
    horas = {}
    por_dia = notas_dropbox.contar([pasta], datetime.date(2026, 12, 2), lambda _p: arquivos, horas)
    assert por_dia == {"João": {"2026-12-04": 3}}                          # a contagem por dia continua igual
    assert horas["João"]["2026-12-04"][10] == 2 and horas["João"]["2026-12-04"][15] == 1 and "2026-12-01" not in horas["João"]
    soma = notas_dropbox.por_hora(horas, "2026-12-04", "2026-12-04")
    assert soma[10] == 2 and sum(soma) == 3
    assert notas_dropbox.por_hora({}, "2026-12-04", "2026-12-04") is None and sum(notas_dropbox.por_hora(horas, "2026-12-05", "2026-12-06")) == 0
    assert notas_dropbox.contar([pasta], datetime.date(2026, 12, 2), lambda _p: arquivos) == por_dia   # sem pedir as horas, nada muda
    assert relatorio_semana.hora_do_carimbo("07/12/2026 13:29:22") == 13 and relatorio_semana.hora_do_carimbo("2026-12-07 9:05") == 9
    assert relatorio_semana.hora_do_carimbo("07/12/2026") is None and relatorio_semana.hora_do_carimbo("") is None
