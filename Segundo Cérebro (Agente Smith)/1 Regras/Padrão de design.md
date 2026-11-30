---
tipo: regra
pasta: "1 Regras"
pai: "[[00 Início]]"
tags: [cerebro/regras]
---
# Padrão de design

**Objetivo (12/10/2026):** o Painel vai ser apresentado a uma empresa grande. Ter **um padrão fixo** em todas as telas (mesma letra, tamanho, aba, card, seleção, tabela, cor), bonito e simples, com animação discreta, tabelas, gráficos e porcentagens, fácil para quem não é de TI, e **rápido**, porque a equipe usa o tempo todo, em ligação e por e-mail.

## Valendo desde 27/11/2026: Painel Fiscal 1.0 em vidro, verde e creme (React)
> Aprovado pelo João em 27/11/2026 ("ficou perfeito"; o verde e o creme são do logo novo da empresa). O desenho
> é a própria tela em React (as páginas HTML de design foram apagadas em 30/11/2026). A tela inteira é React em `app_react/`;
> a tela antiga (JavaScript solto em `app_ui/`) foi apagada em 27/11/2026.

| Item | Onde e como |
|---|---|
| Cores | Só pelos nomes de `app_react/src/estilo/tema.css` (`--verde`, `--creme`, `--vidro`, `--folha`, `--vermelho`, `--ambar-*`, `--azul-*`…). Claro é o padrão; `data-tema="escuro"` troca tudo. Tema por PC: Sistema, Claro ou Escuro (menu do avatar) |
| Verde | **Agora é cor de tema** (antes: "sem verde"): botão de ação verde (Enviar NF), seleção, números bons, etapas feitas |
| Superfícies | Painéis grandes em vidro (`.vidro`: fundo translúcido + desfoque). Menus e janelas que abrem por cima em `--folha` (quase opaca, para ler sem a lista aparecer atrás) |
| Formas | Cápsula na lateral, topo e rodapé em pílula, cartões com cantos 18 a 26 px, botões em pílula |
| Letra | Segoe UI Variable / Segoe UI; números alinhados (`tabular-nums`) |
| Animação | Entrar suave em sequência (`.entra` com `--i`); números contam a partir de 0; tela de carregamento com o K desenhado; tudo para com "reduzir movimento" do Windows |
| Peças únicas | `Botao`, `BotaoEnviarNF` (um só para todas as telas), `Etiqueta`, `Icone`, `Janela`, `Avisos` (recado e Desfazer), `Carregando` (K), `Bloco` (Pergunta, Como ler), gráficos em `Graficos.jsx` |
| Escrita | Cada bloco responde a uma pergunta, com a resposta em frase antes do gráfico e um "como ler"; nunca número inventado (P2) |
| Conferência | Antes de entregar: fotos em 1920, 1440, 1100 e 390 px, claro e escuro, sem texto cortado (`foto_*` no scratchpad, Playwright) |

### Acréscimos de 30/11/2026 (visibilidade)
- **O que pede atenção vem primeiro** e o número é o que se lê primeiro (grande, na cor do assunto; zero fica cinza). Botão que promete uma lista abre a lista já filtrada.
- **Rodapé:** "N coisas pedem atenção" abre os motivos com atalho; "Tudo funcionando" quando não há nenhum.
- **Número que se confere e se copia** (CPF, CNPJ, telefone, CEP, data) nunca quebra de linha.
- **Letra mínima de 12 px** (teste em `testes/test_tela_react_visibilidade.py`).
- **Cápsula:** o nome da aba aparece ao lado do ícone com mouse ou teclado. **Exibir → Lista compacta** na Caixa de entrada.
- Regra de base: [[ADR-13 Design do Painel justificado pelas Leis da UX e por Nielsen]].

## ~~Valendo desde 20/10/2026: Prévia 5 (Outlook escuro)~~ (trocado em 27/11/2026 pelo vidro verde e creme acima)
> Aprovada pelo João ("Design ficou perfeito!" e "use exatamente esse design dentro do painel fiscal"). Prévia no quadro
> "Painel Fiscal — Repaginação", página "Prévia 5". Guia de uso: [[Guia do Painel Fiscal]].
> Cada peça do Painel como está hoje, com o CSS e o HTML embaixo, e todos os designs feitos: [[Designs]].

| Item | Valor |
|---|---|
| Fundo · painéis · cartões | `#1f1f1f` · `#1f1f1f` (cantos 6 px, 10 px entre eles) · `#242424` com borda `#333` |
| Faixa de comandos | caixa `#292929`, cantos 6 px; botão passa a `#3a3a3a` ao passar o mouse |
| Texto | `#f0f0f0` · secundário `#d0d0d0` · apagado `#a8a8a8` |
| Destaque (selecionado, não lido, abas) | azul `#479ef5`; assunto e hora na lista `#6cb8f6`; selecionado `#3a3a3a` com borda `#6b6b6b` |
| Urgente | linha `#3a2326`, texto `#ff8d95`, bandeira `#e8484f` |
| Ficha do pedido | verde escuro `#1d2620`, título `#24362a`, botão principal verde `#3da755` |
| Tabela do formulário | cabeçalho dourado `#a8895c` (texto `#1d1d1d`), linhas `#262626`, bordas `#4a4a4a`, Arial 15 px |
| Letra | Segoe UI (a do Outlook), números alinhados; rótulos pequenos 11 px em maiúsculas com 0,05em |
| Espaços | leitura 20/28 px; texto do e-mail alinhado com o nome (86 px da borda); linha da lista 11 px; ficha 12/16 px |
| Animação | entrar suave (0,24 s) ao abrir e-mail; aviso de envio sobe do canto; nada anima com "reduzir movimento" do Windows |

- **Exceções vindas do Outlook** (o João pediu idêntico): círculo com as iniciais de quem mandou e o roxo dos ícones de Responder.
- Código: camada "Prévia 5 no Painel" no fim do `<style>` do `app_ui/index.html` (vence as camadas antigas).

## ~~Já decidido~~ (antes de 20/10/2026; trocado pela Prévia 5 acima)
- Paleta fiscal: grafite/cinzas + **um verde** (ação principal e selecionado); vermelho/âmbar/verde-claro **só para situação**.
- Verde no fundo + **creme** (cabeçalho de tabela, faixa do dia, selecionado).
- Letras: IBM Plex Sans (texto) e IBM Plex Mono (números). Cantos de 6 px.
- Sem cor por operador, sem emojis, ~~sem bolinhas com inicial, sem roxo~~ (20/10: só onde copia o Outlook), sem laranja/rosa.
- Cada tela: título + resumo de 1 linha → abas → filtros → conteúdo.
- Agentes em abas sublinhadas (nome + número); detalhes só ao clicar no agente.
- Avisos do sistema em 1 linha com "+N avisos".

## Em aprovação
- ~~Rascunho do guia (`guia-painel-fiscal.html`)~~: apagado em 30/11/2026; o padrão valendo é o de 27/11, acima.

Ver: [[Decisões]].

## Figma (14/10/2026)
- Arquivo **Painel Fiscal - Design** (rascunhos da conta Joao Carlos): https://www.figma.com/design/jCfxJgHjuqApxnL1ziu0ec
- Variáveis "Painel Fiscal · Cores" (24 cores) e componentes (Botão, Aba, Selo) na página Componentes.
- Telas aprovadas: **Notas fiscais** (ficha-resumo à direita) e o **seletor "Caixa de"** aberto.
- Regra: no Figma, só **dados fictícios** (é serviço externo, P0).

## Menus que abrem (20/10/2026)
- Todo menu que abre de um botão segue o **menu Filtro** da lista: fundo #2b2b2b, borda #4a4a4a, cantos 8 px; itens 9×12 px com cantos 6 px; passar o mouse #3a3a3a; escolhido #173b63 com texto branco; número à direita, 12 px, #a8a8a8 (no escolhido #cfe5fb); títulos de grupo 11 px cinza; busca escura (#1f1f1f).
- Vale para o Filtro, os menus das pílulas (`#pop`: Hotel e os outros) e o botão direito no e-mail.

## Formulário do hóspede (20/10/2026)
- **Tela 1b do quadro** (aprovada pelo João em 20/10/2026: "ficou perfeito"): tabela Campo / Valor em grupos, **letras creme, fundo cinza, verde nos títulos**. Cabeçalho verde #2f6b4f (texto creme #f6efdc); faixa do grupo verde escuro #1e3f2e (texto creme, 11,5 px maiúsculo); coluna Campo cinza #2e2e2e (texto creme apagado #d9cfb3, 600); coluna Valor cinza #262626 (texto creme #f6efdc, 600; observação #bfb595); linhas separadas por #3a3a3a; borda 1 px #2f6b4f, cantos 8 px; botão copiar 30 px #7fbf9a. Texto sempre quebra (nunca cortado).

## Peças únicas (20/10/2026)
O João: "tudo que for necessário será reutilizado". Uma peça, várias telas; mudou uma vez, muda em todas.
- **Tabela do formulário** (`formularioHtml`): leitura do e-mail e citação ao responder/encaminhar.
- **Filtro** = `app_ui/pecas/filtro.js` (`pecaFiltro({...})` + `registrarFiltro(id, {escolher, redesenhar})`): pílula "Rótulo: **valor** ▾" + ✕ quando ativo; menu escuro com contagem à direita, grupos, separador, bolinha de ligado e busca. Usada em: Filtro da caixa de entrada, Situação e Hotel (Notas fiscais), PC (Monitoramento). `testes/test_pecas.py` barra cópia.
- **Botões de alternar** (`.seg`, `.seg-rd`): fundo #242424, borda #3a3a3a, cantos 8 px; escolhido #173b63 com texto branco.
- **Menus das pílulas** (`#pop`): mesmo visual do menu Filtro.
- **Etiquetas** = `app_ui/pecas/etiqueta.js` + `etiqueta.css` (classe `.peca-etq`; o nome `.etq` já existia no CSS antigo e apagava a cor). Situação (pílula cheia): Sem NF #16324d/#8cc8fa · Falta dado #3d3212/#f2c76b · NF pronta, falta enviar #2c2347/#c3a6f5 · NF enviada #173b2a/#8fd19e · Correção #5a2a31/#ffc2c7. Alerta (contorno): Urgente #e8484f · Possível repetido #f0a04b · Nota dividida #4f9fe8 · CPF/CNPJ diferente (tracejado vermelho) · Diz que não recebeu (tracejado laranja). Regras: `situacaoDoPedido`, `etiquetasDoPedido`, `etiquetasDoEmail`, `nomeSituacao`. `testes/test_etiquetas.py` barra etiqueta montada fora da peça.
- **Janela que abre por cima** = `app_ui/pecas/janela.css` + `janela.js` (21/10/2026, desenho Pr7): cartão #262626, borda #3a3a3a, cantos 8 px, fundo rgba(0,0,0,.5); destaque azul #479ef5. Abre 0,24 s (sobe 12 px, 96%→100%, `cubic-bezier(.16,1,.3,1)`), fecha 0,15 s (`.modal-fundo` vira `.janela-saindo` e sai depois), fundo 0,18 s; com "menos movimento" no Windows, só esmaece. Vale para toda `.modal-fundo` (Novo e-mail, Responder, Enviar NF, Encaminhar, Excluir, Ajuda, Enviar pendentes), o anexo e o aviso de baixo. "Recarregando o Painel…" fica no `index.html` (aparece quando os arquivos não vieram), no mesmo cinza. `testes/test_janela.py` barra animação copiada fora da peça.
- **Sem verde de tema** (21/10/2026): a tela já nasce no modo cinza (`<div class="app modo-ol menu-fechado">`), fundo da página e da janela do app #1f1f1f, fundo suave/"ok" #1d3550. Verde só como cor de situação (etiquetas, PC no ar, gráficos) e na tabela verde/creme do formulário (`testes/test_cinza.py`).
