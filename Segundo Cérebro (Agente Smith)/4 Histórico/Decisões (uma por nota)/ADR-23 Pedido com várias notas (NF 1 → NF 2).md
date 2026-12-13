---
tipo: decisao
pasta: "4 Histórico"
pai: "[[Decisões]]"
tags: [cerebro/historico, decisao, nfse]
---
# ADR-23 Pedido com várias notas (NF 1 → NF 2)

**Data:** 13/12/2026 · **Quem decidiu:** João (nota dividida e "diária separada do estacionamento").

## Decisão
- Um pedido pode ter **mais de uma nota** ("seções"): uma tira "NF 1 → NF 2" aparece no topo da conferência e a linha da lista mostra "N notas · x emitidas".
- **Nota dividida em N hóspedes:** N notas só com *Despesas de hospedagem*; o João digita nome e CPF de cada um. O botão **"Dividir o total da reserva por N"** pega o total do print (menos o estacionamento, se houver) e divide em centavos; a **sobra de centavos vai na última nota**. Só preenche; ele confere e muda. Exceção consciente à regra "nunca calcular valor", pedida por ele.
- Se o hóspede marcou **estacionamento** num pedido dividido, vira **uma nota extra para o titular**, só com o estacionamento.
- **Diária separada do estacionamento:** 2 notas para a **mesma pessoa e mesmo documento** (NF 1 diárias · NF 2 estacionamento), sem despesas de hospedagem. Sai sozinho quando a descrição do formulário pede (estacionamento/garagem/vaga + separado/outra nota/duas notas…, campo `separar_estacionamento`) e também pelo botão manual "Separar estacionamento em outra nota" (e "Juntar de novo", enquanto nenhuma tiver saído).
- O print vale para todas as notas; cada uma fica com o seu hóspede e o seu valor. Cada nota é conferida, emitida e contada à parte (chave `pedido#i`); o "Emitir conferidas" emite uma de cada vez.
- A referência de cada nota leva `NF1`/`NF2` para o aviso "já emiti nota desta reserva" não confundir as irmãs.

## Limites
- O robô só avisa; nada impede o João de editar. Nada sai sem o clique dele.
- Nota emitida nunca é desfeita (Ctrl+Z ignora).
