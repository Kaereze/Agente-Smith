// Histórico agrupado por estada (prompt, 3.8b regra 8): notas do mesmo hotel e da mesma estada viram um grupo "Estada 000123 · 2 notas · R$ 600,00".
// A estada vem do nome guardado quando a nota saiu ("NF 3110 - TITULAR - 410159"). Nota sem estada, ou sozinha na estada, fica como linha comum.
import { cnpjDaNota, valorDaNota } from "./regras.js";

export function estadaDoNome(nome) {
  const p = String(nome || "").split(" - ");
  const ultima = p.at(-1).trim();
  return p.length >= 3 && /^\d{3,12}$/.test(ultima) ? ultima : "";
}

const centavos = (n) => Math.round((valorDaNota(n) || 0) * 100);

// notas: do histórico (ordem do histórico); envios: { chave: { nome } }; bate(n): a nota entra na busca? (sem busca: sempre)
// -> [{ tipo: "nota", nota } | { tipo: "grupo", chave, estada, notas, total (centavos, só emitidas), canceladas }]
export function agruparPorEstada(notas, envios = {}, bate = () => true) {
  const grupos = new Map();
  const itens = [];
  for (const n of notas) {
    const estada = estadaDoNome(envios[n.chave]?.nome);
    if (!estada) { itens.push({ tipo: "nota", nota: n }); continue; }
    const k = `${cnpjDaNota(n)}|${estada}`;
    if (!grupos.has(k)) { grupos.set(k, { tipo: "grupo", chave: `g|${k}`, estada, notas: [] }); itens.push(grupos.get(k)); }
    grupos.get(k).notas.push(n);
  }
  return itens.flatMap((it) => {
    if (it.tipo === "grupo" && it.notas.length < 2) return bate(it.notas[0]) ? [{ tipo: "nota", nota: it.notas[0] }] : [];   // sozinha na estada: linha comum
    if (it.tipo === "grupo") {
      it.total = it.notas.filter((n) => n.situacao === "emitida").reduce((a, n) => a + centavos(n), 0);
      it.canceladas = it.notas.filter((n) => n.situacao === "cancelada").length;
    }
    const alguma = it.tipo === "grupo" ? it.notas.some(bate) : bate(it.nota);   // achou uma nota do grupo: mostra o grupo inteiro
    return alguma ? [it] : [];
  });
}
