"""O e-mail gráfico da Gerência (claro e escuro): só tabelas, agente sem dados não vira zero, nomes escapados."""
from painel import email_relatorio as er


def rel(**extra):
    agente = {"pedidos": 3, "recebidos": 10, "enviados": 8, "nfs": 4, "subst_canc": 1, "ligacoes": 2, "dias": 1}
    base = {"tipo": "dia", "ini": "2026-12-02", "ate": "2026-12-02", "ini_anterior": "2026-11-25", "fim_anterior": "2026-11-25",
            "por_agente": {"Clara": dict(agente), "João": dict(agente, recebidos=20, nfs=6)},
            "anterior": {"Clara": dict(agente, nfs=2), "João": dict(agente, nfs=6)},
            "total": {"pedidos": 6, "recebidos": 30, "enviados": 16, "nfs": 10, "subst_canc": 2, "ligacoes": 4},
            "total_anterior": {"pedidos": 12, "recebidos": 20, "enviados": 16, "nfs": 8, "subst_canc": 0, "ligacoes": 4},
            "nf_dropbox": {"disponivel": True, "por_agente": {"Clara": {"total": 3, "anterior": 1}, "João": {"total": 9, "anterior": 9}}, "total": 12, "total_anterior": 10},
            "hoteis_todos": [{"hotel": "A & B <X>", "agente": "João", "recebidos": 15, "nfs": 2}]}
    base.update(extra)
    return base


def test_as_duas_versoes_saem_com_tabela_barras_e_total():
    claro, escuro = er.montar(rel(), "claro"), er.montar(rel(), "escuro")
    for h in (claro, escuro):
        assert "Quanto cada agente fez?" in h and "Equipe" in h and "NF EMITIDAS" in h and "DROPBOX" not in h and "Os 2 agentes com dados" in h
        assert 'width="75%"' in h and "75%</b>" in h                       # João: 9 das 12 NF do Dropbox
        assert "▲ +2 (200%)" in h and "▼ 50%</span>" in h and "eram 12" in h
        assert "<script" not in h and "display:grid" not in h and "display:flex" not in h   # o Outlook não entende
        assert "A &amp; B &lt;X&gt;" in h and "<X>" not in h
    assert er.TEMAS["claro"]["cartao"] in claro and er.TEMAS["escuro"]["cartao"] in escuro
    assert er.montar(rel(), "qualquer") == claro


def test_agente_sem_dados_aparece_como_sem_dados_e_nao_compara_o_mail_analytics():
    r = rel()
    r["por_agente"]["Clara"] = {"pedidos": 3, "recebidos": 0, "enviados": 0, "nfs": 0, "dias": 0}
    h = er.montar(r)
    assert er.sem_dados(r) == ["Clara"]
    assert "sem dados no Mail Analytics" in h and "Incompleto" in h and "incompleto, sem comparação" in h
    assert "eram 20" not in h and "eram 12" in h                          # pedidos (do Painel) continuam comparados


def test_sem_dropbox_usa_a_nf_do_mail_analytics_e_periodo_longo_tem_rotulo_proprio():
    h = er.montar(rel(nf_dropbox={"disponivel": False}, tipo="mes", ini="2026-12-01", ate="2026-12-02", ini_anterior="2026-11-01", fim_anterior="2026-11-02"))
    assert "RELATÓRIO DO MÊS · 01/12 A 02/12" in h and "01/11 a 02/11" in h
    assert er.montar({"tipo": "semana", "ini": "2026-11-30", "ate": "2026-12-02"})   # relatório vazio não quebra
