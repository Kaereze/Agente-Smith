// Mini-gráfico de linha (sem eixos) para dentro dos cartões de número: mostra para onde o número andou nos últimos dias.
// O último ponto vem destacado; a linha desenha ao abrir a tela. valores = lista de números.
export default function Sparkline({ valores, cor = "var(--verde)", ligado, rotulo }) {
  const L = 120, A = 34, m = 4;
  const topo = Math.max(1, ...valores);
  const x = (i) => m + (i * (L - 2 * m)) / Math.max(1, valores.length - 1);
  const y = (v) => A - m - (v / topo) * (A - 2 * m);
  const d = valores.map((v, i) => `${i ? "L" : "M"}${x(i).toFixed(1)} ${y(v).toFixed(1)}`).join(" ");
  const u = valores.length - 1;
  return (
    <svg className={`sparkline${ligado ? " ligado" : ""}`} viewBox={`0 0 ${L} ${A}`} role="img" aria-label={rotulo || `Últimos ${valores.length} dias: ${valores.join(", ")}`}>
      <path className="sparkline-area" d={`${d} L${x(u)} ${A - m} L${x(0)} ${A - m} Z`} style={{ fill: cor }} />
      <path className="sparkline-linha" d={d} style={{ stroke: cor }} pathLength="1" />
      <circle cx={x(u)} cy={y(valores[u] || 0)} r="3.2" style={{ fill: cor }} />
    </svg>
  );
}
