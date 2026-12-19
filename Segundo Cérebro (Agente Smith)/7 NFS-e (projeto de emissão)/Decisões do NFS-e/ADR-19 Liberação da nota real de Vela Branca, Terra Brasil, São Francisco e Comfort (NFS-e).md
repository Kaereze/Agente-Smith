---
tipo: decisao
data: 2026-12-17
status: aceita
---
# ADR-19: Liberação da nota real de Vela Branca, Terra Brasil, São Francisco e Comfort e Jangadeiro e Casa Blanca

## Decisão
Em 17/12/2026 o João pediu para cadastrar mais hotéis e emitir nota real, e mandou o XML de uma nota real de cada um (Emissor Web, 12 a 15/12/2026).
Entram como `perfil: producao` (`nfse/nota_<hotel>.json`) e com o CNPJ em `nfse/producao_hoteis.json`: **Vela Branca** (Recife, NFS-e 512),
**Terra Brasil** (Porto Seguro, NFS-e 21), **São Francisco** (Curitiba, NFS-e 707) e **Comfort / Ponta Negra** (Natal, NFS-e 150).
Amplia as ADR-14, 16, 17 e 18. Nenhum dado de hóspede foi copiado dos XMLs.

## Dados tirados de cada nota
- **Vela Branca**: não optante (opSimpNac 1), ISS 5%, IM 8197830, cTribMun 501, tributos 11,33 / 0,00 / 5,00.
- **Terra Brasil**: Simples (opSimpNac 3, regApTribSN 1), pTotTribSN 2,00, sem IM, sem cTribMun, descrição "DESPESAS DE HOSPEDAGEM" (`despesas_total`, igual ao Rondonópolis).
- **São Francisco**: não optante, ISS 5%, sem IM, sem cTribMun, tributos 11,33 / 0,00 / 5,00.
- **Comfort (Ponta Negra)**: não optante, ISS 5%, sem IM, sem cTribMun, tributos 11,33 / 0,00 / 5,00. A nota de exemplo tinha tomador empresa (CNPJ com endereço).
- Todos: serviço 09.01.01, NBS 103031100, ISS sem retenção, sem grupo IBS/CBS (`c_class_trib` vazio), telefone e e-mail do prestador como na nota.
- Conferência feita: o DPS que o robô monta tem os mesmos campos e valores da nota de exemplo; só mudam série (70000 no Emissor Web, 1 no robô), versão do aplicativo e dados do hóspede.
- Caixas de formulário (as que já existem no espelho): `notafiscal@redeandrade{velabranca,terrabrasil,saofrancisco,comfort}.com.br`.

## Jangadeiro e Casa Blanca (mesmo dia, depois do primeiro envio)
- **Jangadeiro** (Aracaju, NFS-e 27): Simples (opSimpNac 3, regApTribSN 1), pTotTribSN 2,00, sem IM, sem cTribMun, certificado `JANGADEIRO.pfx`. O DPS do robô ficou idêntico ao da nota.
- **Casa Blanca** (Fortaleza, NFS-e 782): o João afirmou que é do Emissor Nacional e liberou. IM 8812802, cTribMun 001, ISS 5%, sem telefone. **Atenção:** o XML dessa nota é de outro formato (versão 1.01, PIS/COFINS, grupo IBS/CBS com cIndOp 030103 e cClassTrib 200048, tributos em valor e não em percentual, `tpEmis` 2). O robô monta o formato de sempre, sem esse grupo na nota real. Se o governo recusar, esse é o primeiro ponto a revisar. Para voltar atrás, tirar o CNPJ de `producao_hoteis.json`.

## Riscos avisados
- Nenhuma nota de teste desses hotéis foi enviada antes: a primeira nota real é a primeira prova (série 1 ainda não vista no governo para eles).
- Certificados escolhidos pelo nome na pasta (COMFORT - PONTA NEGRA.p12, SAO FRANCISCO.p12, VELA BRANCA.pfx, TERRA BRASIL.pfx). A tela pega o certificado pelo CNPJ de dentro dele e não liga hotel com certificado vencido; os `.pfx` antigos de Ponta Negra e São Francisco constavam vencidos em 04/12/2026.

## Braz (17/12/2026, depois dos outros)

- **Braz** (Curitiba, RAPR Administradora de Hoteis, NFS-e 674 do Emissor Web, 16/12/2026): não optante, ISS 5%, **com IM (8883583)** e sem cTribMun, tributos 11,33 / 0,00 / 5,00, telefone e e-mail da contabilidade como os demais. Certificado `BRAZ.pfx` (na pasta de certificados). Ficha `nfse/nota_braz.json`, CNPJ 39265789000148 em `producao_hoteis.json`. O João pediu para implementar e subir para os outros PCs.
- O Curitiba da tabela por município (`municipios_regras.json`) não pede IM (nota do São Francisco); o Braz leva IM porque a ficha dele traz. É por hotel, não por município.
- **Não confirmado:** o e-mail de envio `notafiscal@redeandradebraz.com.br` segue o padrão dos outros hotéis; não o vi na caixa. Para voltar atrás, tirar o CNPJ de `producao_hoteis.json`.
