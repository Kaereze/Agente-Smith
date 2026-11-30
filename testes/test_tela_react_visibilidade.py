# ruff: noqa: F811  (as peças "navegador/pagina" vêm do teste da caixa: o pytest as usa pelo nome)
"""Visibilidade (30/11/2026, Leis da UX e heurísticas de Nielsen): a Visão geral começa pelo que precisa de atenção e abre a
Caixa de entrada já filtrada; o rodapé diz o que pede atenção e leva até lá; CPF, telefone e CEP não quebram; o Robô não
manda conferir se está ligado quando está ligado. Modo demonstração (dados fictícios), como test_tela_react_correio.py."""
import re

import pytest

pytest.importorskip("playwright.sync_api", reason="pip install -r requirements-dev.txt")

from test_tela_react_correio import navegador, pagina, painel_demo, pytestmark  # noqa: E402,F401


def _visao(pg):
    pg.goto(pg.url.split("#")[0] + "#visao")
    pg.wait_for_selector(".lista-atencao")


def _numero(texto):
    return int(re.search(r"\d+", texto).group())


def test_visao_geral_comeca_pelo_que_precisa_de_atencao(pagina):
    _visao(pagina)
    assert "precisa de atenção" in pagina.locator(".painel-grade > section").first.inner_text()


def test_ver_os_sem_resposta_abre_a_caixa_ja_filtrada(pagina):
    _visao(pagina)
    botao = pagina.locator(".atencao-item button").first
    n = _numero(botao.inner_text())
    botao.click()
    pagina.wait_for_selector(".cl-visao")
    assert pagina.url.endswith("#semresposta")
    assert _numero(pagina.locator(".cl-visao").inner_text().split("dias")[1]) == n
    assert pagina.locator(".em").count() == n
    pagina.locator(".cl-visao").click()                       # tirar o filtro volta para Todas
    assert pagina.locator(".cl-visao").count() == 0 and pagina.locator(".em").count() > n


def test_ver_as_prontas_mostra_o_mesmo_numero_do_botao(pagina):
    _visao(pagina)
    botao = pagina.locator(".atencao-item button").nth(1)
    n = _numero(botao.inner_text())
    botao.click()
    pagina.wait_for_selector(".cl-visao")
    assert pagina.url.endswith("#prontas")
    assert _numero(pagina.locator(".cl-visao .cl-n").inner_text()) == n
    assert f"{n} pedidos" in pagina.locator(".cab-lista .info").inner_text()
    sem = pagina.locator(".grp:has-text('Sem e-mail nesta lista')")
    if sem.count():                                           # o pedido sem e-mail abre a ficha dele
        pagina.locator(".linhas > div").last.locator(".em").first.click()
        pagina.wait_for_selector(".hp-cab h2")


def test_rodape_diz_o_que_pede_atencao_e_leva_ate_la(pagina):
    _visao(pagina)
    botao = pagina.locator("button.rodape-estado")            # a demonstração tem um PC desligado
    n = _numero(botao.inner_text())
    botao.click()
    itens = pagina.locator(".rodape-motivos li")
    assert itens.count() == n and "desligado" in pagina.locator(".rodape-motivos").inner_text()
    pagina.keyboard.press("Escape")
    assert pagina.locator(".rodape-motivos").count() == 0
    botao.click()
    abrir = pagina.locator(".rodape-motivos li button")
    if abrir.count():
        antes = pagina.url
        abrir.first.click()
        assert pagina.url != antes and pagina.locator(".rodape-motivos").count() == 0


def test_numeros_da_ficha_nao_quebram(pagina):
    pagina.set_viewport_size({"width": 1100, "height": 800})
    pagina.locator(".em:has-text('Formulário')").first.click()
    pagina.wait_for_selector(".hp-v.junto")
    alturas = pagina.eval_on_selector_all(".hp-v.junto", "l => l.map(e => e.getBoundingClientRect().height)")
    assert len(alturas) >= 3 and max(alturas) < 28            # uma linha só
    assert pagina.eval_on_selector_all(".hp-campo", "l => l.every(e => e.scrollWidth <= e.clientWidth + 1)")


def test_robo_ligado_nao_manda_conferir_se_esta_ligado(pagina):
    pagina.goto(pagina.url.split("#")[0] + "#robo")
    pagina.wait_for_selector(".robo-grade")
    assert "Confira se o robô está ligado" not in pagina.locator("main").inner_text()
