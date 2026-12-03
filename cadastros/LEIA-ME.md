# Cadastros (edite à mão)

Arquivos JSON que mandam no sistema. Mudou aqui e subiu para o GitHub: o PC principal aplica.

## O agente de cada hotel vem da planilha de divisão (desde 03/12/2026)

Para passar um hotel a outro agente, mude na **planilha de divisão de hotéis** (aba `DIVISÕES DE HOTEIS`): em até 10 minutos o PC principal leva a mudança.
Se trocar o agente só no `hoteis.json`, a planilha desfaz. Hotel novo, tirado ou e-mail da caixa continuam pelo `hoteis.json`.

## hoteis.json: cada hotel e o agente dele

Um hotel por linha:

```json
{"hotel": "NOVO CWB", "agente": "João", "email": "notafiscal@novocwb.com.br", "apelidos": ["CWB"]},
```

| Quero… | Faça |
|---|---|
| **Passar um hotel para outro agente** | Troque o nome em `"agente"` (João, Clara, Cristian, Bernardo ou Camila) |
| **Cadastrar um hotel novo** | Copie uma linha, troque os dados. Toda linha termina com vírgula, menos a última |
| **Tirar um hotel** | Apague a linha |
| **O formulário usa outro nome para o hotel** | Ponha esse nome em `"apelidos"`, ex.: `["Governador Valadares"]` |

**Depois de salvar:**
1. Suba para o GitHub (peça ao Claude).
2. No PC principal, rode **Atualizar este PC** no Monitoramento (ou espere a entrega).
3. Em até 10 minutos o principal grava a mudança na aba **Cadastro_Hoteis** da Central. A partir daí o robô e o Painel dos 4 PCs usam o cadastro novo.
4. Confira em **Monitoramento → Cadastro**: lá aparece o que foi aplicado e o que ainda não bate entre o arquivo e a Central.

**Cuidados:**
- Se o arquivo tiver erro (agente que não existe, hotel repetido, vírgula faltando), **nada** é aplicado. O Monitoramento diz o que corrigir.
- Na primeira vez que o PC principal vê o arquivo, ele só guarda a versão: não sobrescreve nada da Central.
- A caixa de e-mail de cada hotel no Outlook (qual PC tem qual caixa) não muda por aqui: isso é do Outlook de cada PC.
