// Lista de hotéis na lateral dos Pendentes: busca, fixados, quem tem pedido primeiro (e quem pede atenção antes de todos).
// Puro (sem React) para poder testar. Para 100+ hotéis: só aparece quem tem pedido; os outros ficam atrás de um botão.
import { filtrarHoteis } from "./hoteis.js";

export const LIMITE_PEDIDOS = 30;   // pedidos mostrados de uma vez; o resto vem em "Mostrar mais"

const zero = { n: 0, prontas: 0, aten: 0 };

// contagem: { [hotel_id]: { n, prontas, aten } }. Devolve a lista de linhas da lateral, na ordem em que aparecem.
export function organizarLateral({ hoteis = [], contagem = {}, fixados = [], busca = "", mostrarOutros = false }) {
  const de = (h) => contagem[h.id] || zero;
  const porNome = (a, b) => String(a.nome || "").localeCompare(String(b.nome || ""), "pt-BR");
  const porPedido = (a, b) => de(b).aten - de(a).aten || de(b).n - de(a).n || porNome(a, b);
  const linha = (h) => ({ tipo: "hotel", hotel: h, ...de(h), fixado: fixados.includes(h.id) });
  if (String(busca || "").trim()) {   // procurando: só o que bate, em uma lista só (fixados e pedidos primeiro)
    const achados = filtrarHoteis(hoteis, busca).sort((a, b) => Number(fixados.includes(b.id)) - Number(fixados.includes(a.id)) || porPedido(a, b));
    return achados.length ? achados.map(linha) : [{ tipo: "nada" }];
  }
  const fix = hoteis.filter((h) => fixados.includes(h.id)).sort(porNome);
  const resto = hoteis.filter((h) => !fixados.includes(h.id));
  const com = resto.filter((h) => de(h).n > 0).sort(porPedido);
  const sem = resto.filter((h) => de(h).n === 0).sort(porNome);
  const itens = [];
  if (fix.length) itens.push({ tipo: "titulo", texto: "Fixados" }, ...fix.map(linha));
  if (com.length) itens.push({ tipo: "titulo", texto: "Com pedidos" }, ...com.map(linha));
  if (sem.length) {
    if (mostrarOutros) itens.push({ tipo: "titulo", texto: "Sem pedidos" }, ...sem.map(linha));
    itens.push({ tipo: "mais", n: sem.length, aberto: mostrarOutros });
  }
  return itens;
}

// Soma do que há em todos os hotéis (a linha "Todos os hotéis").
export const totalDe = (contagem) => Object.values(contagem).reduce((t, c) => ({ n: t.n + c.n, prontas: t.prontas + c.prontas, aten: t.aten + c.aten }), { ...zero });

// Mostra só os primeiros "limite"; o resto fica atrás de "Mostrar mais".
export const cortar = (itens, limite, tudo) => (tudo || itens.length <= limite ? { itens, resta: 0 } : { itens: itens.slice(0, limite), resta: itens.length - limite });

// Fixados do Painel (por PC): o Cecomtur vem fixado de fábrica.
const CHAVE = "painel.notas.fixados.v1";
export function lerFixados(armazem) {
  try { const v = JSON.parse(armazem?.getItem(CHAVE) || "null"); if (Array.isArray(v)) return v.filter((x) => typeof x === "string"); } catch { /* sem arquivo bom: usa o padrão */ }
  return ["cecomtur"];
}
export function gravarFixados(armazem, ids) { try { armazem?.setItem(CHAVE, JSON.stringify(ids)); } catch { /* cheio ou bloqueado: vale só nesta aba */ } }
