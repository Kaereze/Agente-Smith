// A pré-visualização da NFS-e: os blocos e rótulos do DANFSe (nfse/danfse.py, no projeto de NFS-e), montados da DPS que vai
// ser enviada. O que o governo só cria na emissão (número, chave, QR Code, data) não é inventado: fica escrito que vem
// depois. Nome, endereço e alíquota do hotel são os que o governo escreveu na última nota emitida (base.ultima_nota).
import { brl, dataBR, formatarDoc, so } from "./regras.js";
import { campo, codigoDoServico, dentro, nbsPontuado } from "./previa.js";

const SIMPLES = { 1: "Não optante", 2: "Optante - Microempreendedor Individual (MEI)", 3: "Optante - Microempresa ou Empresa de Pequeno Porte (ME/EPP)" };
const REGIME = { 1: "Regime de apuração dos tributos federais e municipal pelo SN", 2: "Tributos federais pelo SN e ISSQN por fora do SN",
  3: "Tributos federais e municipal por fora do SN" };
const TRIBUTACAO = { 1: "Operação Tributável", 2: "Imunidade", 3: "Exportação de Serviço", 4: "Não Incidência" };
const RETENCAO = { 1: "Não Retido", 2: "Retido pelo Tomador", 3: "Retido pelo Intermediário" };

const ibge = (n) => (so(n).length === 7 ? `${n.slice(0, 2)}.${n.slice(2)}` : n || "-");
const cep = (v) => { const n = so(v); return n.length === 8 ? `${n.slice(0, 2)}.${n.slice(2, 5)}-${n.slice(5)}` : v || "-"; };
const telefone = (v) => { const n = so(v); return n.length >= 10 ? `(${n.slice(0, 2)}) ${n.slice(2, -4)}-${n.slice(-4)}` : v || "-"; };
const porcento = (v) => (v === "" || !Number.isFinite(Number(v)) ? "-" : `${Number(v).toFixed(2).replace(".", ",")} %`);
const tem = (v) => (v && v !== "-" ? v : "");

// Uma célula: rótulo, valor, quantas colunas ocupa e o tipo ("depois" = o governo preenche na emissão).
const c = (rotulo, valor, colunas = 1, tipo = "") => ({ rotulo, valor: valor || "-", colunas, tipo });
const depois = (rotulo, valor = "gerado na emissão", colunas = 1) => c(rotulo, valor, colunas, "depois");
const titulo = (texto) => ({ rotulo: texto, valor: "", colunas: 1, tipo: "titulo" });

export function notaPrevista(xml, base, cidadeDoTomador = "") {
  const prest = dentro(xml, "prest"), toma = dentro(xml, "toma"), end = dentro(toma, "end"), trib = dentro(xml, "trib");
  const cnpj = campo(prest, "CNPJ"), codigo = campo(xml, "cTribNac"), valor = Number(campo(xml, "vServ"));
  const hotel = base.ultima_nota && base.ultima_nota.cnpj === cnpj ? base.ultima_nota : null;
  const tipoIss = campo(trib, "tribISSQN"), retencao = campo(trib, "tpRetISSQN"), temIbs = !!dentro(xml, "IBSCBS");
  // a alíquota é do município e do código do serviço: só serve a da última nota se o código for o mesmo
  const aliquota = hotel && hotel.cod_trib_nac === codigo && tipoIss === "1" ? Number(hotel.aliq_issqn) || 0 : 0;
  const doCadastro = (rotulo, valorDoHotel, colunas = 1) => (hotel ? c(rotulo, valorDoHotel, colunas) : depois(rotulo, "preenchido pelo governo na emissão", colunas));
  const naNota = (rotulo, valorPrevisto) => (aliquota ? c(rotulo, valorPrevisto, 1, "previsto") : depois(rotulo, "calculado na emissão"));
  const local = `${base.municipio} / -`;

  const identificacao = [
    [depois("CHAVE DE ACESSO DA NFS-e", "gerada pelo governo na emissão", 3)],
    [depois("NÚMERO DA NFS-e"), c("COMPETÊNCIA DA NFS-e", dataBR(campo(xml, "dCompet"))), depois("DATA E HORA DA EMISSÃO DA NFS-e")],
    [c("NÚMERO DA DPS", campo(xml, "nDPS"), 1, "previsto"), c("SÉRIE DA DPS", campo(xml, "serie")), depois("DATA E HORA DA EMISSÃO DA DPS", "na hora do envio")],
    [c("EMITENTE DA NFS-e", "Prestador"), c("SITUAÇÃO DA NFS-e", "Ainda não emitida", 1, "alerta"),
      c("FINALIDADE", campo(xml, "finNFSe") === "0" ? "NFS-e regular" : "-")],
  ];

  const blocos = [{ linhas: [
    [titulo("PRESTADOR / FORNECEDOR"), c("CNPJ / CPF / NIF", formatarDoc(cnpj)),
      c("Indicador Municipal (Inscrição)", tem(hotel?.im) || campo(prest, "IM")), c("Telefone", campo(prest, "fone") ? telefone(campo(prest, "fone")) : hotel?.fone)],
    [doCadastro("Nome / Nome Empresarial", hotel?.nome, 2), c("Município / Sigla UF", tem(hotel?.mun) || base.municipio),
      c("Código IBGE / CEP", tem(hotel?.ibge_cep) || `${ibge(campo(xml, "cLocEmi"))} / -`)],
    [doCadastro("Endereço", hotel?.end, 2), doCadastro("E-mail", hotel?.email, 2)],
    [c("Simples Nacional na Data de Competência", SIMPLES[campo(prest, "opSimpNac")], 2),
      c("Regime de Apuração Tributária pelo SN", REGIME[campo(prest, "regApTribSN")], 2)],
  ] }];

  if (toma) {
    const cmun = campo(end, "cMun");
    blocos.push({ linhas: [
      [titulo("TOMADOR / ADQUIRENTE"), c("CNPJ / CPF / NIF", formatarDoc(campo(toma, "CPF") || campo(toma, "CNPJ"))),
        c("Indicador Municipal (Inscrição)", "-"), c("Telefone", "-")],
      [c("Nome / Nome Empresarial", campo(toma, "xNome"), 2), c("Município / Sigla UF", cmun ? cidadeDoTomador || `IBGE ${cmun}` : "-"),
        c("Código IBGE / CEP", cmun ? `${ibge(cmun)} / ${cep(campo(end, "CEP"))}` : "-")],
      [c("Endereço", ["xLgr", "nro", "xCpl", "xBairro"].map((n) => campo(end, n)).filter(Boolean).join(", "), 2), c("E-mail", "-", 2)],
    ] });
  } else blocos.push({ aviso: "TOMADOR/ADQUIRENTE DA OPERAÇÃO NÃO IDENTIFICADO NA NFS-e" });

  blocos.push({ aviso: temIbs && campo(xml, "indDest") === "0" ? "O DESTINATÁRIO É O PRÓPRIO TOMADOR/ADQUIRENTE DA OPERAÇÃO" : "DESTINATÁRIO DA OPERAÇÃO NÃO IDENTIFICADO NA NFS-e" });
  blocos.push({ aviso: "INTERMEDIÁRIO DA OPERAÇÃO NÃO IDENTIFICADO NA NFS-e" });

  const nomeDoServico = hotel && hotel.cod_trib_nac === codigo ? tem(hotel.x_trib_nac) : "";
  blocos.push({ linhas: [
    [titulo("SERVIÇO PRESTADO"), c("Código de Tributação Nacional/Municipal", `${codigoDoServico(codigo)} / ${campo(xml, "cTribMun") || "-"}`),
      c("Código da NBS", nbsPontuado(campo(xml, "cNBS"))), c("Local da Prestação / Sigla UF / País", local)],
    ...(nomeDoServico ? [[c("", nomeDoServico, 4)]] : []),
    [c("Descrição do Serviço", campo(xml, "xDescServ"), 4)],
  ] });

  blocos.push({ linhas: [
    [titulo("TRIBUTAÇÃO MUNICIPAL (ISSQN)"), c("Tipo de Tributação do ISSQN", TRIBUTACAO[tipoIss]),
      c("Município / Sigla UF / País de Incidência do ISSQN", local, 2)],
    [naNota("BC ISSQN", brl(valor)), naNota("Alíquota Aplicada", porcento(aliquota)), c("Retenção do ISSQN", RETENCAO[retencao]),
      naNota("ISSQN Apurado", brl(Math.round(valor * aliquota) / 100))],
  ] });

  blocos.push({ linhas: [
    [titulo("TRIBUTAÇÃO FEDERAL (EXCETO CBS)"), c("IRRF", "-"), c("Contribuição Previdenciária - Retida", "-"), c("Contribuições Sociais - Retidas", "-")],
    [c("PIS - Débito Apuração Própria", "-"), c("COFINS - Débito Apuração Própria", "-"), c("Descrição Contrib. Sociais - Retidas", "-", 2)],
  ] });
  blocos.push({ aviso: temIbs ? "TRIBUTAÇÃO IBS/CBS: CALCULADA PELO GOVERNO NA EMISSÃO" : "TRIBUTAÇÃO IBS/CBS: SEM VALORES NESTA NOTA" });

  const liquido = retencao === "1" ? c("VALOR LÍQUIDO DA NFS-e", brl(valor)) : depois("VALOR LÍQUIDO DA NFS-e", "calculado na emissão");
  blocos.push({ linhas: [
    [titulo("VALOR TOTAL DA NFS-e"), c("VALOR DA OPERAÇÃO / SERVIÇO", brl(valor)), c("Desconto Incondicionado", "-"), c("Desconto Condicionado", "-")],
    [c("Total das Retenções (ISSQN / Federais)", "-"), liquido,
      temIbs ? depois("Total do IBS/CBS", "calculado na emissão") : c("Total do IBS/CBS", brl(0)),
      temIbs || retencao !== "1" ? depois("VALOR LÍQUIDO DA NFS-e + IBS/CBS", "calculado na emissão")
        : c("VALOR LÍQUIDO DA NFS-e + IBS/CBS", brl(valor), 1, "total")],
  ] });

  const totais = (nomes, escrever) => (nomes.some((n) => campo(trib, n))
    ? `Federais: ${escrever(campo(trib, nomes[0]))}; Estaduais: ${escrever(campo(trib, nomes[1]))}; Municipais: ${escrever(campo(trib, nomes[2]))};` : "");
  const aproximados = totais(["pTotTribFed", "pTotTribEst", "pTotTribMun"], porcento)
    || totais(["vTotTribFed", "vTotTribEst", "vTotTribMun"], (v) => brl(Number(v)))
    || (campo(trib, "pTotTribSN") ? `Simples Nacional: ${porcento(campo(trib, "pTotTribSN"))};` : "");

  return {
    municipio: base.municipio.replace(" / ", " - "),
    ambiente: campo(xml, "tpAmb") === "1" ? "Produção" : "Produção restrita (teste)", tpAmb: campo(xml, "tpAmb") || "2",
    identificacao, blocos,
    informacoes: aproximados ? `Totais aproximados dos Tributos cfe. Lei n° 12.741/2012: ${aproximados}` : "-",
    comUltimaNota: !!hotel,
  };
}
