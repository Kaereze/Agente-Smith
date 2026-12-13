---
tipo: decisao
pasta: "4 Histórico"
pai: "[[Decisões]]"
tags: [cerebro/historico, decisao, nfse]
---
# ADR-25 Solicitações por e-mail lidas por regras

**Data:** 13/12/2026 · **Quem decidiu:** João ("puxar também as solicitações… o robô dá só o mastigado: diárias, CPF, nome completo, número de estada").

## Decisão
- Na aba Notas fiscais, o botão **Ler solicitações por e-mail** lê o texto dos e-mails do Cecomtur que pedem nota e **não** são o formulário (classes `pedido_nf` e `dados_tomador`).
- Leitor **de regras**, sem IA e sem conta: acha só o que está escrito (CPF/CNPJ, nome, estada, período, valor). Valida os dígitos do CPF/CNPJ (inclui CNPJ com letras). O que não achar vira "Falta: …". Blocos "NF 1 / VALOR / CPF / NOME" viram uma nota por pessoa (nota dividida), já com o valor que a pessoa escreveu (o João pode mudar).
- Razão social vence o titular da reserva como tomador; o titular fica só como informação.
- O texto vem do PC dono do e-mail **sob pedido** (nunca em segundo plano, para não pesar o Outlook), fica só na memória por 1 hora.
- Texto livre, conversa e encaminhamento ficam em "sem dados": abrir o e-mail e usar "Preencher à mão". IA externa ou o leitor duplo só com o OK do João.
- Só o administrador, no PC dele e no Servidor RA. O robô só avisa; nada impede de editar ou emitir.

## Pesquisa pública (13/12/2026)
Parsers de e-mail por regras são previsíveis e baratos quando o formato é estável; texto variado pede IA, e mesmo assim os campos exatos (documento, data, valor) devem ser validados por código. Daí: regras primeiro e validação dos dígitos.
