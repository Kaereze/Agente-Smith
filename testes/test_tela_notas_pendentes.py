"""Aba Notas fiscais (21/12/2026): só pedidos do formulário, aviso quando o Painel não responde e painel da nota que não escapa.

Abre o Painel de demonstração num navegador e SIMULA a tela de emissão (rotas /nfse e /api/nfse/* respondidas pelo teste),
com hóspedes inventados. Pulado sem Playwright, sem Edge ou sem a tela montada, como os outros testes de tela.
"""
import datetime

import pytest

pytest.importorskip("playwright.sync_api", reason="pip install -r requirements-dev.txt")
from test_tela_react_correio import navegador, painel_demo  # noqa: E402,F401  (as mesmas peças dos outros testes de tela)

HOJE = datetime.date.today().isoformat()
HOTEIS = [{"id": "cecomtur" if i == 0 else f"h{i}", "nome": f"Hotel {i}", "email": f"c{i}@exemplo.test", "municipio": "Cidade", "prestador_cnpj": f"1111111100{i:04d}",
           "perfil": "producao", "serie": "1", "p_tot_trib_sn": 4.5, "certificado_dias": 200} for i in range(3)]
BASE = {"nome": "Hotel 0", "perfil": "producao", "serie": "1", "municipio": "Cidade", "prestador_cnpj": "11111111000100", "p_tot_trib_sn": 4.5,
        "emissao": True, "token": "tok", "hoteis": HOTEIS}


def _pedido(i):
    h = HOTEIS[i % 3]
    return {"chave": f"f{i}", "nome": f"HOSPEDE FICTICIO {i}", "doc": "11144477735", "hotel": h["nome"], "aba": h["nome"], "hotel_id": h["id"], "hotel_nome": h["nome"],
            "data": HOJE, "carimbo": f"{HOJE} 08:{i:02d}:00", "checkin": "10/12/2026", "checkout": "12/12/2026", "partes": 1, "origem": "formulario",
            "na_caixa": {"emails": [], "lido": True}}


@pytest.fixture
def notas(navegador, painel_demo):  # noqa: F811  (as peças importadas acima)
    rede = {"cai": False}
    ctx = navegador.new_context(viewport={"width": 1440, "height": 900}, reduced_motion="reduce")
    pg = ctx.new_page()
    pg.erros, pg.rede, pg.chamadas = [], rede, []
    pg.on("pageerror", lambda e: pg.erros.append(f"JS: {e}"))
    def sem_demo(r):   # este grupo simula a tela de emissão de verdade: o Painel de teste não pode se declarar "demonstração"
        resposta = r.fetch()
        corpo = resposta.json()
        if "demo" in corpo:
            corpo["demo"] = False
        r.fulfill(response=resposta, json=corpo)
    pg.route("**/api/estado*", sem_demo)
    pg.route("**/api/nfse/sessao", lambda r: r.fulfill(json={"ok": True, "entrar": False}))
    pg.route("**/nfse/api/base", lambda r: r.fulfill(json=BASE))
    pg.route("**/nfse/api/**", lambda r: r.fulfill(json={"notas": []} if "historico" in r.request.url else {}))

    def solicitacoes(r):
        pg.chamadas.append("solicitacoes")
        r.fulfill(json={"ok": True, "solicitacoes": [], "falhas": 0, "candidatos": 0})
    pg.route("**/api/nfse/solicitacoes", solicitacoes)

    def pendentes(r):
        if rede["cai"]:
            r.abort()
        else:
            r.fulfill(json={"ok": True, "pendentes": [_pedido(i) for i in range(6)], "sem_pedido": 0, "emails": 6, "por_hotel": None})
    pg.route("**/api/nfse/pendentes", pendentes)
    pg.goto(f"{painel_demo}/v2/#fila")
    pg.wait_for_selector(".nf-pend", timeout=15000)
    yield pg
    assert not pg.erros, pg.erros
    pg.unroute_all(behavior="ignoreErrors")   # uma resposta simulada no meio do caminho estourava no teste seguinte
    ctx.close()


def test_a_lista_mostra_so_formularios_e_nao_le_e_mails_soltos(notas):
    assert notas.locator(".nf-pend").count() == 6
    assert notas.get_by_text("Solicitações por e-mail").count() == 0
    assert notas.chamadas == []   # nem pergunta pelos e-mails soltos


def test_sem_resposta_do_painel_a_lista_fica_e_aparece_o_aviso(notas):
    notas.rede["cai"] = True
    notas.click("button[title='Atualizar a lista']")
    notas.wait_for_selector(".nf-offline", timeout=8000)
    assert notas.locator(".nf-pend").count() == 6   # nada some da tela
    assert "tenta de novo sozinho" in notas.locator(".nf-offline").inner_text()
    notas.rede["cai"] = False
    notas.click(".nf-offline button")
    notas.wait_for_selector(".nf-offline", state="detached", timeout=8000)


def test_a_nota_da_direita_nao_sai_da_tela_e_rola_dentro_de_si(notas):
    notas.click(".nf-pend-acoes .botao")
    notas.wait_for_selector(".nf-nota", timeout=8000)
    notas.evaluate("(()=>{const d=document.createElement('div'); d.style.height='1600px'; document.querySelector('.nf-nota').appendChild(d)})()")
    notas.evaluate("document.querySelector('.principal').scrollTop = 800")
    notas.wait_for_timeout(300)
    r = notas.evaluate("(()=>{const n=document.querySelector('.nf-nota'); const b=n.getBoundingClientRect(); return {top:b.top, bottom:b.bottom, rola:n.scrollHeight>n.clientHeight, janela:innerHeight}})()")
    assert r["rola"]                       # a nota alta rola dentro do painel
    assert 0 <= r["top"] and r["bottom"] <= r["janela"] - 64   # e o painel fica inteiro à vista, acima da barra de baixo


def test_demonstracao_mostra_a_aba_com_hospedes_inventados_e_nao_emite(navegador, painel_demo):  # noqa: F811
    """No modo demonstração (PAINEL_DEMO_EM_CASA.bat) a aba Notas funciona sem a tela de emissão: lista, hotéis e conferência."""
    ctx = navegador.new_context(viewport={"width": 1440, "height": 900}, reduced_motion="reduce")
    pg = ctx.new_page()
    erros = []
    pg.on("pageerror", lambda e: erros.append(f"JS: {e}"))
    chamadas = []
    pg.on("request", lambda r: chamadas.append(r.url) if "/nfse/" in r.url else None)   # nada fala com a tela de emissão
    pg.goto(f"{painel_demo}/v2/#fila")
    pg.wait_for_selector(".nf-pend", timeout=15000)
    assert pg.locator(".nf-pend").count() >= 10
    pg.click(".nf-pend-acoes .botao")
    pg.wait_for_selector(".nf-nota", timeout=8000)
    assert pg.locator("button:has-text('Emitir')").first.is_disabled()   # emissão desligada na demonstração
    assert chamadas == [], chamadas
    assert not erros, erros
    ctx.close()


def test_passar_o_mouse_no_hotel_nao_cria_rolagem_lateral_e_o_fixar_e_um_alfinete(navegador, painel_demo):  # noqa: F811
    """22/12/2026: o item do hotel andava 3 px ao passar o mouse, a lista ganhava rolagem horizontal e a tela piscava."""
    ctx = navegador.new_context(viewport={"width": 1440, "height": 900})
    pg = ctx.new_page()
    erros = []
    pg.on("pageerror", lambda e: erros.append(f"JS: {e}"))
    pg.goto(f"{painel_demo}/v2/#fila")
    pg.wait_for_selector(".nf-lat-lista .nf-lat-item", timeout=15000)
    pg.wait_for_timeout(800)
    pg.locator(".nf-lat-lista .nf-lat-item").nth(2).hover()
    pg.wait_for_timeout(500)
    largura = pg.evaluate("(()=>{const l=document.querySelector('.nf-lat-lista'); return [l.scrollWidth, l.clientWidth]})()")
    assert largura[0] <= largura[1], largura
    assert pg.locator(".nf-lat-estrela").count() > 0                       # o botão de fixar existe...
    assert pg.locator(".nf-lat-estrela path[d^='M12 4l2.5']").count() == 0  # ...e não desenha mais a estrela
    assert not erros, erros
    ctx.close()
