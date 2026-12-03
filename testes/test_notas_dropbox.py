"""Notas por agente contadas nas pastas do Dropbox (Gerência > Mail Analytics): só nome e data do arquivo, nada é aberto."""
import datetime
import time

from painel import notas_dropbox as nd

D = datetime.date
PASTAS = [r"C:\x\PC 1 - JOÃO\2026 - JOÃO", r"C:\x\PC 2 - CLARA\Notas Fiscais Hóspedes\2026 - CLARA", r"C:\x\PC 4 - BERNARDO\2026", r"C:\x\Outra pasta"]


def ts(dia):
    return time.mktime(datetime.datetime(dia.year, dia.month, dia.day, 14, 0).timetuple())


def listagem(dados):
    return lambda pasta: dados.get(pasta)


def test_o_agente_vem_do_nome_da_pasta():
    assert [nd.agente_da_pasta(p) for p in PASTAS] == ["João", "Clara", "Bernardo", None]


def test_conta_so_pdf_de_nf_pelo_dia_do_arquivo_e_ignora_pasta_que_nao_existe():
    d1, d2 = D(2026, 12, 1), D(2026, 11, 30)
    dados = {PASTAS[0]: [("NF 1 - ANA - 10.pdf", ts(d1)), ("NF 2 - BIA - 11.pdf", ts(d1)), ("nf 3 - CAIO.PDF", ts(d2)), ("foto.png", ts(d1)),
                         ("Recibo 9.pdf", ts(d1)), ("NF 0 - VELHA.pdf", ts(D(2026, 1, 5)))],
             PASTAS[1]: [("NF 7 - DUDA.pdf", ts(d1))]}   # a pasta do Bernardo não existe neste PC (None)
    r = nd.contar(PASTAS, D(2026, 11, 1), listagem(dados))
    assert r == {"João": {"2026-12-01": 2, "2026-11-30": 1}, "Clara": {"2026-12-01": 1}}
    assert nd.contar(PASTAS, D(2026, 11, 1), listagem({})) is None                 # nenhuma pasta abriu: sem leitura, não "zero"


def test_a_pasta_da_camila_conta_como_agente():
    assert nd.agente_da_pasta(r"C:\x\PC 5 - CAMILA\2026") == "Camila"


def test_resumo_soma_o_periodo_e_o_anterior():
    dados = {"João": {"2026-12-01": 5, "2026-11-24": 3, "2026-11-30": 9}, "Clara": {"2026-12-01": 2}}
    rel = {"ini": "2026-12-01", "ate": "2026-12-01", "ini_anterior": "2026-11-24", "fim_anterior": "2026-11-24"}
    r = nd.resumo(dados, rel)
    assert r["por_agente"] == {"João": {"total": 5, "anterior": 3}, "Clara": {"total": 2, "anterior": 0}}
    assert r["total"] == 7 and r["total_anterior"] == 3 and r["disponivel"]
    assert nd.resumo(None, rel) == {"disponivel": False}


def test_a_contagem_fica_guardada_e_o_dado_fixo_da_demonstracao_vale():
    chamadas = []

    def listar(pasta):
        chamadas.append(pasta)
        return [("NF 1 - A.pdf", ts(datetime.date.today()))] if "JOÃO" in pasta else None
    c = nd.Contagem(PASTAS, listar)
    primeiro = c.dados()
    assert primeiro["João"][datetime.date.today().isoformat()] == 1
    n = len(chamadas)
    assert c.dados() == primeiro and len(chamadas) == n                          # dentro dos 10 minutos não lê a pasta de novo
    assert nd.Contagem([]).dados() is None                                       # sem pastas no config (ou Dropbox fora): sem leitura
    fixo = nd.Contagem([])
    fixo.fixo = {"Clara": {"2026-12-01": 4}}
    assert fixo.dados() == {"Clara": {"2026-12-01": 4}}


def test_a_nf_do_relatorio_passa_a_ser_so_a_das_pastas():
    dados = {"João": {"2026-12-01": 5, "2026-11-24": 3}, "Clara": {"2026-12-01": 2}}
    rel = {"ini": "2026-12-01", "ate": "2026-12-01", "ini_anterior": "2026-11-24", "fim_anterior": "2026-11-24",
           "por_agente": {"João": {"nfs": 99}, "Clara": {"nfs": 0}, "Camila": {"nfs": 7}}, "anterior": {"João": {"nfs": 1}},
           "total": {"nfs": 106}, "total_anterior": {"nfs": 1}, "serie": [{"dia": "2026-12-01", "nfs": 99}], "por_dia": [],
           "hoteis": [{"hotel": "X", "nfs": 4, "nfs_ant": 1}], "hoteis_todos": []}
    rel["nf_dropbox"] = nd.resumo(dados, rel)
    assert nd.aplicar(rel, dados)
    assert [rel["por_agente"][a]["nfs"] for a in ("João", "Clara", "Camila")] == [5, 2, 0]
    assert rel["total"]["nfs"] == 7 and rel["total_anterior"]["nfs"] == 3 and rel["anterior"]["João"]["nfs"] == 3
    assert rel["serie"][0]["nfs"] == 7 and rel["hoteis"] == [{"hotel": "X"}] and rel["nf_origem"] == "pastas"
    sem = {"nf_dropbox": {"disponivel": False}, "total": {"nfs": 106}}
    assert not nd.aplicar(sem, None) and sem["total"]["nfs"] == 106             # sem as pastas neste PC: fica a do Mail Analytics
