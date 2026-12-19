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

## O código também veio (19/12/2026): pasta `nfse_automatico/`
Na raiz do Painel, `nfse_automatico/` é uma **cópia do estado salvo** (último commit) do repositório `NFS-E-AUTOMATIC`: `nfse/` (código e as fichas dos hotéis), `testes/` (265 testes, passam de lá), `ferramentas/`, `referencias/` leves (XSDs, APIs, cadeia TLS) e as configurações dele (`requirements.txt`, `pytest.ini`, `ruff.toml`, `.gitignore`).
- **Roda de dentro da pasta**, com o Python do sistema e o `requirements.txt` dela (não o `.venv` do Painel): `python -m pytest`, `python -m nfse.tela`.
- O pytest do Painel (`pytest.ini` na raiz) só olha `testes/`; os testes do NFS-e não entram na suíte do Painel nem no GitHub Actions.
- A emissão no Servidor RA **continua rodando da pasta antiga** (`nfse.pasta` no `config.local.json`). Trocar para `nfse_automatico/` é um passo à parte, com teste real.
- **Daqui para a frente, só uma das duas pode receber mudanças.** Enquanto a emissão rodar da pasta antiga, mudanças de emissão entram lá e são copiadas para cá (e vice-versa depois da troca).

## O que NÃO veio (de propósito)
- Certificados, senhas, `abrir_tela_*.cmd` e as pastas `saida_nfse_*` (notas e dados reais). O `.gitignore` do Painel agora também barra `*.pfx`, `*.p12` e `abrir_tela_*.cmd`.
- Os PDFs oficiais de `referencias/` (43,6 MB: guias do emissor e notas técnicas): continuam só no repositório antigo, para não pesar nos 4 PCs.
- O histórico de commits do NFS-e: continua no repositório antigo, que fica como arquivo.
- As edições ainda não salvas de outras sessões nesse repositório (Onde paramos, Pendências, diário de 14/12, `nota.json`).
