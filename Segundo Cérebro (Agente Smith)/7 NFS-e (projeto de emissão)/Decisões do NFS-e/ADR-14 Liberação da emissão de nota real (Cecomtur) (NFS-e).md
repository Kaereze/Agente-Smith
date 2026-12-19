---
tipo: decisao
pasta: "4 Histórico"
pai: "[[Decisões]]"
tags: [cerebro/historico, decisao, nfse]
---
# ADR-14 Liberação da emissão de nota real (Cecomtur)

**Data:** 10/12/2026 · **Quem decidiu:** João ("agora já deixa pronto pra poder fazer o teste pra emitir a nota real com valor fiscal")

## Contexto
O perfil `producao` gera um DPS igual ao de uma nota real do hotel Cecomtur (esquema 1.02) e passa no XSD oficial. Até aqui a trava (`nfse/trava.py`) só deixava falar com a produção restrita (tpAmb 2). O João quer emitir notas reais e mandar aos hóspedes.

## Decisão
A trava passa a ter dois modos, **teste** (o padrão, igual a antes) e **produção**. A produção só funciona com todas estas condições juntas:
1. **O arquivo da nota diz `"perfil": "producao"`.** Sem isso, tudo continua indo só para a produção restrita.
2. **O CNPJ está em `nfse/producao_liberada.json`** (`{"cnpjs": ["..."]}`). O arquivo fica só no PC liberado e nunca sobe ao GitHub. Sem ele, nenhum CNPJ emite nota real. Quem cria é o João.
3. **O endereço do Sefin de produção foi confirmado neste PC** por `python -m nfse.primeiro_teste conexao --producao`, que só consulta: pede uma DPS que não existe e guarda o primeiro endereço que responde como a API (`saida_nfse_real/sefin_confirmado.txt`). O governo lista dois (`sefin.nfse.gov.br/SefinNacional` para 1.01 e `sefin.nfse.gov.br/v2` para 1.02); a documentação só abre com certificado, então o caminho é confirmado na prática.
4. **Hosts:** em produção só `sefin.nfse.gov.br` e `adn.nfse.gov.br`; em teste só os de produção restrita. Um modo nunca aceita o host do outro.
5. **XML e resposta conferidos pelo modo:** `tpAmb` 1 em produção, 2 em teste; resposta com `tipoAmbiente` do modo (a exceção do ADR-13, 0 em erro 4xx, vale nos dois).
6. **Certificado = prestador** e assinatura conferida antes de enviar (como no teste).
7. **Frase própria:** `EMITIR NOTA REAL` e `CANCELAR NOTA REAL`, que não servem no teste (e as de teste não servem aqui). Sempre digitadas pelo João; o Claude nunca digita.
8. **Numeração separada:** a nota real tem seu próprio contador (`saida_nfse_real/ultimo_n_dps.txt`, começa em 1). O número é gasto antes do envio, para nunca repetir.
9. **Tudo da nota real fica em `saida_nfse_real/`** (fora do GitHub): DPS enviado, resposta, XML da NFS-e, PDF do DANFSe e `notas_emitidas.csv`, uma linha por nota, que só cresce.

## Não muda
- Senha e certificado: só com o João. Comandos de emissão rodados por ele no PowerShell.
- Testes e documentos com dados inventados (ADR-05).
- A tela (`python -m nfse.tela`) não envia nada. O botão "Preparar para emitir" só grava `saida_nfse_real/proxima_nota.json` e mostra o comando.

## Consequências
- Testes: `testes/test_nfse_nota_real.py`, com a rede trocada por um dublê.
- Para desfazer: apagar `nfse/producao_liberada.json`, e nada mais emite nota real.
- Dúvidas fiscais ainda abertas (contador): pTotTrib 5,00 com alíquota 2,50; IBS/CBS ausente.

Voltar: [[Decisões]]
