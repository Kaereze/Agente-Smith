// Gráfico do movimento dia a dia (opção A escolhida pelo João, 02/12/2026): linhas suaves, área em degradê, fim de semana sombreado,
// o número do último dia na ponta e uma dica junto do mouse. A legenda liga e desliga cada linha. Ocupa a largura toda do bloco.
// dias = [{ dia: "AAAA-MM-DD", recebidos, enviados, nfs }]. Setas do teclado percorrem os dias; Esc solta.
import { useEffect, useRef, useState } from "react";
import { curvaSuave, separarRotulos } from "../dados/curva.js";
import "./GraficoMovimento.css";

const SERIES = [{ k: "recebidos", nome: "E-mails recebidos", cor: "var(--linha-grafico)" }, { k: "enviados", nome: "E-mails enviados", cor: "var(--azul-texto)" },
                { k: "nfs", nome: "NF emitidas", cor: "var(--verde)" }];
const SEMANA = ["Domingo", "Segunda-feira", "Terça-feira", "Quarta-feira", "Quinta-feira", "Sexta-feira", "Sábado"];
const curto = (iso) => `${iso.slice(8, 10)}/${iso.slice(5, 7)}`;
const diaDaSemana = (iso) => new Date(`${iso}T12:00:00`).getDay();
const nomeCompleto = (iso) => `${SEMANA[diaDaSemana(iso)]}, ${curto(iso)}`;
const arredondar = (v) => Math.max(50, Math.ceil(v / 50) * 50);

export default function GraficoMovimento({ dias, ligado }) {
  const caixa = useRef(null);
  const [w, setW] = useState(640);
  const [ligadas, setLigadas] = useState({ recebidos: true, enviados: true, nfs: true });
  const [foco, setFoco] = useState(null);
  useEffect(() => {
    const el = caixa.current;
    if (!el) return undefined;
    const medir = () => setW(Math.max(280, el.clientWidth));
    medir();
    const ro = new ResizeObserver(medir);
    ro.observe(el);
    return () => ro.disconnect();
  }, []);

  const n = dias.length, ultimo = n - 1;
  const H = 320, m = { l: 40, r: 50, t: 14, b: 34 }, iw = w - m.l - m.r, ih = H - m.t - m.b;
  const ativos = SERIES.filter((s) => ligadas[s.k]);
  const topo = arredondar(Math.max(10, ...ativos.flatMap((s) => dias.map((d) => d[s.k] || 0))));
  const pas = iw / Math.max(1, n - 1);
  const x = (i) => m.l + i * pas, y = (v) => m.t + (1 - v / topo) * ih;
  const marcas = [0, topo / 3, (2 * topo) / 3, topo].map(Math.round);
  const rotulos = separarRotulos(Object.fromEntries(ativos.map((s) => [s.k, y(dias[ultimo][s.k] || 0)])));
  const passoRotulo = n > 20 ? 4 : 2;

  const mover = (ev) => {
    const r = caixa.current.getBoundingClientRect();
    setFoco(Math.max(0, Math.min(ultimo, Math.round((ev.clientX - r.left - m.l) / pas))));
  };
  const tecla = (ev) => {
    if (ev.key === "ArrowLeft" || ev.key === "ArrowRight") {
      ev.preventDefault();
      setFoco((f) => Math.max(0, Math.min(ultimo, (f ?? (ev.key === "ArrowLeft" ? n : -1)) + (ev.key === "ArrowLeft" ? -1 : 1))));
    } else if (ev.key === "Escape") setFoco(null);
  };
  const descricao = ativos.map((s) => `${s.nome}: ${dias.map((d) => d[s.k] || 0).join(", ")}`).join("; ");
  const esquerda = foco != null ? Math.min(Math.max(x(foco), 100), w - 100) : 0;

  return (
    <div className="mov">
      <div className="mov-legenda" role="group" aria-label="Mostrar ou esconder cada linha">
        {SERIES.map((s) => (
          <button key={s.k} type="button" aria-pressed={ligadas[s.k]} onClick={() => setLigadas({ ...ligadas, [s.k]: !ligadas[s.k] })}>
            <i style={{ background: s.cor }} />{s.nome}
          </button>
        ))}
      </div>
      <div className="mov-caixa" ref={caixa} onPointerMove={mover} onPointerLeave={() => setFoco(null)}>
        <svg className={`grafico-mov${ligado ? " ligado" : ""}`} viewBox={`0 0 ${w} ${H}`} role="img" aria-label={descricao} tabIndex={0} onKeyDown={tecla} onBlur={() => setFoco(null)}>
          <defs>
            {SERIES.map((s) => (
              <linearGradient key={s.k} id={`mov-${s.k}`} x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" style={{ stopColor: s.cor, stopOpacity: 0.28 }} /><stop offset="100%" style={{ stopColor: s.cor, stopOpacity: 0 }} />
              </linearGradient>
            ))}
          </defs>
          {dias.map((d, i) => {
            const dow = diaDaSemana(d.dia);
            if (dow !== 0 && dow !== 6) return null;
            const ini = Math.max(m.l, x(i) - pas / 2), fim = Math.min(m.l + iw, x(i) + pas / 2);
            return <rect key={d.dia} className="mov-fds" x={ini} width={fim - ini} y={m.t} height={ih} />;
          })}
          {marcas.map((v) => (
            <g key={v}><line className="mov-grade" x1={m.l} x2={m.l + iw} y1={y(v)} y2={y(v)} /><text x={m.l - 8} y={y(v) + 4} textAnchor="end">{v}</text></g>
          ))}
          {dias.map((d, i) => (i % passoRotulo === 0 || i === ultimo) && (
            <text key={d.dia} x={x(i)} y={H - 8} textAnchor="middle" className={i === foco ? "foco" : ""}>{curto(d.dia)}</text>
          ))}
          {ativos.map((s, k) => {
            const linha = curvaSuave(dias.map((d, i) => [x(i), y(d[s.k] || 0)]));
            return (
              <g key={s.k}>
                <path className="mov-area" d={`${linha} L${x(ultimo)} ${y(0)} L${x(0)} ${y(0)} Z`} style={{ fill: `url(#mov-${s.k})`, transitionDelay: `${0.4 + k * 0.15}s` }} />
                <path className="mov-linha" d={linha} pathLength="1" style={{ stroke: s.cor, transitionDelay: `${k * 0.18}s` }} />
                <circle className="mov-ponta" cx={x(ultimo)} cy={y(dias[ultimo][s.k] || 0)} r="4.5" style={{ fill: s.cor }} />
                {foco == null && <text className="mov-valor" x={x(ultimo) + 10} y={rotulos[s.k] + 4}>{dias[ultimo][s.k] || 0}</text>}
              </g>
            );
          })}
          {foco != null && (
            <g>
              <line className="mov-guia" x1={x(foco)} x2={x(foco)} y1={m.t} y2={m.t + ih} />
              {ativos.map((s) => <circle key={s.k} className="mov-ponto" cx={x(foco)} cy={y(dias[foco][s.k] || 0)} r="5.5" style={{ fill: s.cor }} />)}
            </g>
          )}
        </svg>
        {foco != null && (
          <div className="mov-dica" style={{ left: esquerda }} role="status">
            <b>{nomeCompleto(dias[foco].dia)}</b>
            {ativos.map((s) => <span key={s.k}><i style={{ background: s.cor }} />{s.nome}<strong>{dias[foco][s.k] || 0}</strong></span>)}
          </div>
        )}
      </div>
    </div>
  );
}
