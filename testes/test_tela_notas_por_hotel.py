"""Aba Notas fiscais por hotel (22/12/2026): um quadro por hotel, filtros de agente e região e a conferência, com pedidos como os da planilha.

Abre o Painel de demonstração num navegador e SIMULA a tela de emissão (rotas /nfse e /api/nfse/* respondidas pelo teste), com hóspedes
inventados. Nenhum teste toca em "Emitir". Pulado sem Playwright, sem Edge ou sem a tela montada, como os outros testes de tela.
"""
import datetime
import json

import pytest

pytest.importorskip("playwright.sync_api", reason="pip install -r requirements-dev.txt")
from test_tela_react_correio import navegador, painel_demo  # noqa: E402,F401  (as mesmas peças dos outros testes de tela)

GUARDADO = "painel.notas.trabalho.v1"   # onde a tela guarda o trabalho dele (persistencia.js)
HOJE = datetime.date.today()
ONTEM = HOJE - datetime.timedelta(days=1)


def _hotel(i, id_, nome, agente, municipio, dias=200):
    return {"id": id_, "nome": nome, "agente": agente, "municipio": municipio, "email": f"c{i}@exemplo.test", "prestador_cnpj": f"1111111100{i:04d}",
            "perfil": "producao", "serie": "1", "p_tot_trib_sn": 4.5, "certificado_dias": dias, "emissao": True}


HOTEIS = [_hotel(0, "cecomtur", "Cecomtur Modelo", "Zeca", "Florianópolis / SC", 5), _hotel(1, "vale", "Vale Modelo", "Zeca", "Recife / PE"),
          _hotel(2, "serra", "Serra Modelo", "Yara", "Curitiba / PR")]


def _pedido(chave, hotel, nome, dia, hora, **resto):
    """Como o servidor manda: o carimbo é o texto da planilha (mês/dia/ano, hora sem zero à esquerda) e só "data" é AAAA-MM-DD."""
    h = next(x for x in HOTEIS if x["id"] == hotel)
    return {"chave": chave, "nome": nome, "doc": "11144477735", "titular": nome, "doc_titular": "11144477735", "hotel": h["nome"], "aba": h["nome"], "hotel_id": hotel,
            "hotel_nome": h["nome"], "data": dia.isoformat(), "carimbo": f"{dia.month}/{dia.day}/{dia.year} {hora}", "checkin": "10/12/2026", "checkout": "12/12/2026",
            "partes": 1, "origem": "formulario", "na_caixa": {"emails": [], "lido": True}, **resto}


PEDIDOS = [
    _pedido("c2", "cecomtur", "HOSPEDE FICTICIO DOIS", HOJE, "10:30:00"), _pedido("v1", "vale", "HOSPEDE FICTICIO QUATRO", HOJE, "8:15:00"),
    _pedido("c1", "cecomtur", "HOSPEDE FICTICIO UM", HOJE, "9:05:00"), _pedido("c3", "cecomtur", "HOSPEDE FICTICIO TRES", ONTEM, "22:18:00"),
    # não informou o documento da empresa: o servidor repete o do hóspede da reserva
    _pedido("s1", "serra", "EXEMPLO VIAGENS LTDA", HOJE, "7:40:00", doc="52998224725", titular="PAULO TESTE", doc_titular="52998224725"),
]


@pytest.fixture
def abrir(navegador, painel_demo):  # noqa: F811  (as peças importadas acima)
    abertas = []

    def _abrir(hoteis=HOTEIS, pedidos=PEDIDOS):
        ctx = navegador.new_context(viewport={"width": 1440, "height": 900}, reduced_motion="reduce")
        pg = ctx.new_page()
        pg.erros, pg.conferidas, pg.emitidas = [], [], []
        pg.on("pageerror", lambda e: pg.erros.append(f"JS: {e}"))
        base = {"nome": "Cecomtur Modelo", "perfil": "producao", "serie": "1", "municipio": "Florianópolis / SC", "prestador_cnpj": "11222333000181",
                "p_tot_trib_sn": 4.5, "emissao": True, "token": "tok", "hoteis": hoteis}   # como o servidor: a raiz não traz o prazo do certificado

        def sem_demo(r):   # simula a tela de emissão de verdade: o Painel de teste não pode se declarar "demonstração"
            resposta = r.fetch()
            corpo = resposta.json()
            if "demo" in corpo:
                corpo["demo"] = False
            r.fulfill(response=resposta, json=corpo)

        def emissao(r):
            rota = r.request.url.split("/nfse/")[-1]
            if "conferir" in rota:
                pg.conferidas.append(r.request.post_data)
            if "emitir" in rota:
                pg.emitidas.append(rota)
            r.fulfill(json=base if rota == "api/base" else {"notas": []} if "historico" in rota else {})
        pg.route("**/nfse/api/**", emissao)
        pg.route("**/api/estado*", sem_demo)
        pg.route("**/api/nfse/**", lambda r: r.fulfill(json={"ok": True}))
        pg.route("**/api/nfse/sessao", lambda r: r.fulfill(json={"ok": True, "entrar": False}))
        pg.route("**/api/nfse/pendentes", lambda r: r.fulfill(json={"ok": True, "pendentes": pedidos, "sem_pedido": 0, "emails": len(pedidos), "por_hotel": None}))
        pg.goto(f"{painel_demo}/v2/#fila")
        pg.wait_for_selector(".nf-pend" if pedidos else ".nf-grupos .nf-vazio", timeout=15000)
        abertas.append((ctx, pg))
        return pg
    yield _abrir
    for ctx, pg in abertas:
        assert not pg.erros, pg.erros
        assert pg.emitidas == []
        pg.unroute_all(behavior="ignoreErrors")   # uma resposta simulada no meio do caminho estourava no teste seguinte
        ctx.close()


def _linha(pg, nome):
    return pg.locator(".nf-pend", has=pg.locator(".nf-pend-nome", has_text=nome))


def _conferir(pg, nome):
    _linha(pg, nome).locator(".nf-pend-acoes .botao").last.click()
    pg.wait_for_selector("#nf-nome", timeout=8000)


def _escolher(pg, filtro, opcao):
    pg.locator(f".nf-lado button[aria-label='{filtro}']").click()
    pg.locator(".escolha-menu [role=option]", has_text=opcao).click()


def _opcoes(pg, filtro):
    pg.locator(f".nf-lado button[aria-label='{filtro}']").click()
    textos = pg.locator(".escolha-menu [role=option]").all_inner_texts()
    pg.keyboard.press("Escape")
    return textos


def _quadros(pg):
    return pg.locator(".nf-hotel").evaluate_all("(q) => q.map((s) => [s.getAttribute('aria-label'), [...s.querySelectorAll('.nf-pend-nome')].map((n) => n.textContent)])")


def test_um_quadro_por_hotel_com_agente_municipio_e_os_pedidos_dele(abrir):
    pg = abrir()
    assert _quadros(pg) == [   # os agentes de A a Z, como na Caixa de entrada; dentro do hotel, do mais antigo para o mais novo
        ["Serra Modelo", ["EXEMPLO VIAGENS LTDA"]],
        ["Cecomtur Modelo", ["HOSPEDE FICTICIO TRES", "HOSPEDE FICTICIO UM", "HOSPEDE FICTICIO DOIS"]],
        ["Vale Modelo", ["HOSPEDE FICTICIO QUATRO"]]]
    alto = pg.locator(".nf-hotel[aria-label='Cecomtur Modelo'] .nf-hotel-cab").inner_text()
    for texto in ("3 pedidos", "Florianópolis / SC", "Zeca", "Sul", "Certificado vence em 5 dias"):
        assert texto in alto, (texto, alto)
    assert "5 pedidos do formulário em 3 hotéis" in pg.locator(".nf-andamento").inner_text()


def test_filtros_de_agente_e_regiao_so_oferecem_o_que_existe(abrir):
    pg = abrir()
    _escolher(pg, "Filtrar por agente", "Zeca")
    assert [q[0] for q in _quadros(pg)] == ["Cecomtur Modelo", "Vale Modelo"]
    assert _opcoes(pg, "Filtrar por região") == ["Todas as regiões", "Nordeste (1)", "Sul (3)"]
    _escolher(pg, "Filtrar por região", "Nordeste")
    assert [q[0] for q in _quadros(pg)] == ["Vale Modelo"]
    assert _opcoes(pg, "Filtrar por agente") == ["Todos os agentes", "Zeca (1)"]   # nunca uma escolha que deixaria a lista vazia
    pg.click("text=Tirar os filtros e ver tudo")
    assert len(_quadros(pg)) == 3


def test_quando_pediu_sai_do_dia_certo_e_nao_do_texto_da_planilha(abrir):
    pg = abrir()
    horas = {n: _linha(pg, n).locator("time").inner_text() for n in ("FICTICIO UM", "FICTICIO DOIS", "FICTICIO TRES")}
    assert horas == {"FICTICIO UM": "Hoje, 09:05", "FICTICIO DOIS": "Hoje, 10:30", "FICTICIO TRES": "Ontem, 22:18"}
    _conferir(pg, "FICTICIO UM")
    assert "Hoje, 09:05" in pg.locator(".nf-cab-linha").inner_text()


def test_o_hospede_da_reserva_aparece_quando_a_nota_vai_para_outro_nome(abrir):
    pg = abrir()
    assert "PAULO TESTE" in _linha(pg, "EXEMPLO VIAGENS").inner_text()
    assert "a mesma pessoa" in _linha(pg, "FICTICIO UM").inner_text()
    _conferir(pg, "EXEMPLO VIAGENS")
    assert "PAULO TESTE" in pg.locator(".nf-titular").inner_text()


def test_certificado_perto_de_vencer_aparece_na_conferencia(abrir):
    pg = abrir()
    _conferir(pg, "FICTICIO UM")
    assert "Certificado vence em 5 dias" in pg.locator(".nf-cab-pedido").inner_text()


def test_projeto_de_um_hotel_so_avisa_do_certificado_mesmo_sem_pedido(abrir):
    pg = abrir(hoteis=HOTEIS[:1], pedidos=[])
    assert "Certificado vence em 5 dias" in pg.locator(".tela-cab").inner_text()


def test_nota_sem_formulario_o_titulo_acompanha_o_nome(abrir):
    pg = abrir()
    pg.click("text=Nova nota fiscal")
    pg.locator(".janela .nf-lat-item", has_text="Vale Modelo").click()
    pg.fill("#nf-nome", "Hospede de Exemplo")
    titulo = pg.locator(".nf-cab-quem h2")
    assert titulo.inner_text() == "HOSPEDE DE EXEMPLO"
    pg.click(".nf-cab-pedido button:has-text('Pendentes')")
    _conferir(pg, "HOSPEDE DE EXEMPLO")   # reabre pela lista
    pg.fill("#nf-nome", "Outro Nome de Exemplo")
    assert titulo.inner_text() == "OUTRO NOME DE EXEMPLO"
    assert "Vale Modelo" in pg.locator(".nf-cab-emite").inner_text()


def test_nota_em_duvida_que_nao_saiu_volta_a_poder_ser_conferida(abrir):
    """O estado de "o governo não respondeu" é gravado pelo teste no que a tela guarda; ninguém toca em Emitir."""
    pg = abrir()
    _conferir(pg, "FICTICIO UM")
    pg.wait_for_function("() => /esquema|precis|Olhe/.test(document.querySelector('.nf-situacao')?.textContent || '')", timeout=8000)
    pg.wait_for_timeout(900)   # a conferência automática sai 0,6 s depois da última mudança
    pg.click(".nf-cab-pedido button:has-text('Pendentes')")
    pg.wait_for_function(f"() => (localStorage.getItem('{GUARDADO}') || '').includes('\"c1\"')", timeout=8000)
    guardado = json.loads(pg.evaluate(f"localStorage.getItem('{GUARDADO}')"))
    nota = guardado["dados"]["rascunhos"]["c1"]["secoes"][0]
    nota["emissao"] = {"chave": pg.conferidas[-1], "enviando": False, "r": {"emitida": False, "erro": "O governo não respondeu. NÃO sei se a nota saiu."}}
    guardado["dados"]["duvidosas"] = ["c1#0"]
    pg.add_init_script(f"localStorage.setItem('{GUARDADO}', {json.dumps(json.dumps(guardado))})")
    pg.reload()
    pg.wait_for_selector(".nf-pend", timeout=15000)
    linha = _linha(pg, "FICTICIO UM")
    assert "Em dúvida" in linha.inner_text()
    linha.locator("button:has-text('Já consultei')").click()
    pg.click("text=Não saiu: voltar para emitir")
    pg.wait_for_selector(".janela", state="detached", timeout=8000)
    assert "Em dúvida" not in linha.inner_text()
    _conferir(pg, "FICTICIO UM")
    assert pg.locator("#nf-nome").is_enabled()
    assert pg.locator(".nf-acao button:has-text('Conferir')").count() == 1


# a faixa das situações ("Todas", "A conferir"…) rola de lado no celular de propósito; o resto nunca
ROLA_DE_LADO = """() => [document.documentElement, ...document.querySelectorAll('.principal.nf, .principal.nf *:not(.nf-abas)')].filter((e) =>
  (e === document.documentElement || ['auto', 'scroll'].includes(getComputedStyle(e).overflowX)) && e.scrollWidth > e.clientWidth + 1).map((e) => e.className || e.tagName)"""


@pytest.mark.parametrize("largura", [390, 700, 1100, 1440, 1920])
def test_lista_e_conferencia_cabem_em_qualquer_largura(abrir, largura):
    pg = abrir()
    pg.set_viewport_size({"width": largura, "height": 900})
    pg.wait_for_timeout(200)
    assert pg.evaluate(ROLA_DE_LADO) == []
    assert pg.locator(".nf-pend").count() == 5
    assert pg.locator("button[aria-label='Filtrar por agente']:visible").count() == 1   # no computador, na coluna; no celular, no alto da lista
    _conferir(pg, "EXEMPLO VIAGENS")
    pg.wait_for_timeout(200)
    assert pg.evaluate(ROLA_DE_LADO) == []
    barra = pg.locator(".nf-acao").bounding_box()
    assert barra["y"] + barra["height"] <= 900   # Conferir e Emitir sempre à vista
