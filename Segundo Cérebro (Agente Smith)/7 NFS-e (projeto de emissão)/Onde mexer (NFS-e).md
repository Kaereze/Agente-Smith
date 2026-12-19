# Onde mexer

| Quero mexer em… | Arquivo |
|---|---|
| Endereços permitidos, `tpAmb`, parar se o governo disser que é produção | `nfse/trava.py` (só de propósito, com decisão do João registrada em `docs/cofre/decisoes/`) |
| Abrir o `.pfx`, CNPJ, validade, "Autenticação do Cliente" | `nfse/certificado.py` |
| Assinatura XMLDSIG (SHA-256 / SHA-1), conferência | `nfse/assinatura.py` |
| Montar o DPS e o cancelamento (ordem dos campos, IBS/CBS, totais de tributos, tomador) e validar no XSD | `nfse/dps.py` |
| Conversa com o governo (certificado, repetição só em consulta, declaração UTF-8) | `nfse/cliente.py` |
| CPF, CNPJ, dinheiro, datas, Id da DPS | `nfse/validacao.py` |
| Roteiro do teste, resumo antes de emitir, leitura dos erros do governo | `nfse/primeiro_teste.py` |
| Roteiro, regras de segurança, o que o governo exige, tabela de erros | `nfse/LEIA-ME.md` |
| Dados de um teste (hotel, IM, valor, tomador, `n_dps`) | `nfse/dados_teste*.json` (fora do GitHub); modelo em `nfse/exemplo_dados_teste.json` |
| Conferir um DPS no XSD sem internet | `ferramentas/validar_dps_contra_xsd.py` |
| Procurar uma regra de negócio do governo | `referencias/oficiais/documentacao_homologacao/` (Anexo I, aba RN) e `docs/pesquisa/` |
| Proteção de commit | `ferramentas/checar_commit.py`, `.githooks/pre-commit`, `.gitignore` |

Testes: `testes/test_nfse_*.py`. **Certificado e senha nunca no repositório.**
