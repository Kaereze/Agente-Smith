# APIs da NFS-e Nacional (produção), baixadas em 10/12/2026 13:44

## sefin_v2_1.02
Fonte: https://sefin.nfse.gov.br/v2//swagger/docs/v1
Título: API NFS-e - Sefin Nacional · versão v1

Base: /v2/

- `GET /DANFSe`: Este serviço foi movido para https://adn.producaorestrita.nfse.gov.br/danfse/docs/index.html
- `GET /ParametrosMunicipais`: Este serviço foi movido para https://adn.producaorestrita.nfse.gov.br/parametrizacao/docs/index.html
- `POST /decisao-judicial/nfse`: Recepção de NFSe gerada de acordo com a decisão judicial.
- `GET /dps/{id}`: Retorna a chave de acesso da NFS-e a partir do identificador do DPS.
- `HEAD /dps/{id}`: Verifica se uma NFS-e foi emitida a partir do Id do DPS
- `POST /nfse`: Recepciona a DPS e Gera a NFS-e de forma síncrona.
- `GET /nfse/{chaveAcesso}`: Retorna a NFS-e a partir da consulta pela chave de acesso correspondente (50 posições).
- `POST /nfse/{chaveAcesso}/eventos`: Recepciona o Pedido de Registro de Evento e gera o Evento de forma síncrona
- `GET /nfse/{chaveAcesso}/eventos/{tipoEvento}/{numSeqEvento}`: Consulta eventos por chave de acesso, tipo de evento e número sequencial do evento

## sefin_v1_1.01
Fonte: https://sefin.nfse.gov.br/SefinNacional//swagger/docs/v1
Título: API NFS-e - Sefin Nacional · versão v1

Base: /SefinNacional/

- `GET /DANFSe`: Este serviço foi movido para https://adn.producaorestrita.nfse.gov.br/danfse/docs/index.html
- `GET /ParametrosMunicipais`: Este serviço foi movido para https://adn.producaorestrita.nfse.gov.br/parametrizacao/docs/index.html
- `POST /decisao-judicial/nfse`: Recepção de NFSe gerada de acordo com a decisão judicial.
- `GET /dps/{id}`: Retorna a chave de acesso da NFS-e a partir do identificador do DPS.
- `HEAD /dps/{id}`: Verifica se uma NFS-e foi emitida a partir do Id do DPS
- `POST /nfse`: Recepciona a DPS e Gera a NFS-e de forma síncrona.
- `GET /nfse/{chaveAcesso}`: Retorna a NFS-e a partir da consulta pela chave de acesso correspondente (50 posições).
- `POST /nfse/{chaveAcesso}/eventos`: Recepciona o Pedido de Registro de Evento e gera o Evento de forma síncrona
- `GET /nfse/{chaveAcesso}/eventos/{tipoEvento}/{numSeqEvento}`: Consulta eventos por chave de acesso, tipo de evento e número sequencial do evento

## adn_v2_1.02
Fonte: https://adn.nfse.gov.br/v2/adn/swagger/v2/swagger.json
Título: API NFS-e - ADN Recepção · versão v2

Base: /v2

- `POST /DFe`: Recepciona um lote de Documentos

## adn_contribuintes_1.01
Fonte: https://adn.nfse.gov.br/contribuintes/swagger/v1/swagger.json
Título: API NFS-e - ADN Contribuinte · versão v1

- `GET /DFe/PrimeiroNSU/{data}`: Retorna o primeiro NSU gerado para o contribuinte na data informada.
- `GET /DFe/{NSU}`: Retorna documentos fiscais de serviço a partir do NSU informado (exclusive)
- `GET /NFSe/{ChaveAcesso}/Eventos`: Retorna os Documentos Fiscais de Serviço do tipo Evento vinculados à chave de acesso informada

## adn_parametrizacao
Fonte: https://adn.nfse.gov.br/parametrizacao/swagger/v1/swagger.json
Título: API NFS-e - ADN Parâmetros Municipais · versão v1

Base: /parametrizacao

- `POST /{codigoMunicipio}/beneficiomunicipal/{idManut}`: Alteração de parâmetros de benefícios municipais
- `GET /{codigoMunicipio}/convenio`: Consulta convênios municipais
- `POST /{codigoMunicipio}/regimes_especiais/{idManut}`: Alteração parâmetros regimes especiais
- `POST /{codigoMunicipio}/retencoes/excecoes/{idManut}`: Alteração de parâmetros para exceções às regras de retenção municipais
- `POST /{codigoMunicipio}/retencoes/{idManut}`: Alteração de parametros de retenções municipais
- `GET /{codigoMunicipio}/{codigoServico}/historicoaliquotas`: Consulta histórico de alíquotas
- `GET /{codigoMunicipio}/{codigoServico}/{competencia}/aliquota`: Consulta alíquotas
- `GET /{codigoMunicipio}/{codigoServico}/{competencia}/regimes_especiais`: Consulta regimes especiais
- `GET /{codigoMunicipio}/{competencia}/retencoes`: Consulta retenções município
- `GET /{codigoMunicipio}/{competencia}/retencoes/excecoes`: Consulta regras para exceção às retenções município
- `GET /{codigoMunicipio}/{competencia}/servicos`: Consulta de serviços parametrizados por data de competência
- `GET /{codigoMunicipio}/{numeroBeneficio}/{competencia}/beneficio`: Consulta benefício municipal
