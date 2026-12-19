# Registro das alterações de 12/12/2026 (para o Claude do Servidor RA)

Resumo da conversa de 12/12/2026 entre o João e o Claude, no PC dele (`DESKTOP-GA8IJAU`). Não tem dado de hóspede.
Para instalar no Servidor RA, ver `Passagem para o Servidor RA.md`. As decisões completas estão nos ADRs, no cofre do Painel.

## O que o João pediu e o que foi feito

| # | Pedido dele | O que foi feito | Onde |
|---|---|---|---|
| 1 | Puxar os commits e juntar este projeto com o Painel | Junção feita | Painel |
| 2 | NFS-e Automática dentro da aba Notas fiscais, no Servidor RA e no PC dele | Tela de emissão na aba, só para o João | ADR-15 |
| 3 | Sem janela preta: "somente a opção pra colocar a senha do certificado" | A aba pede a senha e o Painel liga este projeto por trás. A senha não é gravada | ADR-17; `tela.py --pelo-painel` |
| 4 | Tirar a cara de HTML e as barras; guardar o histórico das notas | Tela nativa em React, com aba Histórico | ADR-18; `GET /api/historico` |
| 5 | Projeto de verdade, em React, pensando no celular; ver a nota antes de emitir | Depois do print abre o conferente com a prévia; CEP obrigatório só para CNPJ | ADR-19 |
| 6 | Não conferir um por um | Um botão **Conferir** ao lado de Emitir | ADR-19 |
| 7 | "Uma API que busca os CNPJs todos" | CNPJ preenche razão social e endereço (BrasilAPI e Minha Receita; só o CNPJ é enviado) | ADR-20; `cnpj.js` |
| 8 | Os dados não vinham certos do print | Leitor refeito pelas regras abaixo | `nfse/reserva.py` |
| 9 | "ISS 2,5% não deve contar nunca" | Fora do valor **e** da conferência do pagamento | `nfse/reserva.py` |
| 10 | Pré-visualizar como a nota vai ficar, deixando claro que não vale | Botão **Ver como fica a nota**, com marca d'água e sem número, chave ou QR Code | ADR-21; `previaNota.js`, `NotaPrevista.jsx`, `danfse.dados_do_hotel` |
| 11 | Enviar tudo e atualizar o Servidor RA; vai parar de programar no PC dele | GitHub, pedido de atualização, aviso de projeto desatualizado, pasta para pendrive | `Passagem para o Servidor RA.md` |

## Leitura do print da reserva (como ele explicou)
- **Nº da estada:** o quadro no canto do print.
- **Hóspede:** a linha "Hóspede". Não usar as datas de check-in e check-out do cabeçalho.
- **Diárias e apartamentos:** contar e somar pela tabela de DIÁRIAS; check-in e check-out saem dela.
- **Pagamentos:** somar e cruzar com o valor pedido, para ver se há mesmo pagamento daquele valor.
- **Total das diárias:** o rodapé da tabela. **Total geral:** o SUBTOTAL, que pode ter consumo, estacionamento e outros.
- **ISSQN de 2,5%:** nunca entra, em nenhum lugar onde apareça.
- O valor de cada diária pode variar; o que conta é o **total**.

## Erros já cometidos (não repetir)
- Tirei o ISS do valor da nota, mas o aviso de pagamento ainda comparava com o total **com** a taxa. Uma regra sobre um valor
  vale em todo lugar onde esse valor é comparado.
- A tela mostrava "N diárias × R$ x" numa conta que não fechava o total.
- O leitor exigia três barras cinza e falhava com print sem consumo ou com moldura escura do visualizador.
- Uma demonstração ficou em janela visível e ele começou a digitar no campo da senha.

## Como ele gosta de trabalhar
- Português simples, sem jargão; datas absolutas.
- Tela em React com as peças e o visual do Painel: sem página HTML solta, sem quadro (iframe), sem barra de rolagem à
  mostra, nada com cara de coisa pega do Google. Testar também em 390 px (celular). React Native pode entrar no futuro.
- Regras de negócio fora dos componentes (`telas/notas/regras.js`, `previa.js`, `previaNota.js`).
- Tela nova: mostrar o desenho para ele aprovar antes de construir.
- Antes de emitir ele precisa **ver exatamente o que vai na nota**. Nada de atalho que emita sem o Conferir e a confirmação.
- Demonstração em navegador sem janela, com dados inventados.

## Como testar e aplicar
- **Painel:** `.venv\Scripts\python.exe -m pytest` e `ruff check testes src`. Tela: em `app_react`, `npm ci` e
  `npm run build` (o resultado, `app_ui/v2`, vai no commit). Trabalhar num ramo, um commit por etapa, com teste verde.
- **Este projeto:** `python -m pytest -q`. Ligar a checagem de commit uma vez: `git config core.hooksPath .githooks`.
- **Reiniciar o Painel:** com `PYTHONPATH=src`, `python -c "import atualizador; atualizador.so_reiniciar()"`. Leva uns
  15 s; conferir `logs/atualizacao.log`. Reiniciar desliga a tela de emissão (digitar a senha de novo).
- **Mudou só este projeto:** "Sair do certificado" e entrar de novo.
- **Atualizar outro PC:** botão Atualizar no Monitoramento. Atualiza só o Painel; este projeto, só com `git pull`.
- **Demonstração da emissão:** Painel em modo demonstração e uma **cópia** deste projeto em que a emissão é de mentira (nada
  vai ao governo). Os roteiros usados eram temporários e não foram para o GitHub.

## Segurança
- Nunca pedir, ler, imprimir ou gravar a senha do certificado nem o conteúdo de `.pfx`/`.p12`.
- Nunca digitar as frases de confirmação nem clicar em "Emitir agora": cada emissão é do João.
- Dados inventados em teste e documento. Nunca copiar, abrir ou fotografar dado real de hóspede.
- Commit, push e envio só quando ele pedir. Etiqueta no Painel reinicia os outros PCs: só com o OK dele.
- **O repositório do Painel é público** (`Kaereze/Agente-Smith`, o mesmo que `Notas-Fiscais`); este é privado. O que for
  interno ou sensível fica neste.

## Onde paramos
- Painel `main`: `f75be06`. O PC do João e o Servidor RA confirmados nessa versão às 12:54 de 12/12/2026.
- **Falta no Servidor RA:** `git pull` neste projeto e juntar o histórico das notas.
- Este projeto `main`: o commit que traz este arquivo (a leitura nova entrou em `fb29964`).
- Cada PC guarda as próprias notas: emitir de um só, e juntar o histórico antes (ver a Passagem).
- Falta: ver um print real com ISSQN; comparar a pré-visualização com o PDF de uma nota de verdade; confirmar o texto da
  média por noite quando as diárias diferem muito; tirar `nfse/tela/index.html` quando ele autorizar; um teste antigo do
  Painel que falha (`test_gerencia_mail_analytics`); decidir se o repositório do Painel passa a privado.
