# Histórico de versões

O que mudou em cada entrega do robô Solicitações NF e do Painel Fiscal, da mais nova para a mais antiga.

- **Versão = data da entrega** (`AAAA.MM.DD`), com uma etiqueta no git de mesmo nome. Segunda entrega no mesmo dia:
  `AAAA.MM.DD.1`, `.2`… (etiqueta publicada nunca é movida). O Painel
  continua mostrando o commit (ex.: `f9d21f1 19/10`) em Máquinas.
- Categorias: **Adicionado**, **Mudou**, **Corrigido**, **Removido**, **Segurança**.
- Entradas antigas não são reescritas; só se acrescenta no topo. O detalhe de cada dia fica no diário do
  [Segundo Cérebro](Segundo%20C%C3%A9rebro/4%20Hist%C3%B3rico/Di%C3%A1rio/).

## [Não publicado]

### Adicionado
- Notas fiscais: "Emitir conferidas (N)" aparece em toda a aba (Pendentes, conferência, Histórico e Enviar), leva as conferidas de **todos os hotéis** e agrupa por hotel na revisão. Apagado, o motivo aparece escrito. Nada sai sem o clique dentro da revisão. A nota aberta que saiu (ou pode ter saído) por ele fica travada, também no Ctrl + Enter.
- Notas fiscais: depois de Conferir, "Próxima a conferir (N)" abre o pedido seguinte; no fim, "Voltar aos pendentes".
- Notas fiscais, Pendentes: o caminho da nota no alto (1 Conferir, 2 Emitir, 3 Enviar), com a quantidade de cada passo.

### Mudou
- Notas fiscais, conferência: menos espaço, sem tirar informação. "O hóspede pediu" é uma faixa do tamanho do que ele informou, com letra maior; "Hóspede da reserva" só quando é outra pessoa; check-in, check-out e noites numa linha; a descrição vem embaixo, na largura toda, com o que o hóspede pediu em cima do texto.

### Corrigido
- **Servidor central caía em ciclo** (22/12, 12 quedas entre 11:27 e 12:30): a leitura das abas grandes acontecia com o banco trancado; com o notebook sem memória, mais de 100 pedidos se acumulavam e o vigia encerrava tudo. Agora a leitura tem conexão própria e não espera quem grava, só 3 leituras grandes correm ao mesmo tempo, pedido de PC que já desistiu é descartado e a resposta sai sem decodificar linha por linha (de 6,0 s para 1,6 s de processador para ler o banco inteiro). O formato das respostas é o mesmo: os PCs não precisam atualizar por causa disto.
- **Inserir no topo do registro de envios regravava a aba inteira** (35 mil linhas, 2 a 3 s com o banco trancado por linha nova): era a segunda causa das quedas, vista só depois da primeira correção. Agora mexe apenas no cabeçalho (0,01 s). Conferido com 12 mil operações iguais no programa antigo e no novo. O servidor também passa a aceitar rajadas de conexões (antes recusava a partir da sexta). Para voltar a uma versão de antes disto, rodar `Armazem.normalizar()` no banco primeiro.
- **A conferência automática do GitHub não rodava desde 08/11:** dois nomes de etapa sem aspas invalidavam o arquivo, e toda subida aparecia como falha sem rodar teste nenhum. Agora roda também a cada envio para a `Home`, com os testes antes das etapas de segurança. Dois `sha1` que só comparam se algo mudou foram marcados como tal (mesmo resultado). Quando um teste falha lá, o nome dele aparece na própria página da conferência. Um teste da ponte com a tela de emissão, que só passava em PC de nome todo maiúsculo, foi corrigido.

## [2026.12.22.2] — 2026-12-22 (Fichas de Pampulha, Real e Vernon conferidas com notas reais)
### Corrigido
- Fichas de NFS-e conferidas com o XML de uma nota real: inscrição municipal (Pampulha, Vernon) e código municipal 001 (Pampulha, Real).

## [2026.12.22.1] — 2026-12-22 (Fichas de 6 hotéis conferidas com notas reais)
### Corrigido
- Fichas de NFS-e conferidas com o XML de uma nota real de cada hotel: inscrição municipal (Piratininga, Rio Branco, Baía dos Corais, Guaíra) e código municipal (Piratininga 001, Ideal 001, Campo Grande 007).

## [2026.12.22] — 2026-12-22 (Notas fiscais por hotel, conferência nova e telas mais firmes)
### Adicionado
- Demonstração da aba Notas fiscais (`PAINEL_DEMO_EM_CASA.bat`): lista, hotéis e conferência com hóspedes inventados, sem tela de emissão, sem certificado e sem emitir nada. Ajuste nas colunas da lista de pendentes.
- Mexer na tela em casa (`EDITAR_TELA_EM_CASA.bat`): abre a aba Notas fiscais da demonstração em modo de edição, e a página muda na hora em que um arquivo de `app_react/src` é salvo. Roda ao lado do Painel já aberto (portas 8795 e 8796, pasta de estado própria) e não emite nem envia nada. A montagem da tela (`npm run build`) sai igual.
### Mudou
- Os hotéis fixados na lateral de Notas fiscais usam um alfinete no lugar da estrela.
- O ícone da Caixa de entrada na barra da esquerda virou um desenho de Outlook (envelope com um O), em SVG, para não borrar no zoom.
- Notas fiscais, aba Pendentes: um quadro por hotel, na ordem da Caixa de entrada, com agente, região, município de prestação e CNPJ à mão (um clique copia) e tudo o que o hóspede preencheu no formulário. Filtros por agente, por região e por hotel. "Todos os hotéis" virou a primeira linha da coluna da esquerda, e "Nova nota fiscal" pergunta de qual hotel é a nota.
- Notas fiscais, conferência: o que o hóspede pediu fica ao lado do que vai na nota, os "Pontos para olhar" vêm primeiro e a barra com o total, Conferir e Emitir fica sempre à vista.
- Notas fiscais se ajusta da tela grande ao celular, no tema claro e no escuro.
### Corrigido
- Notas fiscais: a tela não pisca mais ao passar o mouse nos hotéis da lateral. O item andava 3 px e a lista ganhava rolagem horizontal; agora só o texto se mexe.
- Tela de emissão: o Painel esperava só 40 s para ligá-la e recusava a senha certa quando o notebook estava frio (45 s logo depois de reiniciar; 22 s com tudo quente). Agora espera até 150 s, e a mensagem diz que foi demora, não senha.
- Notas fiscais: o número da aba Pendentes baixa logo depois de emitir ou descartar (antes ficava no valor antigo).
- Notas fiscais: abrir de novo o pedido que já estava em andamento não perde mais o que foi preenchido.
- Notas fiscais: depois de consultar uma nota em dúvida e responder que ela não saiu, o pedido abre destravado para conferir e emitir.
- Notas fiscais: o aviso de certificado perto de vencer passa a aparecer também para o Cecomtur.

## [2026.12.21.5] — 2026-12-21 (Notas fiscais mais simples e Painel mais rápido)
### Mudou
- Notas fiscais, aba Pendentes: só os pedidos do formulário (a lista "Solicitações por e-mail" saiu da tela por enquanto). Barra de andamento e "Emitir conferidas" ficam fixas no topo ao rolar; as linhas entram suavemente; em tela estreita cada pedido vira um cartão sem estourar a largura.
- Notas fiscais, conferência: a nota da direita fica à vista e rola dentro do próprio painel quando é mais alta que a tela (antes saía da tela junto com a página).
### Corrigido
- Velocidade: a lista de pedidos pronta guarda um resultado por período. Antes a volta preparava 60 dias e a tela pedia 30, então a lista pronta nunca servia e cada pedido de `/api/estado` refazia o cálculo (cerca de 165 pedidos lentos por hora medidos no Servidor RA, média 0,44 s contra 0,09 s na auditoria de 07/12).
- Notas fiscais: se a internet cai ou o Painel trava, a lista continua na tela com um aviso ("a lista é a das HH:MM"), o Painel tenta de novo sozinho (5, 10, 20, 40 s, depois 1 min), tenta na hora quando a internet volta e a leitura não espera mais de 45 s. A primeira leitura lenta mostra "Tentar de novo".

## [2026.12.21.4] — 2026-12-21 (NFS-e: nota real nos demais hotéis)
### Adicionado
- NFS-e: nota real liberada para mais 38 hotéis (ADR-21). Ficam em teste: Costa Norte (sem nota no Emissor Nacional entre as lidas), Center Premium e Navegantes (a cidade exige inscrição municipal) e TM (sem caixa de entrada). **Confira a primeira nota de cada hotel antes de enviar ao hóspede.**
- NFS-e: os PCs da Clara e da Camila passam a abrir a tela de emissão.

## [2026.12.21.3] — 2026-12-21 (NFS-e: pendentes mais rápidos)
### Corrigido
- NFS-e: a lista de pendentes ficou lenta com muitos hotéis (47 s no Servidor RA). O nome de cada hotel passa a ser tratado uma vez só.

## [2026.12.21.1] — 2026-12-21 (NFS-e: Cecomtur certo e caixas dos hotéis)
### Corrigido
- NFS-e: a aba Cecomtur mostrava o piloto de teste antigo (Recife). Agora é o Cecomtur de Florianópolis, com o certificado RF, e a aba separada "Cecomtur RF" saiu.
- NFS-e: as fichas em modo teste ganharam a caixa de entrada do hotel, e os pedidos do formulário aparecem na aba de cada um (falta o TM, que não está no cadastro).

## [2026.12.21] — 2026-12-21 (NFS-e: hotéis do João)
### Adicionado
- NFS-e: nota real liberada para Cecomtur, Lagoa, Palmas, Jeri e Coimbra (ADR-20), cada um com a sua caixa `notafiscal@`. Confira a primeira nota de cada um antes de enviar. Luxor, Estrela Centro e Ondina ficam para janeiro.
- NFS-e: fichas em modo teste (não emitem nota real) para os demais hotéis com certificado e cidade confirmada.
- O projeto NFS-e passa a fazer parte do Painel (pasta `nfse_automatico/`).
### Corrigido
- Casa Blanca sem inscrição municipal (o governo recusava a nota).
- "Concluir" e "Tirar da caixa de entrada" não movem mais o e-mail para a pasta "NF enviada".
- Script de reinício não acusa mais falha em PC sem conferente.
### Mudou
- Código do servidor do Painel dividido em arquivos menores, sem mudar o que faz.

### Mudou
- Notas fiscais para Bernardo e Cristian (pedido do João, 17/12/2026): os PCs deles conferem e emitem como o do João, só o operador de cada PC (`nfse.pcs_emitem` no config.json). A aba mostra o campo de senha do certificado também nesses PCs; a senha segue ao Servidor RA num pedido assinado e cifrado, sem log, e é lá que a tela liga. Os certificados continuam só no Servidor RA.
- Robô de envio: regras de nova tentativa. PC dono da caixa desligado continua voltando a cada rodada; falha passageira espera 5 min, 30 min, 1 h, 4 h e 16 h e na 5ª para e avisa; recusa do PC dono (HTTP 403 ou 413) para na hora. A marca vence em 24 h. Só vale para falha em que se tem certeza de que o e-mail não saiu.
- Nomes de situação únicos nas telas de notas (Pendentes, Emitir e Histórico): A conferir, Em andamento, Conferida, Enviando, Emitida, Em dúvida e Cancelada, todos vindos de um só arquivo (`status.js`). "Sem resposta: consultar" passou a ser "Em dúvida" e "falta conferir" passou a ser "A conferir".
- Cada emissão leva o identificador do pedido (e da nota dentro dele). O projeto NFS-e liga a nota ao pedido e recusa uma segunda emissão do mesmo identificador (só volta a valer se a nota for cancelada). Precisa do projeto NFS-e atualizado.
- Ao clicar em **Conferir** num pedido do formulário, o e-mail dele fica marcado como **lido** na Caixa de Entrada do hotel (o PC dono da caixa marca no Outlook), para ver o que já foi aberto.

## [2026.12.16.5] — 2026-12-16 (Hotel também em Pendentes)

- A etiqueta com o nome do hotel no meio do cabeçalho também aparece em Pendentes ("Pedidos de Cecomtur", "Pedidos de Todos os hotéis"), não só na conferência.

## [2026.12.16.4] — 2026-12-16 (Baixar a nota já deixa o arquivo copiado; hotel em etiqueta no cabeçalho)

- O hotel em que se emite não é mais uma faixa grande: virou uma etiqueta no meio do cabeçalho ("Emitindo em Bahia Hotel · Salvador/BA"), só na conferência, no mesmo estilo do resto do Painel. O CNPJ e a cidade voltam para a linha de baixo do título; em Pendentes com "Todos os hotéis" não mostra o CNPJ de um hotel só.
- Ao clicar em "Baixar o PDF" (na conferência ou no Histórico), além de salvar na pasta do Dropbox o Painel deixa o arquivo na área de transferência, como se tivesse sido copiado da pasta: Ctrl+V no e-mail, no WhatsApp ou numa pasta já anexa/cola a nota. O aviso na tela diz quando copiou.

## [2026.12.16.3] — 2026-12-16 (Hotel bem à vista, nome do arquivo pelo hóspede do print, aviso por hotel em Pendentes)

- O arquivo da nota leva o nome do HÓSPEDE da reserva, como está no quadro "Hóspede" do print (NF número - NOME DO HÓSPEDE - ESTADA), e não o nome do tomador. Antes, quando o extrato não traz CPF ao lado do nome (Bahia), o arquivo saía com o nome do tomador.
- Notas fiscais: o nome do hotel aparece grande, no meio do topo (como o cabeçalho do extrato do PMS), em Pendentes e na conferência/emissão. Na conferência diz "Emitindo nota em BAHIA HOTEL", com cidade e CNPJ; em Pendentes sem hotel escolhido diz "Todos os hotéis" (antes mostrava o CNPJ do Cecomtur).
- Hotel cuja caixa de e-mail ainda não está no `Cadastro_Hoteis` não some mais calado da lista de Pendentes: vale o nome da ficha de NFS-e para procurar os formulários dele (Nielsen 1: mostrar o estado).
- O aviso de e-mails não ligados agora é do hotel escolhido na lateral. Se nenhum e-mail do hotel chegou ao Painel, diz isso e explica o que falta (caixa no Cadastro_Hoteis e aberta no Outlook de algum PC), em vez de mostrar um total de todos os hotéis.

## [2026.12.16.2] — 2026-12-16 (Design: menu ⋮ sem corte, régua única, barra de emitir fixa, animações e camadas)

- Um só indicador de carregando na tela de Notas (o do Painel, `GiradorPequeno`); saiu o `.nf-gira`, que era outro círculo girando (Similaridade, Nielsen 4).
- O destaque de pedido novo agora é um fundo verde que some em 1,2 s, uma vez só (antes tremia e repetia 2 vezes por 1,6 s). A barra de progresso e as trocas de cor usam 200 ms (Doherty, Selective Attention).
- Tokens de camada (`--z-conteudo 1`, `--z-barra-fixa 10`, `--z-menu 40`, `--z-janela 50`, `--z-aviso 60`) e de movimento (`--mov-rapido 120`, `--mov-normal 200`, `--mov-lento 300`) em `tema.css`. Notas fiscais, Janela e Avisos já usam; o resto do Painel ainda tem os números antigos.

### Também nesta versão — 2026-12-16 (Design: régua única e barra de emitir fixa)

- Régua única em `estilo/tema.css`: espaço 4/8/12/16/24/32/48, letra 12/13/14/16/20/24/32, canto 10/16/pílula (`--esp-*`, `--tx-*`, `--raio-*`). Toda a tela de Notas fiscais (`Notas.css`, 290 valores) foi encaixada nesses degraus. Pode mudar o tamanho de alguns textos e espaços em 1 a 4 px (Proximidade, Aesthetic-Usability).
- A barra "R$ total · Conferir · Emitir nota" gruda acima da barra de abas (antes as duas ficavam coladas no mesmo canto e uma cobria a outra). Altura da barra de abas fixa em 64 px (Fitts, Doherty).

### Também nesta versão — 2026-12-16 (Design: menu ⋮ sem corte e inventário de design)

- O menu ⋮ da linha de Pendentes abria dentro de uma lista que cortava tudo que passava da borda. Agora abre em cima de tudo, para o lado que couber, fecha com clique fora ou Esc, navega com as setas, e o botão tem 44 px. Só o "Descartar" é vermelho (Fitts, Nielsen 3, Região comum).
- Saiu uma barra de progresso duplicada (havia duas definições diferentes de `.nf-barra`).
- Novo `ferramentas/inventario_design.py`: lê todos os CSS e gera `Segundo Cérebro/6 Documentos/Design/inventario.md` (espaços, letras, cantos, camadas, movimento, cores soltas, seletores repetidos, quebras de tela). É o "antes" para medir a limpeza.

## [2026.12.16.1] — 2026-12-16 (Conferência: hóspede da reserva e nome do tomador em maiúsculas)

- Nos quadros "Hóspede da reserva" e "O que o hóspede escreveu", tudo aparece em MAIÚSCULAS, e o CPF/CNPJ sem pontos nem traços.
- O nome do tomador digitado ou colado sempre fica em MAIÚSCULAS. O campo editável de CPF/CNPJ continua com pontos (só o quadro de informação ficou sem).

## [2026.12.16] — 2026-12-16 (Conferência: botão + para dividir a nota; Notas fiscais em tela cheia)

- No topo da conferência há um botão "+" que acrescenta mais uma nota ao pedido (quantas quiser). A primeira vez transforma a nota em "nota dividida" e já reparte o total do print, se ele foi lido; depois cada "+" acrescenta uma nota nova, com as mesmas datas e a mesma estada da primeira.
- A estada digitada na primeira nota vai sozinha para as outras que estão vazias ou com a mesma estada de antes. As que você já mudou ficam como estão, e cada uma continua editável. A nota que muda de estada precisa ser conferida de novo.
- O PDF é guardado com o nome e a estada da primeira nota (NF n - NOME - ESTADA). Ao baixar pelo Histórico os dois campos continuam editáveis.
- "Tirar esta nota" desfaz a última nota acrescentada (só se ainda não saiu); ficando uma só, volta a nota original.

### Também nesta versão — 2026-12-15 (Notas fiscais em tela cheia, abas embaixo, histórico curto, envio sem escolher conversa)

- A página de Notas fiscais ocupa a tela toda, sem cartão no meio nem faixa central; uma única animação curta de entrada.
- Saiu o aviso "Nota real" do alto (o de "Modo de teste" continua) e saíram as abas do alto. Pendentes, Histórico e Enviar ficam numa barra embaixo.
- A aba "Emitir" saiu: a nota se abre por "Conferir" ou "Nova nota fiscal". O seletor de hotel do alto também saiu: o hotel é o escolhido na lateral esquerda.
- Histórico mostra só hoje e ontem. As notas antigas e a numeração continuam guardadas, só não aparecem.
- Enviar: acha sozinho o pedido do hóspede (pelo e-mail e pelo nome) e responde nele; ao enviar, o pedido sai da Caixa de entrada. A escolha da conversa só abre se ele clicar "Não é este e-mail" ou se nada for achado.
- Esta tela passa a emitir só os pedidos do formulário (QR code). Os e-mails continuam sendo lidos, mas só para ver: sem botão de conferir/emitir, fora da contagem e do lote, e escritos como "falta conferir".

## [2026.12.15.2] — 2026-12-15 (Pendentes: nº da estada na lista, menu ⋮, ordem visível)

- A lista de Pendentes ganha a coluna "Nº da estada" (vazio aparece em vermelho como "falta": sem ele a nota não emite) e a coluna "Período". O formulário não traz o número: ele vem do print ou do e-mail.
- A lixeira saiu de perto do Conferir: "Descartar" fica no menu ⋮ da linha (continua com Desfazer de 10 s e a tecla Delete).
- Ordem da lista: mais antigo primeiro (quem espera há mais tempo), escrita na tela; um clique troca para mais novo primeiro.
- O aviso de e-mails não ligados a um pedido ganhou o botão "Ver na Caixa de entrada".

## [2026.12.15.1] — 2026-12-15 (Notas fiscais > Pendentes: hotéis na lateral e pedidos do QR code primeiro)

- Os hotéis ficam numa lateral à esquerda: busca por nome, cidade ou CNPJ, estrela para fixar (o Cecomtur já vem fixado), quem tem pedido vem primeiro e quem pede atenção antes de todos; os hotéis sem pedido ficam atrás de "Mostrar os outros N hotéis". Com um hotel só, a tela continua como antes.
- Ao escolher um hotel, o cabeçalho (CNPJ, cidade, série), "Nova nota fiscal em …" e "Emitir conferidas de …" passam a ser desse hotel; só as conferidas dele entram no lote.
- Os pedidos do QR code (formulário) aparecem primeiro, com título próprio; as solicitações por e-mail ficam abaixo, avisando que o texto é livre e pode faltar dado.
- Mais de 30 pedidos: mostra os 30 mais novos e o resto atrás de "Mostrar mais".

## [2026.12.15] — 2026-12-15 (Notas fiscais: Rondonópolis e Bahia no Painel, trabalho conferido guardado, nota dividida com outros tomadores, envio por tomador, histórico por estada e trava da nota em dúvida)

- **Adicionado (15/12, trava da dúvida no servidor):** o projeto de NFS-e passou a **recusar emitir de novo** uma nota real enquanto houver dúvida aberta para a mesma nota (mesmo hotel, mesmo CPF/CNPJ do tomador e mesmo valor): a linha "sem resposta" de `notas_emitidas.csv` é a dúvida; nada vai ao governo. "Já consultei" em Pendentes avisa o servidor (nova rota `/api/duvida/resolver`, que o Painel libera na ponte) e só então tira a marca daqui; o que foi resolvido fica em `saida_nfse_real/duvidas_resolvidas.txt` (só acrescenta). Vale só depois de o Painel e o projeto de NFS-e estarem atualizados nos dois lados; com o Painel antigo, "Já consultei" continua valendo só aqui.
- **Mudou (15/12):** a nota em dúvida **não vence mais com os 3 dias**: fica guardada até o João resolver em "Já consultei". O resto do trabalho conferido continua valendo 3 dias. `persistencia.js`.
- **Adicionado (15/12, nota em dúvida guardada):** quando o governo não responde ("não sei se a nota saiu"), a nota fica **guardada como em dúvida** (sobrevive ao F5 e ao reinício, como o resto do trabalho) e **sai da fila de emitir**: não volta em "Emitir conferidas" nem conta como conferida. Em Pendentes a linha mostra "Em dúvida: consultar" com **Consultar** (abre o Histórico) e **Já consultei**, que pergunta se a nota saiu (tira da fila) ou não saiu (volta para emitir). `loja.js`, `secoes.js` (andamento), `Pendentes.jsx`, `Emitir.jsx`, `EmitirLote.jsx`.
- **Adicionado (15/12, retomar só a nota que falhou):** quando o lote de "Emitir conferidas" para numa nota, a janela de resultado ganha **"Retomar as N notas que faltam"**: testa de novo só as que não saíram (recusada e não enviadas), volta para a revisão e espera o clique dele. Nota já emitida nunca é refeita; nota **em dúvida** ("não sei se saiu") não é retomada: consulta antes. `lote.js`, `EmitirLote.jsx`; testes `test_nfse_lote_retomar.py`.
- **Adicionado (15/12, Histórico agrupado por estada):** notas do mesmo hotel e da mesma estada aparecem juntas numa linha "Estada 000123 · N notas · R$ total" com o botão "Ver as notas" (a estada vem do nome guardado quando a nota saiu; nota sem estada ou sozinha continua linha comum). Cancelada não entra na soma e o grupo avisa. A busca por qualquer nota do grupo mostra o grupo inteiro. Caixa "Agrupar por estada" liga e desliga. `agrupar.js`, `Historico.jsx`; testes `test_nfse_historico_agrupado.py`.
- **Adicionado (15/12, envio para o e-mail de cada tomador):** nas notas de um pedido com mais de uma nota, a conferência ganha o campo **"E-mail para enviar esta nota (só se for outro)"**. Em branco, a nota vai para o e-mail do pedido, respondendo à conversa (como sempre). Preenchido, a aba Enviar põe essa nota numa linha própria e o PDF vai em **e-mail novo** para esse endereço, pela mesma caixa. O campo não entra na nota fiscal. Ao enviar a resposta de um pedido que ainda tem outra nota sem enviar, o Painel avisa que o e-mail do hóspede vai sair da Caixa de Entrada. `secoes.js` (envioDaNota), `Conferente.jsx`, `Enviar.jsx`; testes `test_nfse_envio_por_tomador.py`.
- **Adicionado (15/12, nota dividida com tomadores diferentes):** botão **"Estacionamento em nome de outra pessoa"** (diárias com o titular, estacionamento com outro CPF ou CNPJ): a NF 2 nasce sem tomador e a leitura do print não coloca o titular nela. Na faixa das notas aparece **"Total da reserva · Soma das notas · fecha / faltam / sobram R$"** (em centavos) e, se não fechar, um aviso grave na conferência (não trava: o hóspede pode ter pedido só uma parte). Arquivos `secoes.js`, `regras.js`, `Emitir.jsx`; testes `test_nfse_tomadores_diferentes.py`.
- **Adicionado (15/12, leitura do e-mail):** nas solicitações por e-mail, cada campo lido agora diz o quão firme é (documento com rótulo "CPF/CNPJ" = alta; solto no texto = confira; não confere = baixa; datas de frase solta = confira). Dois CPF/CNPJ no mesmo pedido geram aviso em vez de escolha calada. Passa a ler "Check-in/Check-out" e "Hóspede:" (este só como titular da reserva, nunca como tomador). Nada é calculado nem adivinhado. `nfse_solicitacoes.py`.
- **Adicionado (15/12, hotéis):** com **mais de 6 hotéis** a escolha do "Hotel da nota" vira uma lista com **busca** (nome, cidade ou CNPJ, sem acento); até 6 continua em botões. Em Pendentes entra o filtro **"Todos os hotéis"**. A lista de hotéis continua vindo de um lugar só (um arquivo `nota_<id>.json` por hotel no projeto de NFS-e). Arquivos `telas/notas/hoteis.js` e `SeletorHotel.jsx`.
- **Corrigido (15/12):** a gravação das notas conferidas regravava a cada milissegundo porque a hora entrava na comparação; agora compara só os dados.
- **Adicionado (15/12, fase 1 do plano do prompt):** as notas já **conferidas**, os rascunhos, as leituras do print, os pedidos já emitidos e os escondidos
  **sobrevivem a F5, a reinício do Painel e a queda de energia** (guardados na própria janela, por 3 dias; o print em imagem e a senha NÃO são guardados).
  "Sair do certificado" apaga a senha mas mantém o trabalho conferido. Arquivo `telas/notas/persistencia.js`; testes em `test_nfse_persistencia.py`.
- **Adicionado (15/12):** nome e CPF do titular da reserva em um quadro logo abaixo do print, na conferência.
- **Adicionado (15/12):** aviso âmbar no topo de Notas fiscais quando o certificado de um hotel vence em 30 dias ou menos (ou já venceu).
- **Adicionado (15/12):** etiqueta "Pediu nota dividida" na lista de pendentes, quando o hóspede escreveu isso (só dica; quem divide é o operador).
- **Mudou (15/12):** Ctrl+C no campo CPF/CNPJ copia só os números (CNPJ alfanumérico mantém as letras).

- **Adicionado:** os e-mails de formulário do **Rondonópolis** (8) e do **Bahia** (6) agora viram pendentes na aba Notas fiscais, como os do
  Cecomtur. O e-mail deles traz "Operador: <e-mail do hotel>" e não o do hóspede, então a ligação com o pedido da planilha é só pela hora:
  vale só quando há **um** pedido do hotel numa janela de 20 minutos; com dois ou nenhum, o e-mail fica de fora (não adivinha). Com os
  dados reais: Rondonópolis 8 de 8; Bahia 5 de 6 (o sexto chegou 44 min depois do formulário). O Cecomtur segue só pelo endereço do hóspede.
- **Mudou:** a prévia da descrição segue o formato próprio do hotel (`descricao_estilo` no arquivo dele, projeto de NFS-e): no
  Rondonópolis as diárias saem como "DESPESAS DE HOSPEDAGEM: R$ total", como na nota real nº 147. Rascunho à mão acompanha.

## [Não publicado] — 2026-12-14 (hora a hora dos e-mails: números pela metade e nomes trocados)

- **Corrigido:** a contagem por hora ficava bem abaixo do Mail Analytics porque era feita às 18h e nunca refeita. O dia contado antes de terminar agora é contado de novo depois da meia-noite (ou de manhã) e fica o maior de cada hora. Os últimos 10 dias são refeitos sozinhos, um por volta.
- **Corrigido:** o PC da Clara publicava a contagem como Bernardo e o do Bernardo como Clara: a contagem passou a usar o nome fixo do PC (`nomes_dos_pcs`), igual ao Painel.

## [Não publicada] — 2026-12-14 (Correções achadas na organização do código)

### Corrigido
- Avisos leves não aparecem mais como graves.
- Anotação no Segundo Cérebro não reinicia mais o Painel dos PCs.
- Arquivo de nomes de notas estragado é guardado à parte antes de gravar, em vez de ser sobrescrito.

## [Não publicada] — 2026-12-13 (Notas fiscais: Baixar salva na pasta do agente)

### Botão "Já enviei" na aba Enviar

- Para a nota mandada direto pelo Outlook: ela sai da lista e aparece como enviada no Histórico. Tem "Desfazer".

### A nota vai como resposta dentro da conversa do hóspede

- Na aba Enviar, o Painel procura a conversa do hóspede nas caixas da Cecomtur, mostra qual achou e responde nela,
  com o histórico embaixo. Dá para escolher outra ou mandar como e-mail novo.
- A conversa aparece embaixo da janela de envio, que ficou mais larga.
- Para achá-la: e-mail informado no pedido, CPF/CNPJ, nº da reserva e nome. A mensagem da própria pessoa vem antes
  do formulário; só o nome parecido não escolhe sozinho. O Para continua sendo o e-mail informado.
- Na resposta o assunto fica o da conversa ("RE: …"); o nome da nota continua no nome do PDF.
- Se o e-mail a responder não estiver mais no Outlook, o envio falha e a nota volta para a lista: não sai como e-mail novo.

### Dois itens novos na nota

- **Despesas taxa pet** e **Despesas do grupo**, junto de diárias, consumo, estacionamento e despesas de hospedagem.

### Emissão só no PC do João e no Servidor RA

- O PC de casa continua com as abas de administrador, mas não emite mais nem pede emissão ao Servidor RA.

### Emitir nota a partir do e-mail

- E-mail do Cecomtur aberto ganha o botão **Emitir nota**, que abre a mesma tela de emissão já preenchida; e-mail que já teve nota mostra **Nota emitida**.
- Nota da Decolar/Hotelbeds (anexo do e-mail, ou anexada à mão em PDF/print): o valor escrito em "taxas e custos no valor" é copiado para *Despesas de hospedagem*, com o trecho à vista. Sem a frase, o campo fica em branco.
- Corrigido um "0" solto no quadro do que o hóspede pediu, em pedidos vindos de e-mail.
- **Corrigido:** na aba **Enviar**, o **Para** é o e-mail informado no pedido (formulário ou escrito na mensagem), nunca o de quem mandou; o **assunto** é o nome do arquivo da nota; a assinatura é a de quem envia.
- **Corrigido:** nas **Solicitações por e-mail**, a linha conferida fica verde, ganha o botão **Emitir** e entra no **Emitir conferidas**.
- **Mudou:** nota enviada sai da aba **Enviar** e o **Histórico** mostra **Emitida** e **Enviada**; a aba Enviar tem uma linha por e-mail, com todas as notas daquela pessoa. Se o envio falhar, a nota volta.
- **Adicionado:** aba **Enviar** nas Notas fiscais: marca as notas emitidas e abre a mesma tela de escrever do Painel com o PDF já anexado (responde ao pedido, se ele ainda está na caixa). Notas da mesma reserva vão num e-mail só. Nada sai sem clicar em Enviar.
- **Mudou:** o **Baixar** do Histórico pergunta o titular da reserva e o nº da estada; nota dividida usa o mesmo titular.
- **Mudou:** o botão **Baixar** não depende mais do navegador (que não baixava nada): o Painel pega o PDF e salva na pasta do Dropbox do agente (`dropbox_notas.pastas` do config), com o nome `NF 3110 - TITULAR - ESTADA.pdf`. Nunca sobrescreve um arquivo que já existe.

## [2026.12.13.2] — 2026-12-13 (Notas fiscais: nota sem e-mail, solicitações por e-mail e nota igual à do governo)

- **Adicionado:** botão **Nova nota fiscal** na lista de Pendentes: abre o mesmo conferente com tudo vazio, para nota que não está no e-mail (por exemplo, pedido por telefone). Fica na lista como rascunho até emitir ou descartar.
- **Adicionado:** **Ler solicitações por e-mail** (Cecomtur, últimos 30 dias): o Painel lê o que está escrito no e-mail (CPF/CNPJ com dígitos conferidos, nome, estada, período, valor) e abre o conferente preenchido. Só sob clique.
- **Mudou:** a pré-visualização da nota agora é igual ao DANFSe oficial (cabeçalho com logo, blocos e rodapé), com aviso vermelho "SEM VALIDADE FISCAL", e aparece ao lado dos dados quando a nota passa na conferência.
- **Mudou:** lista de Pendentes em colunas, botões menores, barra de progresso e sem etiquetas de enfeite.
- **Segurança:** tudo isso só funciona para o João (admin), no PC dele e no Servidor RA; nos outros PCs a rota responde 403.

## [2026.12.13.1] — 2026-12-13 (Pendentes: conferência com o print)

- **Adicionado:** na lista de Pendentes, cada pedido mostra se bate com o print ("Bate com o print", "Confira com o print" com o motivo, ou "Falta o print"), filtro "Pedem atenção" e esses pedidos primeiro em cada dia. Só avisa; nada impede de emitir.
- **Segurança:** igual à versão anterior: só o João (admin), no PC dele e no Servidor RA.

## [2026.12.13] — 2026-12-13 (Notas fiscais: pendentes do Cecomtur)

- **Adicionado:** na aba Notas fiscais, lista de **Pendentes** do formulário do Cecomtur (vem da Caixa de entrada), com Conferir por linha, "Emitir conferidas" (uma nota de cada vez), Ctrl+Z universal, Delete para excluir o e-mail do pedido e pedidos com várias notas (NF 1 → NF 2: dividida e estacionamento separado).
- **Segurança:** tudo isso só funciona para o João (admin) no PC dele e no Servidor RA; nos outros PCs a rota responde 403 e a tela continua como antes. Esta versão também leva o "Outlook mais leve" descrito abaixo.

## [Não publicado] — 2026-12-12 (Outlook travando)

- **Mudou:** enquanto alguém usa o Outlook, as leituras de fundo do robô esperam (no máximo 60 s) e ele faz uma pausa curta entre uma caixa e outra. Nada é pulado, só é lido um pouco depois.
- **Mudou:** o vigia de e-mail novo (a cada 10 s) só conta os e-mails de cada pasta e procura onde mudou; a cada 60 s procura em todas.
- **Mudou:** a conferência de NF lê os endereços dos e-mails em bloco e abre só os novos (no PC do João: 8,7 s → 1,4 s de Outlook a cada 2 min, mesmos e-mails). Com as três mudanças, 12 min medidos sem nenhuma travada acima de 0,2 s depois da partida.
- **Corrigido:** o conferente perguntava ao Outlook a lista de contas uma vez para **cada** e-mail esperando o selo ✅ (1.640 no PC do João, 19 contas): cerca de 65 s de Outlook ocupado por volta, e a volta repetia a cada 60 s. Agora pergunta uma vez por volta. Medido no PC do João depois de aplicar: a volta caiu de cerca de 48 s para 4,5 s em média e o uso de processador do Outlook de 42% para 19% de um núcleo.

## [Não publicado] — 2026-12-12 (como a nota vai ficar)

- **Adicionado:** a emissão avisa quando o projeto NFS-e Automática do PC ficou para trás (o botão Atualizar do Painel não o atualiza).
- **Adicionado (pedido do João):** botão **Ver como fica a nota**: uma folha com os mesmos blocos do DANFSe, montada do XML que vai ser enviado, antes de emitir. Marcada como pré-visualização sem valor fiscal (marca d'água, sem logomarca, número, chave ou QR Code; não baixa nem imprime). Nome, endereço e alíquota do hotel vêm da última nota emitida (precisa do projeto NFS-e Automática atualizado).

## [Não publicado] — 2026-12-12 (conferente com a prévia da nota)

- **Mudou (pedido do João):** depois do print abre um conferente: os dados e, ao lado, a prévia da nota como vai (ou o print, para comparar). Um botão **Conferir** confirma tudo de uma vez; só emite depois dele, e ainda pede a confirmação na janela.
- **Mudou:** endereço e CEP obrigatórios para tomador com CNPJ (continuam opcionais para CPF).
- **Adicionado:** o CNPJ preenche sozinho a razão social e o endereço, pelos dados abertos da Receita Federal (BrasilAPI e Minha Receita; só o CNPJ é enviado).
- **Adicionado:** campo do nº da estada.
- **Corrigido:** leitura do print sem consumo (o nº da estada vinha vazio); datas pela tabela de diárias; o total é o da reserva mesmo com diárias de preços diferentes; ISSQN de 2,5% fica fora; aviso quando a nota passa do que foi pago.

## [Não publicado] — 2026-12-12 (Notas fiscais vira tela do Painel)

- **Mudou (pedido do João):** a aba Notas fiscais deixou de ser uma página dentro de um quadro e virou tela do próprio Painel, com a conferência dos dados ao lado do botão e confirmação antes de emitir.
- **Adicionado:** aba **Histórico** com as notas reais emitidas por este PC (total do mês, busca, PDF e detalhes).
- **Corrigido:** "1.234" num valor era lido como R$ 1,23; nota sem resposta do governo aparecia como "NÃO foi emitida".

## [Não publicado] — 2026-12-12 (NFS-e sem janela preta)

- **Mudou (pedido do João):** a aba Notas fiscais pede a senha do certificado e o Painel liga a tela de emissão por trás, sem janela. Botão "Sair do certificado". A senha não é gravada. Só no PC que tem `nfse.pasta` e `nfse.pfx` no `config.local.json` e o projeto NFS-e Automática com o modo `--pelo-painel`.

## [2026.12.12] — 2026-12-12 (tela de emissão de NFS-e em Notas fiscais)

- **Adicionado:** a página **Notas fiscais** mostra a tela de emissão de NFS-e do projeto NFS-e Automática, **só para o João no PC dele** (e para o usuário "Servidor RA"). A tela roda só no Servidor RA (certificado e senha); no PC do João o Painel a pede ao Servidor RA pela conversa assinada e cifrada dos PCs (`/rede/nfse`). Modo casa e demonstração não valem. Sem a chave `nfse` do `config.json`, a página fica como antes. Decisão: ADR-15 do cofre.
- **Entra junto** (já estavam na `main`, ainda sem etiqueta): marcar como ligação na Caixa de Entrada e na Ficha, que soma no relatório da Gerência (9/12), e o checkpoint do servidor central com TRUNCATE (10/12).
- Outros PCs e usuários: nada muda na tela.

## [Não publicado] — 2026-12-08 (pesquisa de e-mails)

- **Corrigido:** a pesquisa quebrava e-mail e número em pedaços (`maria@x.com` virava "maria", "x" e "com" soltos) e achava e-mails sem relação. O que é digitado junto agora é procurado junto.
- **Mudou:** os resultados vêm em dois grupos: primeiro quem bate no remetente, destinatário, assunto ou nome do anexo; depois quem só cita em outra parte. O limite por PC não corta mais o e-mail do hóspede por causa de e-mails mais novos que só citam a palavra.

## [Não publicado] — 2026-12-07 (e-mail do relatório refeito)

- **Corrigido (auditoria, passo 1):** PC sem Outlook instalado não tenta mais abrir o Outlook a cada minuto. O guardião olha o registro do Windows, fica parado e escreve uma linha só; o conferente e o Painel não registram mais "Outlook indisponível" a cada volta nesses PCs (~7.000 avisos e 250 erros por semana a menos no PC de casa). PC com Outlook só fechado continua igual.
- **Mudou (auditoria, passo 2):** o aviso de "lento" e a linha "onde foi o tempo" saem no máximo uma vez por hora por etapa (era por minuto), dizendo quantas vezes ficou lento desde o anterior e o pior tempo.
- **Mudou (auditoria, passo 5):** o relatório da Gerência não faz mais o clique esperar o Google (chegou a 112 s): o servidor deixa a planilha do Mail Analytics lida por trás, o clique usa o que tem e relê por trás quando venceu ou falta um agente; a tela mostra "lidos há N min" ou "atualizando os números…".

- **Mudou (pedido do João, 07/12):** a aba **Agentes do Smith** ficou parada e virou lugar de faxina. O mapa não tem mais animação (nem as bolinhas andando, nem transições): as setas são fixas. Cada bloco mostra quantos erros e avisos teve no registro (24 h); bloco com erro fica vermelho e as setas dele, tracejadas em vermelho, mostram onde o fluxo trava. Uma faixa só, em cima, junta "Erros no registro" e "Atenção agora".
- **Adicionado:** aba **Registro de tudo**: o log de todos os programas deste PC (Painel, conferente, robô, atualização, janela) numa lista só, do mais novo para o mais antigo, com filtros (nível, arquivo, parte do código, período, busca com a tecla /) e o detalhe técnico (traceback) no clique. "Onde está dando erro" agrupa o que se repete (quantas vezes, a primeira e a última) e diz, em palavras simples, o que o erro quer dizer e onde no código ele nasceu (arquivo e linha, com botão de copiar). Clicar num bloco do mapa mostra os registros dele. Só o administrador vê (`/api/agentes/registro`, `src/painel/registros.py`); só leitura. Feito com as heurísticas de Nielsen e as leis de UX (Hick, Miller, Von Restorff, região comum, Doherty).

- **Mudou:** o hotel RENASSENÇA saiu de `ignorar_hoteis` no `config.json`: a regra era de 01/10 (hotel sem movimento), mas ele já tem pedidos e e-mails (62 linhas no formulário, pedidos até 07/12). O Painel passa a mostrá-lo na lista, nos filtros e nos totais por hotel.
- **Adicionado:** o hora a hora também aparece na aba Mail Analytics do Painel (`GraficoHoraAHora.jsx`), com as mesmas séries do e-mail (pedidos, e-mails recebidos, enviados e NF), o pico marcado, legenda que liga e desliga cada série e números ao passar o mouse. Aparece no relatório do dia e do fim de semana.
- **Mudou:** o e-mail do relatório aos gerentes (claro e escuro) ganhou outro desenho, na ordem pedida pelo João: 5 cartões com o resumo do dia (pedidos, enviados, NF emitidas, ligações, substituições ou cancelamentos) com a comparação; o hora a hora; os pontos de atenção contra o mesmo dia da semana passada, em palavras simples (barra de ontem em cima, barra da semana passada embaixo, "olhar agora / ficar de olho / normal") e um check-up automático "Para começar o dia"; e, por último, a tabela por agente com o total da equipe. Saíram do e-mail "Parte de cada um nas NF", "Em porcentagem" e "Hotéis" (continuam na tela do Painel).
- **Adicionado:** hora a hora com os pedidos do formulário e as NF salvas nas pastas do Dropbox (a hora vem do horário do formulário e da hora em que o arquivo foi salvo). Recebidos e enviados por hora o Mail Analytics não guarda: veja a linha seguinte.
- **Adicionado:** contagem dos e-mails por hora no fim do dia (`painel/contagem_horaria.py`, ideia do João): depois das 18h (ajuste `outlook.hora_da_contagem_por_hora`) o robô de cada PC de agente lê no Outlook a hora de chegada (recebidos) e de envio (enviados) do dia, uma vez só, sem vigiar a caixa; só leitura. PC desligado às 18h conta o dia de manhã. Cada PC publica a aba `HoraAHora_<PC>` e o Painel soma os agentes que trabalharam no dia, desenhando as séries no hora a hora do e-mail e avisando quem não contou. Só passa a existir a partir do dia em que os PCs rodarem esta versão (dia passado não dá para recuperar). Não testado contra o Outlook de verdade.
- **Adicionado:** `pontos_de_atencao` em `email_relatorio.py`: cada regra do check-up é um bloco; o semáforo é 50% ou mais (vermelho) e 20% a 49% (âmbar). Número do Mail Analytics sem os dois períodos inteiros continua sem comparação, agora dizendo quem não gravou.
- O e-mail não tem links nem a fileira de atalhos (Resumo, Hora a hora…): a navegação fica na aba do Painel (pedido do João).
- Não foi enviado nem etiquetado: o envio é manual (o automático foi desligado em 07/12/2026).

## [Não publicado] — 2026-12-06 (atualizar o Mail Analytics dos PCs pela rede)

- **Adicionado:** comando de rede `atualizar_mail_analytics` (`mail_analytics_pc.atualizar_aqui`). Pedido assinado do notebook administrador; o PC roda só `git pull --ff-only` na pasta do próprio Mail Analytics (C:\MailAnalytics ou na Área de Trabalho). O pedido não escolhe pasta, comando nem versão, e alteração local não é atropelada. A escuta do Mail Analytics reinicia sozinha com o código novo.
- **Adicionado:** comando `mail_converter_git` (Comandos_PC): Mail Analytics instalado como cópia solta vira cópia do GitHub (cópia de segurança antes, `config` e `.venv` do PC ficam, depois `pip install -r requirements.txt`). Feito para o PC da Camila.
- **Corrigido:** `mail_dias` também acha o Mail Analytics na Área de Trabalho (no PC da Clara ele não fica em C:\MailAnalytics).
- **Adicionado:** o mesmo pela aba Comandos_PC: comando `mail_atualizar` (não depende do segredo da rede; a resposta diz a versão antes e depois).

## [2026.12.07.2] — 2026-12-07 (relatório de segunda = fim de semana somado)

- **Mudou:** o relatório de segunda traz o FIM DE SEMANA: sábado + domingo somados (recebidos, enviados, NF das pastas, ligações) de cada agente; Bernardo e Clara entram também com a sexta. Os outros dias seguem sem soma (terça traz segunda). Compara com o fim de semana anterior.
- **Mudou:** o envio automático não manda nada no domingo (o sábado vai somado na segunda). A trava exige quem trabalhou e, nesse relatório, sempre Bernardo e Clara (sexta).

## [2026.12.07.1] — 2026-12-07 (Camila no fim de semana e segunda trava no envio)

- **Mudou:** a Camila trabalha sábado e domingo como João e Cristian: o Painel guarda o fim de semana dela e a trava só exige quem trabalhou. A "Parte de cada um nas NF" já vinha certa (domingo: João 51 e Camila 28; Cristian não trabalhou).
- **Adicionado:** o PC principal só envia o relatório se o pedido trouxer a conferência dos agentes (ninguém faltando). Vale para o botão e o automático.

## [2026.12.05.3] — 2026-12-05 (o relatório só vai aos gerentes com os 5 agentes)

- **Mudou:** faltando o Mail Analytics de qualquer um dos 5 agentes, o relatório não sai, nem pelo botão nem pelo automático (antes o automático enviava incompleto depois do limite). No sábado e no domingo só é exigido quem trabalhou (tem NF na pasta do Dropbox naquele dia).
- **Adicionado:** com o envio automático ligado e o relatório de ontem sem sair, aviso na Visão geral, no rodapé e no sino com o motivo.

## [2026.12.05.2] — 2026-12-05 (controle do Mail Analytics em um botão só)

- **Mudou:** saiu o bloco do controle. Ficou o botão **Puxar atrasados** no quadro da data: cada agente atrasado recebe o pedido dos dias que faltam até ontem (até 10). A etiqueta do agente mostra "puxando…" ou "não puxou".

## [2026.12.05.1] — 2026-12-05 (controle do Mail Analytics; **ainda não enviada**)

- **Adicionado:** na Gerência > Mail Analytics (só administrador), o bloco **Controle do Mail Analytics**: puxar ontem de quem não puxou, puxar de todos, escolher dias, e a situação do pedido em cada PC. O PC agora responde também quando termina de rodar.
- **Removido:** o botão e a janela "Recuperar dias…", que pediam um agente por vez.

## [2026.12.05] — 2026-12-05 (a planilha de divisão é a única fonte de hotéis e agentes)

- **Removido:** `cadastros/hoteis.json` e o código que o lia. Os 13 apelidos de hotel foram para `config.json` (`apelidos_hoteis`).
- **Mudou:** o PC principal olha a planilha de divisão a cada 2 minutos (antes, 10) e só lê o resto quando ela muda.
- **Adicionado:** hotel novo na planilha (com e-mail da caixa) entra sozinho no cadastro do Painel; e-mail novo para hotel que já existe só avisa; mais de 5 novos de uma vez não aplica nada.

## [2026.12.03.7] — 2026-12-03 (o agente de cada hotel vem da planilha de divisão; **ainda não enviada**)

- **Adicionado:** o PC principal lê a cada 10 min a planilha de divisão de hotéis (aba `DIVISÕES DE HOTEIS`, **só leitura**) e leva para o `Cadastro_Hoteis` a troca de agente, reconhecendo o hotel pelo e-mail da caixa. Não aplica (e avisa no Painel) se reconhecer menos de 60 hotéis, se a mesma caixa estiver com dois agentes ou se mais de 25 mudarem de uma vez. Hotel novo ou tirado não entra sozinho. A troca vai também para a coluna **Operador** do cadastro do **Mail Analytics** (é por ele que o Mail Analytics reconhece cada máquina).

## [2026.12.03.6] — 2026-12-03 (carregamento leve no lugar da animação do K; **ainda não enviada**)

- **Removido:** a animação do K sendo desenhado (tela de carregamento e ícone do rodapé), que pesava. No lugar, um anel que só gira, sem o desfoque da tela atrás. O que a tela de carregamento faz (travar cliques, cartão com o andamento, stand-by no rodapé) continua igual.

## [2026.12.03.5] — 2026-12-03 (corrige o envio automático no Painel de verdade; **ainda não enviada**)

- **Corrigido:** o arquivo do envio automático não estava no catálogo de dados (`sistema/armazem.py`) e a chave não aparecia nem enviava fora da demonstração.

## [2026.12.03.4] — 2026-12-03 (envio automático do relatório aos chefes; **ainda não enviada**)

- **Adicionado:** na Gerência > Mail Analytics, acima dos botões, a chave **Envio automático** (só administrador), com "Ajustar" (para quem, a partir de que hora, claro ou escuro) e a **última execução** em letra pequena. O Painel do PC onde foi ligado manda o relatório do **dia anterior**, uma vez por dia, a partir de 09:00; faltando o Mail Analytics de alguém espera até 12:00 e envia avisando que está incompleto; sem ninguém, não envia. Falhou: tenta de novo a cada 10 min e mostra o motivo. Precisa do PC principal ligado (o e-mail sai do Outlook dele).

## [2026.12.03.3] — 2026-12-03 (NF emitidas: só a das pastas de cada agente; **ainda não enviada**)

- **Mudou:** na Gerência (tela, texto para copiar e e-mail aos chefes), **NF emitidas** é só a contada nas pastas de cada agente. Saíram a coluna de NF do Mail Analytics e a NF por hotel (a pasta não diz o hotel). E-mails recebidos e enviados, ligações e substituições/cancelamentos continuam do Mail Analytics. Num PC sem as pastas, volta a conta do Mail Analytics.

## [2026.12.03.2] — 2026-12-03 (relatório aos chefes em formato gráfico, claro ou escuro; **ainda não enviada**)

- **Mudou:** o e-mail do relatório da Gerência deixou de ser texto simples: tabela "Quanto cada agente fez?" com o total da equipe, quatro números com a comparação, barras com a parte de cada um nas NF, taxas em % e os hotéis com mais movimento. A janela de enviar tem **Claro | Escuro** e mostra exatamente o que sai. Testado com 2 e-mails reais ao João (03/12).
- **Mudou:** no envio, a planilha do Mail Analytics é lida na hora. Agente sem o período gravado aparece como "sem dados" (não como zero), o e-mail avisa que está incompleto e não compara os totais de e-mails; a janela também avisa.

## [2026.12.03.1] — 2026-12-03 (recuperar dias do Mail Analytics e hotéis da Camila no cadastro; **ainda não enviada**)

- **Adicionado:** na Gerência > Mail Analytics, o botão **Recuperar dias…** (só administrador): escolhe o agente e o período e o Painel do PC dele roda o Mail Analytics (`C:\MailAnalytics`, `robo.py --data=`) um dia de cada vez. Só as duas datas vêm do pedido (no passado, até 45 dias atrás, no máximo 10 por vez), sem shell, um pedido por PC. Precisa do Outlook aberto lá; repetir um dia atualiza a linha, não duplica. O PC do agente precisa estar nesta versão.
- **Mudou:** `cadastros/hoteis.json`: **Itabuna** e **L Ginn** (eram Clara), **Goiânia Centro** e **Hangar** (eram Cristian), **GV**, **Novo CWB** e **Vivaldi** (eram Bernardo) passam para **Camila**. O PC principal leva a mudança para a Central.
- O aviso de Mail Analytics parado já existia ("a planilha não tem dados de X desde dd/mm", 2 dias ou mais) e passou a valer para a Camila.

## [2026.12.03] — 2026-12-03 (Gerência passa a contar a Camila; **ainda não enviada**)

- **Corrigido:** o Painel lia só 4 agentes. Agora inclui a **Camila**: a aba `Agente_Camila` do Mail Analytics e a pasta `PC 5 - CAMILA6` do Dropbox (em `dropbox_notas.pastas`, que o conferente também lê).
- **Fora do código (03/12, a pedido do João):** na aba `Cadastro_Hoteis` do Mail Analytics, o operador de **Goiânia Centro** e **Hangar** (era Cristian) e de **Vivaldi** (era Bernardo) passou a ser **Camila**, para o Mail Analytics reconhecer o PC dela (exige 80% das caixas de um mesmo operador; estava em 57%).

## [2026.12.02.9] — 2026-12-02 (Caixa de Entrada: filtros de atraso e de agente; **ainda não enviada**)

- **Adicionado:** em cima da lista de e-mails, o filtro **Atraso** (Qualquer atraso · Atrasados 48 h+ · Atenção 72 h+) e o filtro **Agente** (dono do PC onde a caixa está), cada opção com a quantidade; os dois se combinam entre si, com as caixas e com os hotéis. Cada e-mail sem resposta ganha o selo **48 h+ atrasado** (âmbar) ou **72 h+ atenção** (vermelho). As horas são corridas, **contando sábado e domingo**. Escolher um agente limpa a caixa marcada à esquerda.

## [2026.12.02.8] — 2026-12-02 (Outlook travando: o coletor para de procurar o mesmo e-mail sem parar; **ainda não enviada**)

- **Corrigido:** no PC do João, 2.748 das 2.781 linhas do dia no `conferente.log` eram "Ainda não achei o consolidado" e a volta de conferência levava em média 67 s (pior 202 s). Para cada pedido pendente o coletor abria o texto de até 300 e-mails por pasta (com subpastas), em toda volta e para sempre. Agora: **uma passada por caixa** procurando todos os pendentes juntos, cada e-mail aberto uma vez, no máximo 8 s de procura por volta (com respiros para o Outlook) e, não achando, nova tentativa em 10 min, depois 1 h, depois 1 vez por dia. Quando o e-mail está na caixa, o ✅ continua como antes; se ele só chegar ou voltar depois, o ✅ pode demorar até a próxima tentativa.
- **Adicionado:** linha no log "Procura de consolidados: N pendentes, N e-mails abertos, N sem achar, N s", para comparar antes e depois.
- Testado só em simulação (Outlook de mentira em memória: de 48.000 textos abertos por volta para 1.200 na primeira e 0 nas seguintes). **Falta confirmar no PC real** que o travamento acabou.

## [2026.12.02.7] — 2026-12-02 (botão Enviar relatório sempre ativo, com pré-visualização do e-mail; **ainda não enviada**)

- **Mudou:** o botão "Enviar relatório…" da aba Mail Analytics está **sempre ativo**. A janela que abre mostra **como o e-mail vai chegar** (De, Para, Assunto e o corpo, o mesmo HTML do envio, em fundo branco como num e-mail) e se atualiza conforme os endereços digitados. Quem não é administrador vê a pré-visualização, mas o "Enviar" fica desligado com o aviso (o servidor continua recusando quem não é administrador). Nada é enviado sem o clique em "Enviar".

## [2026.12.02.6] — 2026-12-02 (novo gráfico do movimento; **ainda não enviada**)

- **Mudou:** o gráfico "Últimos 14 dias" do Mail Analytics foi refeito (opção A, escolhida pelo João): ocupa a largura toda (antes ficava encolhido no meio), linhas suaves que desenham ao abrir, área em degradê, fim de semana sombreado, o número do último dia na ponta (sem um cobrir o outro) e dica junto do mouse. A legenda liga e desliga cada linha; as setas do teclado percorrem os dias. Peça nova reaproveitável: `componentes/GraficoMovimento.jsx`.

## [2026.12.02.5] — 2026-12-02 (NF por agente contadas no Dropbox; **ainda não enviada**)

- **Adicionado:** a aba Mail Analytics mostra as **notas emitidas por agente** contadas nas pastas do Dropbox (as mesmas pastas de `dropbox_notas` do config): a rosca "Quem emitiu as NF?" (com a porcentagem e a variação contra o período anterior) e a coluna "NF no Dropbox" na tabela por agente. A conta é pelo nome ("NF 495 - ….pdf") e pela data de salvamento do arquivo; **nenhum PDF é aberto** (só leitura; uns 0,1 s para as 4 pastas) e fica guardada 10 minutos. Sem o Dropbox no PC, a tela volta a usar a conta do Mail Analytics.
- **Mudou:** respiro de 20px entre as abas Resumo/Mail Analytics e o primeiro bloco.

## [2026.12.02.4] — 2026-12-02 (Mail Analytics: passada de UX; **ainda não enviada**)

- **Mudou:** passada de UX na aba Mail Analytics: espaçamento de 8 em 8, letras e linhas mais folgadas, cartões com "vs ter 24/11", setas ▲▼ além da cor (cancelamento que sobe fica âmbar, não verde), chip "atrasado" com texto, dica em cada número, linhas alternadas nas tabelas, espera com o desenho da tela e erro com "Tentar de novo".
- **Mudou:** a rosca "Quem emitiu as NF?" lista **todos** os agentes, inclusive quem emitiu 0 (antes quem tinha 0 sumia da lista).

## [2026.12.02.3] — 2026-12-02 (Mail Analytics mais completo; **ainda não enviada**)

- **Mudou:** a aba Mail Analytics agora abre no **relatório do dia anterior**, com o dia da semana e a data completa (ex.: "Ontem — Terça-feira, 01/12/2026") e a comparação com o **mesmo dia da semana passada** (terça contra terça). O seletor ganhou **Dia | Semana | Mês**; a seta "dia anterior" volta um dia e o "próximo" para no último dia gravado.
- **Adicionado:** seis cartões (recebidos, enviados, NF, substituídas/canceladas, ligações, pedidos) com mini-gráfico dos últimos 14 dias e a variação; "Em poucas palavras" com até 4 frases prontas; gráfico dos últimos 14 dias; rosca com a parte de cada agente nas NF; três taxas em % (respondidos, viraram NF, substituídas/canceladas); colunas "% das NF" e "% do total" e barrinha por hotel. A tabela com **todos** os hotéis continua (busca, ordem e "Ver todos").
- **Removido:** os textos explicativos da aba, para dar lugar aos números. Agente sem nenhum dia gravado mostra "sem dados" em vez de uma fileira de zeros.
- **Backend:** o relatório devolve `serie` (28 dias), `ref_dia` e `contra`; o e-mail aos chefes também leva o dia da semana e diz "contra o mesmo dia da semana passada".

## [2026.12.02.2] — 2026-12-02 (Gerência com a aba Mail Analytics; **ainda não enviada**)

- **Adicionado:** a Gerência ganhou duas abas, **Resumo** (o que já existia) e **Mail Analytics**: movimento dia a dia (recebidos, enviados e NF), tabela por agente e tabela por hotel (com busca, ordem e comparação com o período anterior) e até que dia cada agente tem dados. O Painel **só lê** a planilha do Mail Analytics, que já lia; nada dele foi mexido.
- **Adicionado:** "Enviar relatório…" (só o administrador): confere os endereços, mostra o texto e manda pelo Outlook do PC principal, da conta do CECOMTUR, pelo mesmo caminho que o notebook administrador já usa (`/rede/enviar_relatorio`, com a lista de destinatários permitidos do PC principal). No `config.local.json` do PC onde se envia: `gerencia.destinatarios` (sugeridos) e `gerencia.conta_remetente` (padrão "cecomtur"). Na demonstração e no modo casa não envia.
- **Corrigido:** na Gerência, a seta "mês anterior" abria o mês que vem (vazio): contava para o lado errado. Agora volta no tempo.
- **Corrigido:** o gráfico não desenha como zero um dia que o Mail Analytics ainda não gravou.
- **Mudou:** peças novas e reaproveitáveis: `Tabela`, `SeletorPeriodo`, `Variacao` e a janela de enviar; o gráfico de linhas aceita período longo (nomes de dia espaçados) e outra unidade.
- Testes: `testes/test_gerencia_mail_analytics.py` e a Gerência no navegador.

## [2026.12.02.1] — 2026-12-02 (lista de escolha com o desenho do Painel e avisos de uma linha; enviada ao GitHub **sem etiqueta**)

- **Mudou:** as listas de escolha (ordem da lista, caixa que envia, agente do cadastro, "Ir para" do mapa) usavam o `<select>` do navegador, que ignorava o desenho. Agora é uma peça React só, `componentes/Escolha.jsx`: menu em vidro, claro e escuro, com teclado (setas, Enter, Esc).
- **Mudou:** os avisos do rodapé ("N coisas pedem atenção") são uma linha curta cada (bolinha de cor, nome, Abrir); o detalhe vai na dica ao passar o mouse. Corrigido o botão Abrir cortado na borda.

## [2026.12.02] — 2026-12-02 (barra de carregamento e espera honesta; enviada ao GitHub **sem etiqueta**)

- **Adicionado:** enquanto a tela espera os dados, uma barra com 4 pedaços coloridos (Painel deste PC, Pedidos/PCs/robô, Planilha central, E-mails) enche conforme cada um chega; depois de 15 s mostra há quanto tempo espera. Uma peça só (`componentes/CarregandoTela.jsx`), usada na Visão geral, na Caixa de entrada e no Robô.
- **Corrigido:** sem dados, o rodapé dizia "Tudo funcionando" e "0 de 0 PCs no ar". Agora diz "Carregando o Painel…".
- **Corrigido:** a tela pedia os dados de novo a cada 15 s mesmo sem a resposta anterior, empilhando pedidos num PC já lento. Agora espera (até 4 min) e mostra cada resposta assim que chega, sem esperar a mais lenta.
- Refeita em cima da velocidade de 01/12 (resposta pronta no servidor e leitura só do que mudou): nada dela foi mexido.

## [2026.12.01.1] — 2026-12-01 (tela só com o que mudou, resposta pronta no servidor e a janela Electron que vira .exe)

- **Mudou (velocidade, medição do João):** a tela baixava de novo, a cada 15 s, os pedidos (1,75 MB) e os e-mails (1,5 MB) mesmo sem novidade, porque a tela nova (React) não mandava a versão que já tinha. Agora manda (`X-Versao`, `app_react/src/api.js`) e, sem novidade, recebe só `{"__igual"}`. Medido no Painel do João: `/api/estado` de 206 KB para 1,4 KB e `/api/correio` de 192 KB para 0,9 KB por leitura, em 2 a 35 ms.
- **Mudou:** o servidor guarda a resposta pronta de `/api/estado`, `/api/correio` e `/api/emails` (já serializada e assinada) enquanto a marca de dados, os PCs ligados, o operador e o tema não mudam (no máximo 15 s). Qualquer ação (POST) apaga a resposta guardada: um clique nunca vê a lista de antes dele. Antes cada pedido da tela montava e serializava 1,8 MB do zero, disputando o Python com a volta de fundo (2,7 s de média nos casos lentos, 1.287 vezes em 7 dias).
- **Mudou:** a pergunta de 3 s (`/api/versao`) conta como sinal de vida; a faixa "Sem dados" só acende se o servidor parar de responder.
- **Adicionado:** a janela do Painel em Electron, na mesma pasta da tela (`app_react/electron/`): `npm run app` abre e `npm run exe` gera o instalador e o portátil (`app_react/dist-exe/`, fora do git). Faz o mesmo que a janela pywebview (`src/app_janela.py`, que continua): liga o servidor, X só esconde, um Painel só, recarrega a tela parada, tamanho da tela; e um ícone perto do relógio. Gasta mais memória (~540 a 625 MB contra ~330 MB). Os PCs não instalam nada com esta versão.
- **Não mexido:** "Enviar NF" continua relendo a aba de status durante o envio (é o andamento ao vivo).

## [2026.12.01] — 2026-12-01 (a volta do Painel só com o que mudou; na branch `volta-so-o-que-mudou`, **ainda não enviada ao GitHub**)

- **Mudou:** com o servidor central, o Painel de cada PC baixava as abas internas inteiras (uns 2,2 MB, 6 mil linhas) a cada 15 s, mesmo sem novidade, e o servidor lia e montava tudo para cada um (sete PCs repetindo o mesmo pedido). Agora o Painel pergunta ao servidor a versão de cada aba (2 ms, 1 KB) e só lê as que mudaram (`src/painel/leitura_incremental.py`). Medido no servidor de verdade, em 10 voltas de 15 s: média de 690 KB e 421 ms por volta, contra 2.256 KB e 1.223 ms; nas voltas sem novidade, de 0 a 48 KB.
- **Segurança da leitura:** a cada 120 s (`google.ler_tudo_segundos`) relê tudo mesmo com a versão igual (cobre um banco restaurado de backup), e o botão de recarregar lê tudo. Servidor sem resposta à pergunta de versão: leitura inteira de sempre. Google puro e demonstração: nada muda.
- **Mudou:** a aba de comandos (atualizar, ligar o servidor), que mora no Google, passa a ser olhada a cada 30 s (`google.reler_comandos_segundos`) em vez de a cada volta de 15 s, só com o servidor ligado. Tira 2 de cada 4 leituras por minuto da cota do Google de cada Painel. Efeito: "Atualizar todos os PCs" pode levar até 30 s a mais para começar.
- **Adicionado:** `BackendRoteado.versoes_das_abas` (só as abas do servidor); bloco novo no mapa do "Agentes do Smith"; dois ajustes novos; teste que prova que toda forma de gravar no servidor sobe a versão da aba (é o que sustenta a leitura incremental). `test_leitura_incremental.py` (18 testes; desligar a economia faz 8 deles falharem).
- **Não mexe no servidor central:** só nos PCs. Medido num horário calmo (almoço); com a equipe trabalhando mudam mais abas.

## [2026.11.30.2] — 2026-11-30 (formulário sobreposto, lista de ordem ilegível e animações leves; enviada ao GitHub **sem etiqueta**)

- **Corrigido:** no formulário do hóspede, os links que o Gmail enfia no meio do texto faziam o nome do campo passar por cima do valor. Eles saem da tela e do texto da emissão, e nome longo quebra linha.
- **Corrigido:** a lista "Mais novo primeiro" ficava ilegível no tema escuro (letra escura fixa). As listas de escolha usam as cores do tema.
- **Adicionado:** animações leves (só opacidade e deslocamento): a tela entra ao trocar de aba, o botão afunda no clique e a lista de avisos do rodapé aparece suave. "Reduzir movimento" do Windows desliga.

## [2026.11.30.1] — 2026-11-30 (envios que demoravam ou não saíam; enviada ao GitHub **sem etiqueta**)

- **Corrigido:** dois e-mails no Para ou no Cc separados só por espaço faziam o Outlook recusar o envio ("não reconhece um ou mais nomes"). Agora valem espaço, vírgula, ponto e vírgula e "Nome <e-mail>"; o que não é e-mail aparece na hora, antes de entrar na fila (`src/emails/enderecos.py`, `app_react/src/dados/enderecos.js`).
- **Corrigido:** o servidor central rodava com a prioridade baixa do Agendador do Windows (7) e travava; o instalador agora cria a tarefa com prioridade normal (4). No Servidor RA a mudança já foi feita à mão em 30/11.
- **Adicionado:** vigia do servidor central: se a trava do banco não sai em 2 minutos, grava onde cada fio estava em `C:\ServidorCentral\travamentos.log`, encerra, e o programa que cuida dele liga de novo (`src/servidor_central/vigia.py`, `ferramentas/rodar_servidor_central.py`). Só vale depois de o Servidor RA receber o código e o servidor ser reiniciado.
- Testes: `testes/test_enderecos.py`, `testes/test_vigia_servidor.py`.

## [2026.11.30] — 2026-11-30 (visibilidade do Painel; enviada ao GitHub **sem etiqueta**: os outros PCs não se atualizam sozinhos)

Pedido do usuário: usar as Leis da UX, as heurísticas de Nielsen e a lei de Murphy para melhorar a visibilidade. O servidor em Python não mudou.

- **Mudou:** na Visão geral, "O que precisa de atenção agora?" é o primeiro bloco, com o **número grande** na cor do assunto (o de hóspedes sem resposta em destaque; zero fica cinza).
- **Mudou:** "Ver e-mails" e "Ver prontas" abrem a Caixa de entrada **já filtrada** (`#semresposta`, `#prontas`), com o filtro à vista e um X para tirar. Nas prontas, os pedidos sem e-mail na lista aparecem num grupo no fim.
- **Mudou:** o rodapé diz **quantas coisas pedem atenção**; o clique lista cada motivo com o atalho para resolver. O robô aparece como "N atrasados" quando há aviso do servidor.
- **Corrigido:** CPF, CNPJ, telefone, CEP e datas não quebram mais em duas linhas na ficha do hóspede.
- **Corrigido:** o Robô mandava "conferir se está ligado" mesmo ligado. Rodapé, Visão geral e Robô seguem o mesmo aviso do servidor (só no horário do robô).
- **Adicionado:** o nome de cada aba aparece na hora ao lado do ícone (mouse ou teclado).
- **Adicionado:** **Lista compacta** em Exibir (esconde a prévia; guardada no PC).
- **Mudou:** a ficha do hóspede não repete o "Enviar NF" na faixa; entre 900 e 1279 px, Responder e Excluir mantêm o nome; botão desativado mais legível; letra mínima de 12 px.
- **Corrigido:** `Automacoes/liberar_rede.ps1` não pede a senha de administrador quando a rede entre os PCs já está liberada.
- Testes: `testes/test_tela_react_visibilidade.py`.

## [2026.11.27] — 2026-11-27 (a tela do Painel toda em React, no vidro verde e creme; a tela antiga saiu)

Ao atualizar, cada PC reinicia o Painel e já abre a tela nova. O motor (Outlook, planilhas, robô, servidor) não mudou.

- **Mudou (feito em 20/11, nunca entregue; trazido para esta ramificação em 27/11):** Monitoramento e Agentes do Smith também aparecem no PC de casa do João, que não é o principal. Nova lista `painel.pcs_admin` no `config.json` (nome do computador; hoje `DESKTOP-7J2E10S`): ali o João escolhe a si mesmo como operador e ganha as abas de admin. O PC **não** passa a copiar nem enviar e-mail (isso continua sendo o papel "principal"), e nos outros PCs nada muda: o servidor confere o nome do computador (`pc_de_admin` em `src/app_servidor.py`).

- **Adicionado:** a tela nova do Painel em **React** (`app_react/`, montada em `app_ui/v2/`), no visual aprovado em 27/11 (vidro verde e creme, claro e escuro). Primeira parte: a moldura (cápsula, topo em pílula, rodapé em linha própria), a **Visão geral** em perguntas (frase do dia, gráficos, "o que precisa de atenção", só com números reais) e a **Caixa de entrada** (só leitura; responder e enviar NF ainda levam para a tela de hoje). Peças únicas em componentes, como um só `BotaoEnviarNF` para todas as telas.
- **Adicionado:** o servidor abre a tela nova em `/v2/` e a de hoje em `/classica` (a reserva). O interruptor `"tela": "react"` no `config.local.json` faz a nova abrir em `/`; sem ele, nada muda nos PCs. Testes em `test_tela_react.py`.
- **Mudou:** `ferramentas/medir_design.py` não conta o CSS montado da tela nova (ela tem a régua própria em `app_react/src/estilo/tema.css`).
- **Adicionado (2ª parte):** Robô (Agora e Registro), Monitoramento, Urgência, Itens enviados, Notas, Agentes e Gerência em React; peças comuns em `Bloco.jsx`; a cápsula não leva mais à tela de hoje.
- **Adicionado (bloco 2, a caixa de entrada completa em React):** o e-mail aberto inteiro (texto pedido ao PC dono, mensagens anteriores, anexos abertos no próprio Painel, verificação da NF, aviso de pedido repetido com comparação); a ficha do pedido no topo (etapas, o que o robô conferiu, "Pedir o que falta" ou "Enviar NF"); **Responder, Responder com a NF, Encaminhar e Novo e-mail** dentro do Painel, com anexo arrastado ou do Dropbox, respostas prontas, assinatura, "Ligação" e a **conferência de CPF/CNPJ e valor antes de enviar**; lido/não lido, Sinalizar (urgência), Tirar da caixa de entrada e Excluir com **Desfazer de 10 s**; menu do botão direito; a **ficha do hóspede** no formulário (Copiar em cada campo e "Copiar tudo para a emissão"); a pesquisa nos 4 PCs no topo; as abas Página Inicial · Enviar/Receber · Exibir; os atalhos do Outlook (Ctrl+R, Ctrl+Shift+R, Ctrl+F, Delete, Ctrl+U, Ctrl+Q, setas). O envio segue sem espera e só a falha aparece (pílula vermelha com "Escrever de novo"). Mesmos endereços do servidor da tela de hoje; nada mudou no Python. Regras do pedido num lugar só (`app_react/src/dados/formulario.js`). Nenhum botão da tela nova leva mais à tela de hoje. Testes em `test_tela_react_correio.py`.
- **Corrigido:** as etiquetas da lista da tela nova seguem as mesmas regras da tela de hoje (Sem NF, Falta dado, NF pronta, Correção, Urgente, Nota dividida, CPF/CNPJ diferente, Diz que não recebeu).
- **Mudou:** `test_telas.py` (tela de hoje) fixa o interruptor desligado, como `test_tela_react.py`, para não herdar o `config.local.json` do PC.
- **Adicionado (bloco 3, o resto da tela em React):** menu "Quem está neste PC" no avatar da cápsula (trocar operador com confirmação, tema Sistema/Claro/Escuro gravado no PC, tamanho da tela na janela do app, fechar o Painel); **Ajuda** (botão ? do rodapé ou a tecla ?) com o que cada etiqueta significa, onde fica cada coisa e os atalhos; sino com os avisos do sistema em frase de gente, "Como resolver" e "Ver no Monitoramento"; botão de **caixas com problema** com "Reiniciar o Outlook de X" (confirmação); histórico da pesquisa (24 h, só neste PC, sem CPF/CNPJ); rodapé com Robô, PCs (Outlook fechado / conferência parada), Central, modo casa e recarregar; **tela de carregamento do K** (ação de mais de 3 s, trava a tela, stand-by em 5 s com o K pequeno no rodapé); faixa "Sem dados do servidor há N min" e F5; a tela responde à janela do app (`__telaInteira`, `__painelVivo`) e recarrega sozinha quando chega versão nova. Robô: **ligar e pausar** (só o João; pausar pede o 2º clique) e os avisos com "Como resolver". Monitoramento: o "Atualizar PC" acompanha até "Atualizado" ou "Sem mudança em 1 min" e o **cadastro de hotéis** que faltam. Os tempos do `ajustes.json` (grupos tela, filtro, recarregar) valem na tela nova (`app_react/src/ajustes.js`).
- **Mudou (pedido do João, 27/11):** Urgência e Itens enviados saíram da cápsula e viraram o **classificador** em cima da lista da Caixa de entrada: Todas · Não lidos · Urgência · Formulários · Enviados (72 h), com a contagem de cada um. As pastas da esquerda ficaram "Todas as caixas" e as caixas de cada hotel por PC. Novo **filtro de hotéis** ("Meus hotéis" guardado neste PC, prioridade Alta/Média/Baixa pela quantidade de e-mails) e a ordem da lista (mais novo, mais antigo ou prioridade do hotel). Os endereços `#urgencia` e `#enviados` continuam abrindo a caixa já filtrada.
- **Removido:** a tela antiga em JavaScript (`app_ui/index.html`, `estilo.css`, todos os `app_ui/*.js`, `pecas/`, `fontes/`), a rota `/classica`, o interruptor `"tela": "react"` e as ferramentas `gerar_tema_claro.py` e `medir_design.py`. O servidor abre a tela em React em `/` (e `/v2/`, por compatibilidade). Saíram 24 arquivos de teste que só conferiam o JavaScript antigo e os testes do JavaScript antigo dentro de outros arquivos; os casos das regras (CPF/CNPJ, o que falta, texto da emissão, assunto pelo PDF, etiquetas, prazo) foram para `test_regras_tela.py`, que roda as mesmas regras da tela nova no Node.
- **Corrigido:** a tela nova não respondia à pergunta "está viva?" da janela do app, que a recarregava a cada minuto no PC de casa.
- **Mudou (pedido do João, 27/11: "tudo em React"):** a aba **Agentes do Smith** também virou React (`app_react/src/telas/agentes/`), no vidro verde e creme, claro e escuro: o mapa abre no caminho da produção já legível, com os caminhos em pílulas, "Ir para…" numa lista (antes os botões ficavam por cima do mapa), o detalhe do bloco num quadro ao lado e a lista "Agentes que rodam sozinhos" com o estado de cada um. Os blocos que falavam da tela antiga (index.html, correio.js, robo.js, peças em JavaScript) agora descrevem as peças em React.
- **Removido:** a página antiga do mapa (`app_ui/agentes/mapa.html`, aberta num quadro) e a rota `/agentes/mapa`. Os blocos e as ligações foram para `app_ui/agentes/mapa.json`, entregue pela rota nova `/api/agentes/mapa`, **só para o administrador**, como antes (não entram no pacote da tela que vai para todos os PCs).
- **Adicionado (pedido do João, 30/11: mais movimento em React):** os gráficos da Visão geral respondem ao mouse e ao teclado. Passar num dia do gráfico de linhas mostra o resultado daquele dia (pedidos, e-mails e a diferença para o dia anterior; as setas ← → fazem o mesmo); a rosca destaca a fatia sob o mouse e a lista ao lado acompanha (e o contrário); as barras da equipe sobem uma a uma. Ao abrir a tela a área do gráfico sobe do chão, a linha se desenha e cada ponto "pula" quando a linha chega nele; o anel de PCs brilha quando todos estão ligados; cada PC ganha uma pílula com o estado.
- **Adicionado:** a Caixa de entrada responde ao passar o mouse: a linha avança, ganha uma barra de cor (verde; vermelha se urgente) e um brilho, os ícones e etiquetas se mexem; o ponto de não lido pulsa. No Robô cada processo tem o seu movimento: etapas do pedido se enchem uma a uma (a próxima respira), "Ligado" com ponto vivo, relógio da última rodada girando, aviso que treme, registro que entra linha a linha. Tudo em React (CSS e JavaScript em `app_react/`); o "reduzir movimento" do Windows desliga tudo.
- **Mudou:** as animações de entrada (`.entra`) deixam o `:hover` da peça mexer no transform depois de entrar. Teste novo garante que nenhum `.py` de `src/` tem CSS, SVG ou animação.
- **Removido (pedido do João, 30/11: "não quero HTML, quero React"):** as 52 páginas HTML de design antigas do Segundo Cérebro (`6 Documentos/Designs/`, o rascunho `guia-painel-fiscal.html` e os exemplos de e-mail) e a `ferramenta-catalogo/`, que montava o catálogo com peças da tela antiga. Continuam no histórico do git. As notas ([[Designs]], Padrão de design, Manual do Claude) dizem que design novo vai para o claude.ai, nunca como arquivo `.html` no projeto. `Automacoes/gerar_exemplo_email.py` grava o exemplo em `estado/exemplos_email/` (só no PC). Teste novo: o único HTML do projeto são as 2 cascas onde o React liga.
- **Adicionado (pedido do João, 30/11, com as heurísticas de Nielsen; layout e animações mantidos):** na Caixa de entrada as colunas **se arrastam para o lado** (pastas e lista), para dar mais espaço ao e-mail: dois cliques no divisor voltam ao normal, as setas ← → mexem pelo teclado, a largura fica guardada no PC e o e-mail aberto nunca fica estreito demais; em Exibir, "Larguras de volta ao normal". Atalhos do Outlook novos: Ctrl+D (excluir), Insert (sinalizar), Ctrl+N (novo e-mail), Ctrl+Enter (enviar), F9 (Enviar/Receber), Alt+F1 (pastas), Home/End; as dicas dos botões e a Ajuda mostram a tecla; a leitura vazia lembra os principais.
- **Mudou (pedido do João, 30/11):** **enviou a NF, o e-mail sai da Caixa de Entrada**: a conversa do hóspede some da lista na hora; quando o PC dono confirma o envio, ela vai para a pasta "NF enviada" do Outlook, com 10 s de Desfazer; se o envio falhar, volta para a lista. A resposta aparece em Enviados. Antes de enviar, a tela avisa que isso vai acontecer.
- **Adicionado (pedido do João, 30/11):** **`cadastros/hoteis.json`**, o cadastro dos hotéis num arquivo só (um hotel por linha: hotel, agente, e-mail da caixa, apelidos). Trocar o agente, cadastrar ou tirar hotel é mudar o arquivo: o PC principal aplica só o que mudou na aba Cadastro_Hoteis da Central (na primeira vez só guarda a versão; arquivo com erro não aplica nada) e o Monitoramento → Cadastro mostra o que foi aplicado e o que não bate. Os apelidos saíram do `config.json` e foram para o arquivo (`src/central/cadastro_json.py`; `cadastros/LEIA-ME.md`).
- **Mudou:** o VS Code mostra o projeto arrumado (`.vscode/settings.json`): esconde `estado/`, `logs/`, a tela montada e os caches, e agrupa arquivos irmãos (documentos debaixo do README, `.bat` debaixo do INSTALAR_OU_ATUALIZAR). Nenhum caminho que os PCs usam mudou.

## [2026.11.26.2] — 2026-11-26 (PC da Camila aparece com o nome dela)

- **Corrigido:** o PC da Camila (`DESKTOP-9IHBG3A`), que entrou no servidor central às 16:44, aparecia para os outros PCs como "Usuário" (o nome do usuário do Windows dela). Agora está em `nomes_dos_pcs` do `config.json` como **Camila**, como os PCs da Clara, do Bernardo e o Servidor RA. Teste em `test_fluidez.py`.

## [2026.11.26.1] — 2026-11-26 (Máquinas para de acusar todo PC de desatualizado)

- **Corrigido:** depois da virada para o servidor central, a tela Máquinas mostrava todos os PCs como desatualizados mesmo na mesma versão. O PC grava a versão com um apóstrofo na frente (`'031bbb2`), só para a planilha não converter o texto; o Google tirava o apóstrofo, o servidor guardava. Agora o servidor faz como o Google nas gravações "como digitado" (`escrever` e `criar_aba_status`): tira o apóstrofo do começo, o que vale também para as horas gravadas do mesmo jeito. As gravações cruas (inserir, anexar, substituir) continuam guardando o texto tal qual, como no Google. As linhas que já estão no servidor se corrigem sozinhas na próxima vez que cada PC grava o seu status. Testes em `test_api_central.py`.

## [2026.11.26] — 2026-11-26 (tema claro de verdade; relatório do Mail Analytics sai do Outlook do PC principal)

- **Corrigido:** o tema Claro não mudava nada: a tela continuava escura e só aparecia o aviso "Tema: Claro". As cores do modo Outlook (o vidro escuro) estavam fixas no CSS. Agora `app_ui/pecas/tema_claro.css` traz a versão clara, gerada por `ferramentas/gerar_tema_claro.py` a partir dos próprios estilos escuros (fundo escuro vira claro, texto claro vira escuro, cor de destaque mantém o tom com mais contraste, sombra fica mais fraca). Vale com o tema Claro e com o tema Sistema quando o Windows está claro; o tema Escuro não muda. Conferido no modo demonstração: Caixa de Entrada, e-mail aberto, Responder, Visão geral, Robô e Ficha do hóspede, todo texto com contraste de pelo menos 4,5:1 (fora o botão Sinalizar, desligado de propósito). Teste `test_tema_claro.py` avisa se um estilo escuro mudar e o arquivo claro não for gerado de novo.

- **Adicionado:** rota de rede `/rede/enviar_relatorio` (`src/emails/envio_relatorio.py`). O notebook administrador do Mail Analytics não abre o Outlook (pedido do usuário, 26/11: "não pode abrir o Outlook dele de jeito nenhum"). Ele pede pela rede e o PC principal envia pelo próprio Outlook, **pela conta do CECOMTUR**, para os chefes que o notebook mandou.
- **Segurança:** só o PC principal atende; só sai da conta do CECOMTUR (conta ausente ou mais de uma "cecomtur" sem dizer qual: recusa); no máximo 20 destinatários; lista opcional `relatorio_pela_rede.destinatarios_permitidos` no `config.local.json` restringe quem recebe. Pedido com id repetido não manda de novo. Anexo só de tipos de documento, sem caminho.

## [2026.11.25.1] — 2026-11-25 (servidor central pronto: sobe sozinho, backup, troca de IP automática; nos PCs continua DESLIGADO)

Nenhum PC passa a usar o servidor com esta versão: a API central continua desligada. Esta entrega só leva o código para todos os PCs.

- **Adicionado:** se o IP do Servidor RA mudar, os PCs acham o servidor sozinhos. O Servidor RA publica o endereço na aba `Servidor_Endereco` (no Google); o PC confere que é o servidor de verdade (prova da senha e identificador do banco) antes de usar; gravação repetida não duplica. Detalhes no plano da API, "Troca de IP do servidor".
- **Adicionado:** no Servidor RA, o servidor, o publicador do endereço e o backup diário rodam como SISTEMA ao ligar o Windows, sem logon e sem senha (`Automacoes\agendar_servidor_central.ps1`, rodado à mão uma vez; as atualizações não rodam esse script).
- **Adicionado:** backup diário do banco do servidor, com a cópia conferida e 14 dias guardados.
- **Adicionado:** ferramentas `trocar_documento_por_exemplo.py` (troca CPF/CNPJ por exemplo sem mostrar o número) e `enviar_fichas_de_design.py`.
- **Corrigido:** teste de segurança instável que barrava commits de vez em quando.
- **Documentos:** notas e fichas de design de 19 e 20/11 (sem dado de hóspede).

## [2026.11.25] — 2026-11-25 (repaginação, etapa 2: medidas, confirmação de operador e tamanho da tela)

- **Nota:** feita e usada no PC do João desde 19/11; entra para todos os PCs só agora. A API central (2026.11.24.1) continua desligada; esta entrega só traz a tela.
- **Adicionado:** "Tamanho da tela" no menu do operador (clicar no avatar): Automático (ajusta à largura e à escala do Windows daquele PC, de 85% a 130%) ou fixo de 90% a 150%, gravado por PC. Só na janela do app; desliga o zoom solto (Ctrl + e -).
- **Mudou:** trocar de operador pergunta antes ("Trocar este PC para Bernardo?", foco em Cancelar), porque a troca por um clique zerou a caixa do João duas vezes.
- **Adicionado:** `pecas/tokens.css` (régua de 8 px, 7 tamanhos de texto, 4 cantos, 5 camadas), `ferramentas/medir_design.py` e uma catraca de testes: o CSS não pode ganhar tamanhos, cores ou `!important` novos.

## [2026.11.24.1] — 2026-11-24 (API central: servidor, cliente, virada; tudo DESLIGADO por padrão)

Nenhum PC passa a usar o servidor sozinho: a API só liga com o comando `ligar_servidor` (ou o arquivo local `estado/central_api.json`). Esta versão só traz o código.

### Adicionado
- **Servidor central (API)**, ainda desligado nos PCs: `src/servidor_central/` guarda as abas da Planilha Central num SQLite e atende pela rede (porta 8770, token em `CENTRAL_TOKEN`); `src/central/backend_api.py` é o cliente, com os mesmos 11 métodos do `BackendGoogle`. Cópia de segurança diária (`servidor_central.backup`), `Dockerfile` e `docker-compose.yml` em `docker/servidor_central/`.
- **Etapa 2:** `ferramentas/copiar_central_para_servidor.py` copia as 33 abas internas da Central para o servidor e confere linha a linha (só lê o Google, não mostra conteúdo, recusa copiar por cima de dados já gravados no servidor). 11 testes.
- **Etapa 3:** `src/central/backend_roteado.py`: todos os programas pedem o acesso aos dados em `criar_backend(cfg)`. Desligado por padrão (nada muda); ligado por PC em `estado/central_api.json` (fora do GitHub), manda as abas internas ao servidor e deixa no Google os formulários dos hotéis, o `Cadastro_Hoteis` e as outras planilhas. A ferramenta de cópia segue a mesma regra (32 abas). 16 testes.
- **Etapa 4:** com a API ligada, o PC dono da caixa é avisado pelo servidor no instante em que o pedido de envio chega (`esperar_mudanca` + `iniciar_vigia_de_envios`), sem o aviso direto entre PCs (que dava timeout) e sem esperar a volta de 15 s. Desligado por padrão. 16 testes.
- **Etapa 5 (ferramentas da virada; a virada em si NÃO foi feita):** comandos `ligar_servidor URL` / `desligar_servidor` (só o admin manda; o PC confere o servidor antes de ligar e responde o motivo se recusar); `Comandos_PC` passa a ficar sempre no Google (canal de volta); token derivado da chave do Google (ninguém copia senha); `ferramentas/virada_servidor_central.py` (`--ligar`, `--desligar`, `--ver`, `--onde` = quem está no servidor e quem ficou no Google); `--para-google` na ferramenta de cópia (caminho de volta); servidor sem Docker (`Automacoes/agendar_servidor_central.ps1`, `ferramentas/rodar_servidor_central.py`). 36 testes.
- Plano completo e etapas em `Segundo Cérebro/6 Documentos/Plano da API central.md`.
- 26 testes novos (`testes/test_api_central.py`), incluindo um que compara os métodos do Google, do cliente e do servidor.

## [2026.11.24] — 2026-11-24 (PC servidor)

- **Mudou:** o PC `DESKTOP-7M6539V` passa a se chamar **Servidor RA** (`config.json > nomes_dos_pcs`; antes aparecia como Camila). Ele será o PC do servidor da futura API.

## [2026.11.16] — 2026-11-16 (envio sem espera, Camila no lugar do Afonso, nomes dos PCs)

- **Mudou:** depois de pedir o envio, a tela não mostra mais a bolinha "Enviando": só um aviso curto de pedido entregue. Só a falha aparece (pílula vermelha com "Ver"). A conferência segue em silêncio, a cada 5 s.
- **Corrigido:** a consulta "e o meu envio?" não espera mais o Google (média 4 s, até 40 s): responde na hora com a última leitura e uma tarefa por trás atualiza.
- **Mudou:** a assinatura do Afonso saiu e entrou a da Camila (CAMILA CASTILHOS / AUXILIAR FINANCEIRO / REDE ANDRADE HOTÉIS).
- **Corrigido:** nomes fixos dos PCs em `config.json > nomes_dos_pcs`: `DESKTOP-DF2300B` = Bernardo (aparecia como Clara) e `DESKTOP-7M6539V` = Camila.

## [2026.11.12.1] — 2026-11-12 (NF amarela: "possível NF")

Regra do João: a NF só fica verde com CPF/CNPJ **e** check-in **e** check-out iguais aos do pedido. O resto é amarela, para a pessoa conferir e enviar a NF ou excluir o e-mail.

- **Mudou:** documento igual e datas de outra estadia deixa de ser descartado e vira "possível NF" (amarela). Só uma das datas bater, ou CPF/CNPJ da nota diferente com nome e data parecidos, também vira amarela (antes ficava verde com aviso). Mês do check-out errado na nota continua valendo, como antes.
- **Adicionado:** nota do Dropbox que parece ser de um único pedido, sem fechar, marca o pedido como "confira" (nunca conclui). Em Enviar NF aparece como sugestão amarela, com o motivo.
- **Não feito (de propósito):** número da estada como prova forte. O pedido ainda não guarda a estada; falta o João dizer de onde ela vem.
## [2026.11.10] — 2026-11-10 (total da Caixa de entrada)

### Mudou
- **PC da Clara com o nome dela:** `DESKTOP-FA8HRTN` aparecia como "Bernardo" (a detecção pelas contas via caixas dele). Agora o `config.json` fixa o nome por PC (`nomes_dos_pcs`) e isso vale mais que a detecção e que a escolha na tela (`nome_fixo_do_pc` em `src/app_servidor.py`).
- **O número vermelho da Caixa de entrada** (menu da esquerda) agora é o **total de e-mails de todas as caixas de entrada somadas** (lidos e não lidos), e não só os não lidos. As pílulas de cada caixa e de cada PC continuam contando os não lidos (`app_ui/correio.js`).

## [2026.11.09.9] — 2026-11-09 (fluidez: cliques instantâneos e etapas lentas em paralelo)

### Mudou
- **Excluir, marcar urgência, concluir e tirar da caixa de entrada valem na hora:** a gravação na Planilha Central (1-3 s) segue por trás, com nova tentativa na volta seguinte se falhar (`src/painel/estado_correio.py`, `_evento_na_hora`).
- **Etapas lentas em linhas próprias:** notas dos e-mails (Dropbox), Fiscal Intelligence e atividade da equipe não rodam mais em fila dentro da volta principal (que chegava a 40-68 s). Pedido novo e cliques não esperam por elas; a tela é avisada quando cada uma termina (`src/app_servidor.py`, `etapa_lenta`).

## [2026.11.09.8] — 2026-11-09 (fluidez: o Painel responde mais rápido)

### Mudou
- **Consulta sem novidade** (a tela pergunta a cada 3 s): 148 → 56 ms (a comparação ignora campos que só mudam de hora, como "atualizado_em").
- **Status do envio de NF:** deixou de ler a Planilha Central a cada pedido (17 s em média); agora uma leitura compartilhada, guardada por 3 s.
- **Leitura dos hotéis:** aba que não mudou não é reinterpretada a cada 2 min (0,81 → 0,04 s no teste sintético).
- **Cache em disco:** guarda só a janela que a tela usa (+15 dias): 14,6 → 10,2 MB; gravar 0,70 → 0,26 s.
- **Novidade chega logo:** a tela é avisada assim que a Central é lida, já com a lista pronta, sem esperar as etapas lentas da volta (`src/app_servidor.py`, `src/painel/*`, `testes/test_fluidez.py`).

## [2026.11.09.7] — 2026-11-09 (recolher as colunas dos E-mails e minimizar a janela de escrever)

Desenho das colunas aprovado pelo João no Artifact "Recolher Colunas do Painel".

### Adicionado
- **Recolher as colunas dos E-mails:** a coluna das **pastas** e a da **lista** têm uma setinha ‹ no canto de cima, à direita. Ela recolhe a coluna para uma **tirinha fina** (seta › e o nome na vertical; a da lista mostra quantos e-mails tem) e a leitura do e-mail ganha o espaço, com animação suave. Clicar na tirinha traz a coluna de volta. As duas são independentes, o Painel **lembra como ficou** (`localStorage` "painel.colunas") e vale também em janela estreita (onde as pastas já somem sozinhas, só a lista recolhe) (`app_ui/colunas.js`, `app_ui/pecas/colunas.css`).
- **Minimizar a janela de escrever, como no Outlook:** botão "–" no topo da janela (Novo e-mail, Responder com a NF, Pedir dados). Ela vira uma **barrinha embaixo à direita** (título + assunto) e o Painel volta a ser usado (pastas, caixas, leitura) sem tela desfocada; o rascunho fica guardado. Clicar na barra volta ao e-mail. O × da barra descarta, com **dois cliques** (não perde o rascunho por engano). Um rascunho de cada vez: abrir outro Novo e-mail/Responder com um minimizado volta a ele e avisa (`app_ui/painel_enviar_nf.js`, `app_ui/pecas/novo_email.css`).

## [2026.11.09.5] — 2026-11-09 (Novo e-mail)

Desenho aprovado pelo João no Artifact "Novo E-mail do Painel".

### Adicionado
- **Botão "Novo e-mail"** na faixa de comandos dos E-mails, ao lado de "Enviar NF". Abre a janela de escrever (a mesma do Painel) **por cima de tudo, com a tela de trás desfocada**, num formato mais compacto, com **Descartar** no topo. A caixa que envia se escolhe na linha **DE** (digita o hotel; mostra por qual PC sai e se ele está desligado); o assunto já vem como "Nota Fiscal - HOTEL". Vale sem nenhum e-mail aberto (`data-cx-novo`, `app_ui/pecas/novo_email.css`). O envio é o que já existia (PC dono da caixa).

## [2026.11.09.4] — 2026-11-09 (ficha do hóspede instantânea)

### Corrigido
- **A ficha do hóspede abre na hora:** ficava em "Lendo o formulário…" esperando o texto do e-mail vir do PC dono da caixa. Agora usa o pedido que o Painel já liga ao e-mail (`na_caixa.id`), sem nenhuma espera de rede. Só quando o pedido não está ligado ela lê o texto do e-mail, e passados 5 s vira um aviso com o botão "Abrir o e-mail" (antes podia ficar "lendo" para sempre). "Abrir e-mail do pedido" e "Enviar NF" também passam a achar o e-mail por essa ligação.

## [2026.11.09.3] — 2026-11-09 (Ficha do hóspede)

Desenho aprovado pelo João no Artifact "Ficha do Hóspede".

### Adicionado
- **Ficha do hóspede** (`app_ui/hospede.js`, `app_ui/pecas/hospede.css`): quando chega um **formulário**, o Painel abre uma página só com os dados que o hóspede preencheu (campos do formulário, na ordem, cada um com **Copiar**), a situação do pedido por extenso, o que o Painel conferiu (CPF/CNPJ, nome, CEP, datas), os e-mails e os outros pedidos dele(a). Abre ao clicar num e-mail de formulário ou num "Pedido do formulário" da pesquisa. **E-mail normal segue a leitura de sempre**; as setas ↑ ↓ da lista também continuam mostrando a leitura.
- **Copiar tudo para a emissão:** janelinha **editável** só com o texto da emissão (DATA DE CHECK-IN, DATA DE CHECK-OUT, QUANTIDADE DE DIÁRIAS, VALOR DA DIÁRIA, VALOR TOTAL e o nome). Nada é inventado: diária sempre em branco; total só se o hóspede informou "Valor da Nota"; diárias são só a conta das datas; "ESTADA nnnn" só se o hóspede escreveu o número. Já copia ao abrir; depois de editar, Esc e clique fora não fecham.
- A demonstração ganhou e-mails de formulário fictícios (`demo.py`).

### Mudou
- **A aba "Notas fiscais" (reservada para a emissão automática) não recebe mais nada:** os cartões e gráficos da Visão geral e o "Ver pedidos" do robô abrem a Caixa de Entrada em "Formulários do robô" (as atrasadas, a Urgência); o botão "Notas fiscais" saiu da faixa de comandos do e-mail; um endereço desconhecido cai na Visão geral. Só o item do menu lateral continua apontando para ela.

## [2026.11.09.2] — 2026-11-09 (lista de agentes por cima de tudo)

### Corrigido
- **A lista "Caixa de: agente" aparecia cortada** (pelos cartões de Notas fiscais e de E-mails): a barra de vidro do topo ficava por baixo do conteúdo. Agora o topo fica acima do conteúdo e a lista abre inteira, por cima de tudo (`app_ui/pecas/centro_leve.css`). Teste de tela novo em 1440 e 1100 px, nas duas telas.

## [2026.11.09.1] — 2026-11-09 (filtro de hotéis e leitor de e-mail cortados)

### Corrigido
- **Menu do filtro de hotéis ("Meus hotéis") saía cortado:** a coluna da lista, de vidro, prendia o `position: fixed` do menu e o `overflow` escondia o resto (em 1440 px ele abria deslocado, fora do lugar). O menu agora fica fora da coluna: abre colado ao botão, inteiro dentro da janela, e some ao clicar fora (`app_ui/pecas/filtro_hoteis.js`).
- **Leitor de e-mail com vazio à direita em janela de até 1180 px:** a regra de 3 colunas vencia a de 2 quando a pasta lateral some; o leitor ficava com 320 px. Agora ocupa o resto da largura (`app_ui/pecas/centro_leve.css`).
- Testes de tela novos (menu em 1920, 1440 e 1100 px; leitor em 1100 e 1000 px).

## [2026.11.09] — 2026-11-09 (PC só Painel sem automação no Outlook)

### Corrigido
- **PC com papel `so_painel` não abre mais o Outlook sozinho:** o conferente (e o Guardião, que reabria o Outlook a cada 60 s) agora sai na hora nesse papel, e também para se o papel mudar com ele rodando.
- O instalador completo (`coracao.ps1`) no papel `so_painel` não identifica o PC pelo Outlook e remove a tarefa `SolicitacoesNF_Conferente` em vez de recriá-la.

## [2026.11.08.2] — 2026-11-08 (Centro leve em todas as telas)

Desenho "Centro leve" aprovado pelo João (`Designs/2026-11-08 O Painel inteiro em vidro (3 opções).html`, opção 3, e o Artifact com todas as telas). Corrige o que a 2026.11.08.1 deixou: coluna vazia no canto, topo e rodapé do desenho antigo, rodapé cortado.

### Mudou
- **O casco inteiro num desenho só** (`app_ui/pecas/centro_leve.css`): a barra lateral flutuante de borda espelhada no meio da altura; **topo de vidro** da largura da coluna; **conteúdo numa coluna central** de até 1.500 px; **rodapé numa pastilha flutuante** no meio de baixo (com os avisos e o botão de caixas junto); mesma margem de 14 px em tudo; fundo com luzes suaves.
- **Cartões de vidro fosco em todas as telas** (Resumo, Visão geral, E-mails, Monitoramento, Gerência, Notas fiscais), a janela do **Robô** e as caixas de confirmação em vidro com borda espelhada. Cartão dentro de cartão usa vidro suave.
- Nas telas sem abas, o topo mostra "Painel Fiscal / tela atual" em vez de ficar vazio. Com os **nomes abertos**, a barra alarga junto e empurra a tela (corrigido: ficava cortada na esquerda).
- Testes novos: o casco cabe na janela inteira em **1920×1080, 1440×900 e 1000×700** em 5 telas (barra no meio da altura, nada embaixo da barra, rodapé dentro da janela, sem rolagem), e a barra com os nomes abertos.

## [2026.11.08.1] — 2026-11-08 (organização, segurança, design e barra flutuante)

### Mudou
- **Barra lateral flutuante, "borda espelhada"** (desenho 3 escolhido pelo João): uma cápsula de vidro escuro com borda de espelho e um reflexo lento, **no meio da altura da lateral**, com logo, abas, Enviar pendentes, operador e o botão dos nomes **todos juntos**; linha fina só entre os grupos (geral, e-mails, admin). O nome de cada aba aparece ao passar o mouse; o botão do pé abre a versão larga, com os nomes, que empurra a tela como antes. O reflexo se desliga com "reduzir movimento". Arquivo novo: `app_ui/pecas/barra_flutuante.css`.
- **Projeto organizado por assunto.** Os 58 módulos de `src/` foram para 7 pastas: `painel`, `emails`, `notas`, `central`, `rede`, `sistema`, `privacidade`. Ficam soltos em `src/` só os 12 programas que os PCs abrem pelo caminho (`app_servidor.py`, `conferente.py`, `sincronizar.py`...). Cada pasta tem um `__init__.py` que diz, em português simples, quando mexer ali. Os imports foram reescritos por ferramenta (492) e os 820 testes confirmam. Mapa em `COMECE_AQUI.md` (raiz) e índice de módulos gerado do código em `3 Mapa do projeto/Módulos por pasta.md`. O `CLAUDE.md` ganhou atalhos e as decisões já tomadas, para o Claude não gastar pergunta à toa.
- **Resumo do dia, 2º ajuste (a partir da foto com dados reais):** o ponto do risquinho agora cola no fim da linha; o último cartão mostra a divisão do que ficou em aberto; mudanças viram pílulas coloridas; o gráfico ficou mais baixo, com o pico escrito direto; a barra de "NF pronta" não fica mais espremida.
- **Aviso do sistema** saiu de cima do conteúdo (cobria os números) e virou uma pastilha na barra de baixo, junto do botão de caixas com problema. A lista sobe dali com animação curta, mostra os graves primeiro, fecha com Esc ou clicando fora, e pulsa só quando entra aviso novo. O texto técnico virou frase ("O Outlook de Maria não está enviando").
- **Central do Robô em português simples:** a "Última rodada" deixou de ser um parágrafo e virou 3 números mais a lista dos e-mails parados (hotel, hóspede, "há 8 dias"); "Esperando o envio ao hotel" virou "Na fila para ir ao hotel"; as 4 barrinhas de cada pedido ganharam legenda.
- **Visão geral centralizada** (coluna de no máximo 1.380 px) e a parte de baixo no mesmo desenho do Resumo: cartões separados no "Agora", títulos com linha fina, realce suave ao passar o mouse, ligações na mesma cor azul, entrada suave só ao abrir a tela.

### Segurança
- Token do Painel comparado em tempo constante; teto de 64 MB no corpo dos pedidos (recusa com 413); cliente que fecha a janela no meio da resposta deixou de gerar erro no log.
- **bandit** (análise estática) limpo para problema médio ou grave; os 14 casos conhecidos foram marcados com a justificativa (SHA-1 só como identificador, SQL só de colunas fixas, bind da rede). **pip-audit**: nenhuma falha conhecida. Os dois passaram a rodar no GitHub (`testes.yml`), junto do teste.

## [2026.11.08] — 2026-11-08 (estrutura, LGPD, armazém dos dados e Resumo novo; inclui a seção logo abaixo)

### Mudou
- **`index.html` dividido** (a Auditoria cobrava): de 3.398 para 227 linhas. O estilo foi para `app_ui/estilo.css` (2.137 linhas) e a lógica das telas para `app_ui/telas.js` (1.034 linhas). Ficam inline só o tema, o token e o guardião da página pela metade (de propósito: se um arquivo externo falhar, é ele que recarrega). Os testes que conferem o código da tela leem os três juntos (`testes/tela_texto.py`).
- **E-mail: dois botões rápidos na lista**, "Sem resposta" e "Correção", com a contagem de cada um, no lugar do menu "Filtro: Todos". Clicar de novo tira o filtro.

- **Abrir e-mail mais rápido quando o PC dono não responde** (medido: 10 s em média, até 44 s, no PC de casa): depois de 1 falha, o Painel usa a cópia da planilha por 45 s em vez de esperar 6 s a cada e-mail.

- **Armazém dos dados** (`src/armazem.py`): catálogo de tudo o que o Painel grava em `estado/` (36 dados: para que serve, se tem dado de hóspede, quanto tempo fica) e único montador de caminhos. 16 módulos passaram a pedir o caminho por ele; arquivo novo fora do catálogo dá erro, e um teste barra caminho montado à mão. Documento gerado: `Mapa dos dados.md` (`ferramentas/mapa_dos_dados.py`). É o ponto de troca para o banco de dados.
- **LGPD, registro de quem viu o dado** (`src/acessos.py`): abrir e-mail, anexo ou ficha anota quando, quem, PC e tipo, sem nome nem CPF; 12 meses, só neste PC.
- **LGPD, pedido do titular** (`ferramentas/pedido_titular.py` e `src/titular.py`): localiza (só quantidades) e apaga do índice e dos caches reconstruíveis os dados de uma pessoa neste PC.

- **Os três arquivos grandes da tela foram divididos por assunto**, sem mudar nenhuma linha de lógica (conferido: o texto das partes juntas é igual ao original). `painel.js` (1.304 linhas) virou 7 arquivos, `correio.js` (1.254) virou 6 e `telas.js` (1.035) virou 4; o maior tem 530 linhas. O servidor entrega todo `app_ui/*.js` e o teste garante que nenhum arquivo fica solto ou repetido no HTML.
  - **painel**: `painel.js` (base), `painel_maquinas.js`, `painel_visao.js` (resumo e Visão geral), `painel_pendentes.js`, `painel_enviar_nf.js`, `painel_eventos.js`, `painel_relatorios.js`.
  - **correio**: `correio.js` (estado), `correio_lista.js` (lista e busca), `correio_leitura.js` (abrir e-mail, texto, anexos), `correio_faixa.js` (Enviar/Receber e faixa), `correio_ficha.js` (resumo, formulário, NF), `correio_acoes.js` (ações, pastas, cliques).
  - **telas**: `telas.js` (base, API, saúde), `telas_dados.js` (carregar, prazos, busca), `telas_notas.js` (filtros, lista, ficha), `telas_janela.js` (tema, ajuda, operador).

### Removido
- Código sem uso: `assunto_sugerido`, `sem_historico`, `e_automatico` e as constantes `CORPO_PADRAO`, `PR_CABECALHOS`, `CONFERENCIA`, `VALORES_DESLIGADO` (e os testes que só conferiam essas funções).

## [2026.11.08] — parte: Resumo do dia novo (2026-11-07)

### Mudou
- **Resumo de ontem / de hoje virou um painel de números e gráficos que se mexem** (desenho aprovado em `Designs/2026-11-07 Resumo de ontem (dashboard).html`), numa peça única nova: `app_ui/pecas/resumo_dia.js` e `.css`.
  - 5 cartões com número que sobe até o valor, mudança contra a semana anterior e risquinho dos últimos 7 dias.
  - Gráfico de linha de pedidos e NFs **por hora**, com linha-guia e quadro de valores ao passar o mouse (ou pelas setas do teclado).
  - Barra de **prazo** (NFs em até 48 h), barra por **situação** (Sem NF, Falta dado, NF pronta falta enviar), barras da **equipe** e dos **hotéis com mais pedidos**, e a lista "Precisa de atenção".
  - Botão **Ver como tabela** (os mesmos números, para ler, copiar ou imprimir). Respeita "reduzir movimento" do Windows.
  - A animação roda ao abrir a tela, ao trocar Ontem/Hoje ou quando os números mudam; **não repete** a cada atualização de 15 s.
  - Cores validadas para daltonismo (azul `#3b8fe3`, dourado `#b8862f`). SVG e CSS puros, sem biblioteca nova.
- Saiu o CSS dos cartões antigos do resumo (`.rd-kpi`, `.rd-grade`, `.rd-painel`, `.rd-tab`). Ficaram `.rd-cab`, `.seg-rd` e as linhas de atenção.
- **E-mail, lista de pastas:** PC sem nenhuma caixa de hotel (o de casa, "0 caixas") não aparece mais.

## [2026.11.07.1] — 2026-11-07 (design pedido pelo João)

### Mudou
- **E-mail, faixa de cima:** saíram Novo e-mail, Excluir, Arquivar e Mover (o contato com o hóspede já está no botão Enviar NF e na resposta de dentro do e-mail). Ficam Responder, Responder a todos, Encaminhar, Não lido/Lido, Sinalizar, Enviar NF e Enviar/Receber.
- **Assunto pelo arquivo da NF:** ao anexar o PDF da nota (resposta, encaminhamento ou e-mail novo), o assunto vira o nome do arquivo ("NF 1234 - NOME - 5678"), no lugar de "Re: Dados para emissão da NF". Tirou o anexo: volta o de antes. Digitou o assunto à mão: o Painel não troca mais.
- **Filtros da Caixa de Entrada:** saíram o grupo "Prioridades (da seleção)" do menu, os blocos "Prioridade alta/média/baixa" da lista e o menu "Filtro: Todos". Ficam o filtro de **vários hotéis** e o botão **Data: mais antigo/mais novo**. A lista agrupa por Hoje, Ontem, Esta semana…
- **Cabeçalho da lista responsivo:** Todas e Não lidos numa linha; Hotel e Data na seguinte; nada é cortado, nem com vários hotéis marcados (teste novo no `test_telas.py`).
- **Notas fiscais em espera:** a página mostra "Emissão de notas fiscais — em construção" (vai receber a emissão automática). O conteúdo antigo ficou guardado e escondido, funcionando, em `#fila-guardada` (`index.html`). A contagem no menu foi escondida.

## [2026.11.07] — 2026-11-07 (auditoria de segurança; leva junto tudo o que estava sem etiqueta desde 2026.11.03.2, inclusive a seção abaixo)

### Segurança
- **`pypdf` 6.16.2 → 6.21.4**: a versão antiga tinha 26 falhas conhecidas (pip-audit). O Painel lê PDF de hóspede, que é arquivo vindo de fora. Só a `pypdf` tinha falha; as outras bibliotecas estão limpas.
- **Cabeçalhos de segurança em toda resposta do Painel** (`nosniff`, `X-Frame-Options: SAMEORIGIN`, `Referrer-Policy: no-referrer`, `Cross-Origin-Resource-Policy: same-origin`), num ponto só (`Handler.end_headers`). Teste novo: `testes/test_cabecalhos_seguranca.py`.

## [2026.11.03.3] — 2026-11-03 (publicada junto com a 2026.11.07)

### Adicionado
- **Ajustes em arquivo de chave e valor (`ajustes.json`)** (pedido do João): tempos, limites, assinaturas, mensagem padrão do e-mail, prazos e cores do e-mail podem ser trocados sem mexer no código. São **177 ajustes em 14 grupos**, cada um com explicação em português, mínimo e máximo. O arquivo fica **só no PC do administrador** (está no `.gitignore`, nunca sobe ao GitHub); `Bat\ajustes.bat` cria e abre no Bloco de Notas e depois confere o que foi digitado. Valor inválido ou chave com erro de digitação **não derruba o Painel**: vale o valor de fábrica e aparece um aviso na faixa de saúde. Assinaturas só de texto, nomes e ordem das assinaturas e a mensagem padrão também são ajustes (o que o João escreve soma ao de fábrica; `null` tira um item). A tela lê os tempos dela pela rota nova `/ajustes.js`. Novos: `src/ajustes.py`, `src/ajustes_tabela.py`, `ajustes.exemplo.json`, `Automacoes/gerar_ajustes_exemplo.py`, `Bat/ajustes.bat`; 18 testes novos. Guia no cofre: Ajustes (ajustes.json). O que **não** vira ajuste (portas, nomes de abas e colunas, identificadores do Windows e do Outlook) está explicado lá. Valem depois de reiniciar o Painel.
- **Filtro de vários hotéis com prioridade** (pedido do João, prévia aprovada). Na Caixa de Entrada e em Notas fiscais o filtro de hotel aceita **vários hotéis** (caixinhas, busca,
  "Meus hotéis", "Só prioridade alta", "Todos", "Limpar", "Salvar como meus hotéis"). A **prioridade vem da quantidade de e-mails** na caixa do hotel: Alta 10 ou mais, Média de 4 a 9, Baixa de 1 a 3.
  A lista fica em blocos por prioridade (alta primeiro) e **um botão só alterna a data** dentro de cada nível: "mais antigo ↑" (padrão) ou "mais novo ↓". No painel da esquerda,
  o número da Caixa de Entrada acompanha os hotéis marcados e entra o bloco **Prioridades (da seleção)** com a quantidade de Alta, Média e Baixa; clicar num nível marca todos os hotéis dele.
  "Meus hotéis" fica salvo **neste PC** (nada vai ao Google) e a tela abre já com essa lista. Peça nova: `app_ui/pecas/filtro_hoteis.js` e `.css`; 8 testes novos.

### Corrigido
- **Guardião do Outlook mostrava "Atenção: sem Outlook, não envia nem recebe e-mail" para a Ingrid e o Afonso.** Eles não têm Outlook de propósito (PC só com o Painel); agora o guardião
  não se aplica a eles. O resto do PC deles continua sendo conferido. 1 teste novo.

### Mudou
- Cerca de 170 constantes dos módulos Python (`LIMITE_TOTAL`, `TIMEOUT_GOOGLE_SEGUNDOS` etc.) e 14 da tela passam a ler de `ajustes.valor(...)` / `aj(...)`, **com o mesmo valor de fábrica de antes** (conferido por script antes da troca). Nada muda para quem não criar o `ajustes.json`.
- O filtro de **um** hotel (`cx.hotel`, `nf-hotel`) saiu; o menu agora não é cortado pela coluna estreita da lista. Na tela de Notas fiscais a prioridade ordena a lista e o botão "Chegou ↑/↓" que já existia continua alternando a data.

## [2026.11.03.2] — 2026-11-03

### Adicionado
- **Assinatura do Afonso Pereira, só de texto (sem imagem)** (pedido do João): o e-mail sai com a mensagem padrão ("... Atenciosamente,") e, embaixo, exatamente
  `AFONSO PEREIRA` / `AUXILIAR FINANCEIRO` / `REDE ANDRADE HOTEIS`. Entra na lista de selos depois da Ingrid; no PC dele já vem escolhida (o nome "Afonso" ou
  "Afonso Pereira" dá no mesmo). Novo conceito: selo só de texto (`envio_nf.SELOS_TEXTO`, `texto_do_selo`, `selo_valido`); a tela mostra o texto no lugar da imagem. 3 testes novos.

## [2026.11.03.1] — 2026-11-03

### Mudou
- **Chamada ao Google com limite de 30 s** (pedido do João). Cada tentativa espera no máximo 15 s (antes 30), até 3 tentativas com espera de 2 s, e a chamada inteira,
  contando as esperas, não passa de 30 s (`rede_util.com_retry(orcamento=...)`, `sheets.LIMITE_CHAMADA_GOOGLE_SEGUNDOS`). Antes eram 5 tentativas de 30 s com esperas de
  10, 20, 40 e 80 s: uma volta ruim chegava a ~5 min (278 s medidos). Se o Google falhar, a volta termina com erro e o Painel segue com o último dado bom. 4 testes novos.

## [2026.11.03] — 2026-11-03

### Adicionado
- **Animação simples do "Atualizar este PC" / "Atualizar todos os PCs"** (pedido do João). Depois do clique o botão vira "Pedido enviado…" com o ícone girando e,
  embaixo, uma barrinha que corre e o que se espera ("Aguardando o PC reiniciar", ou "2 de 5 atualizados · aguardando"). Quando a versão do PC muda (ou aparece o
  aviso ATUALIZADO), vira "✓ Atualizado" em azul por uns 3,5 s. Passou de 1 minuto sem mudar: âmbar, "Sem mudança em 1 min · veja o Log", e o botão fica livre.
  Um clique só enquanto anda (cliques repetidos não pedem de novo; "todos" trava os botões de cada PC); se o pedido falhar, o botão continua livre.
  Regras em `app_ui/pecas/atualizar_pc.js`, 6 testes novos (`testes/test_atualizar_pc.py`).
- **Medição da volta lenta da leitura da Central:** `painel.atualizar.ler_central`, `.interpretar_hoteis` e `.montar_correio` entram em `/api/desempenho`
  e no log (aviso se passar de 15, 10 e 10 s), para separar a espera do Google do cálculo.

## [2026.10.30.1] — 2026-10-30

### Mudou

- **Regras do que falta para emitir a NF** (pedido do João), num lugar só: `app_ui/pecas/regras_nf.js`. Principal: **nome, CPF/CNPJ de verdade (confere os dígitos) e CEP**.
  Dígito errado vira "CPF/CNPJ inválido" e pede de novo. "O que quer na nota" deixou de ser obrigatório. Telefone (e número do endereço, se o formulário tiver o campo)
  entram só na mensagem, nunca como "Falta dado".
- **Pedir o que falta** prepara a mensagem com só o que falta, no campo editável; **nada sai sem a pessoa enviar**.
- Demonstração: CPF/CNPJ fictícios agora com dígitos certos; ~7% vêm com 1 dígito errado e ~5% sem CEP, para ver o Painel reconhecer.

### Removido

- Botão **Marcar tratativa** do e-mail (só abria a ficha; o botão que registra é "Registrar tratativa", na ficha da NF).

## [2026.10.30] — 2026-10-30

Reestruturação do servidor (pedido do João: Painel só de NF e e-mail, rápido, organizado). **Mesma lógica, nada muda na tela.**

### Mudou

- **A classe `Estado` foi partida em 4 módulos por assunto** (mixins, mesmo `self`): `src/estado_correio.py` (e-mails, busca, ações, conferência de NF),
  `src/estado_rede.py` (o que os 4 PCs perguntam uns aos outros), `src/estado_envio.py` (pedir e conferir envio, ligações, Enviar/Receber todas,
  caixas com problema, robô) e `src/estado_sistema.py` (versão e reinício, comandos, saúde, vigias). `app_servidor.py` caiu de 2.575 para 1.093 linhas.
  O que fica nele: dados da Central, tratamento, fila e o servidor HTTP. Os nomes antigos (`app_servidor.NOTAS_EMAILS_SEGUNDOS` etc.) continuam valendo.
- **Tabela de rotas da API** em `src/rotas_api.py` (GET e POST: endereço → o que chama). O `criar_handler` ficou só com HTTP (Host, token, gzip, erros)
  e despacha pela tabela; `app_servidor.py` caiu para ~985 linhas. Rota nova = uma linha na tabela. Rota inexistente e erros seguem iguais (404/409/400/500).
- Mapa de Agentes do Smith e testes que leem o código acompanham os módulos novos (`estado_*.py` entram sozinhos nos testes).

### Removido

- Código sem uso: funções `foi_pelo_painel`, `chave_de_busca`, `limitar_leitura` (Python) e 8 funções de tela (`faixaPedido`, `avisoNfJaEnviada`,
  `historicoHtml`, `linhaHist`, `graficoLinhas`, `graficoBarrasEmpilhadas`, `cartoesOperadores`, `colunaSituacao`), a tela antiga de Log
  (`desenharLog`, `menuPcLog`; o Log é a janela do robô) e as regras de estilo do resumo antigo, do aviso "NF já enviada" e do histórico do hóspede.
- **Não removido de propósito:** o reconhecimento de NF (`nfCobreHtml`, `src/nf_cobre.py`), desligado em 29/10 mas pode voltar.
- Apagados em 30/10, por decisão do João (ninguém importava): `src/classificador.py` e `src/organizador_emails.py`, com os blocos deles no mapa.

## [2026.10.29.7] — 2026-10-29

### Corrigido
- **Tela do K em loop sem fim.** O ⟳ antigo esperava o POST `/api/atualizar` (levou 79 s no PC do João) com a tela grande aberta e travada. Agora
  **toda** ação sai da tela grande depois de 5 s (stand-by), a tela destrava e o ícone ⟳ do rodapé mostra o K pequeno enquanto a ação continuar.
  Antes só o botão de recarregar tinha esse limite. 1 teste novo.

## [2026.10.29.6] — 2026-10-29

### Mudou
- **Botão ⟳ (recarregar) otimizado** (desenho aprovado pelo João): um clique relê a planilha **e** pede o Enviar/Receber (F9) aos PCs com Outlook, o que
  também manda o que estiver preso na Caixa de Saída. A tela do K passa a ser um **loop de 5 s**; depois de 5 s ela sai de cena e o ícone ⟳ mostra o
  **K pequeno** carregando (a tela destrava). O pedido **nunca passa de 10 s**: quem não respondeu vira aviso ("não respondeu em 10 s") e o que
  deu certo ficou feito. **Erro libera o botão na hora**; clique duplo não pede de novo; o PC só com o Painel (sem Outlook) não entra no pedido.
  O botão do rodapé e os da tela de E-mails usam a mesma função. 4 testes novos.

### Removido
- **Reconhecimento automático de NF emitida/enviada na tela do e-mail** (pedido do João: a regra concreta ainda será definida por ele).
  Saem as etapas "NF pronta" e "NF enviada", o botão **Concluir**, "NF na pasta / Ainda não emitida", "Pede nova nota", o aviso "marcada como enviada
  mas não achei o envio" e a caixa "Histórico x notas prontas". Fica só "Recebido" e "Dados completos"; o botão é "Pedir o que falta" ou "Enviar NF".
  Mover para "NF enviada" na mão continua. Desligado por `RECONHECE_NF = false` em `correio.js`. 2 testes novos.

## [2026.10.29.5] — 2026-10-29

### Adicionado
- **Assinatura da Ingrid** (Auxiliar Financeiro) entre os selos do Painel (`app_ui/assinaturas/ingrid.png`, 1200x380 como as outras). Ela abre
  já com o selo dela; os outros operadores também podem escolhê-lo. 1 teste novo.

## [2026.10.29.4] — 2026-10-29

### Adicionado
- `Bat/conferir_contagem.bat`: duplo clique para rodar a conferência da Caixa de Entrada (Outlook x Painel) em qualquer PC. Só lê.

## [2026.10.29.3] — 2026-10-29

### Corrigido
- **PC só com o Painel via tudo vazio.** O Painel abre filtrado no operador do PC; a Ingrid, sem caixas, aparecia como um agente a mais
  com zero hotéis e zero e-mails, e a tela abria em "Ingrid". Agora PC `so_painel` fica fora do filtro de agentes (dela e dos outros PCs)
  e a tela abre em "Todos os agentes". 1 teste novo.

### Adicionado
- `Automacoes/conferir_contagem_outlook.py`: compara, caixa por caixa, a Caixa de Entrada do Outlook do PC (não lidos = número azul, e total) com o que o
  Painel espelhou, com a soma. Só lê. No PC do João: 90 não lidos e 98 no total nos dois lados.

## [2026.10.29.2] — 2026-10-29 (PC novo só com o Painel)

### Adicionado
- **Instalador do PC "só Painel"** (sem Outlook e sem caixas de hotel; primeiro uso: Ingrid): `INSTALAR_PC_SO_PAINEL.bat` +
  `Automacoes/instalar_pc_so_painel.ps1`, em 10 etapas, com teste final que lê a Planilha Central e chama cada PC ligado
  (`Automacoes/testar_pc_novo.py`, só leitura). Guia no cofre: "Instalar um PC novo (só Painel)".
- Papel `so_painel` (`config.sem_outlook`): não indexa nem vigia o Outlook, aparece aos outros PCs como "sem Outlook" (sem alerta de
  "Outlook fechado") e o pedido de envio vai para o PC dono da caixa.
- **Segredo da rede à parte**: `segredo-rede.txt` ao lado da chave vale no lugar do cálculo pela chave (`rede_local.segredo_da_chave`).
  Uma chave nova do Google, só para um PC, falava com os outros e recebia 403; com o arquivo, fala. O arquivo leva só o resumo, nunca a
  chave privada (`Automacoes/gerar_segredo_rede.py`). Os PCs atuais seguem iguais.
- 17 testes novos (`test_so_painel.py`, `test_segredo_rede.py`, `test_instalador_so_painel.py`).

## [2026.10.29.1] — 2026-10-29

### Mudou
- **Excluir direto para o administrador (João no PC principal).** Tecla Delete exclui na hora, sem janela de confirmação, na Caixa de
  entrada, nos itens enviados e nos resultados de pesquisa; continua o "Desfazer" de 10 s. O e-mail vai para Itens Excluídos do Outlook
  do PC dono da caixa (o Outlook faz isso sozinho). Os outros agentes continuam vendo a janela de confirmação.

### Segurança
- Resultado de pesquisa só existe no índice do PC dono, então o pedido de exclusão leva o EntryID. O PC dono só exclui se o par
  (id, EntryID) estiver no índice dele **daquela caixa** (`Indice.confere`); EntryID de fora nunca vale sozinho.
- 12 testes novos (`testes/test_excluir_direto.py`).

## [2026.10.29] — 2026-10-29

### Mudou (fluidez: "o clique responde na hora")

- **Enviar NF/e-mail responde na hora:** o servidor não espera mais as idas e voltas ao Google antes de responder ao clique. A gravação
  do pedido na Central e o envio seguem por trás (`ServicoEnvio.segundo_plano`); a tela acompanha pelo estado do envio. Se o pedido não
  gravar, nada é enviado e o estado vira "falhou: aperte Enviar de novo". Sem o segundo plano (testes), tudo segue como sempre foi.
- **Monitoramento sem Google no clique:** `/api/atividade` agora só lê da memória; quem lê a aba Atividade_Robo é o laço do Painel
  (`atualizar_atividade`, a cada 20 s). Antes, o clique esperava o Google (média 4,7 s, pico 37 s).
- **Mapa de Agentes do Smith mais leve:** linha apagada deixa de ser desenhada (antes só esmaecia e eram ~450 por quadro), bloco apagado
  fica leve, e pontinhos e rótulos somem enquanto o mapa se move. Medido igual antes e depois: de 12 para 35 quadros por segundo ao
  arrastar (navegador sem placa de vídeo; no PC deve ser melhor).
- **Painel travado: causa achada com amostrador (py-spy) e corrigida.** O servidor segurava o processo 28% do tempo e o maior gasto era
  `normalizar` (tirar acento e caixa), chamada milhões de vezes por hora com os mesmos textos: os 36 cabeçalhos de cada aba eram
  normalizados de novo a cada linha lida. Agora o resultado fica lembrado (`tratamento.normalizar`, `tipo_documento`, cabeçalhos em
  `sheets._achar_coluna`). Interpretar a planilha (3.650 pedidos, 73 abas, dados inventados) foi de 1.864 ms para 310 ms (6 vezes).
- **Credencial do Google reaproveitada:** `sincronizar.listar_pasta` criava credencial nova (assinatura RSA e ida à internet) a cada chamada,
  e a vigia dos formulários chama de 10 em 10 s. Agora a sessão do Drive é reaproveitada e só refeita se o Google recusar (401).
- 14 testes novos (`testes/test_fluidez.py`).

## [2026.10.28.3] — 2026-10-28

### Adicionado

- **Medidor de desempenho** (`src/desempenho.py`), primeiro passo de "deixar o Painel mais otimizado e fluido" (pedido do João): só MEDE,
  não muda o comportamento de nada. Cronometra cada etapa da volta de leitura do Painel (atualizar, notas e e-mails, Fiscal Intelligence,
  canceladas, salvar o cache), cada resposta do servidor à tela e cada etapa da volta do conferente (varrer Enviados, confirmar NFs,
  espelho de e-mails, vigia do Outlook, cota de envio). Volta que passa de 30 s ou resposta que passa de 1 s vira aviso no log (no
  máximo 1 por minuto por etapa); o conferente escreve no `conferente.log` as etapas mais pesadas a cada 10 min.
- Rota `/api/desempenho` (só o administrador, no PC principal): média, p95 e máximo de cada etapa do servidor. Só nome da etapa e
  milissegundos; nenhum dado de hóspede.
- 10 testes novos; o mapa de Agentes do Smith ganhou os blocos novos.

## [2026.10.28.2] — 2026-10-28

### Adicionado

- **Aba "Agentes do Smith"** (pedido do João; só o administrador, no PC principal): no grupo Admin, abaixo de Monitoramento. Mostra o
  **mapa de todo o sistema** (155 blocos: os 62 módulos de `src/`, `Automacoes/`, `Bat/`, a interface, os testes e os arquivos de cada
  PC, ligados pelo caminho que o dado percorre, do pedido do hóspede até a nota chegar nele) e a lista dos agentes que rodam sozinhos.
  Abre com o caminho de produção de ponta a ponta aceso; os outros caminhos e as dependências entre módulos aparecem ao escolher.
- **Estado ao vivo só com sinal de verdade** (`src/agentes_smith.py`): PC ligado ou desligado, versão do código, Outlook aberto, última
  conferência, rede local, e-mails presos na Caixa de Saída, e a cópia dos hotéis e o robô de envio do PC principal. O que o Painel
  ainda não consegue medir aparece como "sem sinal ao vivo", nunca com um estado inventado.
- Rotas novas `/agentes/mapa` e `/api/agentes`: o servidor recusa (403) quem não é o administrador no PC principal, e o mapa não sai pela
  lista pública de arquivos. O quadro só carrega quando a aba abre e descarrega ao sair (as animações não pesam quando ninguém olha).
- Teste que exige **todo módulo novo de `src/` no mapa** (`testes/test_agentes_smith.py`): módulo sem bloco no mapa falha os testes.

## [2026.10.28.1] — 2026-10-28

### Adicionado

- **Histórico da pesquisa (últimas 24 h)** (pedido do João): ao clicar na caixa de busca de cima aparecem as pesquisas feitas nas
  últimas 24 h (nome, e-mail do hóspede…), com "há quanto tempo", × para tirar uma e "Limpar"; clicar numa roda a pesquisa de novo;
  setas e Enter funcionam. Passou de 24 h, a pesquisa some sozinha (reseta ao abrir o Painel e a cada uso). Só guarda quando para de
  digitar (quem continua digitando substitui o pedaço anterior). **Fica só no navegador deste PC (`localStorage`): nada vai ao servidor,
  à planilha nem a outro PC.** Não guarda o que parece CPF/CNPJ (LGPD). Troca a decisão de 11/10 ("nada fica guardado"). Código:
  `app_ui/pecas/busca_recente.js` e `.css`.

## [2026.10.28] — 2026-10-28

Inclui tudo da 2026.10.27.16 (compressão, limpeza do cache, travas de teste), que não chegou a ser etiquetada.

### Mudou

- **Tela do e-mail nova, opção C** (desenho animado aprovado pelo João em 27/10): uma ficha só no topo, em vez de várias caixas empilhadas antes da
  mensagem. Cabeçalho (nome, prazo, hotel e PC, 2 botões), 4 etapas (Recebido, Dados completos, NF pronta, NF enviada) e uma lista de conferência
  (certo, falta, ainda não existe) com o que o robô leu. O botão azul principal muda com a situação: **Pedir o que falta**, **Enviar NF** ou
  **Concluir**. Peça nova `app_ui/pecas/etapas.js` e `etapas.css` (regras em `etapasModelo`, testadas); `resumoFixoHtml` e `desenharLeituraCorreio`
  em `correio.js` passaram a usá-la. Saíram da leitura: o remetente e os botões Responder repetidos, "Pedido de NF", as caixas "NF já enviada" e
  "NF enviada" e o **histórico do hóspede** (só a conversa do e-mail fica; "Mostrar mensagens anteriores"). Os avisos da NF enviada viraram linhas
  da lista (âmbar quando algo não bate). "Ver o formulário completo" continua. E-mails enviados mantêm o cabeçalho antigo.
- **Barra de baixo só com ícones pequenos:** caixa e não lidos, robô (com o número de problemas), Central, PCs, atualizar, tema e ajuda; o texto
  virou dica ao passar o mouse. Sem verde (robô com problema em vermelho, rodando em azul).

### Removido

- **Modo Professor** (botão, dicas sob os botões, regras de estilo e a rota `/api/professor`).

## [2026.10.27.16] — 2026-10-27

### Mudou

- **Respostas do Painel comprimidas (gzip)** (auditoria de 27/10, otimização): a página, os `.js` e as respostas grandes da API
  (`/api/estado`, `/api/correio`) vão comprimidas quando o navegador aceita e passam de 1 KB. No modo demonstração: `/api/estado`
  318 KB → 39 KB e `/api/correio` 196 KB → 22 KB; no Painel real eram 1,8 MB e 1,5 MB (cerca de 9 vezes menores). A tela não muda.
  Código: `app_servidor.comprimir_se_vale` e `_json`/`do_GET` dentro de `criar_handler`.
- **Cache da janela limpo ao abrir** (auditoria: 560 MB por PC eram cache do navegador): `src/limpeza.py` apaga só as pastas de cache
  (`Cache`, `Code Cache`, `GPUCache`, shaders, `CacheStorage`, `component_crx_cache`) de `estado/app_webview` e `estado/app_edge`, e só
  se passarem de 50 MB. Tema e preferências (Local Storage, IndexedDB) e todo dado do Painel ficam. O registro `painel.log` diz quantos MB
  saíram e quais pastas ainda pesam mais (só nome e tamanho).
- **Registros menores:** ao ligar, o Painel apaga cópias GIRADAS grandes (`*.txt.1`, `*.log.2`, acima de 15 MB; a saída antiga do console
  de 31 MB ficou parada como `.txt.1`) e cada programa guarda 2 cópias de 5 MB, não 5 (de 30 MB para 15 MB por programa).

### Adicionado

- **Teste de tela** (`testes/test_telas.py`, Playwright + Edge do Windows, modo demonstração, porta livre, sem mexer no Painel aberto
  nem em `estado/`): abre cada tela (Visão geral, Notas fiscais, E-mails, Gerência, Máquinas) e a janela do robô e confere erro de
  JavaScript, rolagem para o lado e texto espremido em coluna estreita; abre um e-mail e confere os 3 estados do bloco "NF enviada".
  Com o código antigo falha ("bloco espremido: 32 px de 738"). Pulado se não houver Playwright ou Edge. Roda no GitHub Actions
  (`requirements-dev.txt` agora traz o `playwright`).
- **Trava de colisão de classes CSS** (`testes/test_css_colisao.py`): uma classe-caixa de tamanho fixo (como `.av`, o círculo do avatar)
  não pode ser usada como estado dentro de `class="${...}"`. Foi o que espremeu o bloco "NF enviada" (corrigido antes, `cb-at`).
- **Trava de CPF/CNPJ em teste e documento** (`testes/test_sem_documento_real.py`): número com dígito verificador válido fora das listas
  derruba os testes, em qualquer PC (casa e GitHub), sem precisar da pasta `estado/`. Os 12 que já existiam ficam só como impressão
  digital (SHA-256), sem o número.

## [2026.10.27.15] — 2026-10-27

### Mudou

- **Logo K desenhada como aquarela** (pedido do João: mais fluida, leve e limpa, mesma animação): antes o desenho riscava o contorno dos dois
  lados de cada traço, o que dava linhas duplas "sujas" durante o desenho. Agora a tinta cheia do K aparece por uma máscara que corre
  pelos mesmos contornos, no mesmo ritmo; a borda começa suave e levemente desfocada e vai ficando nítida, com curva de movimento mais
  macia. Sem movimento se o computador pedir menos animação. Código: `app_ui/pecas/carregando.js` e `carregando.css`.
- **A tela de carregamento trava a tela inteira enquanto a ação roda** (pedido do João): não dá para clicar em mensagem, lista, botões
  flutuantes (avisos, caixas) nem usar atalhos até a ação terminar, certa ou com erro; só o cartãozinho do canto continua clicável. Libera
  na hora ao terminar. Segurança: se a ação não responder em 90 s, a tela deixa de travar (não prende ninguém para sempre).

## [2026.10.27.14] — 2026-10-27

### Adicionado

- **Botão direito > "Tirar da caixa de entrada"** (pedido do João: a Caixa de Entrada é só dos e-mails que ainda esperam resposta): move
  ESTE e-mail para a pasta "NF enviada" da caixa do hotel, no Outlook do PC dono, mesmo que já tenha sido respondido. Some na hora
  para a equipe, tem "Desfazer" de 10 s (só depois o pedido sai) e nada é apagado. A linha cinza (já respondida) agora também abre o
  menu, só com essa ação. Sempre um clique da pessoa, nunca automático. Código: `Estado.mover_email_nf`, rota
  `POST /api/correio/mover_nf`, `tirarDaEntrada` em `correio.js` (reaproveita `envio_nf.MOVER_NF`).

## [2026.10.27.13] — 2026-10-27

### Adicionado

- **O Painel compara o histórico INTEIRO do hóspede com as notas** (pedido do João): ao abrir o e-mail, junta tudo o que o hóspede
  escreveu (texto novo e a parte citada "mensagens anteriores" de todos os e-mails dele), tira cada item pedido (serviço, valor,
  datas: "hospedagem 19 a 23/10 R$ 1.188,00", "estacionamento R$ 120,00"), acha as notas prontas nas pastas pelo CPF/CNPJ e confere
  item por item: "hospedagem → NF 1391 ✓ valor e datas conferem · estacionamento → NF 1392 ✓". Diz quando todas as notas pedidas já
  estão prontas ("falta enviar") ou o que ainda falta. Código: `nf_cobre.pedido_do_historico`/`comparar_historico`,
  `Estado._textos_do_hospede`/`nf_cobre`, `correio.js` `historicoNfHtml`. Só compara; nada é enviado nem movido.

### Corrigido

- O CPF/CNPJ que só aparece na parte citada de uma resposta agora conta (antes o Painel só lia o texto novo), e a resposta herda o
  documento dos outros e-mails do mesmo remetente. Era o caso do e-mail "Re: Nf de hospedagem e estacionamento".

## [2026.10.27.12] — 2026-10-27

### Corrigido

- **Nota nova na pasta agora aparece no próprio e-mail do hóspede (gatilho).** Na 2026.10.27.10 o cruzamento só aparecia dentro do
  Enviar NF e só para pedido do formulário: e-mail "sem formulário" (o hóspede escreve o CPF no texto) não mudava nada. Agora,
  quando o Painel lê uma nota nova das pastas do Dropbox, recalcula na hora a etiqueta "NF pronta, falta enviar · nº" dos e-mails
  (`ao_novas` → `atualizar_notas_emails`). A nota é ligada ao e-mail pelo CPF/CNPJ do tomador, que pode vir do pedido OU estar escrito
  no texto do e-mail (`documentos_do_texto`; o texto de e-mail de outro PC é buscado só para candidatos, que têm palavra do nome da
  nota, no máximo 8 por volta). Vale as notas dos últimos 7 dias. A nota achada também vira sugestão no Enviar NF do e-mail.
  Código: `nf_achadas.notas_por_documento`, `Estado._notas_por_documento`/`_documentos_do_email`.

## [2026.10.27.11] — 2026-10-27

### Adicionado

- **NF já enviada x o que o hóspede pede agora** (desenho do João): ao abrir o e-mail de um hóspede cujo pedido já tem NF, uma
  caixa "NF enviada" compara, no conjunto, o que o e-mail novo pede (datas, serviço, CPF/CNPJ e a descrição, quando o corpo pede
  uma específica) com o que o PDF da nota enviada traz (lido das pastas do Dropbox). Se algo não bate, o e-mail ganha a
  etiqueta "Pede nova nota" e vai para Urgência (na lista, só pela prévia do e-mail; ao abrir, pelo texto inteiro). Só dispara
  quando o e-mail realmente pede algo ("obrigado pela nota" nunca dispara). Tag ✅ sem envio nos Itens Enviados: avisa.
- **Botão Concluir** (sempre um clique da pessoa): move a conversa inteira do hóspede para a pasta "NF enviada" da caixa do hotel,
  no Outlook do PC dono (cria a pasta se não existir). Pede confirmação, tem "Desfazer" de 10 s e não apaga nada. Quando tudo
  bate, o Painel só destaca o botão. **O Painel nunca tira nem apaga e-mail sozinho.**
  Código: `src/nf_cobre.py`, `Estado.nf_cobre`/`concluir_conversa`/`_alertas_nova_nota`, `envio_nf.MOVER_NF`,
  `mover_para_nf_enviada_no_outlook`, rotas `/api/nf_cobre` e `/api/correio/concluir`, `correio.js`.

## [2026.10.27.10] — 2026-10-27

### Adicionado

- **NF achadas nas pastas, dentro do Enviar NF** (desenho do João): um fio em segundo plano (`src/nf_achadas.py`) olha as
  pastas de notas do Dropbox a cada 45 s (só leitura; arquivo ainda só na nuvem não é lido), lê o PDF novo (texto ou
  imagem/OCR) e guarda o CPF/CNPJ do tomador; vale também para as notas dos últimos 30 dias. Ao abrir o Enviar NF de um pedido,
  as notas cujo CPF/CNPJ bate aparecem em "Do Dropbox": uma só e confirmada já vem anexada; "outra nota" (pedido já com
  NF e nota de outras datas/valor), "possível" (o mesmo CNPJ tem outros pedidos) e várias notas (a mais nova em destaque)
  **nunca vêm marcadas**. A tag ✅ não é prova: o aviso "Marcado como enviado, mas não achei o envio…" aparece quando a NF
  da tag não está nos Itens Enviados, e a resposta do hóspede com a nota anexada não conta como envio. A mesma nota já ligada
  ao pedido (ou a outro pedido do mesmo hotel) não volta a aparecer. **Nunca envia sozinho.**
  Código: `Estado.iniciar_nf_achadas`, `_nf_achadas`, `opcoes_envio` (`avisos_nf`), `app_ui/painel.js`.

## [2026.10.27.9] — 2026-10-27

### Adicionado

- **Ligar o robô e Pausar o envio automático** na janela do robô (só o usuário João, no PC dele): grava a caixa
  "Robô ligado?" da aba Status, a mesma que o robô confere antes de cada rodada. Pausar pede um segundo clique em 5 s e
  deixa os pedidos esperando; "Enviar agora" fica travado enquanto desligado. Rota `POST /api/robo/ligado`
  (`Estado.definir_robo_ligado`), botões em `app_ui/robo.js`.

### Corrigido

- **Botão de caixas com problema:** o texto do resultado do reinício saía espremido em coluna, porque a classe `.av` que
  ele usava já é o círculo de avatar do Painel. As classes do quadro agora têm prefixo próprio (`cp-*`).

## [2026.10.27.8] — 2026-10-27

### Adicionado

- **O aviso de Outlook parado diz qual caixa está pedindo senha.** O PC lê o título da janela "Email da Internet -
  caixa@dominio" (só o título, nunca a senha) e publica a caixa na Saúde (`cxs=`); o aviso vira "parado com uma janela
  pedindo senha aberta (caixa BAHIA)". O passo para a senha agora também diz: se a janela voltar com a senha certa, o
  servidor está recusando o login (erro `[SYS/TEMP]`), então espere uns 15 min sem apertar F9 e chame a TI.
  Código: `saude.caixas_pedindo_senha`, `saude.motivo_texto`, `coluna(..., caixas_senha)`.

## [2026.10.27.7] — 2026-10-27

### Mudou

- **Tela de carregamento do K na paleta da Auditoria** (sem verde, pedido do João): K de sucesso, barra e bolinhas em azul,
  cartão em cinza neutro, erro em vermelho, aviso em âmbar. Mesmas cores do botão de caixas com problema.

## [2026.10.27.6] — 2026-10-27

### Corrigido

- **Janela "Email da Internet" (usuário e senha do POP3) agora é reconhecida.** O Painel só procurava a palavra "senha" no
  título; a janela do Outlook se chama "Email da Internet - caixa@dominio", então o aviso saía como "motivo não
  identificado" (era o caso do Outlook do Cristian com 15 e-mails presos). Agora diz "parado com uma janela pedindo senha
  aberta", com o passo "digite a senha na janela do Outlook e aperte F9".

## [2026.10.27.5] — 2026-10-27

### Adicionado

- **Botão de caixas com problema** (desenho do João, cores da Auditoria, sem verde): uma caixa de entrada com sinal de
  perigo, pequena, logo abaixo da bolha de avisos; só aparece enquanto um PC está com o Outlook sem enviar/receber. O
  clique abre um quadro do tamanho do de avisos com as caixas que têm e-mail preso (por conta de envio), o motivo e o
  botão **Reiniciar o Outlook de [PC]**, que fecha o Outlook à força e abre de novo (o que o João fazia à mão), manda o
  que estava preso e diz o resultado; pede confirmação antes e abre a tela do K. O × só guarda o quadro: o botão fica
  enquanto houver problema. Também funciona para o PC de outro agente, pela rede assinada dos PCs. Código:
  `app_ui/pecas/caixas.js/.css`, `outlook_vivo.reiniciar`, `saude.presos_por_conta`, rotas `/api/caixas`,
  `/api/outlook/reiniciar`, `/rede/caixas`, `/rede/reiniciar_outlook`.

## [2026.10.27.4] — 2026-10-27

### Mudou

- Fundo da tela do K só escurecido e desfocado, sem o tom verde (pedido do João).

## [2026.10.27.3] — 2026-10-27

### Adicionado

- **Tela de carregamento do K** (desenho do João): em qualquer ação que passe de 3 s (e na hora no Enviar/Receber), a logo
  K é desenhada traço a traço no meio do Painel, repetindo enquanto a ação dura; termina em K verde (deu certo) ou
  vermelho que treme (falhou). O Enviar/Receber ganha um cartão separado no canto (barra, tempo estimado, os 4 PCs); um PC
  que falha treme em vermelho com o motivo, e ações sem lista de PCs mostram o motivo do erro no cartão. Sem movimento se
  o computador pedir menos animação. Código: `app_ui/pecas/carregando.js` e `carregando.css` (62 contornos do PNG do
  João vetorizados, sem React), `acaoLonga(..., {limiteMs})` em `painel.js`.

### Mudou

- A faixa do rodapé "Pedindo o envio ao robô…" não mostra mais "carregando" (só o erro rápido). Ações rápidas
  (`/api/tema`, `/api/professor`, `/api/correio/evento`) não abrem a tela.

## [2026.10.27.2] — 2026-10-27

### Adicionado

- **"Enviar/Receber todas" pede aos 4 PCs** (desenho do João, opção C): manda um pedido assinado pela rede dos PCs
  (`/rede/enviar_receber`, sem usar a cota do Google); cada PC roda o Enviar/Receber do próprio Outlook (o F9, que também
  manda o que estiver preso na Caixa de Saída) e responde quando a Caixa de Saída esvazia. O botão vira um anel que enche
  e mostra "✓ Atualizado" ou o motivo de cada falha (Trabalhar Offline, desligado, presos). A estimativa é a mediana dos
  últimos 8 tempos de cada PC (`estado/enviar_receber_tempos.json`). Um pedido por vez, 10 s entre pedidos.
  Código: `src/enviar_receber.py`, `Estado.enviar_receber_todas` e `rede_enviar_receber`, `pintarSync`/`enviarReceberTodas`.
- **Gancho de ação longa:** toda ação que passa de 3 s (`LIMITE_ACAO_LONGA_MS`) dispara `painel:acao-longa` e, ao acabar,
  `painel:acao-longa-fim` (`acaoLonga` em `painel.js`; o `api()` liga em todo POST). A animação de carregamento com a logo
  (do João, em React) escuta esses eventos.

## [2026.10.27.1] — 2026-10-27

### Mudou

- **Botão Ligação põe a categoria LIGAÇÃO do Outlook no e-mail.** Ao enviar (Enviar NF, Novo e-mail ou Responder) com o
  botão ligado, o PC dono da caixa aplica a categoria **LIGAÇÃO** (a que o João já tem, verde) no e-mail, mantendo as
  que ele já tiver. Se o Outlook daquele PC não tiver a categoria, cria igual (verde). Erro na categoria nunca impede
  o envio. A categoria aparece no e-mail dos Itens Enviados do Outlook (`envio_nf.aplicar_categoria_ligacao`).

## [2026.10.27] — 2026-10-27

### Mudou

- **Canal de teste:** a atualização automática dos PCs (a cada 15 min) agora só vai até a **última versão com etiqueta**
  (`2026.10.27`…). Commit sem etiqueta fica no GitHub e não chega sozinho: o que espera o OK do João não derruba ninguém
  por engano (foi o tropeço de 23/10). O botão "Atualizar" / "Atualizar todos os PCs" continua indo até o último commit.
- **E-mail de hóspede mascarado nos registros** (`logs/*.log`): `maria@gmail.com` vira `m***@gmail.com`. Ficam inteiros
  os da empresa (caixas dos hotéis, agentes). LGPD: registro técnico não precisa do dado.

## [2026.10.26] — 2026-10-26

### Adicionado

- **Outlook parado: o aviso diz o motivo e o que fazer.** Cada PC olha a cada 2 min se o Outlook está em "Trabalhar
  Offline", com janela pedindo senha ou com aviso de certificado aberto (`saude.motivo_outlook`, publicado na Saúde como
  `mot=`). Um aviso só por PC (Caixa de Saída travada já cobre "nenhum e-mail chega").
- **Alerta do Windows de Outlook parado** no PC dono e no principal, repetindo de 30 em 30 min no horário de trabalho
  (seg–sex 8h–18h, sábado 8h–12h), e "Outlook voltou" quando resolve (`avisos_windows.Avisos.outlook`).

### Mudou

- "Nenhum e-mail novo chega" avisa depois de 3 h (era 6 h), comparando com os outros PCs.

## [2026.10.24.1] — 2026-10-24

### Mudou

- **"Enviar NF" azul em todo lugar** (era verde no topo do e-mail): azul é a ação principal; verde fica para "deu certo".
- **Formatos únicos** na ficha do pedido: data `dd/mm/aaaa hh:mm` (vinha `10/23/2026 19:43:40` da planilha), CPF
  `000.000.000-00`, CNPJ `00.000.000/0000-00`, CEP `00000-000` (volta o zero que a planilha perde).
- **Visão geral compara em quantidade**: "+109 que na quinta passada (12)" no lugar de "▲ 908% · eram 12"; % só com base
  de 20 ou mais; verde quando melhora, vermelho quando piora, neutro em pedidos recebidos; tempo até a NF em "mais
  rápido/mais lento".

## [2026.10.24] — 2026-10-24

### Corrigido

- **Visão geral abria com "E-mails na caixa: 0" e "Enviados 72 h: 0"** até a próxima atualização: a tela era desenhada
  antes de os e-mails chegarem e não era redesenhada quando eles chegavam (`carregarCorreio`).

## [2026.10.23.1] — 2026-10-23

### Mudou

- (A etiqueta `2026.10.23` foi o mesmo código, voltado minutos depois porque subiu antes do OK do João.)

- **Pedido do formulário chega no Painel em ~10-20 s** (antes 6 a 12 min; OK do João). No PC principal, uma vigia nova
  (`src/vigia_formularios.py`, linha própria dentro do conferente) pergunta ao Drive a cada 10 s quais planilhas dos hotéis
  mudaram, copia só aqueles hotéis para a Central e avisa os 4 Painéis pela rede, que releem as abas dos hotéis na hora.
  Medido em 22/10: o Drive mostra o pedido novo em 1-2 s (num caso, 3 min: dois pedidos seguidos na mesma planilha).
  O e-mail para o hotel continua de 10 em 10 min (opção A do João).
- **A rodada das 10 em 10 espera a trava** até 45 s em vez de pular a cópia ou o envio (`adquirir_lock(esperar=)`); a
  vigia não copia enquanto a rodada roda (`estado/_ciclo_copia.txt`).
- **Cota do Google:** a vigia tem fatia própria (4 leituras/min); o Painel de cada PC passou de 7 para 6 (usa ~4).
  Soma dos 4 PCs continua 57 de 60.

## [2026.10.22.7] — 2026-10-22

### Adicionado

- **Marcar quando o pedido veio por ligação** (desenho aprovado pelo João: opção B). Na tela de escrever (Enviar NF,
  Novo e-mail, Responder), um botão **Ligação** embaixo do Enviar: começa desligado em todo e-mail, um clique liga (fica
  verde-água com ✓ e a etiqueta "Ligação" aparece no topo), outro desliga; atalho Alt+L. A marca **não vai no e-mail**,
  só conta no Painel. Fica na aba nova **Ligacoes** da Planilha Central (uma linha por marca, guardada 400 dias).
- **Itens Enviados:** etiqueta verde-água "Ligação", filtro **"Só ligações"** e, no botão direito, **"Marcar como
  ligação"** / "Tirar marca de ligação" (para quando esqueceu de marcar no envio).
- **Visão geral:** cartão **Ligações** com hoje, 7 dias e o mês, e os últimos 7 dias por hotel ou por agente.
- Envio marcado que falhar perde a marca sozinho (o reenvio é que conta, para não contar 2 vezes).

### Corrigido

- **Itens Enviados aparecia vazio** desde 11/10 (no Painel real: 0 na tela, com 602 enviados nas 72 h). O filtro dos
  4 agentes recebia a posição do e-mail no lugar do agente. A pesquisa pelo e-mail do hóspede não era afetada.

## [2026.10.22.6] — 2026-10-22

### Corrigido

- **Barra de rolagem para o lado na lateral:** ao clicar em "Mostrar os nomes", os nomes surgiam antes da barra chegar aos
  232 px e a área das abas criava uma barra de rolagem horizontal. Agora a área das abas só rola para baixo; tudo fica
  dentro da largura (56 px só ícones, 232 px com os nomes).

## [2026.10.22.5] — 2026-10-22

### Mudou

- **Menu da lateral** (desenho aprovado pelo João: Opção A + nomes que empurram a tela): a barra abre só com os ícones
  (56 px, espaços iguais, número vermelho no canto do ícone). O botão do pé da barra mostra os nomes das abas (232 px,
  empurra a tela) e volta a só ícones, com animação de 0,22 s; o Painel lembra neste PC.
- **"Quem está neste PC"** abre ao lado da barra (264 px), com nome inteiro, "você, neste PC", iniciais que não se
  repetem (Cristian "CR", Clara "CL") e "Fechar o Painel" separado embaixo, com o ícone de desligar e a explicação.
  Antes abria espremido na largura dos ícones.

## [2026.10.22.4] — 2026-10-22

### Corrigido

- **Tela do robô, "Esperando a NF":** mostrava todos os pedidos abertos (906 no Painel real, de semanas atrás). Agora só a
  última semana, com um link "N mais antigos ficam em Notas fiscais".

## [2026.10.22.3] — 2026-10-22

### Mudou

- **Tela do robô** (desenho aprovado pelo João; substitui a aba Robô e a tela de Log): uma janela grande, quase da tela
  toda (o Painel aparece atrás), calma e centralizada. Aba **Agora**: frase de como está o robô, barra da rodada, avisos em
  vermelho com "Como resolver", pedidos agrupados por situação (em andamento, esperando a NF, concluídos) em linhas
  compactas com uma trilha de 4 passos, e o resumo do dia ao lado. Clicar num pedido abre o **caminho completo** (passos,
  horas e as linhas do log). Aba **Registro**: o log em frases, com filtros, busca, "Seguir ao vivo" e o texto original ao
  clicar. "Enviar agora" sem janela de confirmação. Fechar ou minimizar não para o robô: um **chip na barra de baixo**
  mostra o andamento (vermelho se houver problema), abre uma gaveta curta, e um aviso discreto diz quando a rodada
  termina. "Registro do robô" no Monitoramento abre a mesma janela. Ficam para depois: "Ligar o robô" e "Pausar o envio
  automático" (só o usuário João), por mexerem na aba Status.

## [2026.10.22.2] — 2026-10-22

### Adicionado

- **Aba Robô** (desenho A aprovado pelo João; aparece para os 4 agentes): uma frase diz como está o robô ("O robô está
  enviando 3 pedidos agora"), a barra mostra a rodada passo a passo, três números do dia, o que precisa de atenção em
  vermelho e a lista de pedidos de hoje com **uma frase por pedido** dizendo onde está (esperando o envio ao hotel,
  enviado, NF emitida, concluído) e o caminho do primeiro pedido em aberto sempre à vista. "Enviar agora" fica; o envio
  automático (a cada 10 min) segue. O botão lateral "Enviar pendentes" agora abre a aba (a janela de confirmação saiu do uso).
  Etapas seguintes: chip na barra de baixo e "Ver registro".

### Mudou

- **Usuário João só no PC dele:** os outros PCs não escolhem o usuário João e não ganham as opções de administrador
  (Monitoramento, Máquinas, Log) trocando de usuário.

## [2026.10.22.1] — 2026-10-22

### Mudou

- **Itens Enviados guardam 72 h** (pedido do João: "não está salvando os enviados, preciso ao menos 72 h para ver se já foi
  enviado"): eram 24 h. Todos os PCs releem uma vez para trazer as 72 h. Os rótulos "24 h" viraram "72 h".
- **Envio do hóspede sempre à mão:** pesquisando o e-mail do hóspede, o envio aparece mesmo com mais de 72 h (o índice
  local guarda 12 meses e responde na hora). Se o índice de algum PC ainda não está completo e nenhum envio apareceu, o
  Painel faz uma consulta rápida só nos Itens Enviados do Outlook (limite de ~1 s) e junta ao resultado.

## [2026.10.22] — 2026-10-22

### Mudou

- **Aviso de envio em pílula** (desenho aprovado pelo João, Opção B: "minimalista, nada poluente"): o cartão grande no
  canto de baixo (3 passos e barra) virou uma pílula de uma linha: "◌ Enviando NF · PC de Clara" → "✓ Enviado 08:44" e
  some sozinha em 3,5 s. Vale para Enviar NF, Responder, Encaminhar e Novo e-mail. **Erro não some:** vira a pílula
  vermelha "Não enviou · Ver" e, clicando, abre o cartão completo de antes (motivo + "Escrever de novo"). Passando o
  mouse, mostra o caminho (entregue → saindo → conferido).

## [2026.10.21.6] — 2026-10-21

### Mudou

- **Envio direto pela rede** (pedido do João: "deixar tudo mais rápido… toma mt cuidado com e-mail duplicado"):
  Responder, Enviar NF, Encaminhar, Excluir e Urgência por caixa de outro PC gravam o pedido na fila `Envios_NF` como
  sempre e avisam o PC dono pela rede do escritório; ele relê o pedido **na fila** e envia pelo mesmo caminho (trava +
  "assumido" antes de enviar). Sai em ~1 a 3 s em vez de 15 s a ~1 min. Rede fora = a fila resolve, como antes.
- **E-mail novo e NF na hora:** o robô olha o Outlook a cada 10 s (eram 20) e, quando grava e-mail ou NF na Central,
  avisa o Painel do PC, que repassa aos outros: todos releem na hora (no máximo 1 vez a cada 12 s, pela cota do Google).
  NF nova no Dropbox: o Painel olha a pasta a cada 10 s e o robô do principal confere na hora (era a cada 2 min).
- **Tela só com o que mudou:** a tela pergunta a cada 3 s se há novidade (`/api/versao`); na volta automática, dado
  igual = o Painel responde só "igual" (~1 KB em vez de ~3,4 MB) e a tela não redesenha. Ação do usuário redesenha
  sempre; tudo é redesenhado 1 vez por minuto.
- **Atualização só de documentação** (notas do cofre, `.md`) baixa sem reiniciar o robô e o Painel.

### Corrigido

- **Envio interrompido por reinício:** o Painel que reiniciava entre o envio e o "enviado" deixava o pedido
  "enviando" para sempre e a NF sem registro. Agora o e-mail leva o nº do envio na marca invisível do Painel e o PC dono
  confere em Itens Enviados: achou = enviado e NF registrada; não achou (nem na Caixa de Saída) em 5 min = "não saiu,
  confira antes de mandar de novo". Nunca reenvia sozinho.
- **Dois Painéis no mesmo PC:** abertos quase juntos, subiam os dois (o Windows deixa abrir a mesma porta) e podiam
  pegar o mesmo pedido da fila. Agora há trava de um Painel por PC, igual à do robô.

## [2026.10.21.5] — 2026-10-21

### Mudou

- **Janelas que abrem por cima no cinza, com animação nova** (desenho aprovado pelo João): Novo e-mail, Responder,
  Enviar NF, Encaminhar, Excluir, Ajuda, Enviar pendentes, o anexo e o aviso de baixo ficavam fora da área do modo cinza
  e usavam o verde antigo. Agora são uma peça única (`app_ui/pecas/janela.css` + `janela.js`): abrem subindo e crescendo
  de leve em 0,24 s e fecham em 0,15 s (com "menos movimento" no Windows, só esmaecem). "Recarregando o Painel…" no
  cinza, com o círculo azul.
- **Sem o verde antigo de tema:** a tela já abre no cinza (antes aparecia por um instante a tela antiga verde ao abrir ou
  recarregar); quadro "NF já enviada" e seleções em azul-escuro; borda da pesquisa, bolinha do operador, barra de
  rolagem e fundo da janela do app em cinza. Cores de situação e a tabela verde/creme ficam.

## [2026.10.21.4] — 2026-10-21

### Corrigido

- **Etiqueta "🧾 NF emitida" no e-mail errado** (caso do João: 3 pedidos de estadas novas ganharam a etiqueta da NF de
  outra estada do mesmo nome, salva 2 dias antes). A busca pelo nome, feita para e-mail sem nº de estada, rodava sempre
  que a busca pelo nº falhava. Agora, se o e-mail diz a estada ("Estada: 12345"), o arquivo tem que ser dela (ou não ter
  nº). O robô também reconfere as etiquetas que já pôs e tira as que não passam mais (só se a NF ainda está na lista do
  Dropbox, para um Dropbox lido pela metade não tirar etiqueta certa).

## [2026.10.21.3] — 2026-10-21

### Corrigido

- **Tela verde sem função** (PC do João, depois da atualização das 09:46): o servidor do Painel aceitava só 5 conexões
  na fila (padrão do Python). Ocupado, logo depois de reiniciar, ele fazia o Windows recusar parte dos arquivos da tela
  (medido: 20 pedidos juntos, 44 de 100 recusados). A página abria pela metade, tentava 3 vezes e desistia em silêncio.
  Agora a fila é de 128 (`ServidorPainel`).
- A página que vem pela metade mostra **"Recarregando o Painel…"** com "Tentar agora" e tenta de novo, cada vez
  esperando um pouco mais, **sem desistir**.

### Adicionado

- Faixa laranja **"Sem dados do servidor há 1 min · Recarregar agora"** (some sozinha quando os dados voltam).
- **F5** recarrega a tela dentro da janela do app; com mensagem sendo escrita, pede o 2º aperto. Ctrl+R continua sendo
  Responder.
- A **janela** (`app_janela`) confere se a tela está viva ao abrir pelo atalho e a cada 30 s; parada (ou página de erro)
  → recarrega sozinha quando o servidor estiver no ar. Anota em `logs/janela.log`. Vale quando a janela reabrir.

## [2026.10.21.2] — 2026-10-21

### Adicionado

- **Aviso de pedido repetido no e-mail** (escolha do João: "1 · Mostrar no e-mail"): quando o pedido do e-mail foi
  juntado pelo robô a outro da mesma estadia (mesmo hotel, CPF/CNPJ, datas e valor), uma faixa laranja embaixo do
  resumo fixo avisa "Este hóspede já pediu nota desta estadia", com a data e a situação do outro. Botões **Abrir o outro
  pedido** e **Comparar** (os dois lado a lado; o que difere em âmbar). Só tela: nada é gravado e a junção automática
  continua igual.

## [2026.10.21.1] — 2026-10-21

### Mudou

- **Resumo fixo do hóspede** (desenho aprovado pelo João): uma faixa parada no topo do e-mail aberto com quem é, as
  etiquetas, o prazo, o que ele quer ("Nota no nome de… · CNPJ", o que entra na nota, hotel e datas com as diárias; o
  que falta em âmbar) e os botões Pedir o que falta · Marcar tratativa · Enviar NF. "Ver ficha completa" abre a tabela
  verde/creme do pedido (o Painel lembra aberta/fechada). A ficha de 3 faixas saiu do meio do e-mail.

## [2026.10.21] — 2026-10-21

### Mudou

- **Etiquetas e situações únicas** (peça `app_ui/pecas/etiqueta.js` + `etiqueta.css`, desenho aprovado pelo João):
  5 situações, uma por pedido (Sem NF · Falta dado · NF pronta, falta enviar · NF enviada · Correção), e 5 alertas que
  somam (Urgente · Possível repetido/Pediu de novo · Nota dividida · CPF/CNPJ diferente · Diz que não recebeu), com cor,
  ícone e palavra iguais na caixa de entrada, em Notas fiscais, na ficha, no histórico e na pesquisa. As regras (qual
  situação e quais alertas) ficam na peça, então todas as telas decidem do mesmo jeito.
- Responder o hóspede não vira mais "NF enviada": só a nota que saiu. A que existe e não saiu é "NF pronta, falta enviar".
- Filtro Situação: "NF emitida" → "NF enviada" (só as que saíram), "Envio pendente" → "NF pronta, falta enviar",
  "Diz que falta nota" → "Diz que não recebeu".

## [2026.10.20.21] — 2026-10-20

### Mudou

- **Peça única do Filtro** (`app_ui/pecas/filtro.js`): o Filtro da caixa de entrada, a Situação e o Hotel de Notas
  fiscais e o PC do Monitoramento passam a ser o MESMO código (pílula "Rótulo: valor ▾", menu com contagem, ✕ para
  tirar, busca no Hotel, Esc e clique fora fecham, setas do teclado). Mudou a peça, muda em todas as telas.
- O Filtro da caixa de entrada virou a pílula **"Filtro: Todos ▾"**.

### Removido

- O menu antigo das pílulas (`#pop`, `pilula`, `desenharPop`) e as três cópias do filtro (caixa, Notas fiscais e
  Monitoramento). Um teste garante que nenhum arquivo volta a montar o filtro sozinho.

## [2026.10.20.20] — 2026-10-20

### Mudou

- **Notas fiscais:** a fileira de abas de situação virou a pílula **"Situação: Todas ▾"**, com o mesmo menu do Filtro
  da caixa de entrada (mesmos filtros e contagens; o ✕ tira o filtro). Desenho escolhido pelo João.
- **Monitoramento:** "PC: Todos ▾" embaixo das abas, com a setinha e sem o ícone, igual ao desenho aprovado.

## [2026.10.20.19] — 2026-10-20

### Mudou

- **Peças únicas, 1º passo:** o botão e o menu do Filtro da caixa de entrada passam a servir para qualquer tela.
- **Monitoramento:** escolher o PC usa essas peças (botão "PC: Todos", menu escuro com a bolinha de ligado/desligado e
  o ✕ para tirar), no lugar da lista branca do Windows.
- **Botões de alternar** (Visão geral: Ontem/Hoje e Período; Gerência: Comparação) com o mesmo visual, no azul do Filtro.

## [2026.10.20.18] — 2026-10-20

### Corrigido

- **Responder um formulário** punha no Para o e-mail do Emissor Automático (o Gmail do robô). Agora vem o e-mail de quem
  preencheu ("Enviado por"); sem ele no texto, o Para fica vazio para quem envia preencher. A NF enviada fica ligada ao
  pedido do hóspede do Para.

### Mudou

- **Responder/encaminhar um formulário**: o e-mail original embaixo aparece na mesma tabela verde e creme da leitura
  (a mesma peça, `formularioHtml`). É só da tela: o e-mail que sai leva o original que o Outlook coloca.

## [2026.10.20.17] — 2026-10-20

### Corrigido

- **Histórico dentro do formulário**: mostrava os e-mails do Emissor Automático de todos os hotéis (ex.: 119
  "Solicitação NF"), porque procurava pelo remetente. Agora vai pelo e-mail de quem preencheu (e os outros dele com o
  mesmo CPF/CNPJ) e mostra só esta hospedagem (mesmo hotel, desde 30 dias antes do check-in), com o botão "ver tudo do
  hóspede". Sem check-in: tudo do hóspede. Sem o e-mail de quem preencheu: sem histórico. E-mails do próprio hóspede:
  como antes.

## [2026.10.20.16] — 2026-10-20

### Mudou

- **Formulário com as cores da tela 1b** (aprovada pelo João): letras creme, fundo cinza, verde no cabeçalho Campo / Valor
  e nas faixas dos grupos. Só a cor mudou.

## [2026.10.20.15] — 2026-10-20

### Mudou

- **Formulário do hóspede = tela 1 do quadro de design** (escolhida pelo João), em verde e creme: a tabela Campo / Valor
  como chega no e-mail, separada em Tomador da nota, Estadia e Como quer a nota. CPF/CNPJ, CEP e telefone formatados
  (com "CPF"/"CNPJ" ao lado), número de diárias junto das datas e botão de copiar nas linhas que se digitam na emissão.
  "Aceitou os termos" e "Enviado em" no rodapé. Substitui os quadros da 2026.10.20.14.

## [2026.10.20.14] — 2026-10-20

### Mudou

- **Formulário do hóspede na caixa de entrada em quadros** verde/creme: o nome do campo em cima (verde) e o valor
  embaixo (creme), em 3 grupos como a ficha: Tomador da nota (Nome, CPF/CNPJ, CEP, Telefone), Estadia (Hotel, Titular,
  CPF do titular, Datas) e Como quer a nota (Pedido, Dividida, Enviar para). Clicar no valor copia. Termos de aceite e
  Enviado em ficam no rodapé.

### Corrigido

- E-mail do Emissor Automático cujo pedido não estava na lista do Painel aparecia como texto corrido ("Campo Valor…"):
  agora os campos saem do próprio texto do e-mail e entram nos mesmos quadros.

## [2026.10.20.13] — 2026-10-20

### Adicionado

- **Pesquisa instantânea pelo índice local de e-mails.** Cada PC monta, aos poucos e só lendo o Outlook, um índice dos
  últimos 12 meses das caixas dos hotéis (Entrada, Enviados, Excluídos) em `estado/indice_emails.sqlite`, fora do git e
  do Google. A pesquisa dos 4 PCs responde pelo índice em milissegundos (medido no PC do João: 11 a 36 ms; antes, 11 a
  13 s direto no Outlook). Sem acento e com palavra pela metade. O botão "Procurar também direto no Outlook" faz a
  pesquisa ao vivo, como antes.

### Mudou

- A regra de 08/10/2026 "pesquisa sempre ao vivo no Outlook" virou "pesquisa pelo índice, Outlook ao vivo no botão"
  (aprovado pelo João em 20/10/2026).

## [2026.10.20.12] — 2026-10-20

### Mudou

- **Menus das pílulas** (Hotel e os outros filtros de cima, nas Notas fiscais e nos E-mails) com o mesmo visual do menu
  Filtro da lista: fundo escuro, cantos arredondados, o escolhido em azul, o número à direita em cinza e a busca escura.

## [2026.10.20.11] — 2026-10-20

### Adicionado

- **Botão direito no e-mail** (lista da tela de e-mails): Marcar como lido / não lido e Marcar como urgente / Tirar
  urgência. Também abre com Shift+F10 ou a tecla de menu; Esc fecha. A marca vale na hora para a equipe e o PC dono põe a
  categoria "Urgente (Painel)" (ou "Sem urgência (Painel)") no e-mail do Outlook, onde fica guardada.
- **E-mail da Ouvidoria entra como urgente** sozinho (remetente ou nome com "ouvidoria"), com o motivo "E-mail da Ouvidoria".

## [2026.10.20.10] — 2026-10-20

### Removido

- O atalho **Itens Enviados** da barra da esquerda. Ele continua nos Favoritos e dentro de cada caixa, na tela de e-mails.

## [2026.10.20.9] — 2026-10-20

### Adicionado

- **Filtro na lista dos e-mails**: botão "Filtro" ao lado de "Por Data", com Pedido de correção, Sem resposta, Com anexo e
  Nota dividida, cada um com quantos e-mails tem na caixa aberta. Um por vez; o filtro escolhido aparece no botão e o ✕ limpa.

## [2026.10.20.8] — 2026-10-20

### Mudou

- A faixa de botões do topo (Novo e-mail, Caixa de Entrada, Notas fiscais, Enviar pendentes, Enviar/Receber) também fica
  só na tela de e-mails; some do resumo, da Gerência e das outras telas. "Enviar pendentes" segue no ícone de avião da
  barra da esquerda e "reler" no ↻ da barra de baixo.

## [2026.10.20.7] — 2026-10-20

### Corrigido

- O resumo de uma linha da verificação da NF mostrava "(texto)"; agora mostra "(texto na nota: “…”)".

## [2026.10.20.6] — 2026-10-20

### Mudou

- As abas **Página Inicial · Enviar/Receber · Exibir** aparecem só na tela de e-mails. No resumo, na Gerência e nas outras
  telas elas somem, e a faixa mostra sempre os comandos principais.

## [2026.10.20.5] — 2026-10-20

### Corrigido

- **A verificação da NF entende o texto que o hóspede pede na nota.** "Não consta a identificação “UEM / (nome)”" aparecia
  como "refazer a nota (o cliente não disse o que mudar)". Agora o texto entre aspas, num trecho que fala de constar,
  incluir ou identificação, vira o motivo ("incluir na nota: “…”"), e o robô procura esse texto em toda a NF (sem acento,
  maiúscula ou pontuação): "não aparece em nenhuma parte da nota" ou "já aparece". Conferido no caso real (NF 879 do
  NOVO CWB, no Dropbox: não aparece). As análises antigas são refeitas na próxima volta. Testes:
  `testes/test_texto_na_nota.py`.

## [2026.10.20.4] — 2026-10-20

### Corrigido

- **O Painel mostra exatamente o que está na Caixa de Entrada de cada caixa.** No PC do João, 9 de 55 e-mails ficavam de
  fora (7 caixas). As caixas são POP3: o e-mail cai no Outlook 10 a 20 minutos depois da hora do servidor, e a volta do
  espelho (a cada 2 min) olhava só 10 minutos para trás pela hora do servidor. Agora a volta procura pela hora em que o
  e-mail caiu ou mudou no Outlook (pega também o e-mail movido de volta) e, no fim de cada volta, confere o total de cada
  caixa no Outlook com o espelho; se não bater, relê aquela caixa inteira. E-mail sem data do servidor conta pela data
  de criação. Testes: `testes/test_contagem_exata.py`.

## [2026.10.20.3] — 2026-10-20

### Mudou

- **Pastas dos e-mails redesenhadas.** O nome do hotel, o e-mail e o número estavam grudados. Agora há um título pequeno
  por grupo, um cabeçalho para cada PC (pessoa, bolinha verde de ligado, nome do PC, quantas caixas e o total), cada caixa
  em 2 linhas (hotel; e-mail inteiro) com os não lidos numa pílula azul, setas desenhadas do mesmo tamanho e o link
  "Mostrar mais N caixas".

## [2026.10.20.2] — 2026-10-20

### Mudou

- **O Painel ganha o visual do Outlook escuro (Prévia 5).** Cinzas e azul `#479ef5`, letra Segoe UI, faixa de comandos
  numa caixa cinza e 10 px entre pastas, lista e leitura, em todas as telas. Aprovado pelo João no quadro de design.
- **E-mail aberto igual ao Outlook.** Cabeçalho com as iniciais, quem mandou e Para; embaixo, de onde veio (hotel e PC),
  os anexos em cima do texto, a ficha do pedido e o texto alinhado com o nome. Na lista: assunto e hora em azul, linha
  urgente avermelhada com bandeira, quadradinho azul no formulário e o nome real de quem mandou.
- **Ficha do pedido em 3 faixas** (título com prazo · Tomador, CNPJ/CPF, O que pede, Hóspede, CPF do hóspede · botões),
  com mais espaço entre os dados.
- **Formulário igual ao e-mail do Emissor Automático.** "Enviado por", "Dados para emissão de Nota Fiscal:", a tabela
  Campo / Valor de cabeçalho dourado numa ordem fixa de 13 campos (os dois formulários caem nela; campo fora da lista vai
  para o fim) e "Enviado em".

### Adicionado

- **Pesquisa instantânea.** Os pedidos do formulário aparecem na hora (com o trecho marcado e o tempo), junto com os
  e-mails que o Painel já tem; o Outlook dos 4 PCs completa depois. Clicar num pedido abre a ficha.
- **Envio sem espera.** Clicou em Enviar, a janela fecha na hora e um aviso no canto acompanha (entregue · saindo ·
  conferido em Itens Enviados). Se falhar, o aviso diz o motivo e "Escrever de novo" reabre a mensagem com o texto.
- `testes/test_previa5.py`: barra nome repetido no topo dos scripts da tela (derruba o arquivo inteiro) e confere as
  peças da Prévia 5.
- Cérebro: "Guia do Painel Fiscal" (cada tela, pesquisa, envio, atalhos); Padrão de design, Onde mexer e app_ui
  atualizados.

### Problemas conhecidos

- O índice local de e-mails em cada PC (pesquisa de e-mails antigos em ~0,2 s) e o envio direto pela rede (sem passar
  pela fila da Central) esperam o OK do João: mudam a regra de 08/10 ("busca sempre ao vivo no Outlook").

## [2026.10.20.1] — 2026-10-20

### Corrigido

- **Log disputado: um arquivo de log por programa.** O robô, o conferente e o Painel escreviam no mesmo
  `logs/solicitacoes_nf.log`. Quando ele chegava a 5 MB, o Windows não deixava girar (`PermissionError`, WinError 32) e
  cada linha virava um "Logging error" na saída da tela (14.017 vezes até 20/10). Agora o robô fica em
  `solicitacoes_nf.log`, o conferente em `conferente.log` e o Painel em `painel.log` (`log_util.arquivo_do_programa`).
  O envio nunca foi afetado.

## [2026.10.20] — 2026-10-20

### Mudou

- **A saída da tela da cópia dos hotéis gira em 5 MB.** `Bat/sincronizar_agendado.bat` guarda a atual e mais 2 antigas,
  como o log do robô. Antes crescia sem limite (30 MB desde 24/09).

### Segurança

- Decisões de LGPD: 2 e-mails simulados de 24/09 com dados reais apagados de `saida_simulacao/`; regra de 12 meses para
  `logs/Historico_de_Envios.csv`; histórico do git mantido (repositório privado).

### Problemas conhecidos

- **Log disputado.** O robô, o conferente e o Painel escrevem no mesmo `logs/solicitacoes_nf.log`. Quando ele chega a
  5 MB, o Windows não deixa girar (`PermissionError`, WinError 32) e cada linha vira um "Logging error" na saída da tela
  (14.017 vezes até 20/10). O envio não é afetado. Conserto proposto: um arquivo de log por programa.

## [2026.10.19] — 2026-10-19

### Adicionado

- **Testes rodam sozinhos no GitHub.** A cada push em `main`, `Bernardo`, `Christian` ou `clara`, o GitHub Actions roda
  todos os testes num Windows com Python 3.14 (`.github/workflows/testes.yml`).
- **Checagem antes de cada commit.** `.githooks/pre-commit` barra `estado/`, `logs/`, `config.local.json`, credenciais e
  CPF de hóspede de verdade, e roda os testes. Ligada só no PC do João (`git config core.hooksPath .githooks`).
- **Guarda do git no Claude Code.** `ferramentas/guarda_git.py` bloqueia push forçado, apagar branch, `reset --hard`,
  `clean` e descartar tudo. O push normal da entrega continua liberado.
- **Manual "Se o robô parar"** no cofre: gravidade G1 a G4, um card por alarme do Painel, desligar o robô, voltar versão
  e modelo de aviso para a equipe.
- **"Dados de hóspedes (LGPD)"** no cofre: onde ficam nome, CPF e e-mail, por quanto tempo, quem vê e como atender o
  pedido de um hóspede.
- README novo (fluxo, garantias, estrutura, qualidade, segurança) e este CHANGELOG.
- **Ruff** (`ruff.toml`) confere erro real no código (sintaxe, nome indefinido, import sem uso) no pre-commit e no
  GitHub. A formatação não é imposta, para não mexer em todo arquivo que roda nos 4 PCs. `requirements-dev.txt` traz o
  ruff só para quem mexe no código.

### Removido

- 5 imports sem uso (`faxina.py`, `rede_pcs.py` e 3 testes) e um `f` sem efeito numa mensagem de `classificador.py`.

### Segurança

- **Dados reais de hóspedes tirados do repositório.** 4 arquivos de teste, um comentário de `controle_nf.py` e o guia de
  design tinham 9 nomes, 5 CPFs e 1 e-mail de hóspedes reais, copiados de casos de verdade. Foram trocados por dados
  inventados, com os testes conferindo a mesma lógica.

### Corrigido

- Aviso de escape inválido em `testes/test_painel_fiscal.py`.

### Problemas conhecidos

- Os dados reais continuam no **histórico** do git (commits de 09/10 a 19/10). O repositório é privado; apagar o
  histórico quebraria a atualização dos 4 PCs. Decisão do João pendente ("Dados de hóspedes (LGPD)", item 1).
- `logs/saida_console_sincronizar.txt` cresce sem limite (30 MB desde 24/09).

## [2026.10.17] — 2026-10-17

### Mudou

- **Tipografia única.** Eram 14 espaçamentos diferentes em 41 rótulos em maiúsculas. Agora há um padrão só: rótulos de
  11 px com 0,05em, e números na fonte do texto, alinhados.
- **Notas fiscais em linhas de 2 andares**, como a lista de e-mails, com a ficha sempre aberta ao lado.

### Removido

- **Urgência sai da barra da esquerda e da faixa de comandos.** Ela continua nos Favoritos da caixa de entrada.

## [2026.10.15] — 2026-10-15

### Adicionado

- **E-mail do robô sai do PC dono da caixa do hotel** (`envio_pc_dono.py`). Pelo pedido na rede (porta 8766) ou, se a
  rede não chega, pela fila `Envios_NF`. PC dono desligado: o pedido espera e não sai por outra caixa.
- **TRUE na coluna Enviado da planilha do hotel**, logo depois de cada envio confirmado. É a única escrita nas planilhas
  dos hotéis. Os antigos foram corrigidos: 428 linhas em 32 hotéis.
- **Alarme de pedido parado**: pedido de formulário sem envio há mais de 2 h aparece nos avisos do Painel.
- **E-mails e todas as telas com o layout do Outlook**: barra fina de ícones, abas Página Inicial / Enviar/Receber /
  Exibir, faixa de comandos, pastas com Favoritos e caixas por agente.
- **Ficha do pedido com 5 campos**: Tomador, CNPJ/CPF, O que pede, Hóspede e **CPF do hóspede sempre**. O formulário
  aberto aparece em tabela Campo/Valor.
- Abrir e-mail mais rápido: textos pré-carregados, histórico local na hora e anexos de imagem.

### Mudou

- **Copiar e enviar a cada 10 min** (eram 30), só no PC principal.

### Corrigido

- **26 pedidos nunca enviados** (Boa Viagem e São Francisco, de 06/10 a 15/10). O formulário novo gravava noutra
  planilha e a cópia lia só a mais recente pela data do Drive. `sincronizar.juntar_planilhas` agora junta todas as
  planilhas do hotel numa aba só da Central. Os 26 saíram às 11:24, cada um da caixa do próprio hotel.
- **E-mails de hotéis de outros PCs saíam pela caixa do Ondina**: uns 25 hotéis desde setembro. Resolvido pelo envio
  pelo PC dono.
- CAMPO GRANDE e IDEAL apareciam com "robô antigo ativo" até 10/12/2026: o carimbo era lido no formato errado. Data no
  futuro não conta mais.

## [2026.10.14] — 2026-10-14

### Adicionado

- **Repaginação v2** (aprovada no Figma e na prévia):
  - tema escuro e menu recolhível;
  - Monitoramento (Log + Máquinas) só para o administrador;
  - avisos numa caixinha no canto;
  - tags Urgente / Falta dado / Nota dividida / NF e "Pedir o que falta";
  - Resumo de ontem;
  - Gerência como relatório do mês.
- **Seletor "Caixa de"** no topo, no lugar das abas de agente, só em Notas fiscais e E-mails.
- **Ficha-resumo** no topo do pedido (tomador, estadia, como quer a nota, situação), com o que falta em âmbar e botão
  "Pedir dados".
- Anexo do hóspede abre no Painel, lido ao vivo do PC dono.

### Mudou

- **Caixa de entrada = espelho literal do Outlook.** O espelho escondia respondidos, formulários e avisos: a Clara tinha
  192 e-mails no Outlook e 91 no Painel. Agora aparece tudo.
- Leitura aberta vai até o topo; a situação do sistema foi para um rodapé fino.

### Corrigido

- "Atualizar todos os PCs" não reiniciava o PC onde o commit nasceu.
- O filtro de Hotel da Caixa de entrada não abria.

## [2026.10.13] — 2026-10-13

### Adicionado

- **Guardião do Outlook** (`outlook_vivo.py`): o Outlook fica sempre aberto com janela. O Painel avisa quando está "sem
  janela" ou quando nenhum e-mail novo chega.
- **Busca ao vivo nos 4 PCs** funcionando (regra da porta 8766 criada no Dia do administrador).
- **Novo e-mail** na Caixa de entrada, saindo da caixa do hotel pelo PC dono, com o modelo Solicitação de dados.
- Trava contra vazamento de credenciais (`.gitignore` + `testes/test_segredos.py`).
- Segundo Cérebro organizado: regras, mapa do projeto, onde mexer, histórico.

### Corrigido

- **PC do Cristian 4 dias sem receber e-mail.** O robô abriu o Outlook sem janela, e as contas POP3 não baixam assim.
- Atualização falhava no PC do Bernardo ("Cannot fast-forward to multiple branches"). Agora usa `fetch` +
  `merge --ff-only`.
- E-mail enviado pelo Painel saía com duas assinaturas.

## [2026.10.12] — 2026-10-12

### Adicionado

- **Segundo Cérebro** (cofre do Obsidian dentro do repositório).
- **Modo casa** (`--visualizar`): dados reais, só leitura, para o PC de casa.
- Rascunho do guia de design (`guia-painel-fiscal.html`).

## [2026.10.11] — 2026-10-11

### Adicionado

- **Notas fiscais = espelho da Caixa de Entrada.** Lido sincronizado com o Outlook, e a busca sempre pergunta ao Outlook.
- **"Atualizar todos os PCs"** pelo Agendador do Windows, com confirmação.
- **Saúde do sistema**, abrir com o Windows, respostas prontas e conferência da NF antes de enviar.
- **Relatório do dia e da semana** (Mail Analytics, só leitura). O fim de semana de João e Cristian é contado pelo
  Painel, sem tocar no Mail Analytics.

### Mudou

- **Design fiscal**: paleta única e sóbria, sem símbolos decorativos, verde e creme no fundo, operadores em abas.

### Corrigido

- **Cópia dos hotéis parada desde 08/10 21:36**: função chamada com um argumento a mais. 95 formulários recuperados.
- Caixa da CECOMTUR nunca espelhada: o cadastro pulava a 1ª linha.
- Página chegando pela metade (código aparecendo na tela) durante uma atualização.

## [2026.10.09] — 2026-10-09

### Adicionado

- **Etapa 1**: modo professor, equipe/meus hotéis, "Sem NF", atalhos do Outlook, etiqueta "NF emitida", e
  responder/encaminhar/enviar NF dentro da leitura.
- **Etapa 2**: prazo por tipo, hóspede único, pedido repetido, CPF/CNPJ da NF comparado com o pedido e motivo principal.
- "Sim" automático no aviso de certificado do Outlook.

## [2026.10.08] — 2026-10-08

### Mudou

- **Painel = espelho do Outlook dos 4 PCs** (a maior virada do projeto). O Painel não guarda histórico, a busca é ao vivo
  e há faxina diária da Central.
- **Cota do Google dividida** entre os programas dos 4 PCs (57 de 60 por minuto).
- Repaginação corporativa, revisada com crítica de design e acessibilidade WCAG 2.1 AA.

### Adicionado

- Busca do jeito do Outlook (sem acento, pedaço de palavra) pelo índice: 1 a 5 s.
- "NF emitida" separada de "envio pendente".
- Modo demonstração para o PC de casa (`PAINEL_DEMO_EM_CASA.bat`).
- Aba Gerência (em teste).

## [2026.10.07] — 2026-10-07

### Adicionado

- **Aba E-mails**: espelho dos e-mails de hóspedes sem resposta de todos os PCs.
- **Atualização dos PCs pelo Painel** e `ATUALIZAR_PAINEL.bat`.
- Design novo com lateral verde, Log e Máquinas.
- Cópia só das planilhas que mudaram; aviso do Windows quando um PC sai do normal.
- Voucher com 2+ quartos vira nota dividida.

### Corrigido

- Resposta do hóspede virava "✅ NF concluído".

## [2026.10.06] — 2026-10-06

### Adicionado

- **Cada PC publica a versão** na aba `PCs_Painel`.
- Vigia do Outlook em todos os PCs, página Atividade e atualização sozinha.
- Enviar NF com seletor de assinatura; sugestões do Dropbox só com nota confirmada.

## [2026.10.05] — 2026-10-05

### Adicionado

- Canceladas/substituídas pelos arquivos renomeados no Dropbox.
- NF enviada ao e-mail do pedido, com o anexo, conclui o pedido.

### Mudou

- Identidade do PC só pelas contas do Outlook: `maquina.json` copiado de outro PC não vale mais.

### Corrigido

- O robô abria PDF "somente online" do Dropbox (agora não abre).

## [2026.10.03] — 2026-10-03

### Adicionado

- Guia de instalação completo (ambientes, `.venv`, tarefas).
- Organizador e classificador de e-mails do PC do Bernardo (só leitura + categorias).

## [2026.10.01] — 2026-10-01

### Adicionado

- **Painel Notas Fiscais** como aplicativo próprio (pywebview + WebView2), com a fila sincronizada pela Planilha Central.
- Confirmação de NFs emitidas para todas as solicitações.
- Telas Visão geral e Hotéis com dados do Mail Analytics.
- **Enviar NF ao hóspede pelo Painel**, saindo da caixa do hotel, no estilo Outlook.

## [2026.09.29] — 2026-09-29

### Mudou

- Limpeza de comentários e docstrings.

## [2026.09.27] — 2026-09-27

Primeira versão no git. Inclui o que veio antes: o robô novo (23/09, Outlook no lugar do Apps Script que estourava a cota
do Gmail) e a Planilha Central (24/09).

### Adicionado

- Identidade do PC pelas contas do Outlook.
- Uma solicitação por e-mail, com teto de e-mails por rodada.
- Nota dividida, leitura da descrição da NF (check-in/out, diárias, estacionamento, consumo); a NF só fecha o pedido
  certo.
- Instalador único (Python, Git, `.venv`, chave, identidade, agendamento) e pacote para pendrive.
