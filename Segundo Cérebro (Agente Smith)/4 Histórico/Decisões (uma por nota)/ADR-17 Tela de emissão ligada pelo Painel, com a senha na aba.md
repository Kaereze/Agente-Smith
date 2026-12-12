---
tipo: decisao
pasta: "4 Histórico"
pai: "[[Decisões]]"
tags: [cerebro/historico, decisao, nfse]
---
# ADR-17 Tela de emissão ligada pelo Painel, com a senha na aba

**Data:** 12/12/2026 · **Quem decidiu:** João ("quando eu fecho o cmd some tudo, faça um esquema de login... coloque somente a opção pra colocar a senha do certificado").

## Decisão
- Na aba Notas fiscais, com a tela desligada, o João digita a senha do certificado e o Painel liga o projeto NFS-e Automática por trás, sem janela. Botão "Sair do certificado" desliga.
- A senha vai pela entrada padrão do processo, só em memória: nunca em arquivo, variável de ambiente, linha de comando ou log. Reiniciou o Painel ou o PC: digitar de novo.
- A tela ligada assim só atende quem tem a chave gerada na hora (o Painel); outro programa do PC não consegue pedir emissão.
- A tela roda nos dois (João: "Servidor RA e o PC do João"): cada PC com a sua, por `nfse.pasta` e `nfse.pfx` no `config.local.json`. Cada PC guarda só as notas que emitiu: não emitir a mesma reserva nos dois.
- A frase de confirmação e o "Emitir agora" continuam sendo do João.

## Onde está
`src/painel/nfse_ponte.py` (`ligar`, `desligar`), `app_servidor.py` (`/api/nfse/entrar`, `/api/nfse/sair`), `app_react/src/telas/Notas.jsx`, `testes/test_nfse_ponte.py`. No projeto NFS-e Automática: `nfse/tela.py` (`--pelo-painel`).

Voltar: [[Decisões]]
