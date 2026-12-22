---
tipo: documento
pasta: "6 Documentos"
pai: "[[00 Início]]"
prioridade: P1
tags: [cerebro/documentos, auditoria, desempenho]
---
# Auditoria do Painel Fiscal · 07/12/2026

> Pedido do João (07/12/2026): "verifica todo o projeto, todos os dados, todas as telas, design, a entrega de dados, a velocidade…
> quero deixar esse projeto 100% perfeito… me dê um passo a passo para a gente poder melhorar tudo".
> Este documento substitui as auditorias em página (24/10, 27/10, 28/10 e 07/11), que saíram na limpeza de 30/11. As notas
> delas continuam na tabela abaixo, para comparar.

## Em 1 minuto

**Nota geral em 19/12: 7,5 / 10** (era 8,3 em 07/12, 8,1 em 07/11, 6,8 em 27/10 e 6,6 em 24/10). O texto abaixo até "Plano passo a passo" é o retrato de 07/12; a tabela de notas e a seção "Atualização de 19/12" têm o retrato novo.

- **O que está bom:** a tela inteira é React, num desenho só (vidro verde e creme), com 1.048 testes passando e nenhum
  erro de checagem (ruff). Os PCs estão todos na mesma versão (`2026.12.07.6`, igual à `main`). A tela responde rápido:
  `/api/estado` e `/api/correio` saem em 0,05 a 0,1 s, e com "só o que mudou" caem de 200 KB para cerca de 1 KB.
- **O que mais atrapalha hoje:**
  1. **Erros repetidos que não querem dizer nada:** num PC sem Outlook, o guardião tenta abrir o Outlook o tempo todo:
     cerca de **7.000 avisos e 250 erros por semana** só no PC de casa. Isso esconde os erros de verdade.
  2. **Voltas lentas quando a leitura é pelo Google:** a volta do Painel leva em média 8,5 s, mas às vezes 38 a 68 s
     (no PC que ainda lê o Google). O relatório da Gerência já levou **112 s** para abrir na primeira vez.
  3. **Documentos e restos da tela antiga:** 26 arquivos ainda citavam a tela de antes (parte arrumada hoje).
  4. **Arquivos grandes demais no código:** `envio_nf.py` (1.296 linhas) e `app_servidor.py` (1.249) fazem coisas demais.

## Como foi medido

- **No PC de casa** (`DESKTOP-7J2E10S`, lê a planilha do Google, não o servidor central), em 07/12/2026: tempos do
  servidor do Painel (`/api/desempenho`), tamanho das respostas, registro (log) dos últimos 7 dias contado pelo
  **Registro de tudo** (só contagens e tipos de erro; nenhum texto de hóspede foi aberto), tamanho do código e da tela.
- **No escritório**, os números de 01/12/2026 do diário (volta de 46 s antes da leitura incremental, Central 27 s,
  `/api/estado` 2,7 s em 1.287 casos, abrir e-mail 9,8 s). Depois disso entraram a "leitura só do que mudou" e a
  resposta pronta no servidor; **medir de novo no PC principal** é o passo 2 do plano.
- O repositório inteiro: arquivos, tamanho por pasta, código sem uso, referências a coisas que não existem mais.

## Notas por área

| Área | 24/10 | 07/11 | 07/12 | 19/12 | Por quê (19/12) |
|---|---|---|---|---|---|
| Dados chegando (cópia, espelho, envio) | 8,5 | 8,5 | 8,5 | **8,5** | Sem mudança; não medi de novo a volta no escritório (passo 3) |
| Velocidade da tela | 6 | 8 | 8,5 | **8,5** | Sem mudança; pacote ainda ~395 KB (passos 7 e 8 abertos) |
| Velocidade do servidor (volta, relatórios) | 5 | 7 | 6,5 | **6,5** | Relatório sem espera (passo 5) feito, mas **não medido** no PC principal; volta pelo Google segue lenta |
| Erros e avisos | 6 | 7 | 6 | **6,5** | Passos 1 e 2 feitos (menos ruído), mas ainda sem contagem nova do Registro de tudo |
| Telas e design (UX) | 6 | 8,5 | 9 | **8,5** | Tela de Notas fiscais nova e ainda sem uso real; botão Entrar ficava mudo com senha autopreenchida; texto "movido para NF enviada" desatualizado |
| Entender o sistema (guia, ajuda) | 8 | 8 | 8,5 | **8** | Guia é de 07/12, anterior à emissão e ao NFS-e dentro do Painel; "?" por tela ainda falta |
| Código e organização | 5 | 8,5 | 8 | **7** | `app_servidor.py` melhorou (1.411 → 752), mas `envio_nf.py` (1.303), `conferente.py` (937) e `espelho_emails.py` (866) cresceram; `except Exception` largo em vários pontos |
| Testes | 8 | 9 | 9,5 | **9** | 1.245 testes e ruff limpo; um teste instável corrigido e outro parecido ainda aparece; CI não roda os testes de `nfse_automatico/` |
| Segurança e LGPD | 6 | 8 | 8 | **7,5** | Senha do certificado só na memória e cifrada na rede; rede entre PCs ainda sem cifra; emissão real depende de cada hotel |
| Entrega nos PCs | 7 | 8 | 9 | **8** | `main` à frente da última etiqueta (`2026.12.16.5`); Servidor RA atualiza sem etiqueta; NFS-e fora do git no Servidor RA |

Média simples de 19/12: **7,8**. A nota geral da auditoria, **7,5**, é mais dura que a média porque pesa os pontos que
ainda não foram medidos ou testados em uso real. Notas desta coluna são julgamento meu a partir do que está no código e
nos testes; só as de testes, tamanho de arquivo e etiqueta foram medidas hoje.

## O que encontrei, área por área

### 1. Erros e avisos (o que mais "suja" o Painel)
Contado no Registro de tudo, últimos 7 dias, PC de casa: **250 erros, 10.596 avisos, 11.852 linhas**, em só 21 tipos diferentes.

| Vezes | Parte do código | O que é |
|---|---|---|
| 4.527 + 2.265 | `conferente` | "Volta do conferente falhou / Outlook indisponível": o PC não tem Outlook aberto |
| 758 + 658 | `outlook_vivo` (Guardião do Outlook) | "Não consegui abrir o Outlook (o sistema não pode encontrar o arquivo)" e "Outlook fechado: abrindo…" |
| 250 (erros) | `outlook_vivo` | "Outlook não abriu com janela em N tentativas: paro de insistir por N min" |
| 447 | `envio_nf` | "Não consegui ler as contas do Outlook" |
| 429 + 429 + 377 + 431 | `app` (servidor do Painel) | "Lento: painel.atualizar / volta_completa / ler_central levou N s" |

**Leitura:** quase tudo é o mesmo problema: **um PC sem Outlook continua tentando usar o Outlook**. Nos PCs do escritório
isso aparece quando o Outlook fecha. O segundo grupo são os avisos de "lento", que se repetem a cada volta.

### 2. Velocidade
| O que | Médio | Pior (p95) | Máximo | Onde |
|---|---|---|---|---|
| Volta completa do Painel | 8,5 s | 38 s | 68 s | `app_servidor.py` → `Estado.atualizar` |
| Ler a Central (Google, PC de casa) | 5,3 s | 11 s | 37 s | `backend.ler_abas` |
| Relatório da Gerência (`/api/relatorio_semana`) | 56 s | — | **112 s** | `painel/relatorio_semana.py` → `ler` (primeira vez, sem cache) |
| Atividade da equipe | 1,6 s | 1 s | 61 s | `estado_rede.py` (laço) |
| `/api/estado` (o que a tela pede) | 0,09 s | 0,18 s | 0,45 s | resposta pronta + "só o que mudou" |
| `/api/correio` | 0,05 s | 0,09 s | 0,36 s | idem |
| Tela (JS + CSS) | 395 KB + 113 KB (130 KB comprimido) | | | `app_ui/v2/assets` |

### 3. Telas e design
- Todas as telas em React, num desenho só. Testes conferem letra mínima de 12 px, tela sem texto cortado e sem animação nos Agentes.
- **Notas fiscais** ainda é uma página reservada ("emissão automática em construção desde 07/11").
- Cada tela já tem "Como ler"; falta um **"?" por tela** que explique os botões daquela tela (hoje a Ajuda é uma só).

### 4. Código e organização
- 22.710 linhas de Python em `src/`, 7.484 linhas de React, 14.319 linhas de teste. Nenhum módulo Python sem uso
  (conferido: todos são importados ou chamados).
- **Grandes demais** (mais difícil de mexer sem quebrar): `emails/envio_nf.py` 1.296 linhas, `app_servidor.py` 1.249,
  `conferente.py` 920, `emails/espelho_emails.py` 864, `telas/CaixaEntrada.jsx` 482.
- **Nomes que sobraram do que já saiu:** ajustes `tela.k_standby_segundos` e `tela.k_trava_maxima_segundos` (o "K" saiu em 03/12).
- **Para decidir:** a pasta `docker/` (o servidor central roda sem Docker desde 24/11), o `apps_script/` (menu da planilha
  do Google, que deixou de ser a Central em 26/11), o `ATUALIZAR_PAINEL.bat` (leva o PC para a `main`, mas os PCs dos colegas
  estão nas ramificações `Bernardo`, `Christian` e `clara`).

### 5. Entender o sistema
- O **Guia do Painel Fiscal** ainda descrevia a tela de outubro (Prévia 5): refeito hoje, tela por tela e botão por botão.
- Vários documentos do cofre ainda citavam a tela antiga (`index.html`, `correio.js`, peças em `app_ui/pecas`): os principais arrumados hoje.

## O que já foi arrumado nesta auditoria (07/12/2026)

- **Apagado do cofre** (fica no histórico do git): o catálogo de fotos da tela antiga (6,6 MB, 64 fotos), as prévias de
  design antigas (1,9 MB) e o desenho vetorizado do "K". O cofre ficou ~8,5 MB mais leve.
- **Corrigido:** o nome `MiniK` (resto do K) virou `GiradorPequeno`; `COMECE_AQUI.md` ainda mandava trocar hotel no
  `hoteis.json` (saiu em 05/12): agora aponta para a planilha de divisão; notas `app_ui`, `Pastas e arquivos` e
  `O que não mexer` descrevem a tela em React; `Designs` sem as fotos.
- **Limpo neste PC:** 20 arquivos de registro vazios em `logs/`.
- **Refeito:** [[Guia do Painel Fiscal]], para quem usa.

## Plano passo a passo

Cada passo diz **o que**, **por quê**, **onde no código**, **o ganho** e **o risco**. Os marcados com 🔒 precisam do OK do João
antes (mexem nos 4 PCs, na rede ou em produção).

### Fase 1 · Menos erros (rápido, maior efeito)
1. ✅ **Feito em 07/12/2026.** **PC sem Outlook para de tentar usar o Outlook.**
   Onde: `src/emails/outlook_vivo.py` → `garantir()` (o `os.startfile("outlook.exe")` falha com WinError 2) e
   `src/conferente.py` (a volta). Fazer: se o Outlook não está instalado ou o PC é "só Painel" (`sem_outlook(cfg)`),
   marcar uma vez "sem Outlook neste PC" e não tentar de novo até reiniciar.
   Ganho: ~7.000 avisos e 250 erros a menos por semana no PC de casa; nos outros, o aviso fica só quando o Outlook
   fecha de verdade. Risco: baixo.
2. ✅ **Feito em 07/12/2026.** **Aviso de "lento" uma vez por hora, com o resumo.**
   Onde: `src/painel/desempenho.py` (o aviso "Lento: … levou N s" na medição e o `talvez_resumir`). Fazer: juntar numa linha por hora
   ("12 voltas lentas, a pior de 38 s, o tempo foi em ler_central"). Ganho: ~1.700 avisos a menos por semana. Risco: baixo.
3. **Medir de novo no PC principal** (só leitura) 🔒: abrir os Agentes → Registro de tudo e o `/api/desempenho` no PC do
   escritório, com a equipe trabalhando. É o número que vale para decidir a fase 2.
4. **Registro dos outros PCs no Registro de tudo** 🔒: hoje cada PC só vê o próprio log. Fazer: uma ação nova, assinada,
   na rede entre os PCs (`src/rede/rede_local.py`) que devolve só os grupos de erro (sem texto de hóspede). Risco: médio
   (segurança da rede); por isso só com OK.

### Fase 2 · Mais rápido, menos travamento
5. ✅ **Feito em 07/12/2026.** **Relatório da Gerência nunca faz o clique esperar.** Onde: `src/painel/relatorio_semana.py` → `ler()` (já tem
   `google.relatorio_semana_cache_segundos`). Fazer: o laço do servidor prepara o relatório em segundo plano; o clique
   só lê a memória (como a atividade faz desde 29/10). Ganho: de até 112 s para menos de 1 s. Risco: baixo.
6. **Todos os PCs que trabalham lendo o servidor central** 🔒. O PC de casa ainda lê o Google (volta de 8,5 s, picos de
   68 s); no servidor a leitura é "só o que mudou". Fazer só se o João quiser o PC de casa como PC de trabalho (precisa de VPN).
7. **Tela abre mais leve.** Onde: `app_react/src/App.jsx`. Fazer: carregar Gerência, Mail Analytics e Agentes só quando
   a pessoa abre (React `lazy`). Ganho: o pacote de abertura cai de ~395 KB para ~250 KB. Risco: baixo.
8. **Um relógio só na tela.** Onde: `app_react/src/dados/usePainel.js` (versão a cada 3 s, estado, correio),
   `useAtividade.js` (20 s), `Agentes.jsx` (15 s), `Registro.jsx` (20 s). Fazer: um "pulso" único que pergunta "mudou
   algo?" e só então busca. Ganho: menos pedidos e menos trabalho no PC fraco. Risco: baixo.
9. **Primeira carga menor.** `/api/estado` sai com ~420 KB na primeira vez (a fila inteira). Fazer: mandar o resumo
   primeiro e a fila completa só na tela que usa (Robô, ficha). Onde: `src/painel/rotas_api.py` → `_estado` (a rota
   `/api/estado`). Ganho: abrir o Painel mais rápido depois de reiniciar. Risco: médio.

### Fase 3 · Um painel fiscal completo (dados e relatórios)
10. **Tela Notas fiscais de verdade:** a emissão automática (NFS-e). O programa de teste da NFS-e está guardado na cópia
    das ramificações (`Documents\Painel Fiscal - copias\ramos-apagados-2026-12-07.bundle`, ramificação `NFS-EaUTOMATIC`). 🔒
11. **Histórico por hotel e por mês:** quantas NF por hotel, tempo médio entre o pedido e a NF, quem emitiu. Hoje a
    Gerência mostra a semana e o mês pelo Mail Analytics; falta o histórico do próprio Painel (precisa decidir onde guardar,
    porque o Painel não acumula histórico por regra: [[Mapa dos dados]]).
12. **Relatório do mês em PDF/e-mail**, igual ao do dia (o envio automático já existe na Gerência).

### Fase 4 · Código de projeto de verdade
13. **Partir os arquivos grandes**, sem mudar o que fazem: `envio_nf.py` (pedido, conferência, envio, fila),
    `app_servidor.py` (rotas para `painel/rotas_api.py`), `conferente.py`, `CaixaEntrada.jsx` (lista, filtros, faixa de
    comandos). Um por vez, com os testes de rede. Risco: médio.
14. **Decidir e apagar o que não se usa:** `docker/`, `apps_script/`, `ATUALIZAR_PAINEL.bat` 🔒.
15. **Só a `main`**: passar os PCs `Bernardo`, `Christian` e `clara` para a `main` e apagar essas ramificações 🔒.
16. **Renomear os ajustes do "K"** (`tela.k_*` para `tela.carregando_*`), lendo o nome antigo por um tempo. Risco: baixo.

### Fase 5 · Quem usa entende sozinho
17. **"?" em cada tela**, abrindo a parte do Guia daquela tela (hoje a Ajuda é uma só para tudo).
18. **Mover para `4 Histórico/`** os documentos que contam como era (Plano de reestruturação, as seções riscadas do Padrão de
    design, Memória do Claude migrada), para o cofre mostrar só o que vale hoje.

## Feito depois da auditoria (07/12/2026, ramificação Home)
- **Passo 1:** `outlook_vivo.instalado()` olha o registro do Windows; sem Outlook, o guardião não liga, `garantir()` devolve False
  calado e `aplicativo()` levanta `SemOutlook`, que o conferente e o Painel não registram como aviso (uma linha só, ao ligar).
- **Passo 2:** aviso de "lento" e a linha "onde foi o tempo" no máximo 1 por hora por etapa (ajuste `saude.aviso_lento_a_cada_segundos`
  de 60 para 3600), contando as vezes caladas e a pior ("mais 12 vezes lentas, a pior de 38 s").
- **Passo 5:** `relatorio_semana.aquecer` numa linha própria do servidor deixa a planilha lida; o clique usa `ler_sem_esperar`
  (cópia vencida responde na hora e relê por trás); faltando um agente, relê por trás e a tela pede de novo em 15 s. A Gerência
  mostra "lidos há N min" / "atualizando os números…".
- Chega aos PCs na próxima entrega (juntar `Home` na `main` + etiqueta, com o OK do João).

## Atualização de 19/12/2026 (passo 13 e arrumações)

Nota da auditoria seguinte (dezembro): **7,5 / 10**, mais dura que a de 07/12 (8,3) porque olhou o código por dentro, não só
as telas. Desde então:

- ✅ **Passo 13 em andamento: `app_servidor.py` caiu de 1.411 para 752 linhas**, sem mudar o que faz. Saíram, um por vez e com
  os testes rodando: arquivos da tela (`painel/tela_estatica.py`), identidade do PC (`identidade_pc.py`), cache em disco
  (`cache_estado.py`), laço de fundo (`laco_fundo.py`), rotas de NFS-e (`rotas_nfse.py`) e quatro blocos do `Estado`
  (`estado_relatorio.py`, `estado_cadastro.py`, `estado_pedidos.py`, `estado_painel.py`). No `do_GET`, 6 cópias do mesmo
  bloco viraram um método só (`_bytes`).
- **Falta no passo 13:** `Estado.atualizar`, `_abas` e o cache (o miolo da volta; só mexer com teste real no Servidor RA,
  fora do horário de trabalho), `envio_nf.py` (1.303 linhas), `conferente.py` (937), `espelho_emails.py` (866) e
  `CaixaEntrada.jsx` (486).
- ✅ **Teste instável corrigido** (`0a51d0e`): o servidor lê o corpo pequeno antes de recusar com 403, o que fazia o teste de
  token falhar às vezes no Windows. Ainda há um parecido no teste da tela do NFS-e (`test_sem_o_codigo_da_pagina…`), visto 1 vez.
- ✅ **Projeto NFS-E AUTOMATIC dentro do Painel** (`nfse_automatico/`, `eb69a61`): a emissão passou a usar essa pasta no
  Servidor RA; o teste de segredos libera só o certificado público da cadeia TLS (`f26b1a2`). O CI ainda **não** roda os
  testes dessa pasta.
- ✅ **Notas fiscais deixou de ser página reservada** (passo 10): a emissão roda pelo Painel; Casa Blanca ficou sem inscrição
  municipal depois da recusa E0120 do governo (`3a69fd9`). Falta confirmar com uma emissão real.
- ✅ **Outlook:** "Concluir" e "Tirar da caixa de entrada" não movem mais o e-mail para "NF enviada" (`f2eb2a8`, chave
  `MOVER_NO_OUTLOOK`). A mensagem da tela ainda diz "movido para NF enviada" (precisa refazer a tela).
- ✅ **Script de reinício** não dá mais falso alarme no Servidor RA (`0ac55d4`).
- **Testes:** 1.245 passando (eram 1.048); ruff sem erro. **Última etiqueta:** `2026.12.16.5`; a `main` está à frente dela.
- **Ainda aberto do plano original:** passos 3, 4, 6, 7, 8, 9, 11, 12, 14, 15, 17 e 18. O passo 16 (nomes `tela.k_*`) segue em
  `src/sistema/ajustes_tabela.py`. Os atalhos 🔒 continuam precisando do OK do João.

## Atualização de 21/12/2026 (aba Notas fiscais e queda de internet/luz)

Pedido do João: deixar a aba Notas fiscais mais simples e responsiva, só com pedidos de formulário, e fazer o Painel aguentar queda de
internet, falta de luz, PC lento ou travado. Feito na ramificação de trabalho, **ainda não publicado**:

- **Só formulário:** saiu a lista "Solicitações por e-mail" da aba Pendentes (o código de leitura continua no Painel, desligado da tela).
- **Rolagem:** a nota da direita (conferência) tem altura máxima e rola dentro dela; a barra de andamento e "Emitir conferidas" ficam fixas
  no topo da lista. Medido com nota alta de teste: painel fica entre 92 e 760 px numa janela de 900 px, acima da barra de baixo.
- **Largura:** a lista estourava a largura no celular/janela estreita (grades sem `minmax(0, 1fr)`); corrigido. Fotos em 1440, 1100 e 390 px.
- **Animação:** entrada em cascata (até 10 linhas), resposta suave ao mouse, tudo desligado com "reduzir movimento".
- **Queda de internet / Painel travado:** a lista fica na tela com aviso "a lista é a das HH:MM"; nova tentativa em 5, 10, 20, 40 s e depois 1 min;
  volta a tentar na hora quando a internet volta ou a janela é reaberta; leitura limitada a 45 s e uma por vez; primeira leitura lenta mostra "Tentar de novo".
- **Falta de luz / F5:** já valia (notas conferidas e rascunhos ficam no navegador por 3 dias, `persistencia.js`); nada mudou.
- **Medição no Servidor RA (21/12, 4,4 h desde as 16:54, só leitura):** volta completa média 5,1 s / p95 8 s / pior 83 s (789 voltas); `ler_central`
  média 0,85 s / pior 37 s; `GET /api/estado` média 0,44 s / p95 2,3 s / pior 10,5 s em 5.399 pedidos, com ~165 lentos por hora, inclusive à noite;
  `GET /api/correio` média 0,13 s. Ruído do log: 328 linhas em 24 h (1 erro, 89 avisos, todos "lento"), contra ~10 mil avisos por semana em 07/12.
- **Causa achada (cache da lista de pedidos):** a volta preparava a lista de 60 dias (`app_servidor.py`), a tela pede 30 (`usePainel.js`) e o cache
  só guardava um período: toda volta trocava o cache e o próximo pedido da tela refazia o cálculo. Corrigido (um resultado por período, até 4) com
  teste `testes/test_fila_pronta_por_periodo.py`. **Falta medir o ganho com dados reais depois de publicar.**
- **Central (`C:\ServidorCentral\central.sqlite`):** 62 MB mais 33 MB de arquivo de escrita (WAL), 102 mil linhas. Maiores abas: Log de Envios (35,6 mil linhas,
  13,5 MB), Tratamento (35,3 mil, 7,5 MB), Envios_NF_Anexos (3,6 MB), Atividade_Robo (17,7 mil, 3,1 MB). Crescem sem limite: precisa de regra de poda.
- **PCs (21:30):** os 4 PCs de trabalho e o de Camila na versão `ac2e13d`, Outlook aberto. Ingrid (`DESKTOP-EGTM86R`, visto em 03/12, versão `03928b2`) e PC de casa
  (`DESKTOP-7J2E10S`, 26/11, `c3bc591`) estão parados e velhos.
- **Não medido:** leitura do Outlook em cada PC (o Servidor RA não tem Outlook e não se abre o do chefe); precisa do `/api/desempenho` do PC do João.
- **Teste novo:** `testes/test_tela_notas_pendentes.py` (3 testes, hóspedes inventados).
- **Ainda não coberto:** a tela de emissão em si cair no meio de uma emissão (já tem o "não sei se saiu"), PC que demora para voltar depois de reiniciar
  (a tela de emissão fica desligada e exige a senha, ADR-17), e o Painel principal sem rede (só a Notas foi tratada).

## Ordem que eu sugiro
1, 2 e 5 primeiro (menos erros e o relatório sem espera, risco baixo), depois 3 (medir no escritório), 7 e 8 (tela mais
leve), 13 aos poucos. O que tem 🔒 só com o OK do João na hora.

Voltar: [[00 Início]] · [[Otimização e desempenho]] · [[Guia do Painel Fiscal]]
