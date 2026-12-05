# Cadastro de hotéis e agentes

**A única fonte é a planilha de divisão de hotéis** (aba `DIVISÕES DE HOTEIS`). O antigo `hoteis.json` foi apagado em 05/12/2026.

| Quero… | Faça na planilha |
|---|---|
| Passar um hotel para outro agente | Mova a linha do hotel (com o e-mail da caixa) para o bloco do agente |
| Cadastrar um hotel novo | Escreva o hotel e o **e-mail da caixa** no bloco do agente |

O PC principal olha a planilha a cada 2 minutos (ajuste `google.planilha_hoteis_segundos`) e leva a mudança para o Cadastro_Hoteis da Central. A planilha é só lida.

**Cuidados:** hotel tirado da planilha não é apagado do Painel; e-mail novo para um hotel que já existe só gera aviso; muitas mudanças de uma vez não são aplicadas. O aviso aparece em Monitoramento → Cadastro.

Outro nome que o formulário usa para um hotel (apelido) fica em `config.json`, em `apelidos_hoteis`.
