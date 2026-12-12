---
tipo: decisao
pasta: "4 Histórico"
pai: "[[Decisões]]"
tags: [cerebro/historico, decisao, nfse]
---
# ADR-15 Tela de emissão de NFS-e na página Notas fiscais, só para o João

**Data:** 12/12/2026 · **Quem decidiu:** João ("conecta essa página dentro da página de notas fiscais... somente com o usuário do João e o Servidor RA", depois "coloca no Servidor RA e no PC do João").

## Decisão
- A tela de emissão do projeto NFS-e Automática (repositório separado, pasta `NFS-E AUTOMATIC`) aparece dentro da página **Notas fiscais** do Painel, num quadro em `/nfse/`.
- Ela roda **só no Servidor RA** (`DESKTOP-7M6539V`, porta 8780, só em 127.0.0.1): lá ficam o certificado A1 e a senha, digitada pelo João. Não há cópia do código dentro do Painel.
- **Neste PC (Servidor RA)** o Painel fala direto com ela. **No PC do João** o Painel pergunta ao Painel do Servidor RA por `/rede/nfse`, a conversa assinada e cifrada que os PCs já usam. A tela de emissão nunca fica aberta na rede.
- **Quem vê:** só o administrador (João, ou o usuário "Servidor RA") no PC dele (principal ou `pcs_admin`). **Modo casa e demonstração não valem** (diferente das abas de admin). Os outros PCs e usuários veem a página como antes.
- O Servidor RA confere de novo quem pediu e de qual PC. Só os endereços da tela de emissão, só GET e POST, só `Content-Type` e `X-Tela-Token` vão adiante.
- A frase `EMITIR NOTA REAL` e o clique em "Emitir agora" continuam sendo do João, na tela de emissão. O Claude nunca os digita.

## Onde está
`src/painel/nfse_ponte.py`, `estado_rede.py` (`nfse_servir`, `rede_nfse`), `app_servidor.py` (`/nfse/`, `/api/nfse/sessao`), `app_react/src/telas/Notas.jsx`, `config.json` (`nfse`), `testes/test_nfse_ponte.py`.

## Limites
- Se o Servidor RA reiniciar, o João precisa abrir `abrir_tela_real.cmd` lá e digitar a senha de novo (a senha nunca é guardada).
- Para desligar: apagar a chave `nfse` do `config.json`; a página volta ao que era.
- Subir para os 4 PCs (etiqueta) só com o OK do João; o código só age no PC dele.

Voltar: [[Decisões]]
