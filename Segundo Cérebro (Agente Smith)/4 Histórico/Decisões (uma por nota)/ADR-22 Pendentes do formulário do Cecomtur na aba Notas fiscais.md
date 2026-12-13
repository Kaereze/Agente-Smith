---
tipo: decisao
pasta: "4 Histórico"
pai: "[[Decisões]]"
tags: [cerebro/historico, decisao, nfse]
---
# ADR-22 Pendentes do formulário do Cecomtur na aba Notas fiscais

**Data:** 13/12/2026 · **Quem decidiu:** João ("conectar somente os e-mails que são de formulários… só do Cecomtur… isso vem direto da planilha… vai ficar somente no Servidor RA e no PC do João").

## Decisão
- A aba Notas fiscais ganha a lista **Pendentes**: os pedidos do formulário do **Cecomtur** que ainda não têm NF (últimos 30 dias, ajustável em `nfse.pendentes_dias`).
- Os dados vêm **da planilha do formulário** (a cópia que o Painel já faz para a Central), não do Outlook. Isso evita ler mais e-mails justo quando o Outlook do João estava travando, e as colunas já chegam separadas (nome, documento, CEP, datas).
- Cada linha tem um botão pequeno **Conferir**: abre a tela de emissão com o hóspede já preenchido; o print traz a reserva e os valores. Nome, documento e CEP do formulário **não são trocados em silêncio** pelo print.
- Depois que o João marca **Conferido**, a linha fica **verde** e ganha o botão **Emitir**, que abre a mesma janela de confirmação de sempre (o clique final continua sendo dele).
- O **valor nunca vem do formulário**: o campo "Valor da Nota Fiscal", quando existe, só aparece como dica. O total vem do print ou digitado.
- Só o administrador, no PC dele e no Servidor RA (a mesma regra da tela de emissão, ADR-15). Outros PCs e usuários não veem a lista nem a rota.
- Chegou pedido novo: a linha entra com um brilho curto e a aba mostra o contador. O Painel olha de 20 em 20 segundos.

## Atualização (13/12/2026)
- **A lista vem da Caixa de entrada do Cecomtur** (e-mails "Solicitação NF - Cecomtur" no PC do João, vistos também no Servidor RA); os dados vêm da planilha, ligados pelo e-mail do hóspede e pela hora. Pedido cujo e-mail saiu da caixa sai da lista.
- **O conferente já abre pré-programado pelo formulário:** os itens marcados na pergunta "Informações necessárias na Nota Fiscal" (diárias, consumo, estacionamento) vêm marcados; o resto fica como está. Despesas de hospedagem nunca vêm marcada.
- **Valor que o hóspede escreveu:** só entra no campo quando não há dúvida (um item só, ou diária de uma noite). Nos outros casos aparece numa caixa "O que o hóspede escreveu" com botões; o clique é do João. Tudo pode ser mudado. O print continua mandando nos valores.

## Emitir conferidas (13/12/2026, pedido do João)
- Botão **Emitir conferidas (N)** na lista: abre uma janela com cada nota (hóspede, reserva, valor, avisos) e o **total em reais**; o **clique do João** nessa janela é a confirmação de todas (o mesmo papel da janela "Emitir esta nota?").
- Antes de mostrar, cada nota é testada no esquema oficial (nada é enviado). Nota que não passa, ou reserva já emitida desde que o Painel abriu, **fica de fora** do lote, com o motivo.
- As notas saem **uma de cada vez**. A **primeira que falhar ou ficar na dúvida ("não sei se saiu") PARA o lote**: as seguintes não são enviadas e nada é repetido sozinho. O resumo final mostra o que saiu e o que não saiu.
- A frase de confirmação e o clique são sempre do João; o programa não emite nada sozinho.

## Onde está
`src/painel/nfse_pendentes.py`, rota `POST /api/nfse/pendentes` (`app_servidor.py`), `app_react/src/telas/notas/Pendentes.jsx`, `loja.js`, `Print.jsx`, `Emitir.jsx`; testes em `testes/test_nfse_pendentes.py`.

## Limites
- O "conferido" e o "emitido" ficam só na memória da tela (como o resto da emissão): reiniciar o Painel apaga a marca verde. A guarda contra nota repetida (histórico e referência da reserva) continua valendo.
- Um pedido some da lista quando recebe NF no Painel (ou é emitido por esta tela); pedido sem NF há mais de 30 dias não aparece.

Voltar: [[Decisões]]
