---
tipo: decisao
pasta: "4 Histórico"
pai: "[[Decisões]]"
tags: [cerebro/historico, decisao, nfse]
---
# ADR-26 Pedidos de nota separados por hotel, com conferência nova

**Data:** 22/12/2026 · **Quem decidiu:** João (pedido em 21/12, desenho aprovado em 22/12: "gostei demais desse design").

## Decisão
- **Pendentes** mostra só os pedidos do formulário, num quadro por hotel, na mesma ordem da Caixa de entrada. Cada pedido traz tudo o que o hóspede preencheu.
- Filtros por **agente**, por **região** e por hotel. A região sai do estado do município de prestação (SC = Sul).
- **Município de prestação** e CNPJ à vista em cada hotel; um clique copia.
- Dentro do hotel, primeiro quem pede atenção, depois o mais antigo.
- **Conferência:** o que o hóspede pediu ao lado do que vai na nota, "Pontos para olhar" primeiro, a nota à direita e a barra com o total, Conferir e Emitir sempre à vista.
- As abas Pendentes, Histórico e Enviar continuam embaixo e somem só na conferência.
- Um desenho só, da tela grande ao celular.

## Por quê
- Ele chega às 7h, cansado, e precisa saber em segundos o que falta em cada hotel. Os dados do hotel ficam ali para não procurar em outro lugar.
- Leis usadas ([[ADR-13 Design do Painel justificado pelas Leis da UX e por Nielsen]]): proximidade (um quadro por hotel), Jakob (a ordem e a coluna da Caixa de entrada), Hick (filtros que só oferecem o que existe), Nielsen (reconhecer em vez de lembrar; situação sempre escrita), Fitts (Conferir e Emitir grandes e no mesmo lugar), Murphy (trava de clique duplo e Desfazer).

## O que mudou em 23 e 24/12
- "Emitir conferidas" leva as conferidas de **todos os hotéis**, qualquer que seja o filtro (João, 23/12), e aparece em toda a aba.
- A conferência ficou mais apertada, sem tirar informação: a versão condensada, sem rolar, foi recusada. Ver [[2026-12-24]].

## O que não mudou
- Quem confere e quem emite é o João. O valor vem do print ou digitado, nunca do formulário ([[ADR-22 Pendentes do formulário do Cecomtur na aba Notas fiscais]]).
