// "+3 (20%)" contra o período anterior, na cor do sentido: sobe verde, desce âmbar, igual cinza. Sem período anterior: traço.
import { variacao } from "../dados/gerencia.js";

export default function Variacao({ agora, antes }) {
  const v = variacao(agora || 0, antes || 0);
  if (!v) return <span className="variacao-sem" title="sem período anterior para comparar">—</span>;
  return <span className={`variacao-texto ${v.igual ? "igual" : v.sobe ? "sobe" : "desce"}`}>{v.texto}</span>;
}
