// Onde cada bloco, quadro e ligação fica no mapa (em px do "mundo", antes do zoom). Mesma grade do mapa de 28/10/2026.
export const W = 240, H = 92;
const X = (k) => 60 + k * 470;
const Y = (r) => 60 + r * 150;

function porta(n, lado, desvio = 0) {
  if (lado === "r") return { x: n.x + W, y: n.y + H / 2 + desvio, dx: 1, dy: 0 };
  if (lado === "l") return { x: n.x, y: n.y + H / 2 + desvio, dx: -1, dy: 0 };
  if (lado === "t") return { x: n.x + W / 2 + desvio, y: n.y, dx: 0, dy: -1 };
  return { x: n.x + W / 2 + desvio, y: n.y + H, dx: 0, dy: 1 };
}

// Quadros que entram no primeiro enquadramento: o fluxo principal (1 a 10) e a leitura da Gerência.
const PRINCIPAIS = new Set(["f1", "f2", "f3", "f4", "f5", "f6", "f7", "f8", "f9", "f10", "f11"]);

export function montarGeometria(dados) {
  const nos = dados.N.map((n) => ({ ...n, x: X(n.k), y: Y(n.r) }));
  const porId = Object.fromEntries(nos.map((n) => [n.id, n]));
  let maxX = 0, maxY = 0;
  for (const n of nos) { maxX = Math.max(maxX, n.x + W); maxY = Math.max(maxY, n.y + H); }
  for (const n of dados.NOTAS) { maxX = Math.max(maxX, n.x + 310); maxY = Math.max(maxY, n.y + 130); }

  const quadros = dados.FR.map((fr) => {
    const membros = fr.m.map((id) => porId[id]).filter(Boolean);
    const pad = 34, topo = 58;
    const x0 = Math.min(...membros.map((n) => n.x)) - pad, y0 = Math.min(...membros.map((n) => n.y)) - topo;
    const x1 = Math.max(...membros.map((n) => n.x + W)) + pad, y1 = Math.max(...membros.map((n) => n.y + H)) + pad;
    return { ...fr, caixa: { x: x0, y: y0, w: x1 - x0, h: y1 - y0 } };
  });
  let principal = null;
  for (const q of quadros) {
    if (!PRINCIPAIS.has(q.id)) continue;
    const b = q.caixa, u = principal || b;
    const x0 = Math.min(u.x, b.x), y0 = Math.min(u.y, b.y);
    principal = { x: x0, y: y0, w: Math.max(u.x + u.w, b.x + b.w) - x0, h: Math.max(u.y + u.h, b.y + b.h) - y0 };
  }

  const prod = new Set(dados.PROD);
  const portas = {};
  // ligação: [de, para, caminho, texto, lado de saída, lado de entrada, desvio saída, desvio entrada, duas pontas]
  const ligacoes = dados.E.map((e, i) => {
    const a = porId[e[0]], b = porId[e[1]], ls = e[4] || "r", le = e[5] || "l";
    const p0 = porta(a, ls, e[6]), p1 = porta(b, le, e[7]);
    const dist = Math.hypot(p1.x - p0.x, p1.y - p0.y);
    const k = ls === le ? 50 : Math.max(50, Math.min(dist * 0.45, 230));
    const c1 = { x: p0.x + p0.dx * k, y: p0.y + p0.dy * k }, c2 = { x: p1.x + p1.dx * k, y: p1.y + p1.dy * k };
    if (!e[6] && !e[7]) { portas[`${e[0]}:${ls}`] = [e[0], ls]; portas[`${e[1]}:${le}`] = [e[1], le]; }
    return {
      i, de: e[0], para: e[1], f: e[2], texto: e[3], duas: !!e[8], prod: prod.has(`${e[0]}>${e[1]}`),
      d: `M${p0.x} ${p0.y} C${c1.x} ${c1.y} ${c2.x} ${c2.y} ${p1.x} ${p1.y}`,
      meio: { x: (p0.x + 3 * c1.x + 3 * c2.x + p1.x) / 8, y: (p0.y + 3 * c1.y + 3 * c2.y + p1.y) / 8 },   // ponto da curva em t = 0,5
      comp: dist * 1.15,
    };
  });
  const portasDe = {};
  for (const [id, lado] of Object.values(portas)) (portasDe[id] ||= []).push(lado);

  // o caminho da produção (onde o mapa abre): a caixa dos blocos que ele toca
  const naProducao = new Set(ligacoes.filter((l) => l.prod).flatMap((l) => [l.de, l.para]));
  const np = nos.filter((n) => naProducao.has(n.id));
  const producao = np.length ? (() => {
    const x0 = Math.min(...np.map((n) => n.x)) - 40, y0 = Math.min(...np.map((n) => n.y)) - 40;
    return { x: x0, y: y0, w: Math.max(...np.map((n) => n.x + W)) + 40 - x0, h: Math.max(...np.map((n) => n.y + H)) + 40 - y0 };
  })() : principal;

  return { nos, porId, quadros, ligacoes, portasDe, principal, producao, tudo:{ x: 20, y: 10, w: maxX + 60, h: maxY + 60 }, largura: maxX + 80, altura: maxY + 80 };
}

// Quais ligações e blocos acendem: o bloco escolhido (e quem ele toca) ou um caminho; nada escolhido = tudo aceso.
export function destaque(geo, selecionado, caminho) {
  const ligadas = new Set(), nosAtivos = new Set();
  for (const l of geo.ligacoes) {
    const on = selecionado ? (l.de === selecionado || l.para === selecionado) : caminho ? (caminho === "prod" ? l.prod : l.f === caminho) : false;
    if (on) { ligadas.add(l.i); nosAtivos.add(l.de); nosAtivos.add(l.para); }
  }
  if (selecionado) nosAtivos.add(selecionado);
  return { ligadas, nosAtivos, filtro: !!(selecionado || caminho) };
}
