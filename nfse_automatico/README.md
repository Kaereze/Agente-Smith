# NFS-e Automática

Emissão de **NFS-e pelo Emissor Nacional** (Sefin Nacional / ADN) para os hotéis da Rede Andrade, sempre com **conferência humana** antes de cada nota.

> Projeto separado do Painel Fiscal em 09/11/2026 (decisão do João: o Painel já é grande e este tem outro ritmo e outros riscos).

## Situação (09/11/2026)

- **Primeira NFS-e criada na produção restrita** (ambiente de teste do governo, HTTP 201), com o certificado A1 de teste do hotel piloto Boa Viagem (Recife). Não vale como nota fiscal de verdade.
- Certificado, conexão com o governo, assinatura **SHA-256 (aceita)** e DPS validado no XSD oficial de teste: **funcionando**.
- Falta testar: consultar, cancelar e DANFSe em PDF.
- **Não emite nota real.** A trava (`nfse/trava.py`) só permite a produção restrita.

## Como usar

Guia completo, roteiro de 6 passos e tabela de erros: **[`nfse/LEIA-ME.md`](nfse/LEIA-ME.md)**.

```
python -m pip install -r requirements-dev.txt
python -m pytest -q
```

## Estrutura

```text
nfse/                 o programa (trava, certificado, assinatura, DPS, cliente HTTP, roteiro de teste)
testes/               testes automáticos (certificado falso, dados inventados)
ferramentas/          conferência de commit, validar DPS no XSD, ler as planilhas e PDFs oficiais
docs/                 histórico do projeto: diário, decisões, pendências, pesquisa
referencias/oficiais/ documentação oficial do governo (manuais, anexos, XSD) usada para construir o DPS
saida_nfse_teste/     (fora do GitHub) respostas e XML das notas de teste deste PC
```

## Segurança (resumo; detalhe em `nfse/LEIA-ME.md`)

- Certificado (`.pfx`/`.p12`) e **senha** nunca no repositório, em arquivo, no log ou em chat. A senha só existe na variável `NFSE_CERT_SENHA` da janela aberta ou digitada no terminal.
- Só produção restrita; liberar produção real exige mudar `nfse/trava.py` de propósito, com decisão registrada em `docs/cofre/decisoes/`.
- Dados de teste inventados (ADR-05). O gancho de commit (`ferramentas/checar_commit.py`) barra credencial e CPF/CNPJ válido fora do exemplo.
- Ligar a proteção uma vez por PC: `git config core.hooksPath .githooks`.

## Documentação

| Para… | Abra |
|---|---|
| Onde paramos e o que falta | [`docs/cofre/Onde paramos.md`](docs/cofre/Onde%20paramos.md) · [`docs/cofre/Pendencias.md`](docs/cofre/Pendencias.md) |
| O que o governo exigiu e por quê (09/11/2026) | [`docs/cofre/diario/2026-11-09.md`](docs/cofre/diario/2026-11-09.md) |
| Onde mexer no código | [`docs/cofre/Onde mexer.md`](docs/cofre/Onde%20mexer.md) |
| Regras de negócio do prestador, filtradas do Anexo I | [`docs/pesquisa/`](docs/pesquisa/) |
| Documentação oficial do governo | [`referencias/oficiais/`](referencias/oficiais/LEIAME.md) |
| De onde este projeto veio | [`docs/cofre/Origem.md`](docs/cofre/Origem.md) |

Projeto interno da Rede Andrade.
