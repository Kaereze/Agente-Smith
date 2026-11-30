// Divisor entre as colunas da Caixa de entrada (30/11/2026, pedido do João: arrastar para dar mais espaço ao e-mail).
// Como no Outlook: arrastar muda a largura, dois cliques voltam ao normal, as setas ← → mexem pelo teclado. A largura
// fica guardada neste PC. Cada coluna tem mínimo e máximo, e o e-mail aberto nunca fica estreito demais.
import { useRef } from "react";

export const LARGURAS = { pastas: { padrao: 280, min: 220, max: 420 }, lista: { padrao: 370, min: 300, max: 640 } };
export const LEITURA_MIN = 460;

export function lerLarguras() {
  try {
    const l = JSON.parse(localStorage.getItem("painel.larguras") || "{}");
    const ok = (k) => (Number.isFinite(l[k]) ? Math.max(LARGURAS[k].min, Math.min(LARGURAS[k].max, l[k])) : LARGURAS[k].padrao);
    return { pastas: ok("pastas"), lista: ok("lista") };
  } catch { return { pastas: LARGURAS.pastas.padrao, lista: LARGURAS.lista.padrao }; }
}
export function guardarLarguras(l) { try { localStorage.setItem("painel.larguras", JSON.stringify(l)); } catch { /* só nesta janela */ } }

// coluna = "pastas" | "lista" · valor = largura atual · maximo() = quanto ela pode crescer sem apertar o e-mail
export default function Divisor({ coluna, valor, maximo, aoMudar, aoSoltar, rotulo }) {
  const arraste = useRef(null);
  const { min, max, padrao } = LARGURAS[coluna];
  const limitar = (v) => Math.round(Math.max(min, Math.min(Math.min(max, maximo()), v)));
  return (
    <div className={`divisor d-${coluna}`} role="separator" aria-orientation="vertical" tabIndex={0} aria-label={rotulo}
      aria-valuemin={min} aria-valuemax={max} aria-valuenow={valor}
      title="Arraste para o lado para mudar a largura · dois cliques volta ao normal"
      onPointerDown={(ev) => {
        ev.preventDefault();
        arraste.current = { x: ev.clientX, v: valor };
        ev.currentTarget.setPointerCapture(ev.pointerId);
        document.body.classList.add("arrastando-coluna");
      }}
      onPointerMove={(ev) => { if (arraste.current) aoMudar(limitar(arraste.current.v + ev.clientX - arraste.current.x)); }}
      onPointerUp={() => { if (!arraste.current) return; arraste.current = null; document.body.classList.remove("arrastando-coluna"); aoSoltar(); }}
      onPointerCancel={() => { arraste.current = null; document.body.classList.remove("arrastando-coluna"); }}
      onDoubleClick={() => { aoMudar(limitar(padrao)); aoSoltar(); }}
      onKeyDown={(ev) => {
        const passo = ev.shiftKey ? 60 : 20;
        if (ev.key === "ArrowLeft" || ev.key === "ArrowRight") { ev.preventDefault(); aoMudar(limitar(valor + (ev.key === "ArrowRight" ? passo : -passo))); aoSoltar(); }
        if (ev.key === "Home" || ev.key === "End") { ev.preventDefault(); aoMudar(limitar(ev.key === "Home" ? min : max)); aoSoltar(); }
      }}>
      <i aria-hidden="true" />
    </div>
  );
}
