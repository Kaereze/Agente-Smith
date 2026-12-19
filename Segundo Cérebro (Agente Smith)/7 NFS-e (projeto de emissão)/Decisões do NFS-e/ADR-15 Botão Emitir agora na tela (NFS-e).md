---
tipo: decisao
pasta: "4 Histórico"
pai: "[[Decisões]]"
tags: [cerebro/historico, decisao, nfse]
---
# ADR-15 Botão "Emitir agora" na tela

**Data:** 10/12/2026 · **Quem decidiu:** João ("preciso que tenha um botão aonde com um clique vai ser feito todo o comando pra poder emitir a nota literalmente em segundos")

## Contexto
Pelo ADR-14, a nota real saía pelo PowerShell: preparar na tela, copiar o comando, digitar a senha e a frase `EMITIR NOTA REAL`. Funciona, mas leva minutos por nota no balcão.

## Decisão
- `python -m nfse.tela --pfx "<certificado>"` (ou o atalho `abrir_tela_cecomtur.cmd`, fora do GitHub) pede a senha **uma vez, escondida, no terminal**, pelo mesmo código do terminal (`primeiro_teste._senha`). A senha fica só na memória do programa e some quando a janela fecha. Não vai para a página nem para arquivo.
- Antes de ligar o botão, a tela confere o CNPJ do certificado contra o prestador do `nota.json`, o CNPJ em `nfse/producao_liberada.json` e o endereço confirmado do Sefin. Se algo falhar, a tela abre só para conferir.
- **Decisão humana por nota:** o botão "Emitir agora" abre uma janela com valor, hóspede, reserva e descrição. A nota só sai com o clique em "Emitir agora" dessa janela (o Cancelar é o botão em foco). Isso substitui, na tela, a frase digitada. No terminal, a frase continua.
- A tela usa **o mesmo caminho** do terminal (`primeiro_teste.emitir_dados`): trava, XSD, assinatura, conferência do certificado, consulta antes de enviar, número da DPS gasto antes do envio, PDF e `notas_emitidas.csv`.
- Proteções da página: só 127.0.0.1; Host/Origin conferidos; o envio exige um código secreto que só a própria página recebe (sorteado a cada abertura); uma emissão por vez; aviso quando a mesma reserva já foi emitida na sessão.

## Não muda
- O Claude não digita senha nem confirma notas. Sem `--pfx`, a tela não envia nada.

## Consequências
- Testes: `testes/test_nfse_tela_emissao.py`.
- Para voltar ao modo só conferência: abrir a tela sem `--pfx`.

Voltar: [[Decisões]]
