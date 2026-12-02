// Contas do Mail Analytics na tela da Gerência: porcentagens, "contra a semana passada" e as frases de duas linhas. Só funções puras (testáveis).
import { dataBR } from "./gerencia.js";

const DIAS = ["domingo", "segunda-feira", "terça-feira", "quarta-feira", "quinta-feira", "sexta-feira", "sábado"];
export const nomeDoDia = (iso) => (iso ? DIAS[new Date(`${iso}T12:00:00`).getDay()] : "");
export const dataCompleta = (iso) => (iso ? `${nomeDoDia(iso).replace(/^./, (c) => c.toUpperCase())}, ${dataBR(iso)}/${iso.slice(0, 4)}` : "");

// parte de todo em %, sem casa decimal; null quando não há todo (nunca "0%" de uma conta que não existe)
export const pct = (parte, todo) => (todo > 0 ? Math.round((parte / todo) * 100) : null);

// as três taxas que contam a história do dia
export function taxas(t = {}) {
  return [
    { chave: "resposta", nome: "Respondidos", ajuda: "E-mails enviados para cada 100 recebidos", valor: pct(t.enviados || 0, t.recebidos || 0) },
    { chave: "nf", nome: "Viraram NF", ajuda: "NF emitidas para cada 100 e-mails recebidos", valor: pct(t.nfs || 0, t.recebidos || 0) },
    { chave: "troca", nome: "Substituídas ou canceladas", ajuda: "De cada 100 NF emitidas, quantas foram trocadas ou canceladas", valor: pct(t.subst_canc || 0, t.nfs || 0) },
  ];
}

// o que o dia teve de diferente, em frases curtas (no máximo 4): maior agente, maior hotel, comparação e quem ainda não gravou
export function frases({ total = {}, antes = {}, agentes = [], hoteis = [], atrasados = [], comparaCom = "o dia anterior" }) {
  const f = [];
  const nfs = total.nfs || 0;
  if (antes.nfs) {
    const d = nfs - antes.nfs;
    f.push(d === 0 ? `Mesmo total de NF que ${comparaCom} (${nfs}).` : `${nfs} NF emitidas: ${Math.abs(d)} a ${d > 0 ? "mais" : "menos"} que ${comparaCom} (${Math.round((Math.abs(d) / antes.nfs) * 100)}%).`);
  } else f.push(`${nfs} NF emitidas${antes.recebidos || antes.enviados ? "" : ", sem período anterior para comparar"}.`);
  const topo = [...agentes].sort((a, b) => (b.nfs || 0) - (a.nfs || 0))[0];
  if (topo && topo.nfs > 0 && nfs > 0) f.push(`${topo.nome} emitiu ${pct(topo.nfs, nfs)}% das NF (${topo.nfs} de ${nfs}).`);
  const hotel = [...hoteis].sort((a, b) => (b.recebidos || 0) - (a.recebidos || 0))[0];
  if (hotel && hotel.recebidos > 0 && total.recebidos) f.push(`${hotel.hotel} foi o hotel com mais e-mails: ${hotel.recebidos} (${pct(hotel.recebidos, total.recebidos)}% do total).`);
  if (total.subst_canc) f.push(`${total.subst_canc} NF substituída${total.subst_canc > 1 ? "s" : ""} ou cancelada${total.subst_canc > 1 ? "s" : ""}.`);
  if (atrasados.length) f.push(`O Mail Analytics ainda não gravou este dia para ${atrasados.join(", ")}.`);
  return f.slice(0, 4);
}

// agente sem nenhum dia gravado no período: "sem dados", e não uma fileira de zeros que parece "não fez nada"
export const semDados = (a) => !a.dias;
