---
tipo: guia
pasta: "2 Como trabalhar"
pai: "[[00 Início]]"
prioridade: P1
tags: [cerebro/trabalho]
---
# Onde mexer — vá direto ao ponto

> Antes de procurar no código, ache a tarefa aqui. Tela = **React em `app_react/src/`** (montada em `app_ui/v2/` com `npm run build`). Servidor = `src/app_servidor.py` (classe `Estado`). Tamanho, propósito e risco de cada pasta e arquivo: [[Pastas e arquivos]].

## A tela em React (desde 27/11/2026): onde fica agora
A tela antiga (`app_ui/*.js`, `index.html`, `estilo.css`, `pecas/`) foi **apagada em 27/11/2026**. As linhas das tabelas abaixo que citam esses arquivos contam onde a coisa ficava; o lugar de hoje é este:

| Assunto | Hoje (React, em `app_react/src/`) |
|---|---|
| **Hotel de cada agente, hotel novo, apelido** | `cadastros/hoteis.json` (o principal aplica na Central; `src/central/cadastro_json.py`) |
| **Colunas da Caixa de entrada que se arrastam** | `telas/correio/Divisor.jsx` |
| **Notas fiscais (emissão de NFS-e e histórico)**, só o João | `telas/Notas.jsx` (entrar/sair) e `telas/notas/` (`Emitir` = os dois passos e a barra, `Conferente`, `Previa` e `previa.js` = a prévia da nota, `NotaPrevista` e `previaNota.js` = como fica a nota (ADR-21), `Historico`, `Print`, `regras.js`); `cnpj.js` = empresa pela Receita, ADR-20; ADR-19; ponte em `src/painel/nfse_ponte.py`; `testes/test_nfse_regras.py` e `test_nfse_ponte.py` |
| Moldura: cápsula, topo, rodapé, "Quem está neste PC" (operador, tema, tamanho da tela), ajuda, sino de avisos, caixas com problema, histórico da pesquisa | `moldura/` (`Capsula`, `Topo`, `Rodape`, `MenuOperador`, `Ajuda`, `CaixasProblema`); `App.jsx` (tema, F5, tecla ?, faixa "sem dados") |
| Dados e tela que não trava (versão nova recarrega, `__telaInteira`/`__painelVivo` para a janela) | `dados/usePainel.js`; ações gerais em `dados/acoes.js`; avisos do sistema em `dados/avisos.js` |
| Caixa de entrada (classificador Todas · Não lidos · Urgência · Formulários · Enviados; filtro de hotéis; pastas por PC) | `telas/CaixaEntrada.jsx`, `telas/correio/` (`Pastas`, `FiltroHoteis`, `Leitura`, `Escrever`, `Ficha`, `Formulario`, `Visor`, `MenuEmail`, `Envios`, `useAcoesCorreio`, `textos`) |
| Regras do pedido (falta dado, CPF/CNPJ, etapas, etiquetas, texto da emissão, mensagens prontas, assunto pelo PDF) | `dados/formulario.js` (teste `testes/test_regras_tela.py`, com Node) |
| Botões, ícones, etiquetas, janelas, recado e Desfazer, tela do K | `componentes/` (`Botao`, `BotaoEnviarNF`, `Icone`, `Etiqueta`, `Janela`, `Avisos`, `Carregando` + `logoK.js`) |
| Robô (ligar/pausar, avisos com "Como resolver"), Monitoramento (Atualizar PC, cadastro de hotéis), Visão geral, Gerência | `telas/` |
| Tempos e limites do `ajustes.json` na tela | `ajustes.js` → `aj("grupo.nome", padrão)` (padrão igual ao de `src/sistema/ajustes_tabela.py`; `test_ajustes.py` confere) |
| "N coisas pedem atenção" no rodapé; listas que a Visão geral abre (`#semresposta`, `#prontas`) | `dados/avisos.js` (`motivosDeAtencao`, `atrasoDoRobo`), `moldura/Rodape.jsx`; `dados/resumo.js` (`semRespostaHa2Dias`, `pedidoProntoParaEnviar`), `telas/CaixaEntrada.jsx` (`DA_VISAO`) |
| Endereços do Para e Cc | `src/emails/enderecos.py` (fila e Outlook) e `app_react/src/dados/enderecos.js` (tela); `test_enderecos.py` |
| Servidor central travando | `src/servidor_central/vigia.py`, `ferramentas/rodar_servidor_central.py` (liga de novo); registro em `C:\ServidorCentral\travamentos.log`; `test_vigia_servidor.py` |
| **Gerência**: aba Resumo e aba Mail Analytics (tabelas, gráfico, enviar relatório aos chefes) | `telas/Gerencia.jsx` (cascas), `telas/gerencia/` (`Resumo`, `MailAnalytics`, `EnviarRelatorio`), `componentes/Tabela.jsx`, `SeletorPeriodo.jsx`, `Variacao.jsx`; dados em `src/painel/relatorio_semana.py` (`montar`, `html_do_relatorio`), envio em `src/painel/estado_rede.py` (`enviar_relatorio_gerencia`) e rota `POST /api/relatorio/enviar` | `test_gerencia_mail_analytics.py` |
| Lista de escolha (ordem da lista, caixa que envia, agente, "Ir para") | `componentes/Escolha.jsx` e `.css`: use esta peça, nunca `<select>` solto |
| Espera de uma tela (barra por tarefa) | `componentes/CarregandoTela.jsx` e `.css`; o que já chegou vem de `dados/usePainel.js` (`carga`) |
| Testes de tela | `testes/test_tela_react.py` (servidor), `testes/test_tela_react_correio.py` e `testes/test_tela_react_visibilidade.py` (navegador, Playwright) |
| O que o servidor entrega | `src/app_servidor.py`: `PAGINAS_DA_TELA`, `arquivo_da_tela_nova`, `_marca_pagina` (da pasta `v2`), `/ajustes.js`, `/assinaturas/`, `/api/agentes/mapa` (os dados do mapa, só para o administrador) |

## Telas do Painel
| Quero mexer em… | Tela (front) | Dados (servidor) |
|---|---|---|
| **Tela de emissão de NFS-e** em Notas fiscais (só o João; no PC dele e no Servidor RA) | `app_react/src/telas/Notas.jsx` e `telas/notas/` | `src/painel/nfse_ponte.py`, `estado_rede.py` (`nfse_servir`, `rede_nfse`), `app_servidor.py` (`/nfse/`, `/api/nfse/sessao`), `config.json` > `nfse`; testes `test_nfse_ponte.py`; ADR-15 |
| **Notas fiscais**: lista, colunas, abas de agente, filtros de situação | `index.html` → `desenharFiltros`, `linhaHtml`, `desenhar`, `segOperadores`, `detalheOperador`, `desenharAbasNotas`, `colunaSituacao` | `fila_da_tela`, `fila`, `resumo_caixa`; ligação pedido↔e-mail em `app_dados.py` → `ligar_caixa` |
| **Ficha da solicitação** | `index.html` → `desenharDetalhe`, `fichaResumoHtml` (resumo no topo; acha os campos pelo nome, sem acento), botão `data-pedir-dados`; seletor do topo em `desenharSeletorCaixa` (mostrado só em fila/correio por `trocarVista` no `painel.js`), `noOutlookHtml`, `quadrosEtapa` | `conversa`, `_alertas_documento`, `_hospedes` |
| **Caixa de entrada / Urgência / Itens enviados** (igual ao Outlook) | `correio.js` → `desenharCorreio`, `desenharPastas` (caixas de entrada à esquerda), `linhaEmail`, `desenharLeituraCorreio`, faixa de comandos `[data-cx-faixa]`; estilo em `index.html` (`#v-correio.ol`) | `_montar_correio`, `lista_correio`; juntar PCs em `correio.py` (`juntar`, `lido_atual`); o que cada PC publica em `espelho_emails.py` |
| **Busca de cima** (índice local; Outlook ao vivo no botão) | `correio.js` → `buscarNoOutlook(busca, vivo)`, `agendarBusca`, `secoesDaBusca` (selo e botão `[data-busca-vivo]`) | `buscar_outlook(termo, vivo)`, `rede_buscar` (responde pelo índice); `indice_emails.py` (`Indice`, `Montador`, linha de fundo `iniciar_indice`); ao vivo em `busca_outlook.py`; entre PCs `rede_local.py` (porta 8766) |
| **Botão direito no e-mail** (lido/não lido, urgente/tirar urgência) | `correio.js` → `abrirMenuEmail`, `acaoMenuEmail`; estilo `.cx-ctx` em `index.html` | `marcar_urgencia` (`POST /api/correio/urgencia`) → evento URGENTE/NAO_URGENTE + fila `envio_nf.URGENCIA` → `marcar_urgencia_no_outlook` no PC dono; categoria lida em `espelho_emails.marca_das_categorias`; regra em `correio.juntar` (Ouvidoria em `motivo_urgencia`) |
| **Resumo fixo do hóspede** (faixa parada no topo do e-mail) | `correio.js` → `resumoFixoHtml`, `dadosDoResumo`, botão `[data-resumo-ficha]` (`cx.fichaAberta`, `localStorage painel.fichaAberta`); estilo `.ol-resumo` em `index.html` | — |
| **Aviso de pedido repetido** (faixa laranja embaixo do resumo, comparar) | `correio.js` → `avisoRepetidoHtml`, `outroDoRepetido`, `linhasComparacao`, botão `[data-repetido-comparar]` (`cx.compararRep`); estilo `.ol-repetido` em `index.html` | só lê `repetido_de`/`repetidos` (junção automática em `hospedes.marcar`) |
| **Histórico embaixo do e-mail** (formulário: pelo e-mail de quem preencheu, só esta hospedagem) | `correio.js` → `alvoHistorico` (`DIAS_ANTES_CHECKIN`), `carregarHistorico`, `historicoHtml(h, e, alvo)`, botão `[data-hist-tudo]` | `/api/correio/conversa`, `/api/correio/buscar` |
| **Ajustes**: mudar um tempo, limite, cor, assinatura ou mensagem sem mexer no código | `ajustes.json` (só no PC do administrador; abre com `Bat\ajustes.bat`) — guia em [[Ajustes (ajustes.json)]] | `src/ajustes.py` (`valor`, `erros`, `js_da_tela`), tabela em `src/sistema/ajustes_tabela.py`, `Automacoes/gerar_ajustes_exemplo.py`; a tela lê `/ajustes.js` (`aj("grupo.chave")`) |
| **Peças únicas** (uma vez só, todas as telas usam) | `app_ui/pecas/` — `filtro.js` (pílula + menu); `etiqueta.js`/`etiqueta.css` (situações e alertas, com as regras); o servidor serve a pasta (`ESTATICOS`) e a janela recarrega quando uma peça muda (`_marca_pagina`) | Teste `test_pecas.py` |
| **Notas fiscais: Situação ▾** (peça do Filtro) | `index.html` → `desenharFiltros` (`#status-cards`, `nfFiltroAberto`, `TOPO`/`AGIR`/`HISTORICO`), clique `data-st` / `data-nf-filtro-abrir` | — |
| **Monitoramento: escolher o PC** (peça do Filtro) | `painel.js` → `menuPcLog`, estado `at.pc` / `at.pcAberto`; estilo `.ol-filtro*` em `index.html` |
| **Lido / não lido** | `correio.js` → `abrirEmail`, `marcarNaoLido` | `evento_correio`, `_lido_no_outlook`; regra dos 5 min em `espelho_emails.lido_confirmado` |
| **Novo e-mail ao hóspede** (Caixa de entrada → "Novo e-mail") | `correio.js` → clique `#cx-novo`; `painel.js` → `abrirEnvioNF(null, {novo:true})`, `modeloSolicitacaoDados` | `contas_de_hotel`, `opcoes_email_novo`, `enviar_email_novo` (`GET/POST /api/email/novo`); `envio_nf.pedir(..., livre=True)` |
| **Responder / encaminhar / excluir** (formulário: Para = "Enviado por", original em tabela) | `correio.js` → `escrever`, `encaminhar`, `excluir`, `mostrarDesfazer`, `citacaoHtml`, `dadosDoFormulario`, `emailDoFormulario`; `painel.js` → Para do formulário em `abrirEnvioNF` | `responder_email`, `encaminhar_email`, `excluir_email` |
| **Visão geral** | `painel.js` → `desenharVisao`, `faixaAgora`, `contarNumeros` | `painel`, `atividade_resumo` |
| **Gerência / relatório dia e semana** | `painel.js` → `desenharGerencia`, `carregarRelatorio`, `htmlRelatorio` | `relatorio_semana`, `_contagem_fim_de_semana`; `relatorio_semana.py`, `contagem_painel.py` |
| **Máquinas / saúde (faixa vermelha)** | `painel.js` → `desenharMaquinas`; `index.html` → `desenharSaude`, `desenharPcsCabecalho` | `problemas_de_saude`, `_extras_pc`, `pcs`; regras em `saude.py`; PCs em `rede_pcs.py` |
| **Cadastro de hotéis** (cartão Cadastrar) | `painel.js` → `carregarCadastro`, `htmlCadastro` | `cadastro_faltando`, `adicionar_cadastro`; `saude.cadastro_faltando` |
| **Enviar NF ao hóspede** | `painel.js` → `abrirEnvioNF`, `validarEnvioNF`, `enviarNF`, `acompanharNF`, `escolherSelo` | `pedir_envio`, `conferir_anexos`, `situacao_envio`; `envio_nf.py` |
| **Enviar pendentes** (robô pela tela) | `painel.js` → `abrirEnvio`, `acompanharEnvio` | `app_envio.py` |
| **Assinaturas** (selos do Painel e imagem das assinaturas do Outlook) | `app_ui/assinaturas/<agente>.png` (1200×380) | `envio_nf.LARGURA_SELO`; no Outlook de cada PC: `python Automacoes	rocar_assinatura_outlook.py <agente>` (só troca a imagem, mantém o texto, guarda cópia `_arquivos.antes-AAAAMMDD`) |
| **Respostas prontas** | `painel.js` → `MODELOS_RESPOSTA`, `linhaModelos`, `dadosDoModelo` | — |
| **Modo Professor** (frases azuis) | `index.html` → `DICAS_BOTOES`, `aplicarDicasBotoes`, `aplicarProfessor` | `POST /api/professor` |
| **Agente do PC / menu do operador** | `index.html` → `desenharOperador`, `menuOperador` | `identidade.py`, `nome_do_agente` |
| **Cores, letras, espaçamento** | `index.html` → bloco `<style>`: base (início) → camada "Design fiscal" (~l.885) → "Organização" (~l.1015) → "limpeza" (fim). **Regra nova vai no fim**; tokens `--chao --folha --verde --creme` | — |
| **Gráficos** | `graficos.js` | — |

## Robôs e bastidores
| Quero mexer em… | Arquivo → função |
|---|---|
| **Outlook parado: motivo e alerta (26/10)** | `saude.py` → `motivo_outlook`, `_janelas_do_outlook`, `MOTIVOS`/`PASSOS`, `coluna(motivo=)`, textos em `problemas`; `avisos_windows.py` → `Avisos.outlook`, `outlook_parado`, `texto_parado`, `HORARIO_ALERTA`, `REPETIR_MIN`; chamado em `app_servidor.vigiar_caixa_de_saida` e `_rede` | `test_alerta_outlook.py` |
| **Cópia rápida dos formulários (23/10)** | `vigia_formularios.py` → `VigiaFormularios.volta`, `_copiador`, `iniciar` (ligada pelo `conferente.main` no principal; desligar: `config.json` → `"vigia_formularios": {"ligada": false}`); cópia parcial `sincronizar.sincronizar(so_hoteis=, mapa=)`; espera da trava `lock_execucao.adquirir_lock(esperar=)`; marca da rodada `sincronizar.CICLO`/`ciclo_rodando`; Painel relê os hotéis em `Estado.rede_novidade` ("formulario"); cota `cota_google.usar_nesta_linha` | `test_copia_rapida.py` |
| **Cópia das planilhas dos hotéis → Central** | `sincronizar.py` → `rodar_agendado`, `sincronizar`, `_ler_planilha_hotel`, `hoteis_que_mudaram` · hotel com mais de uma planilha (formulário antigo + novo): `juntar_planilhas` · e-mail/nome por linha: `sheets._achar_colunas`, `_coluna_da_linha` · TRUE de volta no hotel: `linhas_para_marcar_no_hotel`, `escrever_true_no_hotel`, `espelhar_true_nos_hoteis` (chamado na cópia e em `main._marcar_e_registrar`) |
| **Envio das solicitações por e-mail** | `main.py` → `executar`; corpo do e-mail em `montar_email.py`; envio COM em `outlook.py`; diário em `diario_envios.py` · caixa de outro PC: `envio_pc_dono.py` → `OutlookComPcDono` (rede: `enviar_aqui`/`conferir_aqui`, ações `/rede/enviar` e `/rede/conferir_envio` em `app_servidor`; plano B: `FilaCentral` + `envio_nf.ServicoEnvio` com `ACAO_FORMULARIO`) |
| **Conferente** (lê Outlook, acha NF no Dropbox, etiquetas) | `conferente.py` → `uma_volta`, `varrer_dropbox`, `varrer_enviados`, `marcar_notas_divididas` |
| **Espelho do Outlook de cada PC** (Correio_, CaixaPedidos_, CorreioTexto_) | `espelho_emails.py` → `Espelho`, `pedidos_do_robo`, `classificar`, `resolver` |
| **Etiqueta "🧾 NF emitida"** no e-mail do hóspede (põe e tira) | `espelho_emails._marcar_nf_emitida` (reconfere a já posta; tira a que não passa, só com a NF ainda na lista); qual NF é do e-mail: `envio_nf.notas_do_email` (1: nº da estada + nome; 2: nome inteiro + PDF, e se o e-mail diz a estada o arquivo tem que ser dela), `_reservas_do_arquivo` |
| **Reconhecer a NF que saiu / confirmar NFs** | `controle_nf.py`, `confirmar_nfs.py` |
| **Urgência (NF errada, cancelar)** | `analise_nf.py` |
| **Prazo por tipo de pedido** | `prazos.py` |
| **Hóspede único / pedido repetido** | `hospedes.py` |
| **Canceladas / substituídas (Dropbox)** | `canceladas.py` |
| **Atualizar os 4 PCs** | `atualizador.py` (`pedir_reinicio`); `Automacoes/reiniciar_servicos.ps1`; servidor `_verificar_atualizacao`, `_executar_comando` |
| **Faxina da Central** | `faxina.py` |
| **Cota do Google** | `cota_google.py`, `rede_util.py` (retry) |
| **Janela, X que esconde, abrir com o Windows** | `app_janela.py` |
| **Janela que abre por cima** (cinza + animação de abrir/fechar, peça única) | `app_ui/pecas/janela.css` (cores e entrar), `app_ui/pecas/janela.js` (`fecharJanela`: o `.remove()` de toda `.modal-fundo` sai animado); o foco volta no observador de janelas do `index.html` |
| **Tela que não trava** (fila do servidor, "Recarregando o Painel…", faixa "Sem dados", F5, janela que confere) | servidor: `app_servidor.ServidorPainel` (fila 128); página: guarda no fim do `index.html` (`window.__telaInteira`, sem limite de tentativas), `avisoParado`/`recarregarTela`/`window.__painelVivo` depois de `carregar`; janela: `app_janela.tela_viva`, `conferir_ao_mostrar`, `vigiar_tela` (log em `logs/janela.log`) |
| **Outlook: guardião (abrir com janela), porta única do COM** | `outlook_vivo.py` → `estado`, `garantir`, `aplicativo`, `iniciar_guardiao` (ligado no `conferente.main`); estado no Painel via `rede_pcs.outlook_aberto` |
| **Saúde: último e-mail recebido, alarme "nenhum e-mail chega"** | `saude.py` → `ultimo_recebido`, `problemas`; coletado no `app_servidor.vigiar_caixa_de_saida` |
| **Modo demonstração / modo casa** | `demo.py`; servidor `main()` (`--demo`, `--visualizar`); `sheets.BackendSoLeitura`; `PAINEL_DEMO_EM_CASA.bat` |
| **Mexer na tela em casa, vendo na hora (21/12)** | `EDITAR_TELA_EM_CASA.bat` → `ferramentas/tela_em_casa.py` (demonstração na porta 8795, Vite na 8796); `app_react/vite.config.js` (`PAINEL_DEMO_PORTA`); hóspedes inventados da aba em `telas/notas/demo.js`; `testes/test_tela_em_casa.py` |
| **Avisos do Windows** | `avisos_windows.py` |
| **Prévia 5: visual do Outlook escuro** (cores, espaços, ficha em 3 faixas, faixa de comandos) | `index.html`: camada "Prévia 5 no Painel" no fim do `<style>` |
| **Leitura do e-mail igual ao Outlook** (cabeçalho, de onde veio, anexos em cima, ficha, texto) | `correio.js` → `desenharLeituraCorreio`, `fichaPedidoOl`, `linhaEmail` (urgente, formulário) |
| **Formulário aberto** (tabela verde/creme em grupos, botão copiar) | `correio.js` → `formularioHtml(s, e)`, `GRUPOS_FORM`, `valorDoForm` (formata CPF/CNPJ, CEP, telefone, diárias), `SEM_COPIAR_FORM`, `OCULTOS_FORM`; sem o pedido na lista: `formDoTexto` (lê "Campo<tab>Valor" do texto, `ROTULOS_FORM`); estilo `.ol-form.fg` em `index.html` |
| **Filtro da lista dos e-mails** (Pedido de correção, Sem resposta, Com anexo, Nota dividida) | `correio.js` → `FILTROS_LISTA`, `filtroDaListaHtml`, `itensDaTela` (`cx.filtroL`); clique: `data-ol-filtro`, `data-ol-filtro-abrir` |
| **Pesquisa instantânea** (pedidos na hora + espelho; Outlook ao vivo depois) | `correio.js` → `secoesDaBusca`, `pedidosDaBusca`, `linhaPedidoBusca`, `marcarBusca`; ao vivo: `agendarBusca`/`buscarNoOutlook` |
| **Envio sem espera** (janela fecha na hora; aviso no canto) | `painel.js` → `enviarNF` (fim), `seguirEnvio`, `verEnvio`, `desenharEnvio`, `fecharEnvio`; status: `/api/envio_nf/status` |
| **Contagem exata da Caixa de Entrada** (Outlook x espelho, caixa por caixa, a cada volta) | `espelho_emails.py` → `Espelho.volta` (filtro por `LastModificationTime`), `_conferir_contagem` (`contagem`, `contagem_relida` em `estado/espelho_emails.json`); teste `testes/test_contagem_exata.py` |
| **Verificação da NF: texto que o hóspede pede na nota** (aspas) e busca no PDF inteiro | `analise_nf.py` → `textos_pedidos`, `onde_aparece`, `motivo_principal`, `comparar(…, texto_nf)`, `completo(…, texto_nf)`; teste `testes/test_texto_na_nota.py` |
| **Logs** (um arquivo por programa) | `log_util.py` → `arquivo_do_programa`, `PROGRAMAS` (script de entrada → arquivo); teste `testes/test_log_util.py` |
| **Configuração** | `config.json` (todos), `config.local.json` (só do PC, papel principal/conferente), `config.py` |
| **Travas de entrega** (pre-commit, guarda do git, testes no GitHub) | `ferramentas/checar_commit.py` (via `.githooks/pre-commit`), `ferramentas/guarda_git.py` (hook do Claude Code em `NOTAS/.claude/settings.json`), `.github/workflows/testes.yml`; testes em `testes/test_ferramentas.py`; padrão do código `ruff.toml` (+ `requirements-dev.txt`); versões em `CHANGELOG.md` |

## Armadilhas conhecidas
- **Nunca** chamar `win32com.client.Dispatch("Outlook.Application")` direto: use `outlook_vivo.aplicativo()` (o Dispatch com o Outlook fechado cria um Outlook **sem janela**, que não baixa e-mail POP3).
- `index.html` tem várias camadas de CSS com `!important`: regra nova sempre no **fim** do `<style>`. Há um `h3{…!important}` antigo: título h3 novo precisa de `!important` também.
- Nome novo no topo de `correio.js`/`painel.js`/`index.html`: conferir que não existe (o `test_previa5.py` barra).
- Script de alteração: escrever o `.py` pelo editor (heredoc quebra as barras invertidas do Windows).
- Capturas de tela: scripts `cdp_*.js` no scratchpad, Edge sem janela, porta 8765; **nunca** abrir e-mail não lido, nunca Enviar/Cadastrar, nunca mexer no Professor.
- Dois Painéis no mesmo PC disputam o arquivo de log (erro de rotação): normal em teste, não em uso.
- Porta **8765** = Painel (só 127.0.0.1) · porta **8766** = rede entre os PCs.
- `POST` da tela exige o `X-Token` (fica no HTML servido); só de 127.0.0.1.
| **Repaginação v2 (14/10)** | `index.html`: bloco CSS "Repaginação v2" no fim do `<style>`; `faltaDados`, `motivoUrgente`, `tagsPedido`, `faltaBanner`, `desenharSaude` (caixinha de avisos), `aplicarMenu` (menu recolhível); `painel.js`: `resumoDiaHtml` (resumo de ontem), `numerosPainel` + `htmlRelatorio` (Gerência), `modeloPedirFalta`, abas do Monitoramento em `trocarVista`; `correio.js`: `tagsEmail`, `faixaPedido` | `relatorio_semana.periodo(..., "mes")`; `admin` em `/api/estado` |
| **Velocidade (21/10, 2026.10.21.6)** | Envio direto: `envio_nf.ServicoEnvio.pedir` → `_acordar_dono` / `receber_pela_rede` (o PC dono relê a fila) e `app_servidor._avisar_dono_envio` + ação de rede `envio_nf`. Envio interrompido: `_reconferir_envio` + `conferir_envio_painel` (marca invisível termina em `|ENV-…`; só para ASSUMIDO com `marca_id`). Um Painel por PC: `app_servidor.travar_instancia_unica` (`estado/_painel.lock`). Novidade do robô: `conferente.avisar_paineis` → `Estado.rede_novidade` (repassa 1 vez) → `esperar_proxima_volta` (`ACORDAR_MIN_SEGUNDOS` 12) e `Estado.olhar_dropbox` (10 s). Tela: `/api/versao` (`Estado.marca_tela`), `_json(..., comparar=True)` + `assinatura_tela` (fora: `VOLATEIS_TELA`); no `index.html` `api()` (`GUARDADAS`), `carregar(soSeMudou)` e o relógio de 3 s; `carregarCorreio(soSeMudou)`. Só documentação: `atualizador.so_documentos` + `Estado._adotar_versao_sem_reiniciar` | testes em `test_velocidade.py`, `test_envio_nf.py`, `test_instancia_unica.py`, `test_reiniciar_versao.py` |
| **Aviso de envio em pílula (22/10, 2026.10.22)** | `painel.js`: `seguirEnvio`, `verEnvio`, `desenharEnvio` (pílula; erro vira pílula vermelha e `data-env-ver` abre o cartão); CSS `.env-pilula` e `#envios-andamento` no `index.html` | — |
| **Tela do robô v3 (22/10, 2026.10.22.3/.4)** | `app_ui/robo.js` (tudo com prefixo `rb`: `rbAbrir`, `rbRender`, `rbModelo`, `rbAgora`, `rbRegistro`, `rbGavetaPedido`, `rbChip`, `rbVigiar`); CSS `.rb-*` no `index.html`; `painel.js`: `trocarVista("log")` abre a janela; servidor: `ESTATICOS["/robo.js"]` | `test_tela_robo.py` |
| ~~Aba Robô etapa 1~~ (trocada pela tela v3) e usuário João (22/10, 2026.10.22.2) | `painel.js`: `desenharRobo`, `carregarRobo`, `enviarAgora`, `etapaDaRodada`, `caminhoDoPedido` (usa `ETAPAS_ENVIO` e `/api/envio`); CSS `.rb-*` e a seção `#v-robo` no `index.html`; servidor: `operadores_deste_pc`, `e_admin_aqui` | `test_aba_robo.py` |
| ~~**Catálogo de peças e designs (22/10)**~~ (apagado em 30/11/2026) | `Segundo Cérebro/6 Documentos/Designs/ferramenta-catalogo/` → `copiar_pecas.js` (copia as peças do modo demonstração), `gerar_catalogo.py` (dicionário `T` = textos de cada peça; `limpar` troca e-mail/telefone/CPF/CNPJ), `modelo_catalogo.html`; passo a passo em [[LEIA-ME (catálogo)]]; índice [[Designs]] | — |
| **Enviar/Receber todas + ação longa (27/10)** | `enviar_receber.py` → `rodar_aqui`, `EnviarReceber` (iniciar/status, mediana dos tempos); `app_servidor` → `enviar_receber_todas`, `rede_enviar_receber`, rotas `/api/enviar_receber` e `/rede/enviar_receber`; tela → `correio.js` `enviarReceberTodas`/`pintarSync`, `painel.js` `acaoLonga` (eventos `painel:acao-longa`), `api()` em `index.html`; CSS `.er-anel` | `test_enviar_receber.py` |
| **NF enviada x pedido + Concluir (27/10)** | `src/notas/nf_cobre.py` (`analisar`, `motivo_curto`); `app_servidor` → `nf_cobre`, `concluir_conversa`, `_alertas_nova_nota`; `correio.juntar(nova_nota)`; `envio_nf` → `MOVER_NF`, `mover_para_nf_enviada_no_outlook`; tela → `correio.js` `nfCobreHtml`, `concluirConversa` | `test_nf_cobre.py` |
| **Otimização: limpeza e compressão (27/10)** | `src/sistema/limpeza.py` (`limpar_cache_da_janela`, `aparar_registros`, `maiores_pastas`), chamado em `app_janela.main` (cache) e `app_servidor.main` (registros); `log_util` (2 cópias de 5 MB); gzip em `app_servidor.comprimir_se_vale` | `test_limpeza.py`, `test_compressao.py` |
| **Travas de teste novas (27/10)** | classe CSS que colide (`.av`): `testes/test_css_colisao.py`; CPF/CNPJ válido fora das listas: `testes/test_sem_documento_real.py` (lista `EXEMPLOS` e impressões `JA_EXISTIAM`) | os próprios |
| **Servidor: onde fica cada assunto (29/10)** | `Estado` = `app_servidor.py` (dados da Central, tratamento, fila) + 4 mixins: `estado_correio.py` (e-mails, busca, ações, NF dos e-mails), `estado_rede.py` (PC a PC, Máquinas), `estado_envio.py` (envio da NF, ligações, Enviar/Receber, robô), `estado_sistema.py` (versão, comandos, saúde, vigias). Os mixins perguntam o agente e o arquivo de versão por `self._agente()` e `self._caminho_versao()` (os testes trocam esses nomes no servidor) | `test_*` leem `app_servidor.py` + `estado_*.py` juntos |
| **Tela do e-mail: etapas do pedido (28/10, opção C)** | `app_ui/pecas/etapas.js` (`etapasSituacao`, `etapasModelo`, `etapasTelaHtml`) e `etapas.css`; `correio.js` → `resumoFixoHtml`, `desenharLeituraCorreio`; botões `data-pedir-dados`, `data-abrir-ficha`, `data-nf-concluir` | `test_resumo_fixo.py` (regras com Node), `test_telas.py` |
| **Filtro de vários hotéis e prioridade (03/11)** | `app_ui/pecas/filtro_hoteis.js` e `.css` (regras puras `fhNivel`, `fhContar`, `fhPassa`, `fhAgrupar`, `fhPorData`; tela `fhHtml`); `correio.js` → `itensDaTela`, `desenharPastas`; `index.html` → Notas fiscais (`passa`, `desenharFiltros`). Limites em `FH_ALTA`/`FH_MEDIA`. "Meus hotéis" e a ordem da data ficam no `localStorage` de cada PC |
| **Botão ⟳ recarregar (29/10)** | `app_ui/correio.js` → `enviarReceberTodas`, `pintarTopo` (o botão do rodapé e os de E-mails usam a mesma função); `app_ui/pecas/carregando.js` (`VOLTA_MS`, stand-by em `standbyMs`, `cgMiniK`); `src/emails/enviar_receber.py` (`LIMITE_TOTAL` 10 s, `_cortar`, `INTERVALO_MIN`) |
| **Reconhecer NF emitida/enviada (DESLIGADO em 29/10)** | `correio.js` → constante `RECONHECE_NF = false` (e `reconhece:` em `etapasModelo`). Ligada, o Painel mostra "NF na pasta", "NF enviada", o botão Concluir e o histórico x notas prontas. Fica desligada até o João definir a regra concreta: veja [[Regra para reconhecer NF emitida]] |
| **Barra de baixo em ícones (28/10)** | `index.html` → `<footer class="rodape-status">` e CSS "Barra de baixo só com ícones"; `robo.js` → `rbChip`; `correio.js` → `ol-contagem` | `test_telas.py` |
| **Teste de tela (27/10)** | `testes/test_telas.py` (sobe o demo numa porta livre e abre no Edge pelo Playwright; telas em `TELAS`, texto espremido em `ESPREMIDOS`); dependência em `requirements-dev.txt` | o próprio; pulado sem Playwright/Edge |
| **NF achadas nas pastas (27/10)** | `src/notas/nf_achadas.py` (`varrer`, `achadas_do_pedido`, `sem_envio_confirmado`); `app_servidor` → `iniciar_nf_achadas`, `_nf_achadas`, `opcoes_envio` (`sugestoes` + `avisos_nf`); tela → `painel.js` `abrirEnvioNF` (chips "Do Dropbox") | `test_nf_achadas.py` |
| **Botão de caixas com problema (27/10)** | `app_ui/pecas/caixas.js/.css`; `saude.presos_por_conta` e `tipo: "caixa"` em `saude.problemas`; `outlook_vivo.reiniciar`; `app_servidor` → `caixas_com_problema`, `reiniciar_outlook`, `rede_caixas`, `rede_reiniciar_outlook`; chamada em `index.html` (`caixasProblema`) | `test_caixas_com_problema.py` |
| **Tela de carregamento do K (27/10)** | `app_ui/pecas/carregando.js` (K vetorizado + escuta `painel:acao-longa`), `carregando.css`; `acaoLonga(..., {limiteMs})` em `painel.js`; `SEM_TELA_K` e a faixa em `index.html`; Enviar/Receber em `correio.js` | `test_enviar_receber.py` |
| **Categoria LIGAÇÃO no e-mail enviado (27/10)** | `app_servidor._kw_ligacao`; `envio_nf.pedir(ligacao=)`, `CATEGORIA_LIGACAO`, `aplicar_categoria_ligacao`, chamado em `enviar_pelo_outlook(ligacao=)` | `test_categoria_ligacao.py` |
| **Ligação (22/10, 2026.10.22.7)** | `src/emails/ligacoes.py` (aba `Ligacoes`, `dobrar`, `resumo`, `chave_do_enviado`); servidor: `_marcar_ligacao_do_envio`, `marcar_ligacao` (`/api/ligacao`), `_ligacoes_de_envios_falhos`, `resumo_ligacoes` (vai em `/api/estado`); espelho: `via_do_item`; tela: `alternarLigacao` e `#nf-lig` (`painel.js`), `cartaoLigacoes` (Visão geral), `tagsEmail`/`FILTROS_LISTA.ligacao`/`marcarLigacao` (`correio.js`), `pecaLigacao` (`pecas/etiqueta.js`) | `test_ligacoes.py` |
| **Itens Enviados 72 h (22/10, 2026.10.22.1)** | `espelho_emails.RECENTE_HORAS` e `VERSAO_ESTADO`; pesquisa: `buscar_outlook` + `_enviados_rapido` (`ENVIADOS_RAPIDO_SEGUNDOS`), `busca_outlook.buscar(pastas=)` | `test_enviados_72h.py` |

## Aba Agentes do Smith (só administrador)
| Quero mexer em… | Onde |
|---|---|
| Os **blocos e as ligações** do mapa, os caminhos e os quadros | `app_ui/agentes/mapa.json`: `N` (blocos), `E` (ligações), `FR` (quadros), `PROD` (caminho de produção), `FLOWS` (caminhos), `NOTAS`. O desenho da aba (React) fica em `app_react/src/telas/agentes/`. Espelho editável: `3 Mapa do projeto/Mapa do sistema.drawio` |
| **Quais agentes** aparecem na lista e como se chamam | `AG` em `app_ui/agentes/mapa.json` (o id é o nome do módulo em `src/`); as frases e cores do estado em `app_react/src/telas/agentes/estado.js` |
| O **estado ao vivo** (o que conta como ok, atenção, parado) | `src/painel/agentes_smith.py` → `estado` (limites: `COPIA_ATENCAO_MIN`, `COPIA_PARADA_MIN`) |
| **Qual arquivo da tela (08/11)** | lista e busca de e-mail → `correio_lista.js`; abrir e-mail, texto, anexo → `correio_leitura.js`; faixa e Enviar/Receber → `correio_faixa.js`; ficha e formulário → `correio_ficha.js`; ações e pastas → `correio_acoes.js`. Resumo e Visão geral → `painel_visao.js`; janela Enviar NF → `painel_enviar_nf.js`; Máquinas → `painel_maquinas.js`; relatórios → `painel_relatorios.js`. Carregar dados, prazos e busca → `telas_dados.js`; filtros, lista de pedidos, ficha → `telas_notas.js`; tema, ajuda, operador → `telas_janela.js`. Estilo → `estilo.css`. Arquivo `.js` novo: crie em `app_ui/` e ponha o `<script>` no `index.html` (o servidor entrega sozinho) |
| **Dado novo em `estado/` (08/11)** | declare em `src/sistema/armazem.py` (para que serve, se tem dado de hóspede, quanto tempo fica) e use `armazem.caminho("arquivo")`; depois rode `python ferramentas/mapa_dos_dados.py`. Quem viu o dado: `src/privacidade/acessos.py`; pedido do titular: `ferramentas/pedido_titular.py` |
| **Resumo do dia: cartões e gráficos (07/11)** | desenho e animação em `app_ui/pecas/resumo_dia.js` + `.css`; os números são calculados em `resumoDiaHtml()`, `app_ui/painel.js`; teste `testes/test_resumo_dia.py` |
| **O que falta para emitir a NF (30/10)** | `app_ui/pecas/regras_nf.js` (`faltaDados`, `faltaExtras`, validação de CPF/CNPJ/CEP; teste `testes/test_regras_nf.py`); texto da mensagem em `modeloPedirFalta`, `app_ui/painel.js` |
| **Rota nova da API (30/10)** | uma linha em `GET` ou `POST` de `src/painel/rotas_api.py` (endereço → função do `Estado`); HTTP, token e erros ficam em `criar_handler`, em `src/app_servidor.py` |
| **Quem pode ver** | `e_admin_aqui` em `src/app_servidor.py`; as rotas `/api/agentes/mapa` e `/api/agentes` ficam antes dos arquivos públicos (`ESTATICOS`) |
| O botão no menu e o quadro | `app_ui/index.html` (`#nav-agentes`, `#v-agentes`, `#agentes-quadro`) e `agentesQuadro` em `app_ui/painel.js` |
| Regras que seguram tudo | `testes/test_agentes_smith.py` (todo módulo de `src/` precisa de bloco no mapa) |

## Desempenho (medir antes de otimizar)
| Quero… | Onde |
|---|---|
| Ver quanto cada etapa demora | `/api/desempenho` (só o administrador) e os avisos `⏱️ Lento` em `logs/painel.log` e `logs/conferente.log`; nota [[Otimização e desempenho]] |
| Cronometrar uma etapa nova | `with desempenho.MEDIDOR.medir("nome.da.etapa", logger=logger):` (`src/painel/desempenho.py`); só o nome da etapa, nunca dado de hóspede |
| Mudar os limites de aviso | `LIMITE_LACO_S` (30 s) e `LIMITE_HTTP_S` (1 s) em `src/painel/desempenho.py` |
