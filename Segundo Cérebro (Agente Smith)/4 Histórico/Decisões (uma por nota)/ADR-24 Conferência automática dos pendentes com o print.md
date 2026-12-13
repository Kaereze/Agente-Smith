---
tipo: decisao
pasta: "4 Histórico"
pai: "[[Decisões]]"
tags: [cerebro/historico, decisao, nfse]
---
# ADR-24 Conferência automática dos pendentes com o print

**Data:** 13/12/2026 · **Quem decidiu:** João (aprovou a prévia; resumo do turno fica para Relatórios).

## Decisão
- A lista de Pendentes compara o formulário com o print da reserva e escreve a situação na linha: **Bate com o print**, **Confira com o print** (com o motivo) ou **Falta o print**. Nunca só pela cor.
- Compara documento, nome, entrada, saída, valor que o hóspede escreveu × total do print e estacionamento pedido × presente no print. Nada é calculado: só se comparam valores já escritos.
- Filtro **Pedem atenção** e, em cada dia, quem pede atenção vem primeiro (divergência, nota dividida ou estacionamento separado).
- O que o print disse fica guardado por pedido (`leituras`, na memória da tela), então a lista compara sem abrir o pedido e Voltar não perde a leitura. A imagem do print não é guardada.
- **O robô só avisa**: nada impede abrir, editar ou emitir.

## Fora desta decisão
- Resumo do turno e totais: ficam para a seção de Relatórios. Registro de ocorrências: tela própria, depois.
