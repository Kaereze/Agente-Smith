"""Gerência, sub-aba Mail Analytics (02/12/2026, opção A): os dados por dia, o HTML do e-mail e o envio do relatório pelo PC principal.
Nenhum e-mail sai de verdade: a rede e o Outlook são de mentira; o Mail Analytics só é lido."""
import datetime
import io
import json
import re
import urllib.error

from emails import envio_relatorio
from emails import ligacoes
from painel import demo
from painel import relatorio_semana as rs
from painel import rotas_api
from painel.estado_rede import RedeMixin
from rede import rede_local

HOJE = datetime.date(2026, 12, 2)


def _dados():
    def reg(dia, rec, env, nf):
        return {"dia": dia, "hotel": "HOTEL A", "recebidos": rec, "enviados": env, "ligacoes": 0, "subst_canc": 0, "nfs": nf}
    return {"Clara": [reg(datetime.date(2026, 12, 1), 5, 3, 2), reg(datetime.date(2026, 12, 2), 4, 1, 1)],
            "Cristian": [reg(datetime.date(2026, 12, 1), 2, 2, 1)]}


def test_o_relatorio_traz_o_movimento_de_cada_dia_do_periodo():
    rel = rs.montar(_dados(), HOJE, 0, [], "mes")
    por_dia = {d["dia"]: d for d in rel["por_dia"]}
    assert list(por_dia) == ["2026-12-01", "2026-12-02"]                      # do dia 1 até o último dia gravado
    assert por_dia["2026-12-01"]["recebidos"] == 7 and por_dia["2026-12-01"]["nfs"] == 3     # soma os agentes
    assert por_dia["2026-12-02"]["enviados"] == 1
    dados = _dados()
    dados["Clara"] = dados["Clara"][:1]
    dados["Cristian"] = dados["Cristian"][:1]
    assert [d["dia"] for d in rs.montar(dados, HOJE, 0, [], "mes")["por_dia"]] == ["2026-12-01"]   # hoje ainda não gravado: não vira zero


def test_a_serie_de_28_dias_e_a_comparacao_com_o_mesmo_dia_da_semana_passada():
    d = datetime.date
    dados = {"Clara": [{"dia": d(2026, 12, 1) - datetime.timedelta(days=i), "hotel": "BAHIA", "recebidos": 10 + i, "enviados": 5, "nfs": 3, "subst_canc": 1, "ligacoes": 2}
                       for i in range(0, 30)]}
    rel = rs.montar(dados, d(2026, 12, 2), 1, [("2026-12-01", "Clara")], "dia", None, "semana")
    assert rel["ref_dia"] == "2026-12-01" and len(rel["serie"]) == 28 and rel["serie"][-1]["dia"] == "2026-12-01"
    assert rel["serie"][-1]["recebidos"] == 10 and rel["serie"][-1]["pedidos"] == 1 and rel["serie"][0]["pedidos"] == 0
    assert rel["ini_anterior"] == "2026-11-24" and rel["total_anterior"]["recebidos"] == 17      # terça contra a terça passada, não contra a segunda
    assert rs.montar(dados, d(2026, 12, 2), 1, [], "dia")["ini_anterior"] == "2026-11-30"          # sem pedir, o dia anterior de sempre
    assert "mesmo dia da semana passada" in rel["texto"] and "terça-feira" in rel["texto"]


def test_ligacao_marcada_no_painel_soma_em_cima_da_demarcada_no_email():
    """09/12/2026 (relatório da Gerência, "somar as duas"): a ligação demarcada no e-mail (Mail Analytics, campo
    "ligacoes" de _dados) e a marcada no Painel (botão direito / Ficha) contam as duas — não uma no lugar da outra."""
    linhas = [ligacoes.CABECALHO,
              ligacoes.evento("A", ligacoes.MARCAR, "Clara", quando=datetime.datetime(2026, 12, 1, 9, 0)),
              ligacoes.evento("B", ligacoes.MARCAR, "Clara", quando=datetime.datetime(2026, 12, 2, 10, 0)),
              ligacoes.evento("C", ligacoes.MARCAR, "Cristian", quando=datetime.datetime(2026, 12, 1, 11, 0)),
              ligacoes.evento("D", ligacoes.MARCAR, "Clara", quando=datetime.datetime(2026, 11, 1, 9, 0))]   # mês anterior (mesmos dias decorridos: 01 a 02)
    marcadas = ligacoes.dobrar(linhas)
    rel = rs.montar(_dados(), HOJE, 0, [], "mes", marcadas=marcadas)
    assert rel["por_agente"]["Clara"]["ligacoes"] == 2    # 0 do Mail Analytics (_dados) + 2 marcadas em dezembro
    assert rel["por_agente"]["Cristian"]["ligacoes"] == 1
    assert rel["total"]["ligacoes"] == 3
    assert rel["anterior"]["Clara"]["ligacoes"] == 1      # a marca de novembro cai no período anterior (mês passado)
    assert rs.montar(_dados(), HOJE, 0, [], "mes")["total"]["ligacoes"] == 0   # sem marcadas: nada muda (ligacoes=0 em _dados)


def test_html_do_email_escapa_o_texto_e_mantem_os_topicos():
    html = rs.html_do_relatorio("Relatório do mês — 01/12 a 02/12\n\n• E-mails recebidos: 7 <script>x</script>\nPor operador:")
    assert "<script>" not in html and "&lt;script&gt;" in html
    assert html.count("• ") == 1 and "<h2" in html and "Painel Fiscal" in html


def test_a_demonstracao_tem_mail_analytics_ficticio_para_ver_a_tela():
    ler = demo.BackendDemo().ler_abas(rs.PLANILHA_MAIL_ANALYTICS, list(rs.ABAS.values()))[0]
    assert set(ler) == set(rs.ABAS.values())
    rel = rs.montar(rs.ler(demo.BackendDemo(), forcar=True), datetime.date.today(), 0, [], "mes")
    assert rel["total"]["recebidos"] > 0 and rel["por_dia"] and len(rel["hoteis_todos"]) >= 10


class _Estado(RedeMixin):
    demo = False
    so_ver = False
    segredo = b"segredo-de-teste"
    cfg = {"papel": "conferente", "gerencia": {"conta_remetente": "cecomtur"}}

    extra = {}

    def __init__(self, pcs):
        self._pcs = pcs

    def pcs(self):
        return self._pcs

    def relatorio_semana(self, deslocamento=0, tipo="semana", contra="anterior"):
        return {"texto": "Relatório do mês — 01/12 a 02/12\n\n• NFs emitidas: 4", "tipo": "mes", "ref_dia": "2026-12-02",
                "por_agente": {a: {"dias": 2} for a in rs.ABAS}, "ultimo_dia": {a: "2026-12-02" for a in rs.ABAS}, **self.extra}


PRINCIPAL = {"pc": "PC-DO-JOAO", "papel": "principal", "online": True, "rede": "10.0.0.5:8766"}


def _enviar(monkeypatch, resposta=None, erro=None, pcs=(PRINCIPAL,), **corpo):
    visto = {}

    def perguntar(segredo, endereco, acao, pedido, tempo=0):
        visto.update(endereco=endereco, acao=acao, pedido=pedido)
        if erro:
            raise erro
        return resposta or {"pc": "PC-DO-JOAO", "conta": "cecomtur@exemplo.com.br", "enviado": True}
    monkeypatch.setattr(rede_local, "perguntar", perguntar)
    r = _Estado(list(pcs)).enviar_relatorio_gerencia({"para": "chefe@exemplo.com.br", "tipo": "mes", **corpo}, "João")
    return r, visto


def test_envia_pelo_pc_principal_com_pedido_no_formato_que_ele_aceita(monkeypatch):
    r, visto = _enviar(monkeypatch, para="chefe@exemplo.com.br diretor@exemplo.com.br")
    assert r["ok"] and r["para"] == 2 and r["conta"].startswith("cecomtur")
    assert visto["acao"] == "enviar_relatorio" and visto["endereco"] == "10.0.0.5:8766"
    p = visto["pedido"]
    assert re.fullmatch(envio_relatorio.ID_PEDIDO, p["id"]) and p["para"] == ["chefe@exemplo.com.br", "diretor@exemplo.com.br"]
    assert p["assunto"] == "Relatório do mês — 01/12 a 02/12" and "NFs emitidas" in p["html"] and p["conta_de"] == "cecomtur"
    envio_relatorio.validar(p, set())                                          # o PC principal aceita este pedido


def test_endereco_errado_ou_sem_principal_ou_recusa_voltam_com_motivo_e_nada_sai(monkeypatch):
    r, visto = _enviar(monkeypatch, para="chefe@exemplo.com.br financeiro")
    assert not r["ok"] and "financeiro" in r["motivo"] and not visto
    r, visto = _enviar(monkeypatch, pcs=[{**PRINCIPAL, "online": False}])
    assert not r["ok"] and "principal" in r["motivo"] and not visto
    recusa = urllib.error.HTTPError("http://x", 403, "Proibido", {}, io.BytesIO(json.dumps({"erro": "x@y.com não está na lista"}).encode()))
    r, _ = _enviar(monkeypatch, erro=recusa)
    assert not r["ok"] and "não está na lista" in r["motivo"]
    r, _ = _enviar(monkeypatch, erro=TimeoutError("sem resposta"))
    assert not r["ok"] and "Não consegui enviar" in r["motivo"]


def test_sem_os_5_agentes_o_relatorio_nao_sai(monkeypatch):
    monkeypatch.setattr(_Estado, "extra", {"ultimo_dia": {**{a: "2026-12-02" for a in rs.ABAS}, "Clara": "2026-12-01"}})
    r, visto = _enviar(monkeypatch)
    assert not r["ok"] and "preso" in r["motivo"] and "Clara" in r["motivo"] and not visto
    assert rs.agentes_faltando({}) == list(rs.ABAS)                    # sem saber, também não sai


def test_demonstracao_e_modo_casa_nao_enviam(monkeypatch):
    for atributo in ("demo", "so_ver"):
        e = _Estado([PRINCIPAL])
        setattr(e, atributo, True)
        monkeypatch.setattr(rede_local, "perguntar", lambda *a, **k: (_ for _ in ()).throw(AssertionError("não podia enviar")))
        assert not e.enviar_relatorio_gerencia({"para": "chefe@exemplo.com.br"}, "João")["ok"]


def test_so_o_administrador_envia():
    class C:
        estado = None

        def e_admin(self):
            return False
    corpo, codigo = rotas_api._relatorio_enviar(C(), {"para": "chefe@exemplo.com.br"})
    assert codigo == 403 and not corpo["ok"]
    assert "/api/relatorio/enviar" in rotas_api.POST


def test_no_fim_de_semana_so_exige_quem_trabalhou():
    def rel(com_dados, nf, ini="2026-12-05", disponivel=True):
        return {"tipo": "dia", "ini": ini, "por_agente": {a: {"dias": int(a in com_dados)} for a in rs.ABAS},
                "nf_dropbox": {"disponivel": disponivel, "por_agente": {a: {"total": 3} for a in nf}}}
    assert rs.agentes_faltando(rel(["João"], ["João"])) == []                              # sábado: os outros não trabalharam
    assert rs.agentes_faltando(rel(["João"], ["João", "Cristian"])) == ["Cristian"]        # trabalhou e não gravou
    assert rs.agentes_faltando(rel([], [])) == ["João", "Cristian", "Camila"]                        # nada gravado: não sai
    assert rs.agentes_faltando(rel(["João"], [], disponivel=False)) == ["Cristian", "Camila"]  # sem as pastas, os três
    assert len(rs.agentes_faltando(rel(["João"], ["João"], ini="2026-12-04"))) == 4        # sexta: os 5


class _BackendMA:
    """Planilha do Mail Analytics de mentira: conta quantas vezes foi lida."""
    def __init__(self, abas):
        self.abas, self.leituras = abas, 0

    def ler_abas(self, _planilha, nomes):
        self.leituras += 1
        return {n: self.abas[n] for n in nomes if n in self.abas}, {}


_CAB = ["Data", "Hotel", "Emails Recebidos", "Emails Enviados", "LIgações", "Substituições/Cancelamentos", "NFs Emitidas"]


def test_cabecalho_com_letra_trocada_ainda_le_as_ligacoes():
    # 07/12/2026: a aba do Cristian tem "LIgações" (I maiúsculo) e as ligações dele vinham 0 no Painel
    backend = _BackendMA({"Agente_Cristian": [_CAB, ["06/12/2026", "PORTO MAR", "3", "13", "2", "0", "4"]]})
    reg = rs.ler(backend, forcar=True)["Cristian"][0]
    assert (reg["recebidos"], reg["enviados"], reg["ligacoes"], reg["nfs"]) == (3, 13, 2, 4)


def test_faltando_agente_a_tela_rele_a_planilha_sem_esperar_os_30_min(monkeypatch):
    # 07/12/2026: o Cristian grava às 08:01; a tela do João tinha lido antes e ficava "sem dados" dele por até 30 min
    import threading
    import time
    import app_servidor
    linha = lambda op: ["06/12/2026", "H " + op, "1", "1", "0", "0", "1"]   # noqa: E731
    abas = {aba: [_CAB, linha(op)] for op, aba in rs.ABAS.items() if op != "Cristian"}
    abas["Agente_Cristian"] = [_CAB]
    backend = _BackendMA(abas)
    estado = app_servidor.Estado.__new__(app_servidor.Estado)
    estado.backend, estado.cfg, estado.lock, estado.solicitacoes = backend, {}, threading.Lock(), []
    estado.ligacoes = {}   # as ligações marcadas no Painel (09/12/2026)
    estado._contagem_fim_de_semana = lambda: {}
    estado._nf_dropbox = type("N", (), {"dados": lambda self: {}})()
    monkeypatch.setattr(app_servidor.datetime, "date", type("D", (datetime.date,), {"today": staticmethod(lambda: datetime.date(2026, 12, 7))}))
    monkeypatch.setattr(app_servidor.notas_dropbox, "resumo", lambda *a: {"disponivel": False})
    monkeypatch.setattr(app_servidor.notas_dropbox, "aplicar", lambda *a: False)
    rs.ler(backend, forcar=True)
    assert "Cristian" in estado.relatorio_semana(1, "dia", "semana")["faltam"]
    abas["Agente_Cristian"].append(linha("Cristian"))                      # o robô do Cristian grava
    lidas = backend.leituras
    assert "Cristian" in estado.relatorio_semana(1, "dia", "semana")["faltam"]   # leitura de agora há pouco: não relê ainda
    assert backend.leituras == lidas
    rs._CACHE["em"] = time.monotonic() - app_servidor.RELER_SE_FALTA_S - 1
    rel = estado.relatorio_semana(1, "dia", "semana")   # o clique responde na hora e relê POR TRÁS (07/12/2026, auditoria)
    assert rel.get("atualizando") is True
    for _ in range(100):                                  # a releitura por trás termina
        if not rs._RELENDO.locked():
            break
        time.sleep(0.02)
    rel = estado.relatorio_semana(1, "dia", "semana")   # a tela pede de novo e o Cristian já está lá
    assert rel["faltam"] == [] and rel["por_agente"]["Cristian"]["recebidos"] == 1 and backend.leituras == lidas + 1


def test_camila_trabalha_no_fim_de_semana_como_joao_e_cristian():
    from painel import contagem_painel
    assert rs.AGENTES_FIM_DE_SEMANA == contagem_painel.AGENTES_FIM_DE_SEMANA == ("João", "Cristian", "Camila")
    rel = {"tipo": "dia", "ini": "2026-12-06", "por_agente": {a: {"dias": int(a == "João")} for a in rs.ABAS},
           "nf_dropbox": {"disponivel": True, "por_agente": {"João": {"total": 51}, "Camila": {"total": 28}}}}
    assert rs.agentes_faltando(rel) == ["Camila"]        # domingo: Camila trabalhou e ainda não gravou
    rel["nf_dropbox"]["disponivel"] = False
    assert rs.agentes_faltando(rel) == ["Cristian", "Camila"]


def test_o_pc_principal_recusa_pedido_sem_a_conferencia():
    from emails import envio_relatorio as er
    assert not er.conferido({}) and not er.conferido({"conferido": {"faltam": ["Clara"], "agentes": ["João"]}})
    assert not er.conferido({"conferido": {"faltam": [], "agentes": []}})
    assert er.conferido({"conferido": {"faltam": [], "agentes": ["João", "Clara"]}})


def _fds_dados():
    def reg(dia, n, nf=1):
        return {"dia": dia, "hotel": "HOTEL A", "recebidos": n, "enviados": n, "ligacoes": 1, "subst_canc": 0, "nfs": nf}
    d = datetime.date
    sex, sab, dom = d(2026, 12, 4), d(2026, 12, 5), d(2026, 12, 6)
    return {"João": [reg(sex, 100), reg(sab, 10), reg(dom, 5)],            # a sexta dele já saiu no relatório de sábado
            "Clara": [reg(sex, 7), reg(sab, 2), reg(dom, 1)],              # Clara: sexta + sábado + domingo
            "Bernardo": [reg(sex, 3)], "Cristian": [reg(sab, 4), reg(dom, 0)], "Camila": [reg(sab, 6), reg(dom, 6)]}


def test_relatorio_de_segunda_soma_o_fim_de_semana():
    seg = datetime.date(2026, 12, 7)
    rel = rs.montar(_fds_dados(), seg, 1, [], "dia", None, "semana")
    assert rel["bloco"] and rel["ini"] == "2026-12-05" and rel["ate"] == "2026-12-06"
    p = rel["por_agente"]
    assert p["João"]["recebidos"] == 15 and p["João"]["ligacoes"] == 2          # sábado + domingo, sem a sexta
    assert p["Cristian"]["recebidos"] == 4 and p["Camila"]["recebidos"] == 12
    assert p["Clara"]["recebidos"] == 10 and p["Clara"]["ligacoes"] == 3       # sexta + sábado + domingo
    assert p["Bernardo"]["recebidos"] == 3 and p["Bernardo"]["dias"] == 1      # só a sexta: não trabalhou no fim de semana
    assert rel["total"]["recebidos"] == 15 + 4 + 12 + 10 + 3
    assert rel["texto"].startswith("Relatório do fim de semana — 05/12 a 06/12")


def test_os_outros_dias_seguem_sem_soma():
    rel = rs.montar(_fds_dados(), datetime.date(2026, 12, 8), 1, [], "dia", None, "semana")   # relatório de terça: segunda
    assert not rel["bloco"] and rel["ini"] == "2026-12-07"
    sab = rs.montar(_fds_dados(), datetime.date(2026, 12, 7), 2, [], "dia", None, "semana")   # sábado sozinho, se pedirem
    assert not sab["bloco"] and sab["por_agente"]["João"]["recebidos"] == 10


def test_nf_do_fim_de_semana_vem_das_pastas_na_faixa_de_cada_um():
    from painel import notas_dropbox as nd
    rel = rs.montar(_fds_dados(), datetime.date(2026, 12, 7), 1, [], "dia", None, "semana")
    pastas = {"João": {"2026-12-04": 40, "2026-12-05": 30, "2026-12-06": 51}, "Clara": {"2026-12-04": 20, "2026-12-05": 0, "2026-12-06": 0},
              "Bernardo": {"2026-12-04": 25}, "Cristian": {"2026-12-05": 43}, "Camila": {"2026-12-06": 28}}
    por = nd.resumo(pastas, rel)["por_agente"]
    assert por["João"]["total"] == 81 and por["Clara"]["total"] == 20 and por["Bernardo"]["total"] == 25    # a sexta só entra para os dois
    assert por["Cristian"]["total"] == 43 and por["Camila"]["total"] == 28


def test_trava_do_fim_de_semana_exige_bernardo_e_clara_pela_sexta():
    rel = rs.montar(_fds_dados(), datetime.date(2026, 12, 7), 1, [], "dia", None, "semana")
    rel["nf_dropbox"] = {"disponivel": True, "por_agente": {a: {"total": 3} for a in ("João", "Cristian", "Camila")}}
    assert rs.agentes_faltando(rel) == []
    dados = _fds_dados()
    dados.pop("Bernardo")
    rel = rs.montar(dados, datetime.date(2026, 12, 7), 1, [], "dia", None, "semana")
    rel["nf_dropbox"] = {"disponivel": True, "por_agente": {"João": {"total": 3}}}
    assert rs.agentes_faltando(rel) == ["Bernardo"]
