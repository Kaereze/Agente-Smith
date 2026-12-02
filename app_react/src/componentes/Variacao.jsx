// "▲ +3 (20%)" contra o período anterior, na cor do bom/ruim (e com a seta, para não depender só da cor): bom verde, ruim âmbar, igual cinza. Sem período anterior: traço.
import { variacao } from "../dados/gerencia.js";

export default function Variacao({ agora, antes, ruim = false, contra = "" }) {
  const v = variacao(agora || 0, antes || 0);
  if (!v) return <span className="variacao-sem" title="sem período anterior para comparar">—</span>;
  const bom = ruim ? !v.sobe : v.sobe;   // para o que é ruim subir (cancelamentos), subir é âmbar e descer é verde
  return <span className={`variacao-texto ${v.igual ? "igual" : bom ? "sobe" : "desce"}`}>{v.sobe ? "▲" : v.igual ? "＝" : "▼"} {v.texto}{contra && <small> {contra}</small>}</span>;
}
