---
tipo: guia
pasta: "0 Comece aqui"
atualizado: 2026-12-24
tags: [cerebro/inicio]
---
# Segundo Cérebro — Projeto Notas Fiscais

> A memória do projeto: o João tem as ideias, o Claude programa, os dois leem e escrevem aqui.
> Fica dentro do repositório `Kaereze/Agente-Smith` (todas as branches) e chega a qualquer PC pelo clone. Cores: [[Legenda de cores]].

## Ordem de leitura (Claude: sempre nesta ordem)
0. **[[Manual do Claude (receitas)]]** (receitas com comandos exatos) e **[[Armadilhas conhecidas]]** (o que já deu errado). Preferências e memória do Claude: [[Preferências do João]] e [[Memória do Claude (migrada)]].
1. **Esta página** → onde paramos.
2. [[Hierarquia de prioridades]] → o que vence quando duas coisas brigam.
3. [[O que não mexer]] e [[Credenciais]] → proibições e onde ficam as chaves (nunca o valor).
4. [[Onde mexer]] → a tarefa aponta o arquivo e a função. **Só então** abrir o código.
5. Ao terminar: [[Como entregar]] e atualizar o cofre ([[Como usar este cérebro]]).
6. Emissão de NFS-e (projeto separado): documentos dele em [[00 Início (NFS-e)]].

## Onde paramos (24/12/2026)
- **24/12, PC de casa:** o desenho aprovado da conferência e o "Emitir conferidas" em toda a aba estão na `Home` e no GitHub, para continuar no PC da empresa (`git fetch`, mudar para a `Home`, `git pull`). Não está na `main`. Falta conferir com pedidos reais. Ver [[2026-12-24]].

## Antes (23/12/2026)
- **23/12, PC de casa:** `Home` atualizada com tudo o que o João fez na empresa em 22/12. Os colegas estão emitindo notas pelo Painel: o trabalho de casa fica na `Home` e vai para a `main` **só no fim do dia, uma vez**. Passos em [[Como entregar]]. Ver [[2026-12-23]].

## Antes (22/12/2026)
- **22/12, empresa:** desenho novo entregue aos PCs (etiqueta `2026.12.22`), com a lateral sem piscar e o alfinete no lugar da estrela; depois, fichas de 9 hotéis conferidas com nota real (`2026.12.22.1` e `.2`). Duas correções das quedas do servidor central estão na `main` sem etiqueta: os PCs não precisam delas.
- **22/12, PC de casa:** aba Notas fiscais com o desenho novo (pedidos por hotel, filtros de agente e região, conferência reorganizada, da tela grande ao celular), aprovado pelo João no artifact. Ver [[2026-12-22]] e [[ADR-26 Pedidos de nota separados por hotel, com conferência nova]].

## Antes (21/12/2026)
- **21/12, PC de casa:** a aba Notas fiscais abre em casa para mexer no desenho, com dados inventados (`EDITAR_TELA_EM_CASA.bat`, ver [[Painel em casa]]). Enviado ao GitHub em 22/12, junto com o desenho novo. Ver [[2026-12-21]].

## Antes (12/12/2026)
- **12/12, mudança de PC:** o João passou a programar pelo **Servidor RA**. Painel enviado ao GitHub e pedido de atualização para lá; o projeto NFS-e de lá precisa de `git pull`. Ver [[2026-12-12]].
- **12/12, por último:** botão **Ver como fica a nota**, pré-visualização sem valor fiscal ([[ADR-21 Pré-visualização da nota antes de emitir]]). No PC do João; **não enviada** ao GitHub nem ao Servidor RA.
- **12/12, depois:** a emissão ganhou o conferente com a prévia da nota ([[ADR-19 Todo print passa por um conferente com a prévia da nota]]). No PC do João; **não enviada** ao GitHub nem ao Servidor RA. Falta o João ver com uma reserva real.
- **12/12:** a aba Notas fiscais virou tela do próprio Painel, com histórico das notas emitidas ([[ADR-18 Notas fiscais vira tela do próprio Painel, com histórico]]). Aplicada no PC do João; **não enviada** ao GitHub. Ver [[2026-12-12]].

## Antes (30/11/2026)
- **30/11:** visibilidade do Painel (Leis da UX e Nielsen) enviada ao GitHub **sem etiqueta** e aplicada só no PC onde foi feita. Falta conferir com dados reais e decidir a etiqueta para os outros PCs. Ver [[2026-11-30]].

## Antes (05/11/2026)
- **05/11:** Fase 1 do [[Plano até dezembro]] feita e enviada ao GitHub **sem etiqueta** (código único na rede entre PCs e validade de 30 s, limites de rede, `nf_achadas.json` enxuto, medição de volta lenta, cache só com tipos conhecidos, Actions fixadas, Dependabot). Ver [[2026-11-05]]. A etiqueta `2026.11.03.3` agora leva também isso: **criar só quando o João disser e sem mexer no PC do Afonso**. Mesmo dia: Fase 2 em código (conteúdo cifrado entre os PCs, `EXIGIR_CIFRA` desligado até os 4 subirem). Os 4 PCs precisam subir juntos.

## Antes (04/11/2026)
- **04/11:** `ajustes.json` pronto e testado (177 ajustes, só no PC do administrador): [[Ajustes (ajustes.json)]], ver [[2026-11-04]]. Entra na 2026.11.03.3 junto com o filtro de hotéis e a correção do Guardião. **PODE SUBIR dado em 04/11**, mas o João pediu para não mexer no PC do Afonso (ele estava usando): o código foi para `main` e as 3 branches (commit `903beb7`) **sem a etiqueta** `2026.11.03.3`, então nenhum PC se atualiza sozinho (a atualização automática só vai até a última etiqueta). **Falta criar a etiqueta** quando o Afonso terminar, ou o João atualizar o PC dele pelo botão do Painel. Aberto: servidor do Painel não liga no notebook do Afonso; contagem da Clara.

## Antes (28/10/2026)
- **Painel e PCs:** versão `2026.10.29` (fluidez: envio e Monitoramento respondem na hora, mapa mais leve: [[Otimização e desempenho]]); antes, o medidor de desempenho (2026.10.28.3) e a aba **Agentes do Smith** (2026.10.28.2). A **Auditoria** está em 6,8/10 e tem a revisão de segurança e LGPD; o caminho até dezembro está em **[[Plano até dezembro]]**. Nada da Fase 1 começou: aguarda o OK do João.
- **Cofre:** passou a se chamar **Segundo Cérebro (Agente Smith)** ([[ADR-10 O cofre se chama Segundo Cérebro (Agente Smith)]]). Novidades: [[Incidentes]] (4 notas), uma nota por decisão ([[Decisões]]), [[Guia para quem chegou agora]] e a LGPD atualizada ([[Dados de hóspedes (LGPD)]]).
- **27/10 (um dia cheio):** tela de carregamento com a logo K, Enviar/Receber todas, botão de caixas com problema, Ligar/Pausar o robô, NF achadas nas pastas (CPF/CNPJ), Concluir e Tirar da caixa de entrada. Ver [[2026-10-27]] e [[2026-10-28]].
- **Pendente do João:** os 3 primeiros itens de segurança (OK), conta do Supabase, os e-mails presos do Cristian, o teste do aviso de endereços do Outlook.

## Antes (23/10/2026)
- 23/10: **cópia rápida dos formulários no ar** (2026.10.23.1): pedido no Painel em ~10-20 s. Nova direção: sistema de controle do financeiro
  ([[Marcos do projeto]]). Na fila de hoje: revisão geral do design, CPF mascarado, tarefas automáticas no Painel,
  cronograma até dezembro com o plano do Supabase. Ver [[2026-10-23]].

## Antes (22/10/2026)
- 22/10 (noite): **todos os designs no cofre**: [[Designs]] (prévia de cada um, link para abrir, o que o João escolheu e
  em que versão entrou), o catálogo de peças (a página e a ferramenta saíram em 30/11/2026) e o catálogo antigo
  em fotos. Pendente do João: medir o atraso do Drive (cópia rápida, opção A).
- 22/10 (tarde): **marcar ligação** no ar (2026.10.22.7): botão Ligação no envio, etiqueta e filtro em Itens Enviados,
  cartão na Visão geral; e a pasta **Itens Enviados voltou a listar** (vazia desde 11/10). Antes: barra de rolagem da
  lateral (2026.10.22.6). Pedidos do João para depois: desenhos de cada animação do projeto, por página; medir o atraso
  do Drive para a cópia rápida (pedidos em 10-20 s, opção A). Ver [[2026-10-22]].
- 22/10 (fim da manhã): **tela do robô v3** no ar (2026.10.22.4): janela grande no lugar da aba Robô e da tela de Log. Falta "Ligar" e "Pausar" (só João). Ver [[2026-10-22]].
- 22/10 (manhã): **Itens Enviados com 72 h** (2026.10.22.1) e **aba Robô etapa 1** + usuário João só no PC dele (2026.10.22.2). Falta o chip em segundo plano e o "Ver registro". Ver [[2026-10-22]].
- 22/10: **aviso de envio em pílula** no ar (2026.10.22, `f070aa6`); notas e apresentação enviadas ao GitHub para o PC de casa. Ver [[2026-10-22]].
- 21/10: versões 2026.10.21 a **2026.10.21.5** nos 4 PCs: etiquetas e resumo fixo do hóspede, aviso de pedido repetido,
  tela que não trava (fila do servidor 128, F5), "NF emitida" respeita o nº da estada, janelas por cima no cinza com
  animação nova. **Documentação oficial** em PDF e PowerPoint: [[Apresentação do projeto]]. Ver [[2026-10-21]].
- 21/10 (fim do dia): **velocidade no ar nos 4 PCs (2026.10.21.6, `3f43103`)** (envio direto pela rede,
  e-mail novo e NF do Dropbox na hora, tela só com o que mudou, documentação sem reiniciar + 2 riscos antigos de e-mail
  duplicado consertados). PDF da apresentação com a seção 11 "Velocidade: antes e depois". Ver [[2026-10-21]].
- 20/10: **Prévia 5 no Painel** (Outlook escuro, e-mail e formulário idênticos ao Outlook, pesquisa instantânea, envio sem espera). Como usar: [[Guia do Painel Fiscal]]. Falta o OK do João para o índice local e o envio direto pela rede ([[Ideias e pendências]]).
- 20/10: decisões de LGPD feitas (recomendação do Claude): saída da cópia gira em 5 MB, simulações velhas apagadas, espaço temporário limpo. Achado: log disputado (14 mil "Logging error"), conserto proposto em [[Ideias e pendências]]. Ver [[2026-10-20]].
- 19/10: travas de empresa no repositório: testes automáticos no GitHub a cada push, pre-commit que barra credenciais e `estado/`, guarda do git no Claude Code e README novo. Depois: manual [[Se o robô parar]], [[Dados de hóspedes (LGPD)]] (dados reais tirados do repositório; 6 decisões esperam o João), CHANGELOG com versões por data e ruff. Ver [[2026-10-19]].
- 15/10: robô copia e envia **a cada 10 min**, marca TRUE também na planilha do hotel, **junta as planilhas do formulário
  antigo e do novo** e manda o e-mail **pelo PC dono da caixa do hotel** (nunca mais pela caixa do Ondina). Versão `68b0539`
  nos 4 PCs. Ver [[2026-10-15]].
- GitHub e PC do trabalho na mesma versão (4 branches iguais). Painel e robô no ar.
- Modo casa pronto ([[Painel em casa]]); falta o João criar a chave de casa.
- 13/10: Guardião do Outlook nos 4 PCs; Dia do administrador concluído (busca ao vivo entre os 4 PCs funcionando).
- Commit do PC de casa (`1dbdac4`, conserto do modo demonstração) ainda **não enviado**: vai para a branch `casa`, o Claude revisa e junta.
- O que fazer a seguir e o que espera decisão: **[[Ideias e pendências]]** (lista única).

## As pastas do cofre
> [!cat-inicio] 0 Comece aqui
> [[00 Início]] · [[Como usar este cérebro]] · [[Legenda de cores]] · [[Guia para quem chegou agora]]

> [!cat-regras] 1 Regras — o que vence e o que não se mexe
> [[Hierarquia de prioridades]] · [[O que não mexer]] · [[Credenciais]] · [[Padrão de design]] · [[Preferências do João]] · [[Memória do Claude (migrada)]]

> [!cat-trabalho] 2 Como trabalhar — passo a passo
> [[Manual do Claude (receitas)]] · [[Armadilhas conhecidas]] · [[Onde mexer]] · [[Como entregar]] · [[Painel em casa]] · [[Dia do administrador]]

> [!cat-mapa] 3 Mapa do projeto — como o sistema é
> [[Visão geral do projeto]] · [[Mapa visual do sistema]] · [[Pastas e arquivos]] (+ uma nota por pasta) · [[Planilhas e abas]] · [[API do Painel]] · [[Pessoas e PCs]] · [[Glossário]]

> [!cat-historico] 4 Histórico — por que é assim
> [[Marcos do projeto]] · [[Decisões]] (+ uma nota por decisão) · [[Incidentes]] · [[Problemas resolvidos]] · `Diário/` (um arquivo por dia)

> [!cat-andamento] 5 Em andamento
> [[Plano até dezembro]] · [[Ideias e pendências]]

> [!cat-docs] 6 Documentos — guias longos
> **[[Apresentação do projeto]]** (PDF + PowerPoint) · **[[Auditoria do Painel]]** (notas, achados e o plano passo a passo, 07/12/2026) · **[[Designs]]** (o registro de cada design escolhido) · **[[Guia do Painel Fiscal]]** (cada tela) · **[[Se o robô parar]]** (manual de incidentes) · [[Dados de hóspedes (LGPD)]] · [[README técnico]] · [[Instalação e pendências]] · [[Exemplos de e-mail]]
