---
tipo: decisao
data: 2026-12-16
status: aceita
---
# ADR-18: Liberação da nota real do Hotel Boa Viagem (Recife)

## Decisão
Em 16/12/2026 o João pediu para cadastrar o Boa Viagem e já emitir **nota real, sem etapa de teste**, com as mesmas regras dos outros
hotéis, e passou o XML da nota nº 808 do Emissor Web (13/12/2026). O Boa Viagem passa a `perfil: producao`
(`nfse/nota_boa_viagem.json`) e o CNPJ dele entra em `nfse/producao_hoteis.json`. Amplia as ADR-14 (Cecomtur), ADR-16 (Bahia) e ADR-17 (Rondonópolis).
O João pretende cadastrar depois os outros hotéis dele, um por vez.

## Dados tirados da nota real (nenhum dado de hóspede foi copiado)
- RA BOA VIAGEM HOTEL LTDA, CNPJ 57.727.966/0001-42, inscrição municipal 8574294, Recife (2611606), telefone e e-mail do prestador.
- **Não optante do Simples** (`opSimpNac` 1, `regEspTrib` 0): ISS de 5% (a nota 808 tem ISS de R$ 11,90 sobre R$ 238,00).
  Tributos aproximados 11,33 / 0,00 / 5,00, os mesmos do Cecomtur. Serviço 09.01.01, `cTribMun` 501, NBS 103031100, ISS sem retenção.
- A nota real não leva o grupo IBS/CBS: `c_class_trib` vazio.
- Tomador só com CPF e nome (sem endereço), como nos outros hotéis.
- O Emissor Web usa a série 70000 (a nota 808 era a DPS nº 676); o robô continua na série 1, que tem numeração própria.

## O que continua valendo
- Cada nota pede o clique e a confirmação dele. Certificado escolhido pelo CNPJ de dentro dele; senha só na memória.
- A descrição segue o formato de sempre. A nota 808 tem 3 espaços entre "DIÁRIAS : 1" e "VALOR DA DIARIA"; o robô escreve 1 espaço
  (só aparência, não muda valor nem tributo). Se o João quiser igual, vira um estilo do hotel, como o do Rondonópolis.

## Riscos aceitos e avisados
- Nenhuma nota de teste do Boa Viagem foi enviada antes. A primeira nota real é a primeira prova (série 1 e `cTribMun` 501 ainda não vistos no governo).
- Na pasta de certificados (CERTIFICADOS TESTE) o certificado do hotel é o `BOA VIAGEM.p12` (renovado em 11/11/2026; o `.pfx` antigo constava vencido). A validade dele só aparece na tela, depois da senha: a tela não liga hotel com certificado vencido.
- Caixa do hotel: `notafiscal@redeandradeboaviagem.com.br` (informada pelo João em 16/12/2026). O Painel lê os formulários dela só se o mesmo endereço estiver no `Cadastro_Hoteis` e aberto no Outlook do PC do João.
