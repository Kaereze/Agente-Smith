# Pendências (11/12/2026)

## Teste (produção restrita)
- [ ] **Emitir** pelo `nfse/nota.json` e anotar a chave de 50 dígitos.
- [ ] **Consultar** uma nota de teste pela chave de acesso (`consultar`).
- [ ] **Cancelar** uma nota de teste (`cancelar`, motivo 1, 2 ou 9; texto de 15 a 255 letras).
- [x] **DANFSe (PDF)**: gerado pelo robô a partir do XML (`python -m nfse.primeiro_teste danfse`; `nfse/danfse.py`). A API do governo foi suspensa em 03/08/2026. Cabeçalho, logo, fontes e QR Code conferidos com a NT 008 em 11/11/2026; falta comparar o desenho do Anexo I (imagem) e as medidas em cm de cada bloco.
- [ ] Testar tomador com **CNPJ real** de outra empresa do grupo (precisa existir na Receita).
- [ ] Testar cenários: valores e diárias diferentes, e um erro de propósito.
- [x] ~~P-19: algoritmo de assinatura~~ → SHA-256 aceito (09/11/2026).
- [x] ~~P-34: leiaute do DPS e do evento~~ → validado no XSD de teste.
- [x] ~~Erro de TLS (CERTIFICATE_VERIFY_FAILED)~~ → cadeia GlobalSign R46 incluída (11/11/2026).
- [~] P-21: motivos de cancelamento 1, 2 e 9; falta testar o cancelamento.

- [ ] **João:** reservas Hotelbeds/FATURA: a nota pelo print leva só o pago direto ao hotel, tudo, ou nada (usar o voucher)?
- [ ] Testar no PC da empresa o OCR por seções e o rascunho editável com prints reais de outras reservas.
- [ ] Ver o que a NT-008 v1.03 (`referencias/oficiais/documentacao_homologacao/`) muda em `nfse/danfse.py`.

## Vários hotéis
- [ ] Rodar `ferramentas/conferir_certificados.py` na pasta `CERTIFICADOS TESTE` (fecha a conferência de validade/CNPJ, P-23).
- [ ] Preencher `im` e `cod_municipio` de cada hotel em `nfse/hoteis.json`.
- [ ] Fazer o robô escolher hotel, CNPJ, IM e `.pfx` a partir de `hoteis.json`.
- [ ] Parâmetros municipais de cada cidade (só visto o convênio de Recife).

## Para nota real (depende de decisão do João e do contador)
- [x] ~~Liberar o envio de produção~~ → pedido do João, ADR-14 e trava com modo produção (10/12/2026).
- [x] ~~Primeira nota real~~ → NFS-e nº 3299 pela tela, 10/12/2026 (DPS série 1 nº 4).
- [ ] Conferir a nota 3299 no portal do governo e comparar com o PDF do robô.
- [ ] **João:** de onde saíram as notas 3110, 3116 e 3128 (28/11/2026, série 1, `PAINEL-NFSE-0.1`)? Conferir no portal e cancelar se alguma foi engano.
- [ ] IBS/CBS (E0855): a nota 3299 saiu sem o grupo IBSCBS e foi aceita. Confirmar com o contador.
- [ ] Perfil producao: conferir com o contador `pTotTribMun` 5,00 (alíquota aplicada 2,50), ausência de IBS/CBS e a nota sem consumo (descrição omite o trecho).
- [x] ~~Cancelamento e consulta no esquema 1.02~~ → `cancelar --producao` e `consultar --producao` (10/12/2026); falta testar de verdade.
- [ ] **Total aproximado de tributos** (`vTotTrib`): hoje zerado no teste.
- [ ] Conferir **ISSQN (5%)** e **IBS/CBS** calculados pelo governo.
- [~] Consumo e estacionamento dentro da nota (P-01, P-22, P-24, P-26): a tela já faz nota só de consumo, só de estacionamento ou só de despesas (10/12/2026). Falta o contador dizer se estacionamento à parte vai como hospedagem (09.01) ou estacionamento (11.01).
- [ ] **Certificado A1 real** de cada hotel (os da pasta são de teste).
- [x] ~~ADR para liberar produção~~ → ADR-14.
- [ ] Como os pedidos chegam ao robô (hoje só o `nota.json` editado à mão).

- [ ] **Hotel Bahia:** certificado A1 novo (venceu em 11/12/2026), conferir o telefone e emitir uma nota de teste.

## Projeto
- [x] ~~Criar o repositório no GitHub~~ (`Kaereze/NFS-E-AUTOMATIC`).
- [ ] Commit e push das mudanças de 11/11 (só quando o João pedir).
- [ ] Decidir o que fazer com a branch `NFS-EaUTOMATIC` e a pasta `nfse/` no repositório do Painel.
