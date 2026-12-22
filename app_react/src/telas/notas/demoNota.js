// Demonstração: o que a tela de emissão responderia, com os dados inventados de demo.js. Monta a mesma nota (o XML) que o projeto de NFS-e
// monta na conferência, para dar para ver a tela inteira em casa. Nada sai do computador e nada é emitido.
import { BASE_DEMO, reservaDemo } from "./demo.js";
import { brl, contas, dataBR, descricaoDoRascunho, linhasDaNota, seloDoDoc, so, virgula } from "./regras.js";

const iso = (volta) => new Date(Date.now() - volta * 864e5).toLocaleDateString("sv-SE");
const escapa = (t) => String(t).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
const tag = (nome, valor) => (valor === "" || valor === null || valor === undefined ? "" : `<${nome}>${escapa(valor)}</${nome}>`);

function contaDaReserva(r) {
  const diarias = r.diaria * r.noites;
  return { diarias, total: diarias + r.consumo + r.estacionamento };
}

function lerReserva({ texto }) {
  const r = reservaDemo(/demo-\d+/.exec(texto || "")?.[0]), { diarias, total } = contaDaReserva(r);
  return {
    referencia: `${r.nome} - ${r.estada}`, estada: r.estada, nome: r.nome, hospede: r.nome, cpf: r.doc, checkin: iso(r.volta + r.noites), checkout: iso(r.volta),
    diarias: String(r.noites), apartamentos: "1", valor_diaria: r.diaria.toFixed(2), valor_consumo: r.consumo.toFixed(2), valor_estacionamento: r.estacionamento.toFixed(2),
    valor_despesas: "0.00", valor_total_diarias: diarias.toFixed(2), valor_total: total.toFixed(2), pagamento: total.toFixed(2), alerta_pagamento: "", avisos: [],
    conferido: [`diárias batem com o rodapé da reserva: ${brl(diarias)}`, `pagamento conferido: ${brl(total)} (cartão)`],
  };
}

function conferir(corpo) {
  const h = BASE_DEMO.hoteis.find((x) => x.id === (corpo.hotel || "cecomtur"));
  const valor = (campo) => (corpo[campo] ? virgula(corpo[campo]) : "");
  const c = contas({
    checkin: dataBR(corpo.checkin), checkout: dataBR(corpo.checkout), diarias: so(corpo.diarias), apartamentos: corpo.apartamentos, valor_total_diarias: corpo.valor_total_diarias,
    valor_diaria: valor("valor_diaria"), valor_consumo: valor("valor_consumo"), valor_estacionamento: valor("valor_estacionamento"), valor_despesas: valor("valor_despesas"), valor_pet: "", valor_grupo: "",
    inc: { diarias: !!corpo.valor_diaria, consumo: !!corpo.valor_consumo, estacionamento: !!corpo.valor_estacionamento, despesas: !!corpo.valor_despesas },
  });
  const descricao = corpo.descricao_manual || descricaoDoRascunho(linhasDaNota(c).join("\n")), doc = so(corpo.tomador_doc), selo = seloDoDoc(doc);
  const resumo = { perfil: h.perfil, hotel: h.id, valor: c.total.toFixed(2), descricao, n_dps: "1042", avisos: [] };
  const problemas = [selo && !selo.ok && "o CPF/CNPJ de quem recebe a nota não confere", !(c.total > 0) && "o valor da nota está zerado", doc && !corpo.tomador_nome.trim() && "falta o nome de quem recebe a nota"].filter(Boolean);
  if (problemas.length) return { ok: false, problemas, erros_xsd: [], ...resumo };
  const endereco = so(corpo.tomador_cep) ? `<end><endNac>${tag("cMun", corpo.tomador_cmun)}${tag("CEP", so(corpo.tomador_cep))}</endNac>${tag("xLgr", corpo.tomador_logradouro)}${tag("nro", corpo.tomador_numero)}${tag("xCpl", corpo.tomador_complemento)}${tag("xBairro", corpo.tomador_bairro)}</end>` : "";
  const toma = doc ? `<toma>${tag(doc.length === 14 ? "CNPJ" : "CPF", doc)}${tag("xNome", corpo.tomador_nome.trim())}${endereco}</toma>` : "";
  const tributos = h.p_tot_trib_sn ? tag("pTotTribSN", h.p_tot_trib_sn) : `<pTotTrib>${tag("pTotTribFed", h.p_tot_trib[0])}${tag("pTotTribEst", h.p_tot_trib[1])}${tag("pTotTribMun", h.p_tot_trib[2])}</pTotTrib>`;
  const xml = `<DPS versao="demonstracao"><infDPS>${tag("tpAmb", "2")}${tag("serie", h.serie)}${tag("nDPS", resumo.n_dps)}${tag("dCompet", iso(0))}${tag("tpEmit", "1")}${tag("finNFSe", "0")}${tag("cLocEmi", h.cod_municipio)}`
    + `<prest>${tag("CNPJ", h.prestador_cnpj)}${tag("fone", h.prestador_fone)}<regTrib>${tag("opSimpNac", h.p_tot_trib_sn ? "3" : "1")}${h.p_tot_trib_sn ? tag("regApTribSN", "1") : ""}${tag("regEspTrib", "0")}</regTrib></prest>${toma}`
    + `<serv><locPrest>${tag("cLocPrestacao", h.cod_municipio)}</locPrest><cServ>${tag("cTribNac", h.cod_trib_nac)}${tag("cNBS", h.nbs)}${tag("xDescServ", descricao)}</cServ></serv>`
    + `<valores><vServPrest>${tag("vServ", resumo.valor)}</vServPrest><trib><tribMun>${tag("tribISSQN", "1")}${tag("tpRetISSQN", "1")}</tribMun><totTrib>${tributos}</totTrib></trib></valores></infDPS></DPS>`;
  return { ok: true, problemas: [], erros_xsd: [], xml, ...resumo };
}

function historico() {
  const nota = (i, volta, hora, id, tomador, documento, valor, situacao) => {
    const h = BASE_DEMO.hoteis.find((x) => x.id === id);
    return { emitida_em: `${iso(volta)}T${hora}:00`, n_nfse: situacao === "consultar" ? "" : String(3100 + i), n_dps: String(1030 + i), tomador, documento, valor, situacao, descricao: "",
      chave: `000000000${h.prestador_cnpj}${String(i).padStart(27, "0")}`, id_dps: "", pdf: situacao === "emitida" };
  };
  return [
    nota(9, 0, "06:31", "cecomtur", "DANIEL MODELO REIS", "52998224725", "578,00", "emitida"), nota(8, 0, "06:12", "bahia", "PATRÍCIA TESTE AMORIM", "12345678909", "1.020,00", "emitida"),
    nota(7, 1, "17:48", "mirante", "COMÉRCIO FICTÍCIO LTDA", "11222333000181", "1.525,00", "emitida"), nota(6, 1, "16:20", "coimbra", "ARTUR EXEMPLO DIAS", "01234567890", "690,00", "cancelada"),
    nota(5, 1, "15:02", "aracaju", "RENATA DEMO VIEIRA", "98765432100", "370,00", "emitida"),
  ];
}

export function respostaDemo(caminho, corpo) {
  if (caminho.includes("historico")) return { notas: historico() };
  if (caminho.includes("ler_reserva")) return lerReserva(corpo);
  if (caminho.includes("conferir")) return conferir(corpo);
  return {};
}

// O print que o João colaria: um desenho do quadro da reserva, com os dados inventados do pedido aberto.
export function printDeExemplo(pedido) {
  const r = reservaDemo(pedido?.chave), { diarias, total } = contaDaReserva(r);
  const linha = (y, nome, valor) => `<text x="40" y="${y}">${escapa(nome)}</text><text x="860" y="${y}" text-anchor="end">${escapa(valor)}</text>`;
  const barra = (y, nome) => `<rect x="24" y="${y}" width="852" height="30" fill="#c9c9c9"/><text x="40" y="${y + 21}" font-weight="700">${nome}</text>`;
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 560" width="900" height="560" font-family="Arial, sans-serif" font-size="17" fill="#1c1c1c"><title>${escapa(pedido?.chave || "")}</title>`
    + `<rect width="900" height="560" fill="#fff"/><text x="40" y="52" font-size="22" font-weight="700">ESTADA Nº ${r.estada}</text><text x="860" y="52" text-anchor="end" fill="#8a1f16" font-weight="700">EXEMPLO INVENTADO</text>`
    + linha(98, "Hóspede", r.nome) + linha(128, "CPF", r.doc) + linha(158, "Entrada", dataBR(iso(r.volta + r.noites))) + linha(188, "Saída", dataBR(iso(r.volta)))
    + barra(214, "DIÁRIAS") + linha(272, `${r.noites} x ${brl(r.diaria)}`, brl(diarias)) + barra(300, "CONSUMOS") + linha(358, "Restaurante e frigobar", brl(r.consumo)) + linha(388, "Estacionamento", brl(r.estacionamento))
    + barra(416, "CRÉDITOS") + linha(474, "Cartão", brl(total)) + `<text x="40" y="528" font-size="20" font-weight="700">TOTAL</text><text x="860" y="528" font-size="20" font-weight="700" text-anchor="end">${escapa(brl(total))}</text></svg>`;
  return new File([svg], "print-de-exemplo.svg", { type: "image/svg+xml" });
}

// No lugar do leitor de verdade: qualquer imagem colada na demonstração é lida como o print do pedido aberto.
export async function lerPrintDemo(pedido, avisar) {
  for (const p of [0.35, 0.7, 1]) { avisar({ etapa: "Lendo o print…", progresso: p }); await new Promise((ok) => setTimeout(ok, 260)); }
  return { texto: `Print de exemplo (inventado) ${pedido?.chave || ""}`, confianca: 96 };
}
