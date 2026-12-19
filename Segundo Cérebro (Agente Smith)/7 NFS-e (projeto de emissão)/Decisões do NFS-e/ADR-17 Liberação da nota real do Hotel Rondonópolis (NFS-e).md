---
tipo: decisao
data: 2026-12-15
status: aceita
---
# ADR-17: Liberação da nota real do Hotel Rondonópolis

## Decisão
Em 15/12/2026 o João pediu para deixar funcionando "até emitir nota pro Rondonópolis" e passou o XML da última nota do hotel
(nº 147, 12/12/2026, Emissor Web). O Rondonópolis passa a `perfil: producao` e o CNPJ dele entra em `nfse/producao_hoteis.json`.
Amplia as ADR-14 (Cecomtur) e ADR-16 (Bahia).

## Dados tirados da nota real
- Inscrição municipal, telefone e `pTotTribSN` 2,00 (Simples, `opSimpNac` 3, `regApTribSN` 1, `regEspTrib` 0).
- A nota real **não leva** `cTribMun`: o campo fica vazio. Serviço 09.01.01, NBS 103031100, ISS sem retenção.
- A nota do Emissor Web usa a série 70000; o robô continua na série 1 (a numeração dele é própria).

## Formato igual ao da nota 147 (15/12/2026, pedido do João: "usa o formato da minha nota")
- O DPS leva o e-mail do prestador depois do telefone (campo opcional do esquema 1.02).
- Descrição própria do hotel (`"descricao_estilo": "despesas_total"` em `nfse/nota_rondonopolis.json`): as diárias saem como
  `... QUANTIDADE DE DIÁRIAS : 1   DESPESAS DE HOSPEDAGEM: R$ 65,29`, sem "VALOR DA DIARIA", com os 3 espaços da nota real.
  Conferido letra por letra com a nota 147. Consumo, estacionamento e outras despesas seguem as linhas de sempre depois dela
  (não há nota do Rondonópolis com consumo para copiar: conferir na primeira).
- A prévia ao vivo da tela (React) ainda escreve "VALOR DA DIARIA"; a janela "Emitir esta nota?" e o XML usam o texto do Python.
- Texto digitado à mão no rascunho (`descricao_manual`) continua valendo no lugar do montado.

## O que continua valendo
- Cada nota pede o clique e a confirmação dele. Certificado escolhido pelo CNPJ de dentro dele; senha só na memória. A mesma
  senha abre os certificados do Cecomtur, do Bahia e do Rondonópolis (o João confirmou); por isso não há segunda senha.
- Documentação oficial: a prefeitura usa o Emissor Nacional desde 01/11/2026 (Decreto 13.549/2026). Nada nela fala de senha
  diferente: cada `.pfx` tem a senha de quem o emitiu.

## Riscos aceitos e avisados
- Nenhuma nota de teste do Rondonópolis foi enviada antes. A primeira nota real é a primeira prova.
- A validade do `RONDONOPOLIS.pfx` ainda não foi conferida (a tela não liga hotel com certificado vencido).
- A aba Enviar usa as caixas da Cecomtur: não enviar nota do Rondonópolis por ela.
