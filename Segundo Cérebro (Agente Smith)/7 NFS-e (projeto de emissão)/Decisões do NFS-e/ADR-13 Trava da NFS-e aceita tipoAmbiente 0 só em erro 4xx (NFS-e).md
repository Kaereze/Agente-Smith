---
tipo: decisao
pasta: "4 Histórico"
pai: "[[Decisões]]"
tags: [cerebro/historico, decisao, nfse]
---
# ADR-13 Trava da NFS-e aceita tipoAmbiente 0 só em erro 4xx

**Data:** 09/11/2026 · **Quem decidiu:** João

## Contexto
No primeiro teste (`python -m nfse.primeiro_teste conexao`), o certificado do Boa Viagem foi aceito e o ADN respondeu HTTP 200. Na consulta de uma DPS que não existe, o Sefin da produção restrita respondeu **404 E2404** ("Não foi gerada uma NFS-e com o identificador de DPS informado") com `tipoAmbiente: 0`. A trava de resposta (`nfse/trava.py`) só aceitava 2 e parou o programa, embora o endereço fosse da produção restrita.

## Decisão
- `validar_resposta(resposta, status)` passa a aceitar `tipoAmbiente == 0` **somente** quando o status HTTP for de 400 a 499.
- Qualquer outro valor diferente de 2 (inclusive **1 = produção**, texto, `false`, `null`) continua barrado, com qualquer status.
- Valor 0 com status 200, 5xx ou sem status continua barrado.
- Não mudam: a trava de endereço (só os 2 hosts de produção restrita) e a trava de `tpAmb = 2` no XML.
- Quando a trava barra, a mensagem agora traz o status e os primeiros 600 caracteres do corpo da resposta, para decidir com fatos.

## Consequências
- O passo 3 do roteiro (`conexao`) pode terminar com 404 no Sefin, que é o resultado esperado.
- Teste: `testes/test_nfse_trava.py::test_tipo_ambiente_zero_so_passa_em_erro_4xx`.
- Guia: `nfse/LEIA-ME.md`.

Voltar: [[Decisões]]
