---
tipo: decisao
data: 2026-12-14
status: aceita
---
# ADR-16: Liberação da nota real do Hotel Bahia

## Decisão
Em 14/12/2026 o João pediu: "esquece o teste, vamos botar pra emitir nota do bahia já". O Hotel Bahia passa a `perfil: producao` e o CNPJ dele entra em `nfse/producao_liberada.json` do Servidor RA. Amplia a ADR-14 (antes só Cecomtur).

## O que continua valendo
- Cada nota pede o clique e a confirmação dele. Certificado escolhido pelo CNPJ de dentro dele; senha só na memória.
- Outros hotéis continuam bloqueados: cada um precisa de pedido e registro.

## Riscos aceitos e avisados
- Nenhuma nota de teste do Bahia foi enviada antes (certificado anterior vencido). A primeira nota real é a primeira prova.
- A aba Enviar usa as caixas da Cecomtur: não enviar nota do Bahia por ela.
- O histórico mistura as notas dos dois hotéis, sem coluna de hotel.

## Emissão no PC do João (14/12/2026)
O João pediu: "todas as emissões de notas, teste ou real, será no PC do João; o que atualizar aqui atualiza lá também". A liberação do Bahia passa a ir pelo GitHub, em `nfse/producao_hoteis.json`, somada à lista local de cada PC (`trava.exigir_cnpj_liberado`). Continuam exigidos o certificado do CNPJ, a senha e o clique em cada nota. O Painel atualiza o projeto (`git pull --ff-only`) antes de ligar a tela.
