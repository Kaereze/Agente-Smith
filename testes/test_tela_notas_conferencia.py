"""Conferência com menos espaço e "Emitir conferidas" em toda a aba (24/12/2026): o desenho que o João aprovou.

Mesmas peças do test_tela_notas_por_hotel.py: Painel de demonstração num navegador, tela de emissão SIMULADA e hóspedes inventados.
Um teste clica em "Emitir" na revisão: a resposta é inventada por ele mesmo e nada sai do navegador de teste.
Os outros só abrem e fecham a revisão, e a peça confere que nada foi pedido à emissão.
"""
import json
import re

import pytest

pytest.importorskip("playwright.sync_api", reason="pip install -r requirements-dev.txt")
from test_tela_notas_por_hotel import HOJE, _conferir, _escolher, _pedido, abrir, navegador, painel_demo  # noqa: E402,F401

SO_DIARIAS = {"diarias": True, "consumo": False, "estacionamento": False}
CURTA = {"checkin": "10/12/2026", "checkout": "11/12/2026", "itens": SO_DIARIAS}   # uma noite e só diárias: o valor dele já completa a nota
POUCO = _pedido("p1", "cecomtur", "HOSPEDE POUCO", HOJE, "9:00:00", valor_num=250, valor_informado="250", **CURTA)
BREVE = _pedido("p3", "serra", "HOSPEDE BREVE", HOJE, "11:00:00", doc="98765432100", doc_titular="98765432100", valor_num=180, valor_informado="180", **CURTA)
MUITO = _pedido("p2", "vale", "HOSPEDE MUITO", HOJE, "10:00:00", doc="52998224725", doc_titular="52998224725", cep="88000000", telefone="48999990000",
                email="hospede.de.exemplo.com.nome.comprido@exemplo.test", acompanhantes="ANA EXEMPLO E BRUNO EXEMPLO", checkin="10/12/2026", checkout="13/12/2026",
                itens={"diarias": True, "consumo": True, "estacionamento": True}, separar_estacionamento=True, valor_num=750, valor_informado="750",
                descricao="Colocar o nome da empresa na descrição")
EMPRESA = _pedido("p4", "serra", "EXEMPLO VIAGENS LTDA", HOJE, "7:40:00", doc="12345678000195", titular="PAULO TESTE", doc_titular="52998224725")

# o branco entre a última coisa escrita na faixa do hóspede e o fim dela
SOBRA = """(caixa) => { const fundo = Math.max(...[...caixa.querySelectorAll('dt, dd, p, button, h4')].map((e) => e.getBoundingClientRect().bottom));
  return Math.round(caixa.getBoundingClientRect().bottom - fundo); }"""
# cortado de verdade: campo ou botão que não mostra o texto inteiro, ou algo que passa da borda da faixa do hóspede
CORTADOS = """() => { const faixa = document.querySelector('.nf-hosp').getBoundingClientRect();
  return [...[...document.querySelectorAll('.nf-form input, .nf-acao button')].filter((e) => e.offsetParent && e.scrollWidth > e.clientWidth + 1),
    ...[...document.querySelectorAll('.nf-hosp dt, .nf-hosp dd *, .nf-hosp p, .nf-hosp button')].filter((e) => e.offsetParent && e.getBoundingClientRect().right > faixa.right + 0.5)]
    .map((e) => e.id || e.textContent.slice(0, 40)); }"""


@pytest.fixture
def tela(abrir):  # noqa: F811  (a peça importada acima)
    """A mesma tela, falhando em segundos (e não em meio minuto) quando uma peça não está nela."""
    def _tela(**resto):
        pg = abrir(**resto)
        pg.set_default_timeout(8000)
        return pg
    return _tela


def _com_conferir(pg):
    """O "conferir" de mentira: o XML passou no teste, no hotel pedido (nada é gravado nem enviado)."""
    def ok(r):
        corpo = json.loads(r.request.post_data or "{}")
        r.fulfill(json={"ok": True, "hotel": corpo.get("hotel", "cecomtur")})
    pg.route("**/nfse/api/conferir*", ok)


def _botao_da_barra(pg, nome):
    return pg.locator(".nf-acao").get_by_role("button", name=nome, exact=isinstance(nome, str))


def _marcar(pg, nome):
    """Abre o pedido e toca em Conferir."""
    _conferir(pg, nome)
    _botao_da_barra(pg, "Conferir").click()
    _botao_da_barra(pg, "Conferido").wait_for(timeout=8000)


def _voltar(pg):
    pg.click(".nf-cab-pedido button:has-text('Pendentes')")
    pg.wait_for_selector(".nf-pend", timeout=8000)


def _aba(pg, nome):
    pg.locator(".nf-baixo").get_by_text(nome, exact=True).click()


def test_a_faixa_do_que_o_hospede_pediu_tem_a_altura_do_que_ele_informou(tela):
    pg = tela(pedidos=[POUCO, MUITO])
    alturas = {}
    for nome in ("HOSPEDE POUCO", "HOSPEDE MUITO"):
        _conferir(pg, nome)
        faixa = pg.locator(".nf-hosp")
        alturas[nome] = faixa.bounding_box()["height"]
        assert faixa.evaluate(SOBRA) <= 20, nome
        _voltar(pg)
    assert alturas["HOSPEDE MUITO"] > alturas["HOSPEDE POUCO"] + 60, alturas   # informou mais, a faixa cresce
    _conferir(pg, "HOSPEDE POUCO")
    assert pg.locator(".nf-hosp").bounding_box()["height"] < pg.locator(".nf-form").bounding_box()["height"] - 40   # e não estica até o fim da nota


def test_hospede_da_reserva_so_aparece_quando_a_nota_vai_para_outra_pessoa(tela):
    pg = tela(pedidos=[POUCO, EMPRESA])
    _conferir(pg, "HOSPEDE POUCO")
    assert pg.locator(".nf-hosp").count() == 1
    assert pg.locator(".nf-titular").count() == 0   # o nome já está em cima
    _voltar(pg)
    _conferir(pg, "EXEMPLO VIAGENS")
    assert "PAULO TESTE" in pg.locator(".nf-hosp .nf-titular").inner_text()


def test_check_in_e_check_out_numa_linha_so(tela):
    pg = tela(pedidos=[POUCO])
    _conferir(pg, "HOSPEDE POUCO")
    assert pg.locator(".nf-hosp dt", has_text="Check-in e check-out").count() == 1
    assert "10/12 a 11/12 · 1 noite" in pg.locator(".nf-hosp").inner_text()


def test_a_descricao_fica_embaixo_na_largura_toda_e_diz_o_que_ele_pediu(tela):
    pg = tela(pedidos=[POUCO, MUITO])
    _conferir(pg, "HOSPEDE POUCO")
    desc = pg.locator("section[aria-label='Descrição']")
    assert desc.locator("h4", has_text="Descrição que vai na nota").count() == 1
    assert "não pediu nada" in desc.inner_text()
    lados, caixa = pg.locator(".nf-lados").bounding_box(), desc.bounding_box()
    assert abs(caixa["width"] - lados["width"]) <= 2 and caixa["y"] >= lados["y"] + lados["height"] - 2
    _voltar(pg)
    _conferir(pg, "HOSPEDE MUITO")
    assert "Colocar o nome da empresa" in desc.inner_text()


@pytest.mark.parametrize("largura", [1100, 1440])
def test_nada_cortado_na_conferencia(tela, largura):
    pg = tela(pedidos=[MUITO])
    pg.set_viewport_size({"width": largura, "height": 800})
    _conferir(pg, "HOSPEDE MUITO")
    pg.wait_for_timeout(300)
    assert pg.locator(".nf-hosp").count() == 1
    assert pg.evaluate(CORTADOS) == []


def test_emitir_conferidas_leva_todos_os_hoteis_e_esta_em_toda_a_aba(tela):
    pg = tela(pedidos=[POUCO, BREVE])   # hotéis e agentes diferentes
    _com_conferir(pg)
    botao = pg.locator(".nf-conferidas button")
    assert "Emitir conferidas (0)" in botao.inner_text() and botao.is_disabled()
    for nome in ("HOSPEDE POUCO", "HOSPEDE BREVE"):
        _marcar(pg, nome)
        assert botao.count() == 1 and "Emitir conferidas" in botao.inner_text()   # na própria conferência
        _voltar(pg)
    _escolher(pg, "Filtrar por agente", "Zeca")   # o filtro esconde o outro hotel, a conta não muda
    assert "Emitir conferidas (2)" in botao.inner_text() and botao.is_enabled()
    for aba in ("Histórico", "Enviar"):
        _aba(pg, aba)
        assert "Emitir conferidas (2)" in botao.inner_text() and botao.is_enabled(), aba
    botao.click()   # só a revisão: quem emite é o botão de dentro, que o teste não toca
    janela = pg.locator(".janela")
    janela.locator(".nf-lote-hotel").first.wait_for()   # primeiro cada nota é testada no esquema
    assert [t.splitlines()[0] for t in janela.locator(".nf-lote-hotel").all_inner_texts()] == ["Cecomtur Modelo", "Serra Modelo"]
    janela.get_by_role("button", name="Cancelar").click()
    janela.wait_for(state="detached")


def test_depois_de_conferir_vem_a_proxima_e_no_fim_a_volta_para_os_pendentes(tela):
    pg = tela(pedidos=[POUCO, BREVE])
    _com_conferir(pg)
    _marcar(pg, "HOSPEDE POUCO")
    _botao_da_barra(pg, re.compile(r"Próxima a conferir \(1\)")).click()
    pg.wait_for_function("() => document.querySelector('.nf-cab-quem h2')?.textContent === 'HOSPEDE BREVE'", timeout=8000)
    _botao_da_barra(pg, "Conferir").click()
    _botao_da_barra(pg, "Voltar aos pendentes").click()
    pg.wait_for_selector(".nf-pend", timeout=8000)


def test_o_caminho_da_nota_no_alto_da_lista(tela):
    pg = tela(pedidos=[POUCO, BREVE])
    passos = [re.sub(r"\s+", " ", t).strip() for t in pg.locator(".nf-passos li").all_inner_texts()]
    assert len(passos) == 3 and "Conferir" in passos[0] and "2" in passos[0] and "Emitir conferidas (0)" in passos[1] and "Enviar" in passos[2], passos


@pytest.mark.parametrize("resposta, aviso", [
    ({"emitida": True, "chave": "0" * 50, "n_dps": 1, "valor": 250}, "Nota emitida."),
    ({"emitida": False, "erro": "O governo não respondeu. NÃO sei se a nota saiu."}, "Consulte antes de emitir de novo."),
], ids=["saiu", "em-duvida"])
def test_a_nota_aberta_que_foi_no_emitir_conferidas_nao_pode_ser_emitida_de_novo(tela, resposta, aviso):
    pg = tela(pedidos=[POUCO])
    _com_conferir(pg)
    pedidas = []

    def de_mentira(r):   # fica aqui no teste: nada chega à tela de emissão nem ao governo
        pedidas.append(r.request.post_data)
        r.fulfill(json=resposta)
    pg.route("**/nfse/api/emitir*", de_mentira)
    _marcar(pg, "HOSPEDE POUCO")
    pg.locator(".nf-conferidas button").click()
    janela = pg.locator(".janela")
    janela.get_by_role("button", name=re.compile(r"^Emitir 1 nota")).click()
    janela.get_by_role("button", name="Fechar").last.click()
    janela.wait_for(state="detached")
    assert len(pedidas) == 1
    assert aviso in pg.locator(".nf-acao").inner_text()
    assert pg.locator(".nf-acao").get_by_role("button", name=re.compile("^(Emitir|Conferi)")).count() == 0
    pg.keyboard.press("Control+Enter")   # o atalho de emitir também tem de estar travado
    pg.wait_for_timeout(500)
    assert pg.locator(".janela").count() == 0
