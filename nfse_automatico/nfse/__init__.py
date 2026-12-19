"""Emissão de NFS-e pelo Emissor Nacional (Sefin Nacional / ADN).

Projeto independente (separado do Painel Fiscal em 09/11/2026). Teste (produção restrita) e nota REAL só para CNPJ liberado
(ADR-14 e ADR-16); a trava que separa os dois fica em `nfse/trava.py`.

Regras que valem para tudo aqui (ver nfse/LEIA-ME.md):
- Certificado (.pfx/.p12) e senha NUNCA entram no repositório, no log nem na conversa.
- Nada é emitido sem uma pessoa conferir e confirmar.
- POST de emissão nunca é repetido sozinho (pode duplicar nota).
- Dados de teste são sempre inventados (ADR-05).
"""
