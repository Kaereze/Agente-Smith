// Curva suave que passa pelos pontos sem "barriga" (monótona, Fritsch-Carlson): nunca desce abaixo de zero entre dois dias.
// pontos = [[x, y], ...] -> texto do caminho SVG.
export function curvaSuave(p) {
  const n = p.length;
  if (n < 2) return n ? `M${p[0][0]} ${p[0][1]}` : "";
  const dx = [], m = [], t = [];
  for (let i = 0; i < n - 1; i++) { dx[i] = p[i + 1][0] - p[i][0]; m[i] = (p[i + 1][1] - p[i][1]) / dx[i]; }
  t[0] = m[0]; t[n - 1] = m[n - 2];
  for (let i = 1; i < n - 1; i++) t[i] = m[i - 1] * m[i] <= 0 ? 0 : (m[i - 1] + m[i]) / 2;
  for (let i = 0; i < n - 1; i++) {
    if (m[i] === 0) { t[i] = t[i + 1] = 0; continue; }
    const a = t[i] / m[i], b = t[i + 1] / m[i], s = a * a + b * b;
    if (s > 9) { const k = 3 / Math.sqrt(s); t[i] = k * a * m[i]; t[i + 1] = k * b * m[i]; }
  }
  const f = (v) => v.toFixed(1);
  let d = `M${f(p[0][0])} ${f(p[0][1])}`;
  for (let i = 0; i < n - 1; i++) {
    d += ` C${f(p[i][0] + dx[i] / 3)} ${f(p[i][1] + (t[i] * dx[i]) / 3)} ${f(p[i + 1][0] - dx[i] / 3)} ${f(p[i + 1][1] - (t[i + 1] * dx[i]) / 3)} ${f(p[i + 1][0])} ${f(p[i + 1][1])}`;
  }
  return d;
}

// números das pontas do gráfico: nunca um em cima do outro (mínimo `folga` px entre eles). ys = {chave: y} -> {chave: y ajustado}
export function separarRotulos(ys, folga = 15) {
  const saida = {};
  let ultimo = -Infinity;
  Object.entries(ys).sort((a, b) => a[1] - b[1]).forEach(([k, y]) => { ultimo = Math.max(y, ultimo + folga); saida[k] = ultimo; });
  return saida;
}
