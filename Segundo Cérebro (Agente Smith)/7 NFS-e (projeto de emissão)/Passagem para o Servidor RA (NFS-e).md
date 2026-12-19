# Passagem para o Servidor RA (12/12/2026)

O João vai parar de programar no PC dele (`DESKTOP-GA8IJAU`) e continuar no **Servidor RA** (`DESKTOP-7M6539V`).
Este arquivo é para quem abrir o projeto lá (pessoa ou Claude).
O que mudou e por quê: `Registro das alterações de 12-12-2026.md`.

## Onde está o código
- **Painel:** `Kaereze/Agente-Smith` (o mesmo que `Kaereze/Notas-Fiscais`). **É público.** Ramos `main` e `nfse-no-painel`.
  Atualiza pelo botão do Monitoramento. Sem etiqueta, os outros PCs não mudam. Etiqueta só com o OK do João.
- **Emissão de NFS-e:** este repositório (`Kaereze/NFS-E-AUTOMATIC`, privado), ramo `main`. O Painel **executa o código desta
  pasta**. O botão Atualizar **não** o atualiza: aqui é `git pull`.

## Para terminar a instalação no Servidor RA
1. Achar a pasta deste projeto (o ADR-15 do Painel fala em `NFS-E AUTOMATIC`). `git status`; depois `git pull --ff-only`.
   Se o `nfse/nota.json` de lá estiver mudado, ele fica como está.
2. No Monitoramento, conferir que o Painel do Servidor RA está na mesma versão da `main`.
3. **Juntar as notas emitidas no PC do João** (pasta `LEVAR PARA O SERVIDOR RA` do pendrive). Antes, copiar a
   `saida_nfse_real` de lá para um lado. Depois: trazer só os arquivos que faltam; acrescentar em `notas_emitidas.csv` as
   linhas que faltam; em `ultimo_n_dps.txt` deixar o maior dos dois números. Nunca apagar nem substituir nota.
4. Para a aba Notas fiscais pedir a senha, o `config.local.json` da pasta do Painel precisa de
   `{"nfse": {"pasta": "<pasta deste projeto>", "pfx": "<arquivo do certificado>"}}` (o resto vem do `config.json`).
5. `nfse/nota.json` precisa ter `"perfil": "producao"` e os dados do hotel para emitir nota real. Há uma cópia do que estava
   no PC do João na pasta do pendrive, para comparar.
6. **Só o João:** copiar o certificado, digitar a senha, criar `nfse/producao_liberada.json` (ADR-14) e emitir.

**Emitir de um PC só.** Cada PC guarda as próprias notas; emitindo dos dois, o aviso de "já existe nota para este hóspede"
deixa de valer.

## Como o João gosta de trabalhar
- Responder em português simples, sem jargão; datas absolutas.
- Telas em React, com a cara do Painel e desenho próprio (nada de página HTML, quadro ou barra de rolagem), já pensando no
  celular. Tela nova: desenho para ele aprovar antes de construir.
- Demonstração sempre em navegador sem janela e com dados inventados (ele já digitou numa janela de teste).
- Nunca abrir, fotografar nem copiar dado real de hóspede para teste ou documento. CPF/CNPJ de exemplo: os do CLAUDE.md.
- Commit, push e envio só quando ele pedir. Nunca ler senha nem o conteúdo do certificado; emissão é decisão dele.
- Antes de emitir: conferente com a prévia da nota e um botão Conferir. CEP e endereço obrigatórios só para CNPJ.
- Leitura do print: vale o total da reserva; ISSQN de 2,5% nunca entra; datas pela tabela de diárias (topo de `nfse/reserva.py`).

## Falta ver
- Primeira reserva real com ISSQN no print (só foi testado com print inventado).
- Comparar a pré-visualização (ADR-21 do Painel) com o PDF de uma nota de verdade.
- Média por noite na descrição quando as diárias têm preços muito diferentes: confirmar o texto com o João.
- `nfse/tela/index.html` (a página antiga) pode sair quando ninguém mais abrir a tela fora do Painel.
- Painel: um teste falha desde antes, sem relação (`test_gerencia_mail_analytics`, "faltando_agente").
- O repositório do Painel está público, com e-mails e IDs de planilha no `config.json`: decidir se fecha.
