---
tipo: decisao
pasta: "4 Histórico"
pai: "[[Decisões]]"
tags: [cerebro/historico, decisao, nfse]
---
# ADR-21 Pré-visualização da nota antes de emitir

**Data:** 12/12/2026 · **Quem decidiu:** João ("um pré-visualizador de como ficaria a nota… deixando bem claro que é somente pré-visualização e não vale como documento fiscal, somente após a emissão").

## Decisão
- Botão **Ver como fica a nota** no conferente. Só liga quando os dados passam na conferência: a folha sai do mesmo XML (DPS) que vai ser enviado.
- Mesmos blocos e rótulos do DANFSe (`nfse/danfse.py`), desenhados em React.
- **Não pode passar por documento:** marca d'água "PRÉ-VISUALIZAÇÃO · SEM VALOR FISCAL", sem a logomarca da NFS-e, sem chave, número ou QR Code, sem baixar nem imprimir.
- O que o governo cria na emissão aparece escrito como "gerado/calculado na emissão". Nada é inventado.
- Nome, endereço, e-mail e alíquota do ISSQN do hotel vêm da **última NFS-e emitida** deste CNPJ (só os campos do hotel; nada do hóspede). O ISSQN aparece como "(previsto)".
- O ISSQN é só informativo no quadro de tributação: **não é somado** ao total nem ao valor líquido.

## Onde está
`app_react/src/telas/notas/previaNota.js` (o que vai em cada campo), `NotaPrevista.jsx` e `.css` (a folha), `testes/test_nfse_regras.py`; no projeto NFS-e, `danfse.dados_do_hotel` e `tela.hotel_da_ultima_nota` (`/api/base` → `ultima_nota`).

## Limites
- É uma previsão: o PDF oficial pode mudar em detalhe (arredondamento do ISSQN, texto do código do serviço).
- Sem nota anterior neste PC, os campos do cadastro do hotel aparecem como preenchidos na emissão.

Voltar: [[Decisões]]
