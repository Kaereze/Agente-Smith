"""Registro de tudo (07/12/2026): o log de todos os programas deste PC numa lista só, agrupado, para a faxina.
Registros fictícios numa pasta de teste: nada do log real deste PC entra aqui."""
import datetime

import pytest

from painel import registros

AGORA = datetime.datetime(2026, 12, 7, 20, 0, 0)


def _l(min_atras, nivel, mod, msg):
    return (AGORA - datetime.timedelta(minutes=min_atras)).strftime("%d/%m/%Y %H:%M:%S") + f" {nivel} [{mod}] {msg}"


@pytest.fixture
def logs(tmp_path, monkeypatch):
    monkeypatch.setattr(registros, "PASTA_LOGS", tmp_path)
    registros._cache.clear()
    pai = [_l(50, "INFO", "app", "Volta do Painel: 3 abas mudaram, 210 ms"),
           _l(40, "ERROR", "envio_nf", "Envio 1201 falhou: sem resposta em 30 s"),
           "Traceback (most recent call last):", '  File "src/emails/envio_nf.py", line 1113, in enviar', "TimeoutError: sem resposta",
           _l(30, "ERROR", "envio_nf", "Envio 1202 falhou: sem resposta em 30 s"),
           _l(20, "WARNING", "central.sheets", "Cota do Google: espera de 4 s"),
           _l(60 * 30, "ERROR", "envio_nf", "Envio 900 falhou: sem resposta em 30 s")]   # 30 h atrás: fora das 24 h
    (tmp_path / "painel.log").write_text("\n".join(pai) + "\n", encoding="utf-8")
    (tmp_path / "conferente.log.1").write_text(_l(100, "WARNING", "outlook_vivo", "Outlook sem janela há 3 min") + "\n", encoding="utf-8")
    (tmp_path / "conferente.log").write_text(_l(10, "INFO", "conferente", "Volta da conferência: 2 NF") + "\n", encoding="utf-8")
    (tmp_path / "atualizacao.log").write_text(AGORA.strftime("%d/%m/%Y %H:%M:%S") + " reiniciado na versao 3232e63\n", encoding="utf-8")
    return tmp_path


def test_junta_todos_os_programas_do_mais_novo_para_o_mais_antigo(logs):
    r = registros.ler(24, agora=AGORA)
    assert r["totais"] == {"erros": 2, "avisos": 2, "linhas": 7}                       # o .1 entra; o de 30 h atrás, não
    assert [l["quando"] for l in r["linhas"]] == sorted((l["quando"] for l in r["linhas"]), reverse=True)
    assert r["linhas"][0]["arquivo"] == "atualizacao.log" and r["linhas"][0]["modulo"] == "atualizador"
    erro = next(l for l in r["linhas"] if "1201" in l["texto"])
    assert erro["nivel"] == "erro" and erro["detalhe"][-1] == "TimeoutError: sem resposta"   # o traceback vai junto


def test_o_que_se_repete_vira_um_grupo_e_os_erros_vem_primeiro(logs):
    r = registros.ler(24, agora=AGORA)
    g = r["grupos"][0]
    assert g["nivel"] == "erro" and g["modulo"] == "envio_nf" and g["vezes"] == 2              # 1201 e 1202: o mesmo erro
    assert g["primeiro"] < g["ultimo"] and r["por_modulo"]["envio_nf"]["erros"] == 2
    assert registros.ler(168, agora=AGORA)["grupos"][0]["vezes"] == 3                           # 7 dias: pega o de 30 h atrás


def test_filtros_de_nivel_parte_do_codigo_arquivo_e_busca(logs):
    assert {l["nivel"] for l in registros.ler(24, nivel="erro", agora=AGORA)["linhas"]} == {"erro"}
    assert {l["modulo"] for l in registros.ler(24, modulo="central.sheets", agora=AGORA)["linhas"]} == {"central.sheets"}
    assert {l["arquivo"] for l in registros.ler(24, arquivo="conferente.log", agora=AGORA)["linhas"]} == {"conferente.log"}
    assert len(registros.ler(24, busca="timeouterror", agora=AGORA)["linhas"]) == 1          # procura também no detalhe


def test_so_o_administrador_ve_e_nada_e_lido_antes_de_checar():
    from codigo_fonte import fonte_servidor
    from pathlib import Path
    fonte = fonte_servidor(Path(__file__).resolve().parents[1])
    trecho = fonte[fonte.index('if url.path in ("/api/agentes/mapa", "/api/agentes", "/api/desempenho", "/api/agentes/registro")'):]
    trecho = trecho[:trecho.index("estatico = ESTATICOS.get(url.path)")]
    assert trecho.index("e_admin_aqui") < trecho.index("registros.ler")
