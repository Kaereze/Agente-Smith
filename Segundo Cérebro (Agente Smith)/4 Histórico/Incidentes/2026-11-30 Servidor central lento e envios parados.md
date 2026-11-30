---
tipo: incidente
pasta: "4 Histórico"
pai: "[[Incidentes]]"
tags: [cerebro/historico, incidente]
---
# 2026-11-30 Servidor central lento e envios parados

**Data e hora:** 30/11/2026, falhas desde 09:45 · **Gravidade:** alta · **Quem percebeu:** o usuário (e-mail demorando e às vezes não saindo)

## O que aconteceu
O servidor central (roda no Servidor RA) ficou muito lento: pedidos de envio ficaram parados na fila por 11 a 47 minutos e um não saiu.

## Linha do tempo
- 09:45: o registro do endereço passa a anotar "o servidor central deste PC não respondeu".
- 10:31 a 10:36: pedidos de envio entram na fila e ninguém os pega.
- 11:17 a 11:19: os pedidos começam a sair. Um deles terminou como "não saiu" (conferido em Itens Enviados e Caixa de Saída).
- 11:22: servidor reiniciado. Voltou a demorar em poucos minutos.
- 11:28: prioridade da tarefa `ServidorCentral` mudada de 7 para 4 e servidor reiniciado. 30 de 30 respostas, metade em até 14 ms.

## Causa
- A tarefa agendada não definia prioridade e o padrão do Agendador do Windows (7) é abaixo do normal. Num notebook de 8 GB, com menos de 1 GB livre, o servidor ficava por último.
- Antes do reinício havia 2.826 fios parados e cerca de 700 MB no processo, sem uso de processador. **Hipótese** (não confirmada): a trava do banco demorando muito, e os pedidos se acumulando.
- O Claude rodou testes e fotos pesados no Servidor RA entre 9h50 e 11h, com a equipe trabalhando: provavelmente piorou. As falhas já apareciam todos os dias desde 25/11.

## Impacto
Envios da equipe atrasados. Nenhum dado exposto.

## O que fizemos
Reinício, prioridade normal (cópia da tarefa antiga em `C:\ServidorCentral\tarefa_ServidorCentral_antes_20261130.xml`), conferência de endereços e vigia do servidor.

## O que muda para não repetir
- Não rodar testes pesados no Servidor RA no horário de trabalho.
- Se continuar lento: levar o servidor central para um computador dedicado, com mais memória.

## O que não conseguimos conferir
A causa exata do travamento (o vigia grava os dados na próxima vez). O efeito da prioridade só foi medido por poucos minutos.
