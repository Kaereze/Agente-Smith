# NFS-e Nacional: roteiro de teste (produção restrita) e nota real

> Projeto independente (separado do Painel Fiscal em 09/11/2026). Por padrão, tudo fala **só com o ambiente de teste do governo**. A nota real (ADR-14, 10/12/2026) tem seção própria e travas próprias.

## Situação em 09/11/2026

**Primeira nota criada na produção restrita** (HTTP 201, hotel piloto Boa Viagem, Recife, IBGE 2611606): certificado A1, conexão, assinatura **SHA-256 (aceita: P-19 fechada)** e DPS validado no XSD oficial de teste. Detalhes e erros que o governo foi cobrando: `docs/cofre/diario/2026-11-09.md`.

Ainda **não testados**: consultar, cancelar, DANFSe em PDF. Pendências completas: `docs/cofre/Pendencias.md`.

## O que é

Um programa de linha de comando para provar, **no ambiente de teste do governo**, que:

1. o certificado A1 do hotel serve (vale, CNPJ certo, finalidade "Autenticação do Cliente");
2. o PC conversa com o governo (certificado dos dois lados);
3. a assinatura do XML está certa e o governo aceita o algoritmo;
4. uma nota de teste é criada, consultada e cancelada.

## Regras de segurança (não mude)

- **Senha do certificado nunca vai em chat, arquivo, commit nem linha de comando.** O programa lê a variável `NFSE_CERT_SENHA` (que você define só na janela aberta) ou pergunta no terminal, sem mostrar o que você digita.
- **Certificado (`.pfx`/`.p12`) nunca entra no repositório.** O `.gitignore`, o gancho de commit (`ferramentas/checar_commit.py`) e os testes barram esses arquivos. Guarde o `.pfx` fora desta pasta.
- **Por padrão, só produção restrita.** `nfse/trava.py` recusa endereço que não seja `sefin.producaorestrita.nfse.gov.br` ou `adn.producaorestrita.nfse.gov.br`, XML com `tpAmb` diferente de 2, e resposta do governo que indique outro ambiente (exceção: `tipoAmbiente=0` em erro 4xx, ver `docs/cofre/decisoes/ADR-13*`).
- **Nota real (ADR-14)** só com tudo junto: arquivo com `"perfil": "producao"`, CNPJ listado em `nfse/producao_liberada.json` (só neste PC), endereço confirmado por `conexao --producao` e a frase `EMITIR NOTA REAL`. Veja a seção "Nota real" abaixo.
- **Emitir e cancelar exigem digitar a frase de confirmação** (`EMITIR TESTE` / `CANCELAR TESTE`).
- **Envio (POST) nunca é repetido sozinho.** Se a rede cair no meio, **consulte** antes de qualquer coisa. Antes de emitir, o programa pergunta ao governo se aquele Id de DPS já virou nota (consulta HEAD) e, se virou, não envia de novo.
- **Dados de teste inventados** (ADR-05): nada de CPF/CNPJ de pessoa real em arquivo que sobe ao GitHub. Exemplo válido para testes de código: CPF `111.444.777-35`, CNPJ `11.222.333/0001-81`.

## Preparar o PC (uma vez)

```
cd C:\Users\Usuário\Desktop\NFSe-Automatica
python -m pip install -r requirements-dev.txt
python -m pytest -q
git config core.hooksPath .githooks
```

## Roteiro (nesta ordem; pare no primeiro erro)

Numa janela do **PowerShell**, na pasta do projeto. Defina a senha uma vez (some quando a janela fecha):

```
$s = Read-Host -AsSecureString "Senha"; $env:NFSE_CERT_SENHA = [Net.NetworkCredential]::new("", $s).Password
```

Não use `-MaskInput`: no PowerShell do Windows (5.1) ele não existe e a senha aparece na tela. Ou não defina nada: o programa pergunta a senha sem mostrar o que você digita.

| # | Comando | Internet? | O que prova |
|---|---|---|---|
| 1 | `python -m nfse.primeiro_teste certificado --pfx "C:\caminho\HOTEL.pfx" --cnpj-hotel <CNPJ do hotel>` | Não | Validade, CNPJ, finalidade, tamanho da chave |
| 2 | `python -m nfse.primeiro_teste assinatura --pfx "C:\caminho\HOTEL.pfx"` | Não | A conta de assinar fecha neste PC |
| 3 | `python -m nfse.primeiro_teste conexao --pfx "C:\caminho\HOTEL.pfx"` | Só leitura | ADN 200 e Sefin **404 (E2404) = deu certo** |
| 4 | `python -m nfse.primeiro_teste emitir --pfx "C:\caminho\HOTEL.pfx" --dados nfse\dados_teste.json --xsd referencias\oficiais\xsd_prod_restrita\DPS_v1.01.xsd --algoritmo sha256` | Grava no teste | Nota de teste criada + chave de acesso de 50 dígitos |
| 5 | `python -m nfse.primeiro_teste consultar --pfx "C:\caminho\HOTEL.pfx" --chave <50 dígitos>` (ou `--dps-id`) | Leitura | A nota aparece |
| 6 | `python -m nfse.primeiro_teste cancelar --pfx "C:\caminho\HOTEL.pfx" --chave <50 dígitos> --motivo "texto de 15 a 255 letras" --motivo-codigo 1 --xsd referencias\oficiais\xsd_prod_restrita\pedRegEvento_v1.01.xsd` | Grava no teste | Evento 101101 aceito |

**Antes de cada emissão**, valide o DPS offline (pega os erros de estrutura sem gastar tentativa):

```
python ferramentas\validar_dps_contra_xsd.py nfse\dados_teste.json
```

Arquivos de dados: copie `nfse\exemplo_dados_teste.json` para `nfse\dados_teste.json` (fica fora do GitHub) e troque `prestador_cnpj` e `prestador_im` pelos do hotel. **Mude `n_dps` a cada emissão** (o Id da DPS não pode se repetir). `dh_emi` e `competencia` devem ser de agora. Sem `tomador_doc` e `tomador_nome`, a nota sai com tomador não identificado.

Se o governo recusar a assinatura, repita com `--algoritmo sha1` e anote o resultado.

## Nota real, com valor fiscal (ADR-14)

Gera imposto e vai para o hóspede. Faça na ordem; pare no primeiro erro e mande a saída ao Claude.

**Uma vez por PC:**
1. Crie `nfse\producao_liberada.json` com o CNPJ do hotel: `{"cnpjs": ["CNPJ do hotel"]}`. Sem esse arquivo, nada emite nota real. Para travar de novo, apague o arquivo.
2. Use o **certificado A1 real** do hotel (não o de teste).
3. `python -m nfse.primeiro_teste certificado --pfx "C:\caminho\HOTEL_REAL.pfx" --cnpj-hotel <CNPJ>`
4. `python -m nfse.primeiro_teste conexao --producao --pfx "C:\caminho\HOTEL_REAL.pfx"`: só consulta. Tem que terminar em **CONFIRMADO**.

**A cada nota:**
1. `python -m nfse.tela`, cole o print da reserva, confira, ponha o CPF e o nome do hóspede, clique **Conferir nota** e depois **Preparar para emitir**.
2. Copie o comando que a tela mostra (ele usa `saida_nfse_real\proxima_nota.json`) e rode-o no PowerShell.
3. Confira o resumo **NOTA FISCAL REAL** e só então digite `EMITIR NOTA REAL`.
4. Ficam em `saida_nfse_real\`: `NFSe_<chave>.xml`, `NFSe_<chave>.pdf` (DANFSe para o hóspede) e a lista `notas_emitidas.csv` (abre no Excel).

**Se der errado:**
- Rede caiu no envio: **não emita de novo**. Rode `consultar --producao --pfx ... --dps-id <Id mostrado>`.
- Cancelar: `python -m nfse.primeiro_teste cancelar --producao --pfx ... --chave <50 dígitos> --motivo "texto de 15 a 255 letras" --motivo-codigo 1` e digite `CANCELAR NOTA REAL`.

### Onde ver a nota emitida

- XML completo: `saida_nfse_teste\nfse_emitida.xml` (abra no Edge/Chrome).
- Portal público de teste: `https://www.producaorestrita.nfse.gov.br/ConsultaPublica` (cole a chave de acesso).
- Emissor Nacional Web de teste: `https://www.producaorestrita.nfse.gov.br/EmissorNacional/Login` (certificado).

## O que o governo exige no DPS (aprendido em 09/11/2026)

Use sempre o **XSD da produção restrita** (`referencias/oficiais/xsd_prod_restrita/`), não o da "Documentação Atual (Produção)". O governo reporta **um erro por vez, em ordem de código**: por isso leia a tabela de regras (Anexo I, aba RN) em vez de só ir pelos erros. Resumo do que `nfse/dps.py` já faz:

| Regra | Exigência |
|---|---|
| E1229 | XML com `<?xml version="1.0" encoding="UTF-8"?>` na frente (entra depois de assinar) |
| E1235 | Ordem do esquema de teste (20/10/2026): `finNFSe` (=0) depois de `tpEmit`; `xDescServ` por último em `cServ`; `pAliq` depois de `tpRetISSQN`; `totTrib` obrigatório |
| E0116 | IM do prestador obrigatória quando o município a registrou no CNC |
| E0617 | Não optante do Simples com município ativo **não** manda `pAliq` (o governo calcula) |
| E0713 / E0712 | Não optante não manda `indTotTrib` nem `pTotTribSN`: manda `vTotTrib` (zeros no teste; nota real: o contador define). ME/EPP não manda `indTotTrib` |
| E0855 | **IBS/CBS obrigatório com competência a partir de 01/10/2026.** Hospedagem (09.01, NBS 1.0303.11.00): `cIndOp 030101`, `cClassTrib 200048`, CST 200 (3 primeiros dígitos), `gIBSCBS` vazio |
| E0207 / E0190 | CPF e CNPJ do tomador **precisam existir** no cadastro da Receita (mesmo no teste). Tomador é opcional (leiaute 0-1) |
| E0121 / E0162 | Prestador emitente não manda `xNome`; não optante não manda `regApTribSN` |
| Cancelamento | Autor em `CNPJAutor`; sem `nPedRegEvento`; motivos: 1 erro na emissão, 2 serviço não prestado, 9 outros |

## Tabela de erros

| Sinal | Quer dizer | O que fazer |
|---|---|---|
| Falha antes de qualquer HTTP (handshake/SSL) | O governo nem viu o pedido | Certificado sem "Autenticação do Cliente", cadeia ICP-Brasil não instalada, relógio errado, proxy/antivírus no HTTPS |
| HTTP 403 | Certificado recusado | Vencido/revogado, CNPJ sem cadastro no Emissor Nacional, cadeia incompleta |
| HTTP 400 + lista de erros | Dado ou XML recusado | Ler `Codigo` e `Descricao`; achar a regra no Anexo I; corrigir o **dado**; não repetir às cegas |
| HTTP 404 em consulta | Não existe | Normal (ainda não foi emitido) |
| HTTP 500 | Erro do governo | **Não reenviar.** Consultar pelo Id da DPS |
| `AmbienteProibido` | A trava barrou | Não é defeito: algo tentou sair da produção restrita (a mensagem mostra o corpo da resposta) |
| "Esse Id de DPS JÁ virou nota" | Proteção contra duplicidade | Mude `n_dps` ou use `consultar` |
| E2210 a E2214 (ADN) | Certificado inválido, revogado, cadeia, expirado, LCR | Ver certificado e rede |
| `RECUSADO: CNPJ do certificado diferente` | Hotel errado | Usar o certificado do hotel que consta no DPS |

## Mapa dos arquivos

| Arquivo | Para quê |
|---|---|
| `trava.py` | Só produção restrita (endereço, `tpAmb`, resposta) |
| `certificado.py` | Abrir `.pfx`, CNPJ, validade, finalidade |
| `assinatura.py` | XMLDSIG enveloped, SHA-256/SHA-1, conferência |
| `dps.py` | Montar DPS e pedido de cancelamento; validar contra o XSD |
| `cliente.py` | HTTP com certificado, repetição só em consulta, declaração UTF-8, sem redirecionamento |
| `validacao.py` | CPF, CNPJ (inclui alfanumérico), dinheiro, datas, Id da DPS |
| `primeiro_teste.py` | O roteiro acima |
| `tela.py` + `tela/index.html` | Tela de conferência em `http://127.0.0.1:8770` (`python -m nfse.tela`): campos da nota, CEP automático, Ctrl+V com OCR, XML e XSD. Só confere; não envia nada |
| `exemplo_dados_teste.json` | Dados inventados para a emissão |

## O que ainda não está fechado

- Consultar, cancelar e DANFSe: não testados.
- `vTotTrib` zerado: só vale para teste; nota real precisa do valor definido pelo contador.
- Consumo e estacionamento dentro da nota (P-01/P-22/P-24/P-26): o programa **não decide**; a descrição vem pronta e é conferida por gente.
- Conferir ISSQN (5%) e IBS/CBS calculados pelo governo com o contador antes de qualquer nota real.
- Para produção real: certificado A1 de cada hotel, decisão registrada para mexer na trava, e a ligação com a fonte dos pedidos (hoje inexistente neste projeto).
