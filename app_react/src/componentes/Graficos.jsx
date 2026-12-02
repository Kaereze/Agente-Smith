// Gráficos do Painel (linhas, rosca, barras, anel). Todos animam ao abrir a tela e respondem ao mouse e ao teclado:
// passar o mouse (ou as setas) num dia mostra o resultado daquele dia; passar numa fatia da rosca a destaca. Texto para leitor de tela em todos.
import { useRef, useState } from "react";
import Conta from "./Conta.jsx";
import "./Graficos.css";

const nomeDoDia = (d) => {
  const t = new Date(`${d}T12:00:00`);
  if (Number.isNaN(+t)) return d;
  const f = t.toLocaleDateString("pt-BR", { weekday: "long", day: "2-digit", month: "2-digit" });
  return f.charAt(0).toUpperCase() + f.slice(1);
};

export function GraficoLinhas({ dias, series, ligado, maximo, rotuloFinal = "Hoje", unidade = "pedido" }) {
  const L = 640, A = 220, esq = 30, dir = 40, cima = 12, baixo = 28;
  const [foco, setFoco] = useState(null);   // índice do dia em destaque (mouse ou teclado)
  const caixa = useRef(null);
  const topo = Math.max(10, Math.ceil(((maximo ?? Math.max(...series.flatMap((s) => s.valores))) || 10) / 10) * 10);
  const x = (i) => esq + (i * (L - esq - dir)) / Math.max(1, dias.length - 1);
  const y = (v) => cima + (1 - v / topo) * (A - cima - baixo);
  const caminho = (vs) => vs.map((v, i) => `${i ? "L" : "M"}${x(i).toFixed(1)} ${y(v).toFixed(1)}`).join(" ");
  const ultimo = dias.length - 1;
  const passo = Math.ceil(dias.length / 8);   // período longo (mês): um nome de dia a cada tanto, para não amontoar
  const marcas = [0, topo / 2, topo];
  const descricao = series.map((s) => `${s.nome}: ${s.valores.join(", ")}`).join("; ");

  const diaDoPonteiro = (ev) => {
    const r = caixa.current.getBoundingClientRect();
    const vx = ((ev.clientX - r.left) / r.width) * L;
    return Math.max(0, Math.min(ultimo, Math.round(((vx - esq) / (L - esq - dir)) * ultimo)));
  };
  const tecla = (ev) => {
    if (ev.key === "ArrowLeft" || ev.key === "ArrowRight") {
      ev.preventDefault();
      setFoco((f) => Math.max(0, Math.min(ultimo, (f ?? (ev.key === "ArrowLeft" ? ultimo + 1 : -1)) + (ev.key === "ArrowLeft" ? -1 : 1))));
    } else if (ev.key === "Escape") setFoco(null);
  };
  const primeira = series[0], anterior = foco > 0 && primeira ? primeira.valores[foco - 1] : null;
  const dif = foco != null && anterior != null ? primeira.valores[foco] - anterior : null;

  return (
    <div className="grafico-caixa" ref={caixa} onPointerMove={(ev) => setFoco(diaDoPonteiro(ev))} onPointerLeave={() => setFoco(null)}>
      <svg className={`grafico-linhas${ligado ? " ligado" : ""}${foco != null ? " com-foco" : ""}`} viewBox={`0 0 ${L} ${A}`} role="img" aria-label={descricao}
        tabIndex={0} onKeyDown={tecla} onBlur={() => setFoco(null)}>
        {marcas.map((v) => (
          <g key={v}><line x1={esq} x2={L - dir} y1={y(v)} y2={y(v)} className="grade" /><text x={esq - 8} y={y(v) + 4} textAnchor="end">{v}</text></g>
        ))}
        {primeira && <path className="area" d={`${caminho(primeira.valores)} L${x(ultimo)} ${y(0)} L${x(0)} ${y(0)} Z`} style={{ fill: primeira.cor }} />}
        {foco != null && <line className="guia" x1={x(foco)} x2={x(foco)} y1={cima} y2={A - baixo} />}
        {series.map((s, k) => <path key={s.nome} className="serie" d={caminho(s.valores)} style={{ stroke: s.cor, transitionDelay: `${k * .2}s` }} />)}
        {dias.map((d, i) => (i === ultimo || (i % passo === 0 && ultimo - i >= passo)) && (
          <text key={d} x={x(i)} y={A - 6} textAnchor="middle" className={i === foco ? "foco" : i === ultimo && rotuloFinal ? "hoje" : ""}>{i === ultimo && rotuloFinal ? rotuloFinal : d.slice(8, 10) + "/" + d.slice(5, 7)}</text>
        ))}
        {ligado && series.map((s) => s.valores.map((v, i) => (
          <circle key={`${s.nome}${i}`} className={`ponto${i === foco ? " foco" : ""}`} cx={x(i)} cy={y(v)} r={i === foco ? 6.5 : i === ultimo ? 5 : 3.2}
            style={{ fill: s.cor, "--k": i }} />
        )))}
        {ligado && foco == null && series.map((s) => (
          <text key={s.nome + "v"} x={x(ultimo) + 9} y={y(s.valores[ultimo]) + 4} className="valor">{s.valores[ultimo]}</text>
        ))}
      </svg>
      {foco != null && (
        <div className={`grafico-dica${foco > ultimo / 2 ? " esquerda" : ""}`} style={{ left: `${(x(foco) / L) * 100}%` }} role="status">
          <b>{foco === ultimo && rotuloFinal ? rotuloFinal : nomeDoDia(dias[foco])}</b>
          {series.map((s) => <span key={s.nome}><i style={{ background: s.cor }} />{s.nome}<strong>{s.valores[foco]}</strong></span>)}
          {dif != null && <small className={dif > 0 ? "sobe" : dif < 0 ? "desce" : ""}>{dif === 0 ? "Igual ao dia anterior" : `${Math.abs(dif)} ${unidade}${Math.abs(dif) > 1 ? "s" : ""} a ${dif > 0 ? "mais" : "menos"} que no dia anterior`}</small>}
        </div>
      )}
    </div>
  );
}

// foco = nome da fatia em destaque (ou null); aoFocar(nome|null) deixa a lista ao lado acompanhar o mouse.
export function Rosca({ partes, ligado, rotulo, foco = null, aoFocar }) {
  const total = partes.reduce((s, p) => s + p.total, 0);
  const r = 60, c = 2 * Math.PI * r;
  let acumulado = 0;
  const atual = partes.find((p) => p.nome === foco);
  return (
    <div className="rosca">
      <svg width="150" height="150" viewBox="0 0 150 150" role="img" aria-label={`${total} ${rotulo}, ${partes.map((p) => `${p.total} ${p.nome}`).join(", ")}`}>
        <circle cx="75" cy="75" r={r} className="trilha-rosca" />
        {partes.filter((p) => p.total).map((p) => {
          const tam = (p.total / total) * c - (partes.length > 1 ? 3 : 0);
          const el = (
            <circle key={p.nome} cx="75" cy="75" r={r} className={`fatia${foco === p.nome ? " foco" : foco ? " fraca" : ""}`}
              style={{ stroke: p.cor, strokeDasharray: `${ligado ? tam : 0} ${c}`, strokeDashoffset: -acumulado }}
              onPointerEnter={() => aoFocar?.(p.nome)} onPointerLeave={() => aoFocar?.(null)} />
          );
          acumulado += (p.total / total) * c;
          return el;
        })}
      </svg>
      <div className="rosca-meio">
        {atual ? <><b key={atual.nome} className="troca">{atual.total}</b><small>{atual.nome}</small></> : <><b><Conta valor={total} /></b><small>{rotulo}</small></>}
      </div>
    </div>
  );
}

// atraso: cada barra começa um pouco depois da anterior (ms)
export function Barra({ parte, todo, ligado, atraso = 0 }) {
  return <div className="barra"><span style={{ width: ligado && todo ? `${(parte / todo) * 100}%` : 0, transitionDelay: `${atraso}ms` }} /></div>;
}

export function Anel({ porcento, ligado, rotulo }) {
  const r = 56, c = 2 * Math.PI * r;
  return (
    <div className={`anel${porcento >= 100 ? " cheio" : ""}`}>
      <svg width="140" height="140" viewBox="0 0 140 140" role="img" aria-label={`${porcento}% ${rotulo}`}>
        <circle cx="70" cy="70" r={r} className="trilha-anel" />
        <circle cx="70" cy="70" r={r} className="anel-cheio" style={{ strokeDasharray: c, strokeDashoffset: ligado ? c * (1 - porcento / 100) : c }} />
      </svg>
      <div className="rosca-meio"><b><Conta valor={porcento} sufixo="%" /></b><small>{rotulo}</small></div>
    </div>
  );
}
