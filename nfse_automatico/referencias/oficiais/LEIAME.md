# Documentação oficial do governo (NFS-e Nacional)

Baixada em **09/11/2026** do portal `https://www.gov.br/nfse/pt-br/biblioteca/documentacao-tecnica`. O conteúdo do portal é publicado sob a licença Creative Commons Atribuição-SemDerivações 3.0: os arquivos aqui são as **cópias originais, sem alteração**. Reconfira o portal de tempos em tempos: os esquemas mudam (o de teste de 20/10/2026 já era mais novo que o de Produção de 09/02/2026).

| Pasta | O que é | Quando usar |
|---|---|---|
| `xsd_prod_restrita/` | **Esquemas XSD da produção restrita (20/10/2026), já extraídos** | **Sempre** na validação e na emissão de teste |
| `documentacao_homologacao/` | Documentação técnica de **Homologação/testes**: Anexo I (leiaute e regras do DPS), Anexo II (eventos), Anexos B e C (NBS e INDOP), guias do Emissor Nacional, `esquemas_prod_restrita_20261020.zip`, e as **notas técnicas 001 a 009** da reforma tributária (IBS/CBS) com as tabelas de correlação | Para achar a regra de um erro e os códigos do IBS/CBS |
| `xsd_producao_1.02/` | XSD **v1.02 de 08/12/2026** (produção real), usado só pelo perfil `producao` de `nfse/dps.py` (não envia nada) | Para conferir o DPS no formato da nota real |
| `documentacao_producao/` | Documentação da **Produção**: manuais das APIs (contribuintes, municípios, ADN, CNC), Anexos, XSD de Produção (zip) | Para o dia em que a produção real for liberada; **não use o XSD daqui no teste** |

Dicas:
- As regras de negócio estão no **Anexo I, aba "RN DPS_NFS-e"**. A tabela tem células mescladas: confira a regra importante na planilha original. `ferramentas/dump_xlsx.py` converte uma planilha em texto e `ferramentas/filtrar_regras_prestador.py` filtra as regras do prestador. Um resultado já filtrado está em `docs/pesquisa/`.
- Para PDFs: `ferramentas/pdf_para_txt.py <pasta com PDFs> <pasta de saída>`.
- O código de classificação tributária do IBS/CBS de cada serviço está na **tabela de correlação** (`rtc__anexo_viii...xlsx`), por item da LC 116 e NBS. Hospedagem (09.01, NBS 1.0303.11.00): INDOP 030101, cClassTrib 200048.

## Atualização de 11/12/2026 (baixado do portal, cópias originais)
- `documentacao_producao/`: **Anexo I v1.02 de 10/12/2026** (só corrige "destdor" → "tomador" em textos; nenhum campo mudou em relação ao de 08/12) e o **manual de municípios do ADN v2.0**.
- `documentacao_homologacao/`: **NT-008 v1.03** do DANFSe (`rtc__nt-008-se-cgnfse-danfse-v1-03.pdf`). Falta conferir o que mudou em relação à v1.02.
- Links quebrados no portal (devolvem página de erro): NT-004 v2.00, Anexo VI v1.01.03 e zip de XSD RTC v1.00. Não baixados.
- Mapa das APIs e exemplo de DPS de hotelaria: `docs/pesquisa/Mapa das APIs e da nota de hotelaria.md`.

## Atualização de 10/12/2026 (baixado do portal, cópias originais)
- `documentacao_producao/`: Anexo II **v1.02** (eventos, 08/12/2026), Guia do Emissor Nacional Web **v1.4** (08/12/2026), manual de contribuintes da API do Emissor Público v1.0 e da API do ADN **v1.1** (03/11/2026).
- `documentacao_homologacao/`: Anexos I e II da produção restrita **v1.02** (08/12/2026), XSD da produção restrita de 08/12/2026, Guia Web v1.4 com formulário IBS/CBS, **NT 009 v1.02**, Anexo VI **v1.04.02** e **NT 010** (NFS-e Via).
- O zip de XSD da produção restrita de 08/12/2026 tem **os mesmos arquivos** do XSD de produção 1.02 (`xsd_producao_1.02/`).
- Endereços (página "Documentação Atual", 09/12/2026): Sefin produção v1.01 `sefin.nfse.gov.br/SefinNacional`, **v1.02 `sefin.nfse.gov.br/v2`**; ADN v1.02 `adn.nfse.gov.br/v2`. Os Swaggers (`/docs/index`) só abrem com certificado.
- **IBS/CBS:** o Anexo I 1.02 traz a regra E0855 (obrigatório a partir da competência 01/10/2026), marcada para DPS do prestador. Mesmo assim, a nota real do Cecomtur nº 3289 (Emissor Web, competência 10/12/2026) foi autorizada (cStat 100) **sem** grupo IBS/CBS. O robô segue a nota real; se o governo recusar com E0855, o grupo entra (hospedagem: cIndOp 030101, cClassTrib 200048, NT 009 item 2.16).
