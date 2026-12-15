# Plano do prompt "Painel Fiscal" — Fase 0 (15/12/2026)

O prompt foi escrito como se o projeto começasse do zero. O Painel já faz boa parte. Esta é a **Fase 0**: o que já existe, o que falta e em que ordem fazer.
A leitura abaixo é por busca rápida no código (não é auditoria completa). Cada item "já existe" precisa de conferência na tela antes de ser dado como pronto.

## Já existe (conferir na tela)
- Pendentes do formulário e do e-mail, Conferir com print + leitura do print (OCR), Emitir, Histórico, Enviar (React em `app_react/src/telas/notas`).
- Baixar PDF depois de emitir (`Emitir.jsx`) e no Histórico.
- Nota dividida: divisão em seções/partes, estacionamento em nota separada (`secoes.js`, `separar_estacionamento`).
- Filtro de hotéis no correio (`FiltroHoteis.jsx`); busca global Ctrl+K.
- Notas dos 3 hotéis (Cecomtur, Bahia, Rondonópolis) pelo projeto NFS-E-AUTOMATIC, com ficha por hotel (`nfse/nota_<hotel>.json`).
- Contador de DPS por hotel, número livre achado por saltos (15/12/2026).
- Travas de emissão (sem valor, diária sem valor) e confirmação de emissão real.

## Falta ou está parcial (a confirmar item a item)
1. Cadastro único de hotéis para 90+ (hoje: 1 ficha por hotel, sem tabela única).
2. Filtro de hotel (com busca e "Meus hotéis") nas telas de Notas (hoje há abas por hotel).
3. Persistência: rascunho e print sobrevivem a F5 e a reinício do Painel (hoje as notas conferidas ficam só na memória da tela).
4. Extração do e-mail em campos (estada, itens pedidos, divisão pedida, tomadores) com confiança por campo.
5. Descrição "Valor da diária" × "Despesas de hospedagem" só quando o hóspede escrever (hoje o Rondonópolis usa "Despesas de hospedagem" por ficha, copiando a nota 147).
6. Cruzamento CONSUMOS × pagamentos (caso 110/20/20).
7. Nota dividida com tomadores diferentes e conservação do valor em centavos.
8. Enviar como resposta ao e-mail e mover da Caixa de Entrada para "NF Enviadas" depois do envio confirmado (hoje existe excluir/mover em `envio_nf.py`; falta a pasta e a regra de "só depois de todas as notas").
9. Estado "emitindo incerto" + consulta antes de reenviar.
10. Alerta de validade dos certificados.
11. Modo Homologação bem visível; PDF de teste "SEM VALOR FISCAL".

## Regras do repositório que mandam sobre o prompt
- Tela nova: desenho para o João aprovar antes de construir (CLAUDE.md).
- Não subir nem etiquetar sem o OK do João (a etiqueta reinicia os PCs).
- Nunca usar dado real de hóspede em teste/foto.
- Nunca emitir nota real em teste; emissão real é sempre decisão do João.

## Ordem proposta (uma fase por vez, parando para o João ver)
1. Persistência das conferências (item 3): maior dor hoje.
2. Descrição diária × despesas e pré-seleção de itens pelo pedido (5).
3. Estado "emitindo incerto" (9) e modo Homologação visível (11).
4. Enviar como resposta + mover para "NF Enviadas" (8).
5. Cadastro único de hotéis + filtro (1, 2).
6. Extração do e-mail em campos (4).
7. Cruzamento de pagamentos (6) e nota dividida com tomadores diferentes (7).
8. Alerta de certificado (10).

## Perguntas para o João (do item 10 do prompt)
- Regime tributário e data da virada de cada um dos 3 hotéis (Simples? 01/11/2026 ou 01/01/2027?).
- Formato do número da estada no QOps.
- CPF/CNPJ ausente: trava dura (padrão) ou aviso com justificativa?
- Nota dividida: grupo completo (padrão) ou parcial?
- Certificados: A1 (arquivo) ou A3 (token)?
- Consumo/frigobar/estacionamento/taxa pet/late check-out entram na NFS-e? (levar ao contador)

## Andamento (15/12/2026, enquanto o João almoçava, sem etiqueta de versão)
- Feito e testado: fase 1 (notas conferidas sobrevivem a F5 e reinício; `persistencia.js`), aviso de certificado vencendo, etiqueta "Pediu nota dividida",
  Ctrl+C do CPF/CNPJ só com números, teste da resposta incerta no envio (número gasto, nunca reaproveitado), teste da divisão em centavos
  (600/2, 100,01/2, 100/3 fecham), contador de DPS por hotel e busca rápida de número livre.
- Já existia (conferido por teste ou leitura): descrição só com diárias (despesas só por ficha do hotel), itens pré-marcados pelo pedido,
  mover o e-mail para "NF enviada" depois do envio ("Concluir"), baixar PDF depois de emitir, modo de teste visível.
- NÃO feito (precisa do João ou é grande demais para um intervalo): cadastro único de hotéis + filtro com busca, extração do e-mail em campos
  com confiança, cruzamento de pagamentos 110/20/20, divisão com tomadores diferentes, destaque do trecho do print, emissão em produção restrita
  (precisa da senha do certificado, que o Claude não usa).
