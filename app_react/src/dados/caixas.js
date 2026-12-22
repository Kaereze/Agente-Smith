// A ordem e o nome das caixas dos hotéis, num lugar só: a Caixa de entrada (telas/correio/Pastas.jsx) e a aba Notas fiscais
// (telas/notas/organizar.js) mostram os hotéis na mesma ordem.
export const nomeDaCaixa = (c, hoteis) => (hoteis || []).filter((h) => h.email === c).map((h) => h.hotel).join(" / ")
  || String(c).split("@")[1]?.replace(/^(redeandrade|hotel)/, "").replace(/(hotel)?\.com(\.br)?$/, "").toUpperCase() || c;

// PC sem caixa de hotel (o de casa) não entra. Este PC vem primeiro; os outros, pelo nome do agente.
export const pcsNaOrdem = (pcs, estePc) => [...(pcs || [])].filter((p) => (p.contas_lista || []).length)
  .sort((a, b) => (a.pc === estePc ? -1 : b.pc === estePc ? 1 : String(a.agente).localeCompare(String(b.agente), "pt")));
