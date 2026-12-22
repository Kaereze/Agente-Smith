// Lista de hotéis na lateral dos Pendentes: busca, fixados no alto e, por agente, quem tem pedido, na ordem que recebe (a da Caixa de
// entrada, organizar.js). Puro (sem React) para poder testar. Para 100+ hotéis: os sem pedido ficam atrás de um botão.
import { filtrarHoteis } from "./hoteis.js";

export const LIMITE_PEDIDOS = 30;   // pedidos mostrados de uma vez; o resto vem em "Mostrar mais"

const zero = { n: 0, prontas: 0, aten: 0 };

// contagem: { [hotel_id]: { n, prontas, aten } }. Devolve a lista de linhas da lateral, na ordem em que aparecem.
export function organizarLateral({ hoteis = [], contagem = {}, fixados = [], busca = "", mostrarOutros = false }) {
  const de = (h) => contagem[h.id] || zero;
  const linha = (h) => ({ tipo: "hotel", hotel: h, ...de(h), fixado: fixados.includes(h.id) });
  if (String(busca || "").trim()) {   // procurando: só o que bate, em uma lista só
    const achados = filtrarHoteis(hoteis, busca);
    return achados.length ? achados.map(linha) : [{ tipo: "nada" }];
  }
  const itens = [];
  const parte = (texto, lista) => { if (lista.length) itens.push({ tipo: "titulo", texto, n: lista.reduce((s, h) => s + de(h).n, 0) }, ...lista.map(linha)); };
  // Fixado é atalho, como os Favoritos do Outlook: aparece no alto e continua no lugar dele.
  parte("Fixados", hoteis.filter((h) => fixados.includes(h.id)));
  const com = hoteis.filter((h) => de(h).n > 0);
  const agentes = [...new Set(com.map((h) => h.agente || ""))];
  const semNenhum = agentes.every((a) => !a);
  agentes.forEach((a) => parte(a || (semNenhum ? "Com pedidos" : "Sem agente"), com.filter((h) => (h.agente || "") === a)));
  const sem = hoteis.filter((h) => de(h).n === 0 && !fixados.includes(h.id));
  if (sem.length) {
    if (mostrarOutros) parte("Sem pedidos", sem);
    itens.push({ tipo: "mais", n: sem.length, aberto: mostrarOutros });
  }
  return itens;
}

// Soma do que há em todos os hotéis (a linha "Todos os hotéis").
export const totalDe = (contagem) => Object.values(contagem).reduce((t, c) => ({ n: t.n + c.n, prontas: t.prontas + c.prontas, aten: t.aten + c.aten }), { ...zero });

// Fixados do Painel (por PC): o Cecomtur vem fixado de fábrica.
const CHAVE = "painel.notas.fixados.v1";
export function lerFixados(armazem) {
  try { const v = JSON.parse(armazem?.getItem(CHAVE) || "null"); if (Array.isArray(v)) return v.filter((x) => typeof x === "string"); } catch { /* sem arquivo bom: usa o padrão */ }
  return ["cecomtur"];
}
export function gravarFixados(armazem, ids) { try { armazem?.setItem(CHAVE, JSON.stringify(ids)); } catch { /* cheio ou bloqueado: vale só nesta aba */ } }
