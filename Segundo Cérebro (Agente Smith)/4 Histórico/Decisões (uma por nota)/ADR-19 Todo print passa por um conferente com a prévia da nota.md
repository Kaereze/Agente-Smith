---
tipo: decisao
pasta: "4 Histórico"
pai: "[[Decisões]]"
tags: [cerebro/historico, decisao, nfse]
---
# ADR-19 Todo print passa por um conferente com a prévia da nota

**Data:** 12/12/2026 · **Quem decidiu:** João ("eu preciso sempre visualizar a nota... a cada vez que a gente envia essa imagem, leva para um conferente onde tem uma pré-visualização do que vai ser emitido").

## Decisão
- Dois passos: **print** (ou preencher à mão) e depois o **conferente**.
- Os dados ficam em três blocos (hóspede, estadia, o que entra na nota). Um botão só, **Conferir**, ao lado de Emitir, confirma tudo de uma vez. Mudou um dado, pede Conferir de novo.
  - No mesmo dia o João trocou a confirmação bloco a bloco por esse botão: "não precisa conferir um por um".
- Ao lado, sempre à vista, a **prévia da nota** como vai. Depois que o esquema oficial aprova, a prévia é lida do próprio XML que será enviado. Dá para trocar pelo print, para comparar.
- **Emitir** só depois de Conferir e ainda com a janela de confirmação. O "Emitir agora" continua sendo do João.
- **Endereço e CEP:** opcionais para CPF, obrigatórios para CNPJ (vale na tela e no projeto NFS-e).
- **Rumo do projeto (para as próximas decisões):** tudo em React, desenho próprio (nada com cara de modelo pronto), sem página HTML solta, pensando no celular. React Native fica como possibilidade futura; por isso as regras ficam fora dos componentes.

## Onde está
`app_react/src/telas/notas/`: `Emitir.jsx` (os dois passos e a barra de emitir), `Conferente.jsx`, `Previa.jsx`, `previa.js` (lê o XML), `regras.js` (o que o Conferir cobre e a regra do CNPJ), `testes/test_nfse_regras.py`. No projeto NFS-e Automática: `nfse/tela.py` (regra do CNPJ) e `nfse/reserva.py` (CPF lido com espaço).

## Limites
- A prévia é uma leitura dos dados da DPS, não é o DANFSe do governo (esse só existe depois de emitida).
- No celular a tela já se ajusta, mas o acesso do celular ao Painel ainda não foi decidido. React Native seria outro aplicativo.

Voltar: [[Decisões]]
