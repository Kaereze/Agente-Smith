---
tipo: documento
pasta: "6 Documentos"
pai: "[[00 Início]]"
prioridade: P2
tags: [cerebro/documentos, painel, guia]
---
# Guia do Painel Fiscal

> Para a equipe (João, Clara, Cristian, Bernardo, Camila) e para quem chegar depois. Como cada tela funciona **hoje**
> (tela em React, vidro verde e creme, desde 27/11/2026; refeito em 07/12/2026). Dentro do Painel, a tecla **?** abre a
> Ajuda com os nomes e os atalhos.

## O que é o Painel
O Painel é o **espelho do Outlook dos 4 PCs** e o **controle dos pedidos de nota fiscal**. Ele mostra os e-mails das caixas
dos hotéis e os pedidos que chegam pelos formulários, e deixa responder, enviar a NF e encaminhar **pela caixa do próprio
hotel, no PC dono dela**. Ele não guarda histórico próprio: quem guarda é o Outlook e a planilha de cada hotel.
Por trás, em Python, ficam o robô (copia os pedidos e manda ao hotel), o conferente (confere as NF no Outlook) e o servidor
central (onde os PCs trocam os dados).

## A moldura (o que aparece em toda tela)

| Parte | Onde | O que faz |
|---|---|---|
| **Cápsula** | Barra da esquerda | Um círculo por tela: Visão geral, Caixa de entrada (com o número de não lidos), Notas fiscais, Robô; depois Monitoramento e Agentes do Smith (só administrador) e Gerência. A tela aberta fica no círculo claro |
| **Avatar** | Embaixo da cápsula | Abre **Quem está neste PC**: trocar o operador (pede confirmação), o tema (Sistema, Claro, Escuro), o tamanho da tela, a Ajuda e **Fechar o Painel** (o X da janela só esconde) |
| **Pesquisa** | Topo | Procura hóspede, CPF/CNPJ, número da NF ou uma frase **nos 4 PCs**. Ctrl+K ou Ctrl+E levam até ela. Guarda as buscas das últimas 24 h só neste PC, sem CPF/CNPJ |
| **Sino** | Topo, à direita | Os avisos do sistema (Outlook parado, PC desligado, robô atrasado), cada um com **Como resolver** |
| **Caixas com problema** | Topo (só aparece quando há) | Caixa que não envia nem recebe: mostra os e-mails presos e **Reiniciar o Outlook de X** (sempre com confirmação) |
| **Rodapé** | Embaixo, em pílula | A situação geral, o robô (abre o Robô), os PCs (abre o Monitoramento), a hora da Central, **Recarregar** (relê a planilha e pede o Enviar/Receber aos PCs), o tema e a ajuda |

## Visão geral
O resumo do dia em perguntas. Cada bloco responde uma pergunta, com a resposta escrita antes do gráfico e um "como ler".

| Bloco | O que mostra | O que dá para fazer |
|---|---|---|
| Hoje em uma frase | Pedidos que chegaram, NF enviadas, pedidos esperando, hóspedes sem resposta há mais de 2 dias, comparado com ontem | Passe o mouse num número para destacar |
| Ritmo da semana | Pedidos dos formulários × e-mails recebidos, nos últimos 8 dias úteis | Passe o mouse (ou as setas ← →) num dia: aparece o resultado daquele dia e a diferença para o anterior |
| Pedidos esperando | Por que os pedidos ainda estão abertos (motivos, em rosca) | Passe o mouse numa cor ou num motivo da lista: os dois se destacam juntos |
| Equipe | Com quem estão os e-mails da caixa | — |
| Robô e PCs | Quantos PCs estão ligados, o robô e os pedidos esperando para ir ao hotel | Cada PC numa pílula (verde = ligado) |
| O que precisa de atenção | Hóspedes sem resposta, NF prontas, pedidos que não foram ao hotel | **Ver os e-mails**, **Ver na caixa**, **Enviar pendentes** |

## Caixa de entrada
O mesmo jeito do Outlook: **pastas** à esquerda, **lista** no meio, **e-mail aberto** à direita.
As colunas **se arrastam para o lado** (passe o mouse entre elas e arraste a linha verde; dois cliques voltam ao normal).

**Em cima da lista**
- **Classificador:** Todas · Não lidos · Urgência · Formulários · Enviados (72 h), com a contagem de cada um.
- **Filtros:** hotéis (marque vários; "Meus hotéis" fica guardado neste PC), **atraso** (Atrasados 48 h+, Atenção 72 h+),
  **agente** e a **ordem** (mais novo, mais antigo, prioridade do hotel).
- Cada e-mail mostra o remetente, o assunto, a hora, o hotel e etiquetas (Sem NF, Falta dado, NF pronta, Correção,
  Urgente, Formulário, atraso).

**Faixa de comandos** (abas Página Inicial · Enviar/Receber · Exibir)

| Botão | O que faz | Tecla |
|---|---|---|
| Responder | Abre a resposta dentro do e-mail | Ctrl+R |
| Responder a todos | Igual, para todos | — |
| Encaminhar | Encaminha pela caixa do hotel | Ctrl+F |
| Não lido/Lido | Marca para a equipe toda | Ctrl+U / Ctrl+Q |
| Sinalizar | Marca como urgente (fica no Outlook do PC dono) | Insert |
| Excluir | Some na hora, com **Desfazer** por 10 s | Delete ou Ctrl+D |
| Novo e-mail | Você escolhe a caixa do hotel que envia | Ctrl+N |
| **Enviar NF** | Responde ao hóspede já com a nota | Ctrl+Shift+R |
| Enviar/Receber todas | Pede aos PCs o Enviar/Receber do Outlook | F9 |
| Exibir → Esconder as pastas / Larguras de volta ao normal | Mais espaço para o e-mail | Alt+F1 |

**O e-mail aberto:** a ficha do pedido no topo (etapas, o que o robô conferiu), o texto inteiro, os anexos (abrem ali
mesmo; setas trocam de anexo) e o menu **⋯** (ou o botão direito na lista): lido, urgência, tirar da caixa de entrada,
marcar ligação.

**Formulário:** quando chega um formulário, abre a **Ficha do hóspede**: cada campo com **Copiar**, a situação do pedido,
o que o Painel conferiu, os outros pedidos dele(a), **Copiar tudo para a emissão**, **Pedir o que falta** e **Enviar NF**.

**Escrever e enviar**
- Arraste o PDF (ou XML) da nota para a área tracejada, ou escolha uma sugestão do Dropbox. O assunto vira "NF 1234 - NOME".
- Antes de enviar, o Painel **abre a nota e confere** CPF/CNPJ, valor e nome com o pedido. Se algo não bate, avisa e
  você decide (**Conferi, pode enviar** ou **Voltar e corrigir**).
- **Ligação** (Alt+L): marque quando o hóspede pediu por telefone (só conta no Painel).
- **Respostas prontas** e **Assinatura** de cada agente.
- **Ctrl+Enter** envia. **Enviou com a NF, o e-mail sai da Caixa de Entrada** e vai para a pasta "NF enviada" (com
  Desfazer por 10 s); se o envio falhar, ele volta e aparece "Não enviou · Ver" com **Escrever de novo**.

## Notas fiscais
Emissão de NFS-e, só nos PCs liberados e com o certificado ligado. Embaixo: **Pendentes**, **Histórico** e **Enviar**. (22/12/2026)

| Parte | O que mostra / faz |
|---|---|
| Pendentes | Os pedidos do formulário sem nota, num quadro por hotel, na ordem da Caixa de entrada |
| Coluna da esquerda | Filtro por **agente** e por **região**; clique num hotel para ver só ele, na estrela para fixar |
| Quadro do hotel | Município de prestação e CNPJ (um clique copia), agente, região e **Dados do hotel** |
| Nova nota fiscal | Nota de quem não preencheu o formulário (por telefone, por exemplo). Pergunta de qual hotel é |
| Conferir | O que o hóspede pediu ao lado do que vai na nota. O valor vem do print ou digitado |
| Emitir | Só depois de Conferir, com uma janela de confirmação. **Emitir conferidas** manda todas, uma de cada vez |

## Robô
O que o robô (cópia dos formulários e envio ao hotel) está fazendo. Abas **Agora** e **Registro**.

| Parte | O que mostra / faz |
|---|---|
| Ligado / Pausado | A situação do envio automático. **Pausar o robô** pede um segundo clique (só o João) |
| Avisos | O que está atrapalhando o robô, cada um com **Como resolver** e **Copiar instruções** |
| Faixa vermelha | Pedidos sem envio ao hotel há mais de 2 h, por hotel, com **Enviar agora** |
| Fila | O que espera para ir ao hotel; cada pedido com 4 etapas (recebido, enviado ao hotel, NF emitida, NF enviada) |
| Hoje / Rodadas | Quanto saiu hoje e quando o robô rodou |
| Registro | Tudo o que o robô e os PCs fizeram, com filtro (entradas, saídas, avisos) e busca |

## Monitoramento (só administrador)
Um cartão por PC: se está **no ar** (e quando foi visto), se o Painel está aberto e em que tela, as caixas de hotel e os
e-mails, a parte dos e-mails da equipe, a última conferência, o que fez por último e se está na **mesma versão**.
- **Atualizar este PC** / **Atualizar todos os PCs**: leva o PC ao último código (mostra "Pedido enviado…", "Atualizado"
  ou "Sem mudança"). Atenção: vai até o último commit, mesmo sem etiqueta.
- **Cadastro**: caixas e planilhas de hotel que faltam no Cadastro_Hoteis, com **Cadastrar**. Hotel e agente se trocam na
  **planilha de divisão de hotéis** (o PC principal leva ao cadastro a cada 2 min).

## Agentes do Smith (só administrador)
Duas abas, sem nenhuma animação:
- **Mapa**: cada parte do sistema é um bloco; as setas mostram por onde o dado anda. Os caminhos em cima (Produção, Pedido,
  E-mails…) acendem só aquele caminho; **Ir para…**, **−**, **+** e **Ver tudo** mexem no mapa (arraste e role também).
  Bloco com erro no registro fica **vermelho**, com o número, e as setas dele ficam tracejadas em vermelho: é onde o fluxo
  trava. Clique num bloco: o que ele faz, o estado em cada PC, os últimos registros dele, de quem recebe e para quem entrega.
  À direita, **Agentes que rodam sozinhos**, cada um com Em dia, Atenção, Parado ou Sem sinal.
- **Registro de tudo**: o log de todos os programas deste PC numa lista só. **Onde está dando erro** junta o que se repete
  (quantas vezes, a primeira e a última), diz **o que quer dizer** e **onde no código** nasceu (com **Copiar**). Filtros de
  nível, arquivo, parte do código, período (1 h, 24 h, 7 dias) e busca (tecla **/**); clique numa linha para o detalhe técnico.

## Gerência
O relatório para o gerente. Abas **Resumo** (o relatório em 1 minuto) e **Mail Analytics** (o que a planilha do Mail
Analytics gravou: data, cartões, frases prontas, evolução, quem fez, hotéis, hora a hora).
- **Enviar relatório**: mostra os endereços e o texto que vai e só envia com o clique (sai pelo Outlook do PC principal).
- **Envio automático** (administrador): ligar e desligar, para quem e a que horas; mostra a última execução.
- **Puxar atrasados** (administrador): pede aos PCs os dias do Mail Analytics que faltam (o PC precisa estar ligado, com o Outlook aberto).

## Atalhos (iguais aos do Outlook)
Ctrl+R responder · Ctrl+Shift+R com a NF · Ctrl+F encaminhar · Delete ou Ctrl+D excluir · Ctrl+Q lido · Ctrl+U não lido ·
Insert sinalizar · Ctrl+N novo e-mail · Ctrl+Enter enviar · F9 Enviar/Receber · Alt+F1 pastas · ↑ ↓ Home End andam pela lista ·
Ctrl+K pesquisa · Esc fecha · F5 recarrega · ? ajuda.

## Quando algo dá errado
1. Olhe o **sino** e o **rodapé**: eles dizem o que está parado e, em geral, **Como resolver**.
2. E-mail que não saiu: a pílula vermelha **Não enviou · Ver** mostra o motivo e **Escrever de novo**.
3. Administrador: **Agentes do Smith → Registro de tudo** mostra o erro, quantas vezes aconteceu e onde no código.
4. Robô parado: [[Se o robô parar]].

Regras de fundo: [[Painel em casa]], [[O que não mexer]], [[Dados de hóspedes (LGPD)]]. Auditoria e plano: [[Auditoria do Painel]].
