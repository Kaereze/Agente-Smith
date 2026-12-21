---
tipo: decisao
data: 2026-12-17
status: aceita
---
# ADR-20 Liberação da nota real de Cecomtur, Lagoa, Palmas e Jeri (NFS-e)

**Data:** 21/12/2026 · **Quem decidiu:** João (colocar no emissor os hotéis das caixas dele e "permitir pra emitir nota fiscal real").

## Decisão
- Cecomtur, Lagoa, Palmas e Jeri passam a `perfil: producao` e entram em `producao_hoteis.json`, cada um com a sua caixa `notafiscal@`.
- No mesmo dia o João informou que o Coimbra também já migrou: liberado, montado como o Casa Blanca (Fortaleza).
- Sem inscrição municipal: hoje se emite assim; as exigências novas vêm em janeiro (João, 21/12/2026).

## Limites
- Os dados vêm da planilha CONTROLE - CNPJS e das chaves das notas (cidade). **Nenhum dos cinco foi conferido campo a campo com uma nota real**: a primeira nota de cada um se confere antes de enviar ao hóspede.
- Jeri não teve nota lida: cidade e regime vêm só da planilha.
- Ficaram fora, das caixas do João: Estrela Centro, Luxor e Ondina (o João confirmou que seguem no emissor da prefeitura); Vila Jeri e Pousada Jericoacoara (cidade a confirmar).

Voltar: [[Decisões]]
