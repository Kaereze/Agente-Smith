// Estado ao vivo dos agentes (vem de /api/agentes, src/painel/agentes_smith.py). Quem o Painel ainda não consegue medir
// aparece como "sem sinal ao vivo", nunca com um estado inventado (regra P2).
export const NOMES = { ok: "Em dia", atencao: "Atenção", parado: "Parado", desligado: "PC desligado", semdado: "Sem sinal ao vivo" };
export const TIPO = { ok: "verde", atencao: "ambar", parado: "vermelho", desligado: "cinza", semdado: "cinza" };
export const ICONE = { ok: "check", atencao: "alerta", parado: "fechar", desligado: "desligar", semdado: null };
const PESO = { semdado: -1, ok: 0, desligado: 0, atencao: 2, parado: 3 };

// ag = [[id, nome, ritmo, onde], …] (mapa.json, campo AG) · dados = resposta de /api/agentes (ou null)
export function montarAgentes(ag, dados) {
  const vivo = {};
  for (const [id, nome, cada, onde] of ag || []) {
    const s = dados?.agentes ? dados.agentes[id] : null;
    vivo[id] = { id, nome, cada, onde, pcs: s?.length ? s
      : [{ pc: onde === "4 PCs" ? "Todos os PCs" : onde, est: "semdado", texto: "O Painel ainda não recebe sinal ao vivo deste agente." }] };
  }
  return vivo;
}

// O pior estado entre os PCs e uma frase curta.
export function agregado(a) {
  let pior = "semdado";
  for (const x of a.pcs) if (PESO[x.est] > PESO[pior]) pior = x.est;
  let resumo;
  if (pior === "ok") {
    const fora = a.pcs.filter((x) => x.est === "desligado").map((x) => x.pc);
    resumo = a.pcs.length > 1
      ? `Em dia em ${a.pcs.length - fora.length} de ${a.pcs.length} PCs${fora.length ? ` (${fora.join(", ")} desligado)` : ""}. ${a.cada}.`
      : a.pcs[0].texto;
  } else if (pior === "semdado") resumo = a.pcs[0].texto;
  else resumo = a.pcs.filter((x) => x.est !== "ok" && x.est !== "semdado").map((x) => `${x.pc}: ${x.texto}`).join(" · ");
  return { est: pior, resumo };
}

export function contar(vivo) {
  const c = { ok: 0, atencao: 0, parado: 0, desligado: 0, semdado: 0 };
  for (const a of Object.values(vivo)) c[agregado(a).est]++;
  return c;
}

// A frase de cima da tela.
export function fraseResumo(vivo, resposta, falhou) {
  if (!resposta) return falhou ? "Não consegui ler o estado dos PCs agora." : "Lendo o estado dos PCs…";
  const c = contar(vivo), com = c.ok + c.atencao + c.parado + c.desligado;
  const ligados = `${resposta.pcs_ligados} de ${resposta.pcs_total} PCs ligados.`;
  const sem = c.semdado ? ` ${c.semdado} ainda sem sinal ao vivo.` : "";
  if (c.atencao + c.parado === 0) return `${com ? `Tudo em dia: ${com} agentes com sinal ao vivo.` : "Nenhum agente com sinal ao vivo."}${sem} ${ligados}`;
  const partes = [];
  if (c.parado) partes.push(`${c.parado} ${c.parado > 1 ? "estão parados" : "está parado"}`);
  if (c.atencao) partes.push(`${c.atencao} ${c.atencao > 1 ? "pedem" : "pede"} atenção`);
  return `${partes.join(" e ")}.${sem} ${ligados}`;
}

const ORDEM = { parado: 0, atencao: 1, ok: 2, desligado: 3, semdado: 4 };
export function ordenados(vivo) {
  return Object.values(vivo).map((a) => ({ ...a, g: agregado(a) }))
    .sort((x, y) => ORDEM[x.g.est] - ORDEM[y.g.est] || x.nome.localeCompare(y.nome, "pt"));
}
