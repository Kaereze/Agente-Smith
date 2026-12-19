# NFS-e Automática (Rede Andrade)

Projeto de emissão de NFS-e pelo Emissor Nacional, com conferência humana. Veio do repositório do Painel Fiscal (ver `docs/cofre/Origem.md`) e agora é independente.

## Antes de qualquer coisa, leia (nesta ordem)
0. `docs/cofre/Registro das alterações de 12-12-2026.md` (o que mudou e como o João gosta de trabalhar) e, no Servidor RA,
   `docs/cofre/Passagem para o Servidor RA.md`.
1. `docs/cofre/Onde paramos.md` e `docs/cofre/Pendencias.md`.
2. `nfse/LEIA-ME.md` (roteiro, regras de segurança, o que o governo exige no DPS, tabela de erros).
3. `docs/cofre/diario/2026-11-09.md` (o que o governo cobrou e como foi resolvido) e `docs/cofre/Onde mexer.md`.

## Regras que não mudam
- **Nunca** peça, leia, imprima ou grave a senha do certificado, nem o conteúdo de `.pfx`/`.p12`. Ela só existe na variável `NFSE_CERT_SENHA` da janela do usuário ou digitada por ele no terminal. Você não consegue digitá-la por ele, e isso é de propósito.
- **Nunca** digite por ele as frases de confirmação (`EMITIR TESTE`, `CANCELAR TESTE`). Cada emissão é uma decisão humana.
- **Só produção restrita.** Não afrouxe `nfse/trava.py` sem pedido explícito do João e registro em `docs/cofre/decisoes/` (ADR). O precedente é o ADR-13.
- **Dados inventados** em testes e documentos (ADR-05). CPF/CNPJ de exemplo: `111.444.777-35` e `11.222.333/0001-81`. Dados do hotel piloto (CNPJ, IM) ficam só em `nfse/dados_teste*.json`, que o `.gitignore` não deixa subir.
- **Commit, push e qualquer envio ao GitHub só quando o João pedir.**
- Responda em português simples, sem jargão; datas absolutas.

## Como trabalhar
- **O governo reporta um erro por vez, em ordem de código.** Não corrija chutando: ache a regra na tabela RN do Anexo I (`referencias/oficiais/documentacao_homologacao/`, planilha `anexo_i...prodrest`; ferramentas em `ferramentas/`) e o campo no XSD de `referencias/oficiais/xsd_prod_restrita/`, e corrija tudo de uma vez.
- **Use sempre o XSD e a documentação de "Homologação/testes"**, não os da "Documentação Atual (Produção)".
- Antes de pedir uma emissão ao usuário: `python ferramentas/validar_dps_contra_xsd.py nfse/dados_teste.json` e `python -m pytest -q`.
- Cada tentativa de emissão precisa de `n_dps` novo; `dh_emi` e `competencia` de agora.
- Comandos de emissão são rodados **pelo usuário** no PowerShell dele (a senha não passa por você). Você prepara os dados e explica a saída.
- Ao terminar uma etapa: atualize `docs/cofre/diario/AAAA-MM-DD.md`, `Onde paramos.md` e `Pendencias.md`; decisão do João vira nota em `docs/cofre/decisoes/`.
- Mexeu no código: `python -m pytest -q` tem que passar.
