# ruff: noqa: F811  (as peças "navegador/pagina" vêm do teste da caixa: o pytest as usa pelo nome)
"""Visibilidade (30/11/2026, Leis da UX e heurísticas de Nielsen): a Visão geral começa pelo que precisa de atenção e abre a
Caixa de entrada já filtrada; o rodapé diz o que pede atenção e leva até lá; CPF, telefone e CEP não quebram; o Robô não
manda conferir se está ligado quando está ligado. Modo demonstração (dados fictícios), como test_tela_react_correio.py."""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]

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
    n = _numero(pagina.locator(".atencao-item .at-num").first.inner_text())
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
    n = _numero(pagina.locator(".atencao-item .at-num").nth(1).inner_text())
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


def test_a_ficha_nao_repete_o_botao_de_enviar_nf(pagina):
    pagina.locator(".em:has-text('Formulário')").first.click()
    pagina.wait_for_selector(".hp-cab h2")
    assert pagina.locator("button:has-text('Enviar NF'):visible").count() <= 1


def test_lista_compacta_cabe_mais_e_fica_guardada(pagina):
    altura = lambda: pagina.locator(".em").first.bounding_box()["height"]   # noqa: E731
    antes = altura()
    pagina.locator(".topo-abas button:has-text('Exibir')").click()
    pagina.locator(".cmd[title^='Cabem mais']").click()
    assert altura() < antes - 12 and not pagina.locator(".em .pv").first.is_visible()
    pagina.reload()
    pagina.wait_for_selector(".linhas.compacta .em")


def test_nome_da_aba_aparece_ao_passar_o_mouse_ou_pelo_teclado(pagina):
    botao = pagina.locator(".capsula-botao").first
    opacidade = "e => getComputedStyle(e, '::after').opacity"
    assert botao.evaluate(opacidade) == "0"
    botao.hover()
    pagina.wait_for_function("() => getComputedStyle(document.querySelector('.capsula-botao'), '::after').opacity === '1'")
    assert botao.evaluate("e => getComputedStyle(e, '::after').content").strip('"') == botao.get_attribute("aria-label")


def test_nenhuma_letra_menor_que_12px_no_css_da_tela():
    import re
    from pathlib import Path
    pasta = Path(__file__).resolve().parents[1] / "app_react" / "src"
    pequenas = [f"{p.name}: {m}" for p in pasta.rglob("*.css") for m in re.findall(r"font(?:-size)?:[^;{}]*?(?<![\d.])(?:[0-9]|1[01])(?:\.\d+)?px(?=[ /;])", p.read_text(encoding="utf-8"))]
    assert not pequenas


@pytest.mark.parametrize("largura", [900, 1100, 1279, 1440])
def test_comandos_nao_se_atropelam(pagina, largura):
    pagina.set_viewport_size({"width": largura, "height": 800})
    caixas = pagina.eval_on_selector_all(".faixa > button", "l => l.map(e => { const r = e.getBoundingClientRect(); return [r.left, r.right, e.scrollWidth - e.clientWidth]; })")
    assert all(sobra <= 1 for _, _, sobra in caixas)                                  # o texto cabe no botão
    assert all(b[0] >= a[1] - 1 for a, b in zip(caixas, caixas[1:]))                  # um botão não entra no outro
    faixa = pagina.locator(".faixa").bounding_box()
    assert caixas[0][0] >= faixa["x"] - 1 and caixas[-1][1] <= faixa["x"] + faixa["width"] + 1


def test_endereco_errado_avisa_antes_de_enviar_e_dois_enderecos_valem(pagina):
    pagina.locator(".em:not(.cinza):not(:has-text('Formulário'))").first.click()
    pagina.wait_for_selector(".c-texto")
    pagina.locator(".c-acoes button:has-text('Responder')").click()
    pagina.wait_for_selector(".esc-enviar:not([disabled])")
    para = pagina.locator(".esc-linha input").first
    for _ in range(4):                                                          # com o computador ocupado o campo pode ser refeito logo ao abrir: tenta de novo
        para.fill("ana@exemplo.com.br financeiro")
        pagina.locator(".esc-linha input").nth(2).click()                       # sair do campo de verdade: o foco vai para o Assunto
        if pagina.locator(".esc-erro[role=alert]:has-text('financeiro')").count() or pagina.wait_for_timeout(1500) is None and pagina.locator(".esc-erro[role=alert]:has-text('financeiro')").count():
            break
    pagina.wait_for_selector(".esc-erro[role=alert]:has-text('financeiro')")
    assert pagina.locator(".esc-enviar").is_disabled()
    para.fill("ana@exemplo.com.br bruno@exemplo.com.br")
    pagina.wait_for_selector(".esc-enviar:not([disabled])")
    assert pagina.locator(".esc-erro[role=alert]").count() == 0


def test_lista_de_ordem_tem_o_desenho_do_painel_e_funciona_pelo_teclado(navegador, painel_demo):
    contexto = navegador.new_context(viewport={"width": 1440, "height": 900}, color_scheme="dark")
    pg = contexto.new_page()
    pg.goto(f"{painel_demo}/v2/#correio")
    botao = pg.locator(".escolha-botao[aria-label='Ordem da lista']")
    botao.click()
    opcoes = pg.locator(".escolha-opcao")
    assert opcoes.all_inner_texts() == ["Mais novo primeiro", "Mais antigo primeiro", "Prioridade do hotel"]
    claridade = lambda cor: sum(p * v for p, v in zip((.299, .587, .114), map(float, re.findall(r"[\d.]+", cor)[:3])))   # noqa: E731
    cores = pg.eval_on_selector_all(".escolha-opcao", "l => l.map(e => [getComputedStyle(e).color, getComputedStyle(e.parentElement).backgroundColor])")
    assert all(claridade(texto) - claridade(fundo) > 120 for texto, fundo in cores), cores     # legível no escuro
    primeiro = pg.locator(".em .de").first.inner_text()
    pg.keyboard.press("ArrowDown")
    pg.keyboard.press("Enter")                                                                 # "Mais antigo primeiro"
    pg.wait_for_selector(".escolha-menu", state="detached")
    assert botao.inner_text().strip() == "Mais antigo primeiro"
    assert pg.locator(".em .de").first.inner_text() != primeiro
    botao.click()
    pg.keyboard.press("Escape")
    assert pg.locator(".escolha-menu").count() == 0
    contexto.close()


def test_avisos_do_rodape_sao_uma_linha_curta_cada():
    if not shutil.which("node"):
        pytest.skip("Node não instalado")
    estado = json.dumps({"status": {"ligado": False}, "fila": [], "pcs": [
        {"agente": "Bernardo", "pc": "A", "online": False}, {"agente": "Cristian", "pc": "B", "online": True, "outlook": "fechado"},
        {"agente": "Clara", "pc": "C", "online": True, "conferencia_atrasada": True}],
        "saude": [{"nivel": "erro", "texto": "Cristian parado (sem conferir o Outlook há mais de 10 min)"},
                  {"nivel": "erro", "texto": "PC de Servidor RA rodando outra versão (abc1234 em vez de def5678). Em Monitoramento, use Atualizar todos os PCs"},
                  {"nivel": "erro", "texto": "Caixa de Saída do Outlook de Clara travada: 2 e-mail(s) parado(s) há mais de 10 min"}]})
    codigo = (f"import {{ motivosDeAtencao }} from '{(RAIZ / 'app_react' / 'src' / 'dados' / 'avisos.js').as_uri()}';\n"
              f"console.log(JSON.stringify(motivosDeAtencao({estado}, '', true)));")
    saida = subprocess.run(["node", "--input-type=module", "-e", codigo], capture_output=True, text=True, encoding="utf-8", timeout=30)
    assert saida.returncode == 0, saida.stderr
    linhas = json.loads(saida.stdout)
    assert len(linhas) >= 6 and all(len(m["texto"]) <= 42 and "(" not in m["texto"] for m in linhas), [m["texto"] for m in linhas]
    assert any(m["texto"] == "Servidor RA com versão diferente" for m in linhas)               # o resto fica na dica, não na linha


def test_rotulo_longo_do_formulario_nao_passa_por_cima_do_valor(pagina):
    pagina.locator(".em:has-text('Formulário')").first.click()
    pagina.locator("button:has-text('Abrir e-mail do pedido')").click()
    pagina.wait_for_selector(".fg-l .k")
    rotulo = pagina.locator(".fg-l .k").first
    rotulo.evaluate("e => e.textContent = 'Endereco <https://exemplo.invalid/maps/search/' + 'Rua+Inventada+'.repeat(12) + '>'")
    assert rotulo.evaluate("e => e.scrollWidth <= e.clientWidth + 1")


def test_espera_mostra_o_que_ja_chegou_e_nao_empilha_pedidos(navegador, painel_demo):
    contexto = navegador.new_context(viewport={"width": 1440, "height": 900}, reduced_motion="reduce")
    pg = contexto.new_page()
    presos = []
    pg.route("**/api/estado*", lambda rota: presos.append(rota))      # os pedidos ficam sem resposta até o teste soltar
    pg.goto(f"{painel_demo}/v2/#visao")
    pg.wait_for_selector(".carga li.creme.pronta", timeout=15000)      # os e-mails chegaram sem esperar os pedidos
    assert pg.locator(".carga li.azul.pronta").count() == 0
    assert "Carregando o Painel" in pg.locator(".rodape").inner_text()
    assert "Tudo funcionando" not in pg.locator(".rodape").inner_text()
    pg.wait_for_selector(".carga-demora", timeout=25000)               # mais de 15 s: avisa há quanto tempo espera
    assert len(presos) == 1                                           # não pediu de novo com o anterior sem resposta
    presos[0].continue_()
    pg.unroute("**/api/estado*")
    pg.wait_for_selector(".lista-atencao", timeout=15000)
    contexto.close()


def _o_que_veio(respostas):
    """Uma linha com o que o servidor respondeu e o que estava guardado (o aviso do GitHub mostra só a primeira linha do erro)."""
    from painel import relatorio_semana
    vistas = []
    for r in respostas:
        try:
            j = r.json()
            vistas.append(f"{r.status} agentes={len(j.get('ultimo_dia') or {})} {j.get('erro') or j.get('motivo') or ''}".strip())
        except Exception as e:
            vistas.append(f"{r.status} ilegivel: {type(e).__name__}")
    guardado = relatorio_semana._CACHE["dados"]
    return f"respostas={vistas} guardado={None if guardado is None else {a: len(v) for a, v in guardado.items()}}"


def test_gerencia_mail_analytics_mostra_dados_e_a_seta_anterior_vai_para_tras(pagina):
    respostas = []   # em 24/12/2026 a tela veio sem os agentes no GitHub (e não aqui): se repetir, o erro diz o que veio
    pagina.on("response", lambda r: respostas.append(r) if "/api/relatorio_semana" in r.url else None)
    pagina.goto(pagina.url.split("#")[0] + "#gerencia")
    pagina.wait_for_selector(".ger-numeros")
    pagina.locator(".abas-pilula button:has-text('Mail Analytics')").click()
    pagina.wait_for_selector(".ma-topo")
    assert pagina.locator(".ma-frescor span").count() == 5, _o_que_veio(respostas)   # os 5 agentes, com a Camila
    assert pagina.locator(".ma-cartao").count() == 6                                  # os seis números do dia, cada um com mini-gráfico e comparação
    assert pagina.locator(".ma-cartao svg.sparkline").count() == 6
    assert pagina.locator(".ma-frases li").count() >= 2 and pagina.locator(".ma-taxa").count() == 3
    assert pagina.locator(".ma-quando").inner_text().strip()
    atual = pagina.locator(".ma-data").inner_text()                                  # a data do dia anterior, com o dia da semana
    assert ("/" in atual and "," in atual and atual[0].isupper()) or (" a " in atual and "/" in atual)   # dia com o dia da semana; no domingo, o fim de semana
    pagina.locator("button[aria-label='dia anterior']").click()
    pagina.wait_for_function("t => document.querySelector('.ma-data')?.innerText && document.querySelector('.ma-data').innerText !== t", arg=atual, timeout=15000)   # a seta vai para trás, não para o dia que vem
    pagina.locator("button[aria-label='Próximo dia']").click()                      # e a seta do próximo volta ao dia de antes
    pagina.wait_for_function("t => document.querySelector('.ma-data')?.innerText === t", arg=atual, timeout=15000)
    assert pagina.locator("button[aria-label='Próximo dia']").is_disabled()
    pagina.locator(".abas-pilula button:has-text('Mês')").click()                    # no mês a tela segue completa e com o período no lugar da data
    pagina.wait_for_selector(".ma-cartao")
    assert pagina.locator(".ma-quando").inner_text().strip().lower() == "relatório do mês"
    pagina.locator(".abas-pilula button:has-text('Dia')").click()
    pagina.wait_for_selector(".ma-data")
    assert pagina.locator(".tabela[aria-label='Números por agente'] tbody tr").count() == 5
    assert pagina.locator(".ma-fonte").count() == 1 and pagina.locator(".ma-fatias li").count() == 5        # as NF de cada agente, contadas no Dropbox
    cab = pagina.locator(".tabela[aria-label='Números por agente'] thead").inner_text().lower()
    assert "nf emitidas" in cab and "dropbox" not in cab     # uma NF só: a das pastas
    chave = pagina.locator(".ma-auto button[role=switch]")                          # o envio automático: nasce desligado e pede destinatário
    assert chave.get_attribute("aria-checked") == "false" and "Ainda não enviou" in pagina.locator(".ma-auto").inner_text()
    pagina.locator(".ma-auto-ajustar").click()
    pagina.fill("#auto-para", "financeiro@exemplo.com.br")
    pagina.locator(".janela button:has-text('Guardar')").click()
    pagina.wait_for_selector(".janela", state="detached")
    chave.click()
    pagina.wait_for_selector(".ma-auto button[role=switch][aria-checked=true]")
    assert "1 pessoa" in pagina.locator(".ma-auto").inner_text()
    chave.click()
    pagina.wait_for_selector(".ma-auto button[role=switch][aria-checked=false]")
    assert not pagina.locator("button:has-text('Enviar relatório')").is_disabled()   # o botão está sempre ativo
    pagina.locator("button:has-text('Enviar relatório')").click()                   # a janela abre e confere os endereços (nada é enviado)
    pagina.wait_for_selector(".janela")
    assert "Como o e-mail vai chegar" in pagina.locator(".janela").inner_text()                 # a pré-visualização: De, Para, Assunto e o corpo
    assert pagina.locator(".ger-email-cab dt").all_inner_texts() == ["De", "Para", "Assunto"]
    quadro = pagina.frame_locator(".ger-email-corpo")
    assert quadro.locator("h2").inner_text().startswith("Como foi")                              # o e-mail gráfico (07/12/2026: começa pelo resumo do período)
    claro = quadro.locator("table").first.get_attribute("bgcolor")
    pagina.locator(".janela .abas-pilula button:has-text('Escuro')").click()
    pagina.wait_for_timeout(500)
    assert quadro.locator("table").first.get_attribute("bgcolor") != claro                     # a versão escura
    pagina.locator(".janela .abas-pilula button:has-text('Claro')").click()
    pagina.fill("#rel-para", "chefe@exemplo.com.br financeiro")
    pagina.wait_for_selector(".esc-erro[role=alert]:has-text('financeiro')")
    assert pagina.locator(".janela button:has-text('Enviar')").is_disabled()
    pagina.fill("#rel-para", "chefe@exemplo.com.br diretor@exemplo.com.br")
    pagina.wait_for_selector(".ger-chip >> nth=1")
    assert pagina.locator(".janela button:has-text('Enviar')").is_disabled()          # sem os 5 agentes não sai (falta um na demonstração)
    assert "Relatório preso" in pagina.locator(".janela").inner_text()


def test_filtros_de_atraso_e_de_agente_na_caixa_de_entrada(pagina):
    pagina.goto(pagina.url.split("#")[0] + "#correio")
    pagina.wait_for_selector(".em")
    total = lambda: int(pagina.locator(".classificador button >> nth=0").locator(".cl-n").inner_text())
    antes = total()
    atraso, agente = pagina.locator(".escolha-botao[aria-label='Atraso sem resposta']"), pagina.locator(".escolha-botao[aria-label='Agente']")
    atraso.click()
    pagina.locator(".escolha-opcao:has-text('Atrasados 48 h+')").click()
    n48 = total()
    assert 0 < n48 <= antes and pagina.locator(".em").count() == pagina.locator(".em .tags:has-text('h+')").count()   # só atrasados, todos com selo
    atraso.click()
    pagina.locator(".escolha-opcao:has-text('Atenção 72 h+')").click()
    assert total() <= n48 and pagina.locator(".em .tags:has-text('48 h+ atrasado')").count() == 0
    atraso.click()
    pagina.locator(".escolha-opcao:has-text('Qualquer atraso')").click()
    assert total() == antes
    agente.click()
    opcao = pagina.locator(".escolha-opcao").nth(1)                                # o primeiro agente, com a quantidade dele
    nome, quantos = opcao.inner_text().rsplit(" (", 1)
    opcao.click()
    assert total() == int(quantos.rstrip(")")) < antes
    assert f"agente {nome}" in pagina.locator(".info").inner_text()


def test_a_tela_reconhece_os_niveis_de_aviso_que_o_servidor_manda():
    from pathlib import Path
    raiz = Path(__file__).resolve().parents[1]
    saude = (raiz / "src" / "painel" / "saude.py").read_text(encoding="utf-8")
    tela = (raiz / "app_react" / "src" / "dados" / "avisos.js").read_text(encoding="utf-8")
    assert '"nivel": "aviso"' in saude and 'nivel === "aviso"' in tela and '"warn"' not in tela
