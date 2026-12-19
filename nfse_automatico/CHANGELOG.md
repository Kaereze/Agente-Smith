# Histórico de mudanças

Da mais nova para a mais antiga. O detalhe de cada dia fica em `docs/cofre/diario/`.

## 2026-12-16: Hotel Boa Viagem (Recife) com nota real

### Novo
- `nfse/nota_boa_viagem.json` (dados da NFS-e nº 808: não optante, ISS 5%, IM 8574294, cTribMun 501) e CNPJ liberado em `producao_hoteis.json` (ADR-18). Teste de ponta a ponta com certificado de teste e governo trocado por dublê.

## 2026-12-12: leitura do print e dados para a pré-visualização da nota

### Corrigido
- **Leitura do print:** datas pela tabela de DIÁRIAS; vale o total da reserva mesmo com noites de preços diferentes; aceita print sem consumo e com moldura escura.
- **ISSQN de 2,5% fica fora**, do valor da nota e da conferência do pagamento, onde quer que apareça.

### Mudou
- Tomador com CNPJ sem CEP barra a conferência (CPF continua opcional).

### Adicionado
- `GET /api/base` leva `ultima_nota`: nome, endereço e alíquota do hotel como o governo escreveu na última NFS-e (nada do hóspede). O Painel usa na pré-visualização e, se o campo faltar, avisa que este projeto está desatualizado.

## 2026-11-09: projeto separado do Painel Fiscal e primeira nota de teste

### Adicionado
- **Primeira NFS-e criada na produção restrita** (HTTP 201). SHA-256 aceito pelo governo (P-19 fechada).
- Grupo **IBS/CBS** no DPS (obrigatório a partir da competência 01/10/2026, E0855): hospedagem com `cIndOp 030101`, `cClassTrib 200048`, CST 200.
- `prestador_im` (E0116), `finNFSe` (E1235), `totTrib` conforme o regime do prestador (E0713/E0712) e **tomador opcional**.
- Declaração `<?xml ... UTF-8?>` na frente do XML enviado (E1229).
- `ferramentas/`: `validar_dps_contra_xsd.py`, `filtrar_regras_prestador.py`, `ler_xlsx.py`, `dump_xlsx.py`, `pdf_para_txt.py`, `checar_commit.py`.
- `referencias/oficiais/`: documentação oficial de Produção e de Homologação/testes, com o XSD da produção restrita de 20/10/2026.

### Mudou
- Ordem dos campos do DPS conforme o XSD de teste (`xDescServ` por último em `cServ`, `pAliq` depois de `tpRetISSQN`) e versão do leiaute 1.01.
- Alíquota do ISSQN deixa de ir no DPS para não optante com município ativo (E0617): o governo calcula.
- Cancelamento: autor em `CNPJAutor`, sem `nPedRegEvento`.
- Trava de resposta aceita `tipoAmbiente=0` **só** em erro 4xx (ADR-13). `1` (produção) continua barrado sempre.

### Corrigido
- O programa lia `r.text` (o campo é `texto`) e quebrava depois de uma consulta bem-sucedida.
- Erros do governo apareciam como `erro None: None` (o Sefin escreve `Codigo`/`Descricao` com maiúscula na emissão).
- Quando a trava barra, a mensagem agora mostra o status e o corpo da resposta.

## 2026-11-07: primeiro programa de teste (no repositório do Painel, branch NFS-EaUTOMATIC)

### Adicionado
- Pacote `nfse/`: trava de ambiente (`trava.py`), certificado A1 (`certificado.py`), assinatura XMLDSIG SHA-256/SHA-1 conferida de volta (`assinatura.py`), cliente HTTP com certificado que nunca repete envio (`cliente.py`), DPS e cancelamento em rascunho (`dps.py`) e o roteiro `python -m nfse.primeiro_teste`. 81 testes, todos com certificado e dados inventados.

### Segurança
- `*.pfx`, `*.p12`, a saída dos testes e os dados de teste do PC ficam fora do GitHub.
