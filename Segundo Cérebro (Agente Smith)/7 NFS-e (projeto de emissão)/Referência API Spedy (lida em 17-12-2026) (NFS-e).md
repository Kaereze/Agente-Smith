# Referência: API de NFS-e da Spedy (lida em 17/12/2026)

Fonte: https://docs.spedy.com.br (Mintlify), páginas: autenticação, ambiente de testes, erros e respostas, guia de emissão de NFS-e, webhooks (eventos e payload), criar/cancelar NFS-e, reenviar e-mail, e https://spedy.com.br/precos. Não lidas: assinatura de webhook, ciclo de vida da nota, municípios integrados, changelog, /api e /integracoes. Nada disso foi testado; é só leitura da documentação.

- **Autenticação:** header `X-Api-Key`, uma chave por empresa; a chave só aparece inteira na criação; gerar outra revoga a anterior; só do backend, nunca de tela. Base `https://api.spedy.com.br/v1`; sandbox `https://sandbox-api.spedy.com.br/v1` (conta separada, exige certificado A1).
- **Emitir:** `POST /v1/service-invoices` (obrigatórios: `description`, `total.invoiceAmount`). Prestador vem da chave, não do corpo. Tomador em `receiver` (nome, CPF/CNPJ, e-mail, endereço). Serviço: `federalServiceCode`, `cityServiceCode`, `nbsCode`, `nationalTaxationCode`, `taxationType`, `effectiveDate`, `integrationId` (até 36, idempotência), `issue` (false = rascunho). Tributos: `issRate` (em %), `issWithheld` etc. Reforma: `ibsCbs`. Sem campo próprio de hospedagem.
- **Assíncrono:** 2xx = `enqueued`; status `authorized`, `rejected`, `canceled`...; normalmente menos de 10 s. `processingDetail` com `status`, `message`, `code` (rejeição da Spedy começa com `SPD`).
- **Consultar/baixar:** `GET /service-invoices/{id}`, `/pdf`, `/xml`; `POST /{id}/check-status` (reconcilia com a prefeitura).
- **Cancelar:** `DELETE /service-invoices/{id}` com `{"reason": "..."}`. Sem carta de correção/inutilização de NFS-e: cancelar e reemitir.
- **E-mail:** `sendEmailToCustomer` na criação; `POST /{id}/resend-email`.
- **Webhooks:** `invoice.status_changed|authorized|rejected|canceled`; assinatura `webhook-signature` (Standard Webhooks); 5 tentativas (5 min, 30 min, 1 h, 4 h, 16 h) e depois desliga; evento perdido não é reenviado.
- **Limites:** 60 req/min, 5 req/s. Erros: 400 definitivo, 401 chave, 403 plano, 429 limite.
- **Simulação:** no sandbox a nota "aprova" sem validação tributária real; pode ser rejeitada em produção. A própria Spedy recomenda uma emissão real de validação.
- **Preços (anual):** Essencial R$ 890 (1.800 notas), Avançado R$ 1.890 (7.200), Profissional R$ 2.490 (24.000), Enterprise sob consulta; nota extra R$ 0,62 / 0,44 / 0,35. Não ficou claro qual plano inclui a API.
