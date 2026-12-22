// A lista de pedidos separada por hotel: de qual agente e de qual região é cada um, e em que ordem aparecem (a da Caixa de entrada).
// Puro (sem React) para poder testar.
import { pcsNaOrdem } from "../../dados/caixas.js";
import { semAcento } from "../../dados/formulario.js";
import { hotelDoPedido } from "./hoteis.js";
import { so } from "./regras.js";
import { andamento } from "./secoes.js";

const UFS = { Norte: "AC AP AM PA RO RR TO", Nordeste: "AL BA CE MA PB PE PI RN SE", "Centro-Oeste": "DF GO MT MS", Sudeste: "ES MG RJ SP", Sul: "PR RS SC" };
const REGIOES = Object.keys(UFS);
const SEM = "?";   // no filtro: hotel sem agente (ou sem região) conhecido

// "Florianópolis / SC" -> "Sul"
export function regiaoDe(municipio) {
  const uf = /\/\s*([a-z]{2})\s*$/i.exec(String(municipio || ""))?.[1].toUpperCase();
  return (uf && REGIOES.find((r) => UFS[r].split(" ").includes(uf))) || "";
}

const chaveDoEmail = (t) => String(t || "").trim().toLowerCase();

// Os hotéis do projeto de NFS-e com agente e região, na ordem da Caixa de entrada: o agente é o do PC que tem a caixa aberta; sem caixa
// aberta, o do cadastro (Cadastro_Hoteis). Hotel sem agente conhecido vai para o fim, nunca some.
export function hoteisNaOrdem(hoteis, estado) {
  const cadastro = estado?.hoteis || [], agentes = [], agenteDaCaixa = new Map();
  const entra = (a) => { if (a && !agentes.includes(a)) agentes.push(a); };
  pcsNaOrdem(estado?.pcs, estado?.pc).forEach((p) => {
    entra(p.agente);
    p.contas_lista.forEach((c) => { if (!agenteDaCaixa.has(chaveDoEmail(c))) agenteDaCaixa.set(chaveDoEmail(c), p.agente || ""); });
  });
  const prontos = (hoteis || []).map((h) => {
    const caixa = chaveDoEmail(h.email);
    const dele = (caixa && cadastro.find((x) => chaveDoEmail(x.email) === caixa)) || cadastro.find((x) => semAcento(x.hotel) === semAcento(h.nome));
    return { hotel: { ...h, agente: agenteDaCaixa.get(caixa) || dele?.agente || h.agente || "", regiao: regiaoDe(h.municipio) }, nome: String(dele?.hotel || h.nome || "") };
  });
  [...new Set(prontos.map((x) => x.hotel.agente))].sort((a, b) => a.localeCompare(b, "pt")).forEach(entra);
  const lugar = (x) => (x.hotel.agente ? agentes.indexOf(x.hotel.agente) : agentes.length);
  return prontos.sort((a, b) => lugar(a) - lugar(b) || a.nome.localeCompare(b.nome, "pt")).map((x) => x.hotel);
}

// O que ainda espera nota: os pedidos do formulário e as notas começadas à mão, menos o que já saiu inteiro e o que foi descartado.
// A lista e o número da aba de baixo saem daqui: os dois dizem sempre o mesmo. e = a loja (loja.js).
export const semFormulario = (p) => p.origem === "manual";
export function naFila(e) {
  const aMao = Object.entries(e.rascunhos).filter(([k, r]) => k.startsWith("manual:") && r.pedido).map(([, r]) => {
    const f = r.secoes?.[0]?.form || {};
    return { ...r.pedido, nome: f.tomador_nome || "Nota sem nome", doc: f.tomador_doc || "", checkin: f.checkin || "", checkout: f.checkout || "" };
  });
  return [...aMao, ...(e.pendentes || [])].filter((p) => !andamento(p, e).completo && !e.escondidas.includes(p.chave));
}

// [{ hotel, pedidos }] na ordem dos hotéis; pedido de hotel que o projeto não conhece aparece no fim.
export function porHotel(pedidos, hoteis) {
  const grupos = new Map(hoteis.map((h) => [h.id, { hotel: h, pedidos: [] }]));
  pedidos.forEach((p) => {
    const id = hotelDoPedido(p);
    if (!grupos.has(id)) grupos.set(id, { hotel: { id, nome: p.hotel_nome || id, agente: "", regiao: "" }, pedidos: [] });
    grupos.get(id).pedidos.push(p);
  });
  return [...grupos.values()].filter((g) => g.pedidos.length);
}

// Muitos pedidos: hotéis inteiros até passar do limite; o resto fica atrás de "Mostrar mais".
export function cortarPorHotel(grupos, limite, tudo) {
  let n = 0;
  const cabem = tudo ? grupos : grupos.filter((g) => { const cabe = n < limite; n += g.pedidos.length; return cabe; });
  return { grupos: cabem, resta: grupos.slice(cabem.length).reduce((s, g) => s + g.pedidos.length, 0) };
}

// Opções dos filtros "agente" e "regiao", com quantos pedidos cada um tem. contagem: { [hotel_id]: { n } }
const TODOS = { agente: ["Todos os agentes", "Sem agente"], regiao: ["Todas as regiões", "Sem região"] };
export function opcoesDe(campo, hoteis, contagem = {}) {
  const soma = new Map();
  hoteis.forEach((h) => { const v = h[campo] || SEM; soma.set(v, (soma.get(v) || 0) + (contagem[h.id]?.n || 0)); });
  const nomes = campo === "regiao" ? REGIOES.filter((r) => soma.has(r)) : [...soma.keys()].filter((v) => v !== SEM);
  const [todos, nenhum] = TODOS[campo];
  return [["", todos], ...nomes.map((v) => [v, `${v} (${soma.get(v)})`]), ...(soma.has(SEM) ? [[SEM, `${nenhum} (${soma.get(SEM)})`]] : [])];
}
export const noFiltro = (h, { agente, regiao }) => (!agente || (h.agente || SEM) === agente) && (!regiao || (h.regiao || SEM) === regiao);

// "Diárias, consumo e estacionamento"; resposta que não marca item nenhum aparece como o hóspede escreveu.
const NOMES_ITENS = { diarias: "diárias", consumo: "consumo", estacionamento: "estacionamento" };
export function itensPorExtenso(p) {
  const nomes = Object.keys(NOMES_ITENS).filter((i) => p?.itens?.[i]).map((i) => NOMES_ITENS[i]);
  if (!nomes.length) return String(p?.informacoes || "").trim() || "Não respondeu";
  const texto = nomes.length > 1 ? `${nomes.slice(0, -1).join(", ")} e ${nomes.at(-1)}` : nomes[0];
  return texto[0].toUpperCase() + texto.slice(1);
}

// O hóspede da reserva é quem recebe a nota? Nome e documento têm de bater: quando o documento de quem recebe não veio, o servidor repete o do
// hóspede da reserva, então documento igual, sozinho, não basta (e o nome dele é o que acha a reserva).
export const mesmaPessoa = (p) => (!p.doc_titular || so(p.doc_titular) === so(p.doc)) && (!p.titular || semAcento(p.titular) === semAcento(p.nome));

// O carimbo vem da planilha como está escrito lá (mês/dia ou dia/mês, hora com um ou dois dígitos); o dia certo é "data" (AAAA-MM-DD).
const diaDe = (p) => p.data || /^\d{4}-\d{2}-\d{2}/.exec(p.carimbo || "")?.[0] || "";
function horaDe(p) {
  const [, h, m, s = "00"] = /(\d{1,2}):(\d{2})(?::(\d{2}))?/.exec(p.carimbo || "") || [];
  return h ? `${h.padStart(2, "0")}:${m}:${s}` : "";
}
export const momentoDoPedido = (p) => `${diaDe(p)} ${horaDe(p)}`;   // para pôr a lista em ordem

// { data: "2026-12-22", carimbo: "12/22/2026 7:17:00" } -> "Hoje, 07:17"
export function quandoPediu(p, hoje) {
  const dia = diaDe(p || {});
  if (!dia) return String(p?.carimbo || "");
  const ontem = new Date(new Date(`${hoje}T12:00`).getTime() - 864e5).toLocaleDateString("sv-SE");
  const nome = dia === hoje ? "Hoje" : dia === ontem ? "Ontem" : dia.split("-").reverse().slice(0, 2).join("/");
  return [nome, horaDe(p).slice(0, 5)].filter(Boolean).join(", ");
}
