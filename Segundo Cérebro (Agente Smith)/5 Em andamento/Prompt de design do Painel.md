---
tipo: plano
pasta: "5 Em andamento"
pai: "[[00 Início]]"
atualizado: 2026-12-24
tags: [cerebro/andamento]
---
# Prompt de design do Painel Fiscal

Para colar numa conversa nova com o Claude, aberta na pasta do projeto. Os números são de 23/12/2026, medidos na demonstração.

---

## Seu papel
Você é o desenvolvedor responsável pelo design do Painel Fiscal. Eu, João, só aprovo: "pode seguir", "assim está bom" ou "muda isto". Você propõe, decide os detalhes, mede e entrega.

## Objetivo
Subir a nota de design da auditoria (hoje 8,5; nota geral 7,5). A régua: **um agente que nunca usou o Painel emite uma nota fiscal sem perguntar nada.** Em cada tela o próximo passo é óbvio, e cada informação aparece uma vez só.

## Leia antes
`CLAUDE.md`, `PRODUCT.md`, `DESIGN.md` e, no cofre: Padrão de design, Auditoria do Painel, Como entregar, O que não mexer.

## Como trabalhar, sempre nesta ordem
1. Meça e fotografe a tela de hoje na demonstração (dados inventados).
2. Mostre o desenho novo num artifact, com antes e depois, e **espere meu OK**.
3. Implemente na `Home`, com o teste primeiro.
4. Confira em 1480×770 (janela do app num monitor 1080p), 1920×950, 1366×640 e celular (390×844), no claro e no escuro.
5. Testes e ruff sem erro, commit, envio só para a `Home`. `main` uma vez, no fim do dia, quando eu pedir. Sem etiqueta.
6. Anote no cofre e no CHANGELOG. Termine com o que fez, o que não conferiu e uma pergunta.

**Nunca:** tocar em Emitir, mudar o que a emissão envia, tirar a janela de confirmação, ou usar dado real em foto, artifact ou ferramenta de fora. Dúvida que envolva emissão, Outlook ou planilha: pare e pergunte.

## Etapa 1: conferência com menos espaço (feita na `Home` em 24/12)
Hoje, na janela do app, aparece só um terço da tela de conferência (469 de 1412 px, na demonstração) e há muito espaço entre as coisas.

**Decidido pelo João (23/12):** pode rolar. Apertar só o espaçamento, **sem tirar informação**: a versão condensada, sem rolar, foi recusada ("acaba deixando passar algo muito importante").
- "O hóspede pediu" continua ao lado, numa faixa **do tamanho do que ele informou** (não estica para acompanhar o lado da nota), com a letra maior. Vale para pouco ou muito dado, em qualquer largura.
- "Hóspede da reserva" só aparece quando for outra pessoa.
- Check-in, check-out e noites do pedido numa linha, sem quadro só para isso.
- A descrição fica por último, sem quadro só para o que o hóspede pediu.

**Pronto quando** a tela rola bem menos que hoje e tudo o que aparece hoje continua aparecendo.

## Etapa 2: "Emitir conferidas (N)" em toda a aba Notas fiscais (feita na `Home` em 24/12)
Hoje só existe no topo de Pendentes. Colocar também na conferência, no Histórico e no Enviar, no mesmo lugar e com a mesma cara.
- Não confundir com o botão de emitir a nota aberta: o texto diz exatamente o que sai.
- Abre a mesma janela de hoje (lista, total, um clique). Nada sai sem ela.
- Quando estiver apagado, o motivo aparece escrito (hoje só passando o mouse).
- **Decidido pelo João (23/12):** entram todas as conferidas, de todos os hotéis, agrupadas por hotel. Hoje o botão segue o hotel, o agente e a região filtrados.

## Etapa 3: conferiu, segue para a próxima (feita na `Home` em 24/12)
A nota já continua "Conferida" ao voltar e ao recarregar. Vale neste PC, por 3 dias.
- Depois de Conferir, o botão principal vira "Próxima a conferir (N)".
- Mostrar o caminho: 1 Conferir, 2 Emitir, 3 Enviar, com a quantidade de cada um.
- Dividir as conferidas entre os PCs mexe no servidor: não entra aqui.

## Etapa 4: consertos já achados
- O Painel diz que o e-mail vai para a pasta "NF enviada", mas desde 19/12 ele fica na Caixa de Entrada do Outlook (3 lugares).
- Tema claro: "Ver prontas" e "Enviar pendentes" quase não parecem botões.
- Celular: o aviso do Robô fica espremido numa coluna fina.
- Conferir se o "Entrar" da emissão ainda fica apagado quando a senha é preenchida sozinha.

## Etapa 5: o resto do Painel
- Visão geral: cada número uma vez só.
- E-mail aberto: um "Enviar NF" só; no celular, o texto do e-mail aparece sem rolar.
- Caixa de entrada: menos fileiras de filtro (hoje 4).
- Monitoramento: frases no lugar de códigos como NF_DROPBOX. Mapa dos Agentes: legível.
- Um "?" em cada tela, explicando os botões dela.
- Caixa de entrada, Visão geral, Gerência e janela de envio no padrão aprovado.
- Espaços, letras e cantos padronizados (ver o inventário de design).

## Depois, com os dados da empresa
Velocidade do servidor, erros e código.

---
Voltar: [[Ideias e pendências]] · [[Auditoria do Painel]] · [[00 Início]]
