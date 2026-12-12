---
tipo: decisao
pasta: "4 Histórico"
pai: "[[Decisões]]"
tags: [cerebro/historico, decisao, nfse]
---
# ADR-18 Notas fiscais vira tela do próprio Painel, com histórico

**Data:** 12/12/2026 · **Quem decidiu:** João ("quero que essa tela vire do projeto mesmo... tira essas barras laterais... preciso que essa aba guarde algum histórico das notas emitidas").

## Decisão
- A aba Notas fiscais deixa de mostrar a página do projeto NFS-e num quadro. A tela é do Painel, em React, com o mesmo visual das outras. Quem monta, assina e envia a nota continua sendo o projeto NFS-e Automática.
- Aba **Histórico**: as notas reais emitidas por este projeto neste PC (mês, busca, PDF, detalhes). Nota sem resposta do governo aparece como "Sem resposta: consultar". Nota de teste não entra.
- Conferência dos dados sozinha (não grava nem envia nada), ao lado do botão. Emitir sempre pede confirmação numa janela com o resumo; o "Emitir agora" continua sendo do João.
- A leitura do print (OCR) roda dentro do Painel (`tesseract.js`): a imagem não sai do computador.

## Onde está
`app_react/src/telas/Notas.jsx` e `telas/notas/` (`Emitir`, `Historico`, `Print`, `regras.js`), `src/painel/nfse_ponte.py` (`historico`, `abrir_pdf`), `app_servidor.py` (`/api/nfse/abrir_pdf`), `testes/test_nfse_regras.py`. No projeto NFS-e Automática: `nfse/tela.py` (`GET /api/historico`).

## Limites
- O histórico é o `notas_emitidas.csv` de cada PC: nota emitida em outro PC ou fora deste projeto não aparece.
- A página antiga (`/nfse/`) continua existindo no projeto NFS-e para uso fora do Painel: mudou uma regra de preenchimento num lugar, conferir o outro (`telas/notas/regras.js`).

Voltar: [[Decisões]]
