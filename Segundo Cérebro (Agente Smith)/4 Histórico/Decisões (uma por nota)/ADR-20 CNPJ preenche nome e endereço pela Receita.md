---
tipo: decisao
pasta: "4 Histórico"
pai: "[[Decisões]]"
tags: [cerebro/historico, decisao, nfse]
---
# ADR-20 CNPJ preenche nome e endereço pela Receita

**Data:** 12/12/2026 · **Quem decidiu:** João ("aplica também uma API que busca os CNPJs todos cadastrados do Brasil").

## Decisão
- CNPJ válido, digitado ou lido do print: a tela busca **razão social e endereço** nos dados abertos da Receita Federal e preenche. O que for corrigido à mão depois fica.
- Fontes, grátis e sem chave: **BrasilAPI**; se não responder, **Minha Receita**.
- **O que sai do computador:** só o número do CNPJ (cadastro público de empresa). CPF e nome de hóspede nunca são enviados.
- CNPJ que não está como ATIVA na Receita vira aviso em "Pontos para olhar".

## Onde está
`app_react/src/telas/notas/cnpj.js` (consulta), `regras.js` (`empresaDaReceita`, `preencherEmpresa`, `tirarEmpresa`), `testes/test_nfse_regras.py`.

## Limites
- A base pública é atualizada de tempos em tempos: empresa recém-aberta ou que mudou de endereço há pouco pode vir desatualizada. Por isso ele confere antes de emitir.
- São serviços de terceiros: se saírem do ar, preenche-se à mão.

Voltar: [[Decisões]]
