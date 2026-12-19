---
tipo: guia
pasta: "7 NFS-e (projeto de emissão)"
atualizado: 2026-12-19
tags: [cerebro/nfse]
---
# NFS-e: documentos do projeto de emissão

Aqui ficam os documentos que moravam só no projeto **NFS-E AUTOMATIC** (`Kaereze/NFS-E-AUTOMATIC`), trazidos para o cofre do Painel em 19/12/2026.
Todos os nomes terminam em **(NFS-e)** para não se confundir com as notas de mesmo nome do Painel (há "Onde mexer", diários e ADRs com os mesmos números).

> **Atenção com os números de ADR:** o NFS-e tem numeração própria (ADR-05, 13 a 19: trava do ambiente, liberação da nota real por hotel, botão Emitir agora).
> As decisões do Painel sobre a mesma tela (ADR-15 a ADR-25) estão em `4 Histórico/Decisões (uma por nota)`. São séries diferentes.

## O que tem aqui
- **Situação:** [[Onde paramos (NFS-e)]], [[Pendencias (NFS-e)]], [[Passagem para o Servidor RA (NFS-e)]].
- **Código:** [[Onde mexer (NFS-e)]], [[Origem (NFS-e)]], [[Registro das alterações de 12-12-2026 (NFS-e)]].
- **Regras do projeto:** [[CLAUDE (NFS-e)]], [[README (NFS-e)]], [[CHANGELOG (NFS-e)]].
- **Decisões do NFS-e:** pasta `Decisões do NFS-e` (liberação da nota real hotel a hotel).
- **Diário do NFS-e:** pasta `Diário do NFS-e`.
- **Pesquisa:** pasta `Pesquisa` (mapa das APIs e a nota de hotelaria, regras do prestador).

## O que NÃO veio (de propósito)
- Certificados, senhas, `abrir_tela_*.cmd` e as pastas `saida_nfse_*` (notas e dados reais).
- A pasta `referencias/` (44 MB de PDFs e XSDs oficiais): continua só no projeto NFS-e.
- O código (`nfse/`, `testes/`, `ferramentas/`): continua no projeto NFS-e, que a tela de emissão usa pelo caminho `nfse.pasta` do `config.local.json`.
