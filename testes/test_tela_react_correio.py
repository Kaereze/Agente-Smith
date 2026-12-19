"""Caixa de entrada da tela nova (React, 27/11/2026): abre o Painel de verdade num navegador, no modo demonstração, e usa a
caixa como a equipe usa: ler o e-mail inteiro, responder, a ficha do hóspede no formulário, o menu do botão direito,
excluir com Desfazer e a pesquisa nos 4 PCs.

Dados 100% fictícios (demo.py) e o "enviar" da demonstração não manda nada (o Outlook é de mentira). Usa o Edge do Windows
pelo Playwright; sem Playwright, sem Edge ou sem a tela montada (app_ui/v2) os testes são pulados em vez de falhar.
"""
import datetime
import threading
from http.server import ThreadingHTTPServer

import pytest

sync_api = pytest.importorskip("playwright.sync_api", reason="pip install -r requirements-dev.txt")

import app_servidor  # noqa: E402
from painel import demo  # noqa: E402
from config import carregar_config  # noqa: E402

pytestmark = pytest.mark.skipif(not (app_servidor.PASTA_UI / "v2" / "index.html").is_file(), reason="tela nova ainda não montada (cd app_react; npm run build)")


@pytest.fixture(scope="module")
def painel_demo(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("react_correio")
    mp = pytest.MonkeyPatch()
    for nome, arq in (("CAMINHO_CANCELADAS", "canceladas.json"),):
        mp.setattr(app_servidor, nome, tmp / arq)
    from painel import identidade_pc
    mp.setattr(identidade_pc, "CAMINHO_PREFS", tmp / "app.json")
    from painel import cache_estado
    mp.setattr(cache_estado, "CAMINHO_CACHE", tmp / "cache.pkl")
    from painel import registros
    (tmp / "logs").mkdir()
    # 09/12/2026 (achado): data fixa "expirava" sozinha — `registros.ler` só mostra as últimas 24 h; um dia fixo
    # vira passado assim que o relógio de verdade passa dele, e o teste falha sem ninguém ter mexido em nada.
    agora_de_mentira = (datetime.datetime.now() - datetime.timedelta(hours=1)).strftime("%d/%m/%Y %H:%M:%S")
    (tmp / "logs" / "painel.log").write_text(f"{agora_de_mentira} ERROR [envio_nf] Envio 1 falhou: teste" + chr(10), encoding="utf-8")
    mp.setattr(registros, "PASTA_LOGS", tmp / "logs")   # o log real deste PC nunca aparece na tela de teste
    servidor = None
    try:
        cfg = demo.configurar_cfg(carregar_config(exigir_chave=False))
        backend = demo.BackendDemo()
        estado = app_servidor.Estado(backend, cfg)
        demo.preparar(estado, backend)
        estado.demo, estado.so_ver = True, False
        estado.atualizar()
        estado.atualizar_notas_emails()
        estado.versao_tela += 1
        reserva = ThreadingHTTPServer(("127.0.0.1", 0), lambda *a, **k: None)
        porta = reserva.server_address[1]
        reserva.server_close()
        mp.setattr(app_servidor, "PORTA", porta)
        estado.uso_ref = [-1e9]
        servidor = ThreadingHTTPServer(("127.0.0.1", porta), app_servidor.criar_handler(estado, cfg, "token-de-teste", estado.uso_ref))
        threading.Thread(target=servidor.serve_forever, daemon=True).start()
        yield f"http://127.0.0.1:{porta}"
    finally:
        if servidor:
            servidor.shutdown()
            servidor.server_close()
        mp.undo()


@pytest.fixture(scope="module")
def navegador():
    with sync_api.sync_playwright() as p:
        try:
            b = p.chromium.launch(channel="msedge")
        except Exception as e:   # sem Edge instalado
            pytest.skip(f"Edge não encontrado para o teste de tela: {str(e)[:80]}")
        yield b
        b.close()


@pytest.fixture
def pagina(navegador, painel_demo):
    contexto = navegador.new_context(viewport={"width": 1440, "height": 900}, reduced_motion="reduce")
    pg = contexto.new_page()
    pg.erros = []
    pg.on("pageerror", lambda e: pg.erros.append(f"JS: {e}"))
    pg.goto(f"{painel_demo}/v2/#correio")
    pg.wait_for_selector(".em", timeout=15000)
    yield pg
    assert not pg.erros, pg.erros
    contexto.close()


NORMAL = ".em:not(.cinza):not(:has-text('Formulário'))"


def test_abre_o_email_inteiro_e_responde_sem_sair_da_tela(pagina):
    pagina.locator(NORMAL).first.click()
    pagina.wait_for_selector(".c-texto")
    assert pagina.locator(".c-texto").first.inner_text().strip()                         # o texto inteiro, pedido ao "PC dono"
    pagina.locator(".c-acoes button:has-text('Responder')").click()
    pagina.wait_for_selector(".esc-enviar:not([disabled])")
    para = pagina.locator(".esc-linha input").first.input_value()
    assert "@" in para and pagina.locator(".esc-linha input").nth(2).input_value().upper().startswith("RE:")
    assert pagina.locator(".esc-citacao").count() == 1                                    # o original citado embaixo
    pagina.locator(".esc-enviar").click()
    pagina.wait_for_selector(".aviso-curto:has-text('Pedido de envio entregue')")
    assert pagina.locator(".escrever").count() == 0 and pagina.locator(".em.cinza").count() >= 1   # respondido: a linha fica cinza


def test_formulario_abre_a_ficha_do_hospede_com_copiar_e_a_emissao(pagina):
    pagina.locator(".em:has-text('Formulário')").first.click()
    pagina.wait_for_selector(".hp-cab h2")
    assert pagina.locator(".hp-cab h2").inner_text().strip() not in ("", "Formulário")
    assert pagina.locator(".hp-cp").count() >= 5                                          # cada campo com Copiar
    pagina.locator(".hp-acoes button:has-text('Copiar tudo')").click()
    texto = pagina.locator(".janela textarea").input_value().split("\n")
    assert texto[0].startswith("DATA DE CHECK-IN : ") and texto[3] == "VALOR DA DIÁRIA :"   # nada inventado
    pagina.locator(".janela button:has-text('Fechar')").click()
    pagina.locator(".hp-faixa button:has-text('Voltar')").click()
    pagina.wait_for_selector(".linhas")


def test_excluir_some_na_hora_e_desfazer_volta(pagina):
    antes = pagina.locator(".em").count()
    pagina.locator(NORMAL).nth(1).click()
    pagina.keyboard.press("Delete")
    if pagina.locator(".janela").count():                                                  # quem não é administrador confirma
        pagina.locator(".janela button:has-text('Excluir')").click()
    pagina.wait_for_selector(".aviso-desfazer")
    assert pagina.locator(".em").count() == antes - 1
    pagina.locator(".aviso-desfazer button").click()
    pagina.wait_for_timeout(300)
    assert pagina.locator(".em").count() == antes and pagina.locator(".aviso-desfazer").count() == 0


def test_menu_do_botao_direito_marca_urgente_para_a_equipe(pagina):
    linha = pagina.locator(".em:not(.urg):not(.cinza)").first
    linha.click(button="right")
    itens = pagina.locator(".menu-email button").all_inner_texts()
    assert "Marcar como urgente" in itens and itens[-1] == "Excluir"                       # o perigoso fica por último
    pagina.locator(".menu-email button:has-text('Marcar como urgente')").click()
    pagina.wait_for_selector(".aviso-curto:has-text('urgente')")


def test_pesquisa_procura_nos_4_pcs_e_limpar_volta_a_caixa(pagina):
    pagina.fill("#busca-topo", "nota")
    pagina.wait_for_selector(".busca-info:has-text('e-mails com')", timeout=10000)
    assert pagina.locator(".em").count() > 0 and pagina.locator(".busca-pcs > span").count() >= 1
    pagina.locator(".busca-bts button:has-text('Limpar')").click()
    pagina.wait_for_selector(".classificador")


def test_classificador_mostra_so_urgencias_ou_so_enviados_dentro_da_caixa(pagina):
    rotulos = pagina.locator(".classificador button").all_inner_texts()
    assert [r.split("\n")[0].strip() for r in rotulos] == ["Todas", "Não lidos", "Urgência", "Formulários", "Enviados (72 h)"]
    pagina.locator(".classificador button:has-text('Urgência')").click()
    assert pagina.locator(".em").count() > 0 and pagina.locator(".em:not(.urg)").count() == 0   # só os urgentes
    pagina.locator(".classificador button:has-text('Enviados')").click()
    de = pagina.locator(".em .de").all_inner_texts()
    assert de and all(x.startswith("Para:") for x in de)                                      # só o que saiu
    pagina.goto(pagina.url.split("#")[0] + "#urgencia")                                        # o endereço antigo abre a caixa já filtrada
    pagina.wait_for_selector(".classificador button[aria-selected='true']:has-text('Urgência')")


def test_capsula_sem_urgencia_e_enviados_e_admin_ve_monitoramento(pagina):
    nomes = [b.get_attribute("aria-label") for b in pagina.locator(".capsula-botao").all()]
    assert "Urgência" not in nomes and "Itens enviados" not in nomes and "Caixa de entrada" in nomes
    assert "Monitoramento" in nomes and "Agentes do Smith" in nomes                             # demonstração = administrador


def test_menu_do_operador_tema_e_ajuda(pagina):
    pagina.locator("button.capsula-avatar").click()
    pagina.wait_for_selector(".menu-op")
    assert pagina.locator(".menu-op .op-item.sel").count() == 1                                 # quem está neste PC
    pagina.locator(".menu-op .op-botoes button:has-text('Escuro')").click()
    assert pagina.evaluate("document.documentElement.dataset.tema") == "escuro"
    pagina.locator(".menu-op .op-botoes button:has-text('Claro')").click()
    assert pagina.evaluate("document.documentElement.dataset.tema") == "claro"
    pagina.keyboard.press("Escape")
    pagina.locator(".linhas").click(position={"x": 5, "y": 5})
    pagina.keyboard.press("?")
    pagina.wait_for_selector(".janela.ajuda")
    assert "Ctrl+Shift+R" in pagina.locator(".janela.ajuda").inner_text()


def test_a_janela_do_app_sabe_que_a_tela_esta_viva(pagina):
    assert pagina.evaluate("window.__telaInteira === true && typeof window.__painelVivo === 'function' && window.__painelVivo() < 60000")


def test_agentes_do_smith_em_react_mapa_detalhe_e_lista(pagina):
    """27/11/2026: a aba Agentes do Smith é React (não é mais a página antiga num quadro). O mapa vem do servidor, a lista
    mostra os agentes que rodam sozinhos e escolher um abre o detalhe com o estado de cada PC."""
    pagina.goto(pagina.url.split("#")[0] + "#agentes")
    pagina.wait_for_selector(".ag-no", timeout=15000)
    assert pagina.locator("iframe").count() == 0
    assert pagina.locator(".ag-no").count() >= 170 and pagina.locator(".ag-item").count() >= 19
    assert pagina.locator(".ag-chip[aria-pressed='true']").inner_text() == "Produção"            # abre no caminho da produção
    pagina.locator(".ag-item").first.click()
    pagina.wait_for_selector(".ag-painel")
    assert "AGORA" in pagina.locator(".ag-painel").inner_text().upper()
    assert pagina.locator(".ag-no.sel").count() == 1
    pagina.keyboard.press("Escape")
    pagina.wait_for_selector(".ag-painel", state="detached")
    pagina.locator(".ag-chip:has-text('Pedido')").click()
    assert pagina.locator(".ag-chip[aria-pressed='true']").inner_text() == "Pedido"
    assert pagina.locator(".ag-lig.quente").count() > 0 and pagina.locator(".ag-lig.apagada").count() > 0
    pagina.locator(".ag-no[data-id='main']").focus()
    pagina.keyboard.press("Enter")                                                               # também pelo teclado
    pagina.wait_for_selector(".ag-painel:has-text('Entrega para')")


def test_graficos_mostram_o_dia_e_a_fatia_ao_passar_o_mouse(pagina):
    """27/11/2026: o gráfico de linhas mostra o resultado do dia sob o mouse (e pelas setas); a rosca destaca a fatia e a lista acompanha."""
    pagina.goto(pagina.url.split("#")[0] + "#visao")
    pagina.wait_for_selector(".grafico-linhas", timeout=15000)
    assert pagina.locator(".grafico-dica").count() == 0
    pagina.locator(".grafico-caixa").first.scroll_into_view_if_needed()                       # o gráfico fica abaixo de "precisa de atenção"
    caixa = pagina.locator(".grafico-caixa").first.bounding_box()
    pagina.mouse.move(caixa["x"] + caixa["width"] * 0.5, caixa["y"] + caixa["height"] * 0.5)
    pagina.wait_for_selector(".grafico-dica")
    texto = pagina.locator(".grafico-dica").inner_text()
    assert "Pedidos dos formulários" in texto and "E-mails recebidos" in texto
    pagina.mouse.move(5, 5)
    pagina.wait_for_selector(".grafico-dica", state="detached")
    pagina.locator(".grafico-linhas").focus()
    pagina.keyboard.press("ArrowLeft")                                                        # teclado: o último dia, "Hoje"
    assert pagina.locator(".grafico-dica b").inner_text() == "Hoje"
    antes = pagina.locator(".rosca .rosca-meio").inner_text()
    pagina.locator(".partes li").nth(1).hover()
    assert pagina.locator(".fatia.foco").count() == 1 and pagina.locator(".fatia.fraca").count() >= 1
    assert pagina.locator(".rosca .rosca-meio").inner_text() != antes
    pagina.mouse.move(5, 5)
    assert pagina.locator(".fatia.foco").count() == 0


def test_colunas_se_arrastam_e_a_largura_fica_guardada(pagina):
    """30/11/2026 (João: arrastar as telas para o lado para dar mais espaço ao e-mail). Mínimo e máximo, dois cliques volta ao normal."""
    lista = pagina.locator("section[aria-label='Lista de e-mails']")
    antes = lista.bounding_box()["width"]
    d = pagina.locator(".divisor.d-lista").bounding_box()
    pagina.mouse.move(d["x"] + d["width"] / 2, d["y"] + d["height"] / 2)
    pagina.mouse.down()
    pagina.mouse.move(d["x"] - 60, d["y"] + d["height"] / 2, steps=5)
    pagina.mouse.up()
    depois = lista.bounding_box()["width"]
    assert depois < antes - 40                                                                   # a lista ficou mais estreita, o e-mail mais largo
    pagina.wait_for_timeout(400)
    assert "lista" in pagina.evaluate("localStorage.getItem('painel.larguras')")
    pagina.mouse.move(d["x"] - 2000, 10)
    d2 = pagina.locator(".divisor.d-lista").bounding_box()
    pagina.mouse.move(d2["x"] + 4, d2["y"] + 40); pagina.mouse.down(); pagina.mouse.move(d2["x"] - 900, d2["y"] + 40, steps=4); pagina.mouse.up()
    assert lista.bounding_box()["width"] >= 299                                                  # não passa do mínimo
    pagina.locator(".divisor.d-lista").dblclick()
    assert abs(lista.bounding_box()["width"] - 370) < 2                                          # dois cliques: volta ao normal
    pagina.locator(".divisor.d-pastas").focus()
    largura = pagina.locator(".pastas").bounding_box()["width"]
    pagina.keyboard.press("ArrowRight")
    assert pagina.locator(".pastas").bounding_box()["width"] > largura                          # também pelo teclado


def test_atalhos_novos_do_outlook(pagina):
    pagina.locator(NORMAL).first.click()
    pagina.wait_for_selector(".c-texto")
    urg = pagina.locator(".em[aria-selected='true'].urg").count()
    pagina.locator(".em[aria-selected='true']").focus()
    pagina.keyboard.press("Insert")                                                              # sinalizar
    pagina.wait_for_timeout(300)
    assert pagina.locator(".em[aria-selected='true'].urg").count() != urg
    pagina.keyboard.press("Insert")
    assert pagina.locator(".pastas").count() == 1
    pagina.keyboard.press("Alt+F1")                                                              # pastas somem e voltam
    assert pagina.locator(".pastas").count() == 0
    pagina.keyboard.press("Alt+F1")
    assert pagina.locator(".pastas").count() == 1
    pagina.keyboard.press("Control+n")                                                           # novo e-mail
    pagina.wait_for_selector(".escrever-janela")


def test_enviar_a_nf_tira_o_email_da_caixa_de_entrada(pagina, tmp_path):
    """30/11/2026 (João: "a partir do momento que eu enviar a nota fiscal, eu já quero que ele saia da caixa de entrada").
    Na demonstração o "enviar" não manda nada; o e-mail some na hora e o aviso mostra o Desfazer."""
    pagina.locator(NORMAL).first.click()
    pagina.wait_for_selector(".c-texto")
    de = pagina.locator(".em[aria-selected='true'] .de").inner_text()
    pagina.keyboard.press("Control+Shift+r")
    pagina.wait_for_selector(".esc-enviar")
    pdf = tmp_path / "NF 1234 - TESTE.pdf"
    pdf.write_bytes(b"%PDF-1.4\n%fim\n")
    pagina.locator(".escrever input[type=file]").set_input_files(str(pdf))
    pagina.wait_for_selector(".esc-sai")                                                         # avisa antes de enviar
    pagina.locator(".escrever textarea").first.press("Control+Enter")
    conferencia = pagina.locator("button:has-text('Enviar assim mesmo')")
    pagina.wait_for_timeout(800)
    if conferencia.count():
        conferencia.first.click()
    pagina.wait_for_selector(".escrever", state="detached", timeout=15000)
    assert pagina.locator(f".em .de:text-is('{de}')").count() == 0                             # saiu da caixa na hora
    pagina.wait_for_selector("text=o e-mail saiu da Caixa de Entrada", timeout=20000)          # o PC dono confirmou: vai para "NF enviada", com Desfazer
    pagina.locator("button:has-text('Desfazer')").last.click()
    pagina.wait_for_selector(f".em .de:text-is('{de}')")                                         # desfez: voltou para a lista


def test_agentes_parados_e_registro_de_tudo(pagina):
    """07/12/2026 (João): nada se mexe nos Agentes; o registro de todos os programas fica numa aba, com os erros agrupados."""
    pagina.goto(pagina.url.split("#")[0] + "#agentes")
    pagina.wait_for_selector(".ag-no", timeout=15000)
    assert pagina.locator("animateMotion").count() == 0
    assert pagina.evaluate("getComputedStyle(document.querySelector('.ag-no')).transitionDuration") in ("0s", "")
    pagina.locator(".abas-pilula button:has-text('Registro de tudo')").click()
    pagina.wait_for_selector(".rg-grupo")
    assert "Envio 1 falhou" in pagina.locator(".rg-grupo").first.inner_text()
    pagina.locator(".rg-grupo").first.click()
    assert pagina.locator(".rg-linha").count() >= 1
