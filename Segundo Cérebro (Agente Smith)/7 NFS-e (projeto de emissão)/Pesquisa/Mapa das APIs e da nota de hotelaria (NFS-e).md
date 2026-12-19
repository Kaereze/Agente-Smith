# Mapa das APIs da NFS-e Nacional e como é uma nota de hotelaria

Pesquisa de 11/12/2026. Fonte: portal oficial `gov.br/nfse` (documentação técnica), o resumo das APIs de `referencias/oficiais/apis_producao/RESUMO.md` (baixado no PC da empresa com certificado em 10/12/2026) e o Anexo I v1.02 (leiaute do DPS). Nada aqui foi inventado: o que não deu para confirmar está na seção "O que não foi possível".

## 1. As APIs

Todas as APIs do governo exigem **certificado digital (mutual TLS)**: sem ele a conexão cai antes de responder. Por isso os Swaggers só foram baixados no PC da empresa.

### Para quem emite nota (o que o hotel usa)

| API | Para que serve | Endpoints que importam |
|---|---|---|
| **Sefin Nacional** (`sefin.nfse.gov.br`; teste: `sefin.producaorestrita.nfse.gov.br`) | Emitir e consultar a NFS-e e registrar eventos | `POST /nfse` (envia o DPS e recebe a NFS-e, síncrono) · `GET /nfse/{chave}` (consulta pela chave de 50 dígitos) · `GET /dps/{id}` (chave a partir do Id da DPS) · `HEAD /dps/{id}` (a nota já foi emitida?) · `POST /nfse/{chave}/eventos` (cancelamento e outros eventos) · `GET /nfse/{chave}/eventos/{tipo}/{seq}` |
| **ADN – Contribuinte** (`adn.nfse.gov.br/contribuintes`) | Baixar os documentos fiscais do próprio CNPJ, por NSU | `GET /DFe/{NSU}` · `GET /DFe/PrimeiroNSU/{data}` · `GET /NFSe/{chave}/Eventos` |
| **ADN – Parâmetros Municipais** (`adn.nfse.gov.br/parametrizacao`) | Ver as regras do município antes de emitir | `GET /{município}/convenio` · `.../{serviço}/{competência}/aliquota` · `.../historicoaliquotas` · `.../regimes_especiais` · `.../retencoes` · `.../servicos` · `.../beneficio` |
| **Emissor Público Nacional (web e API)** | O mesmo emissor, pelo portal ou por integração. Há um manual da API de emissão por decisão administrativa/judicial | Manual em `documentacao_producao/` |

Versões: Sefin **v1.01** em `/SefinNacional` e **v1.02** em `/v2`; o esquema (XSD) v1.02 é de 08/12/2026.

### Para o município e o ADN (o hotel não usa; ficam aqui para conhecer o sistema)

| API | Quem usa | Observação |
|---|---|---|
| **ADN – Recepção v2** (`POST /DFe`) | Municípios que têm sistema próprio e mandam as notas ao Ambiente Nacional | Manual de municípios do ADN v2.0 (baixado em 11/12/2026) |
| **CNC** (Cadastro Nacional de Contribuintes) | Municípios e contribuintes | Manuais e Anexo III em `documentacao_producao/` |
| **Painel Administrativo Municipal** | Prefeituras | Guia v1.4 de 08/12/2026: não baixado, é só da prefeitura |

### O que mudou de endereço
`GET /DANFSe` e `GET /ParametrosMunicipais` do Sefin **foram movidos** para o ADN. A API do DANFSe foi suspensa em 03/08/2026: o PDF da nota precisa ser gerado pelo programa (NT-008, v1.03 baixada em 11/12/2026).

## 2. Como uma nota de hotelaria é montada

O programa monta o **DPS** (Declaração de Prestação de Serviço) e o governo devolve a **NFS-e** já com impostos calculados. Exemplo do perfil de produção (esquema 1.02), com **dados inventados** (CNPJ, CPF e nome são de exemplo):

```xml
<DPS xmlns="http://www.sped.fazenda.gov.br/nfse" versao="1.02">
  <infDPS Id="DPS420540721122233300018170000000000000003060">
    <tpAmb>1</tpAmb>                          <!-- 1 = produção, 2 = teste -->
    <dhEmi>2026-12-10T09:53:00-03:00</dhEmi>  <!-- data e hora de emissão, com fuso -->
    <verAplic>PAINEL-NFSE-0.1</verAplic>
    <serie>70000</serie><nDPS>3060</nDPS>     <!-- série e número da DPS (o Id é montado com eles) -->
    <dCompet>2026-12-10</dCompet>             <!-- competência = dia do fato gerador (a prestação) -->
    <tpEmit>1</tpEmit>                        <!-- 1 = emitida pelo prestador (o hotel) -->
    <finNFSe>0</finNFSe>                      <!-- 0 = NFS-e regular -->
    <cLocEmi>4205407</cLocEmi>                <!-- código IBGE do município emissor -->
    <prest>
      <CNPJ>11222333000181</CNPJ><fone>1199999999</fone>
      <regTrib><opSimpNac>1</opSimpNac>       <!-- 1 = não optante pelo Simples; 2 = MEI; 3 = ME/EPP -->
               <regEspTrib>0</regEspTrib></regTrib>   <!-- 0 = nenhum regime especial -->
    </prest>
    <toma><CPF>11144477735</CPF><xNome>HOSPEDE FICTICIO DE TESTE</xNome></toma>  <!-- hóspede; o grupo é opcional -->
    <indDest>0</indDest>                      <!-- 0 = o destinatário é o próprio tomador -->
    <serv>
      <locPrest><cLocPrestacao>4205407</cLocPrestacao></locPrest>   <!-- onde o serviço foi prestado -->
      <cServ>
        <cTribNac>090101</cTribNac>           <!-- item 09.01 da LC 116 (hospedagem), tabela nacional -->
        <cNBS>103031100</cNBS>                <!-- NBS 1.0303.11.00 (serviço de hospedagem) -->
        <xDescServ>DATA DE CHECK-IN : 08/12/2026 DATA DE CHECK-OUT : 09/12/2026 QUANTIDADE DE DIÁRIAS : 1 VALOR DA DIARIA: R$ 143,05 VALOR DO CONSUMO: R$ 13,80</xDescServ>
      </cServ>
    </serv>
    <valores>
      <vServPrest><vServ>156.85</vServ></vServPrest>      <!-- total da nota -->
      <trib>
        <tribMun><tribISSQN>1</tribISSQN>     <!-- 1 = operação tributável -->
                 <tpRetISSQN>1</tpRetISSQN></tribMun>     <!-- 1 = ISS não retido -->
        <totTrib><pTotTrib><pTotTribFed>11.33</pTotTribFed><pTotTribEst>0.00</pTotTribEst><pTotTribMun>5.00</pTotTribMun></pTotTrib></totTrib>
      </trib>
    </valores>
  </infDPS>
</DPS>
```

Cada campo foi conferido no Anexo I v1.02 (aba `6_LEIAUTE_DPS_NFS_e_1_02`). Este exemplo é o mesmo do teste `testes/test_nfse_perfil_producao.py`, que também o valida contra o XSD oficial.

**O Id da DPS** tem 45 caracteres: `DPS` + município (7) + tipo de inscrição (1) + CNPJ (14) + série (5) + número (15).

**O fluxo**
1. O programa monta o DPS e valida contra o XSD.
2. Assina o XML (XMLDSIG, SHA-256 aceito) com o certificado A1 do hotel.
3. Antes de enviar, consulta `HEAD /dps/{id}` para não duplicar.
4. `POST /nfse`: o governo responde com a NFS-e (chave de acesso de 50 dígitos, ISS e IBS/CBS calculados).
5. O programa gera o DANFSe (PDF) e registra o resultado.
6. Para cancelar: `POST /nfse/{chave}/eventos` com o pedido de registro de evento (motivo 1, 2 ou 9).

**O que muda em cada nota de hotel:** só o prestador e o município, o hóspede, as datas, o valor e a descrição. A descrição segue o padrão do portal: check-in, check-out, quantidade de diárias, valor da diária, e consumo/estacionamento/despesas quando entram.

## 3. O que mudou nos documentos (baixados em 11/12/2026)
- **Anexo I v1.02 de 10/12/2026** (leiaute do DPS de produção): comparado com o de 08/12/2026, só trocou "destdor" por "tomador" em textos. Nenhum campo, regra ou código mudou. Nada a alterar no programa.
- **NT-008 v1.03** (DANFSe): nova versão do padrão do PDF. Falta conferir se muda algo em relação à v1.02 em que o `nfse/danfse.py` se baseou.
- **Manual de municípios do ADN v2.0.**
- Três links do portal estão **quebrados** (devolvem uma página de erro, não o arquivo): NT-004 v2.00, Anexo VI v1.01.03 e o zip de XSD RTC v1.00. As NT-001 a 010 e os anexos do RTC que o projeto já tinha cobrem o assunto.

## 4. O que não foi possível
- **Baixar os Swaggers das APIs daqui.** Exigem certificado. Os do Sefin e do ADN (contribuinte, parâmetros, recepção) já estão em `referencias/oficiais/apis_producao/`. Ficaram sem especificação própria: **CNC**, **Municípios** e a API do **DANFSe**, que só dá para baixar no PC da empresa.
- **Exemplos oficiais de XML do governo.** O portal não publica nenhum. Os exemplos reais são as notas emitidas no teste (`saida_nfse_teste/nfse_emitida.xml`) e este DPS.
- **Ver notas no Emissor Nacional (web).** Exige login com certificado ou gov.br. A consulta pública por chave existe, mas precisa de uma chave real e de captcha.
- **APIs de municípios que NÃO usam o sistema nacional** (cada prefeitura com seu próprio padrão): não foram pesquisadas. Se algum hotel ficar em uma cidade assim, é um levantamento à parte.
