// Contas pequenas da Gerência, para as duas abas (Resumo e Mail Analytics).
export const dataBR = (d) => (d ? `${d.slice(8, 10)}/${d.slice(5, 7)}` : "");

// agora contra antes: { texto, sobe, igual } ou null quando não há período anterior para comparar
export function variacao(agora, antes) {
  if (!antes) return null;
  const d = agora - antes;
  return { texto: d === 0 ? "igual" : `${d > 0 ? "+" : "−"}${Math.abs(d)} (${Math.round((Math.abs(d) / antes) * 100)}%)`, sobe: d > 0, igual: d === 0 };
}

// o dia mais novo que o Mail Analytics já gravou, e se está atrasado (mais de 2 dias antes de hoje)
export function frescorDoDado(ultimoDia, hoje = new Date()) {
  if (!ultimoDia) return { texto: "sem dados", atrasado: true };
  const dias = Math.round((new Date(hoje.toDateString()) - new Date(`${ultimoDia}T00:00:00`)) / 864e5);
  return { texto: `até ${dataBR(ultimoDia)}`, atrasado: dias > 2 };
}
