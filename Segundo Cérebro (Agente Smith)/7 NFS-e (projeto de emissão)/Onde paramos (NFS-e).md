# Onde paramos (11/12/2026)

## 14/12/2026: Hotel Bahia na tela (só teste)
- Ver `diario/2026-12-14.md`. Um certificado por hotel, escolhido pelo CNPJ. Falta o certificado novo do Bahia.

## 12/12/2026: base de casa, branch pc-conferente e tela no Painel
- Ver `diario/2026-12-12.md`. A tela agora usa a porta 8780; o Painel Fiscal a mostra em Notas fiscais (só João).

## Feito
- **12/12: o desenvolvimento passa para o Servidor RA.** Instalação e o que falta: `Passagem para o Servidor RA.md`.
- **Primeira NFS-e criada na produção restrita (HTTP 201)** em 09/11/2026 com o certificado A1 de teste do hotel piloto (Boa Viagem, Recife, IBGE 2611606). Ambiente de teste: não vale como nota.
- Certificado, conexão (ADN 200, Sefin 404 E2404), assinatura **SHA-256 aceita** (P-19 fechada) e DPS validado no XSD oficial de 20/10/2026.
- 11/11: erro de TLS do PC do João resolvido (cadeia GlobalSign R46 em `referencias/cadeia_tls/`).
- 11/11: **arquivo único `nfse/nota.json`** com número, data e hora automáticos.
- 11/11: `ferramentas/conferir_certificados.py` e tabela `nfse/hoteis.json` (fora do GitHub).
- Projeto no GitHub (`Kaereze/NFS-E-AUTOMATIC`); testes passando (83).

- 10/12: **perfil `producao`** em `nfse/dps.py`: DPS idêntico ao de uma nota real do hotel Cecomtur (esquema 1.02 de 08/12/2026, guardado em `referencias/oficiais/xsd_producao_1.02/`). Só gera e valida; a trava continua barrando o envio. 96 testes passam. Ver `diario/2026-12-10.md`.

- 10/12: **emissão de nota real pronta (ADR-14)**, com travas: CNPJ liberado em `nfse/producao_liberada.json`, conexão confirmada, frase `EMITIR NOTA REAL` e tudo guardado em `saida_nfse_real/`. A tela tem o botão "Preparar para emitir". 126 testes passam. **Nenhuma nota real enviada ainda.**

- 10/12: **primeira nota real pela tela (ADR-15, botão "Emitir agora")**: NFS-e nº 3299, DPS série 1 nº 4. O robô pulou sozinho os nº 1 a 3 da série 1, que já eram notas de 28/11/2026. Na mesma tarde: diárias divididas com centavo usam o total da reserva; o pagamento é conferido; o estacionamento é achado mesmo com o OCR bagunçado; a chave com letras abre o PDF. 161 testes passam.

- 11/12: **tela redesenhada, OCR por seções e rascunho editável** (feito em casa, sem certificado). O rascunho mostra `VALOR DO CONSUMO:` vazio quando o item está marcado e aceita texto digitado, que vale para a nota. 175 testes passam. Ver `diario/2026-12-11.md`.

## Aprendido
- Detalhe em `diario/2026-11-09.md` e `diario/2026-11-11.md`.
- O governo reporta um erro por vez; CPF/CNPJ do tomador precisam existir na Receita; IBS/CBS é obrigatório desde 01/10/2026.
- **A API de DANFSe do governo foi suspensa em 03/08/2026**: o PDF precisa ser gerado pelo robô (NT-008).

## Próximo passo
0. **João:** conferir no portal as notas 3110, 3116 e 3128 (28/11/2026, série 1, programa `PAINEL-NFSE-0.1`), que não têm registro neste projeto. Se alguma foi engano, cancelar dentro do prazo.
1. João: emitir pelo `nota.json`, depois consultar e cancelar (passos 4, 5 e 6 do roteiro).
2. Rodar `conferir_certificados.py` na pasta `CERTIFICADOS TESTE` e preencher `im` e `cod_municipio` por hotel.
3. Gerar o DANFSe em PDF a partir do XML (NT-008).
4. Definir de onde vêm os pedidos e ligar ao robô, com conferência humana.
5. Com o contador: total de tributos, ISSQN, IBS/CBS, consumo/estacionamento.

- 12/12: a tela roda dentro do Painel (aba Notas fiscais) e o João digita a senha do certificado lá; não precisa mais de janela preta. Ver `diario/2026-12-12.md`.
