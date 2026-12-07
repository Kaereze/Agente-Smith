// Hora a hora do dia do relatório (pedido do João, 07/12/2026): as mesmas séries do e-mail, em colunas lado a lado, com o pico marcado.
// por_hora = { pedidos: [24], recebidos: [24], enviados: [24], nf: [24] } (o que existir). A legenda liga e desliga cada série.
// Tocar ou passar o mouse numa hora mostra os números; setas do teclado percorrem as horas. Sem dado nenhum, não se desenha.
import { useEffect, useRef, useState } from "react";
import "./GraficoMovimento.css";
import "./GraficoHoraAHora.css";

const SERIES = [{ k: "pedidos", nome: "Pedidos pelo formulário", cor: "var(--verde)" }, { k: "recebidos", nome: "E-mails recebidos", cor: "var(--linha-grafico)" },
                { k: "enviados", nome: "E-mails enviados", cor: "var(--azul-texto)" }, { k: "nf", nome: "NF no Dropbox", cor: "var(--ambar-texto)" }];
const MINIMAS = [8, 18];   // a janela mostrada começa pelo menos em 08h e vai pelo menos até 18h; abre mais se houver movimento fora dela
const hh = (h) => `${String(h).padStart(2, "0")}h`;
const arredondar = (v) => (v <= 5 ? 5 : v <= 10 ? 10 : Math.ceil(v / 10) * 10);
const plural = (n, um, varios) => `${n} ${n === 1 ? um : varios}`;

export function resumoDoPico(por_hora) {
  const series = SERIES.filter((s) => (por_hora[s.k] || []).some((v) => v > 0));
  if (!series.length) return null;
  const soma = (h) => series.reduce((t, s) => t + (por_hora[s.k][h] || 0), 0);
  let pico = 0;
  for (let h = 1; h < 24; h += 1) if (soma(h) > soma(pico)) pico = h;
  return { series, pico, soma };
}

export default function GraficoHoraAHora({ porHora, ligado }) {
  const caixa = useRef(null);
  const [w, setW] = useState(640);
  const base = resumoDoPico(porHora || {});
  const [ligadas, setLigadas] = useState({ pedidos: true, recebidos: true, enviados: true, nf: true });
  const [foco, setFoco] = useState(null);
  useEffect(() => {
    const el = caixa.current;
    if (!el) return undefined;
    const medir = () => setW(Math.max(280, el.clientWidth));
    medir();
    const ro = new ResizeObserver(medir);
    ro.observe(el);
    return () => ro.disconnect();
  }, [!!base]);   // eslint-disable-line react-hooks/exhaustive-deps
  if (!base) return <p className="resposta">Ainda não há movimento por hora neste dia.</p>;

  const { series, pico, soma } = base;
  const ativos = series.filter((s) => ligadas[s.k]);
  const comMov = [...Array(24).keys()].filter((h) => soma(h) > 0);
  const de = Math.min(MINIMAS[0], ...comMov), ate = Math.max(MINIMAS[1], ...comMov);
  const horas = Array.from({ length: ate - de + 1 }, (_, i) => de + i);
  const H = 260, m = { l: 36, r: 8, t: 14, b: 30 }, iw = w - m.l - m.r, ih = H - m.t - m.b;
  const topo = arredondar(Math.max(1, ...ativos.flatMap((s) => horas.map((h) => porHora[s.k][h] || 0))));
  const faixa = iw / horas.length, grossura = Math.max(3, Math.min(18, (faixa - 6) / Math.max(1, ativos.length)));
  const y = (v) => m.t + (1 - v / topo) * ih;
  const marcas = [0, topo / 2, topo].map(Math.round);
  const mover = (ev) => {
    const r = caixa.current.getBoundingClientRect();
    setFoco(horas[Math.max(0, Math.min(horas.length - 1, Math.floor((ev.clientX - r.left - m.l) / faixa)))]);
  };
  const tecla = (ev) => {
    if (ev.key === "ArrowLeft" || ev.key === "ArrowRight") {
      ev.preventDefault();
      setFoco((f) => Math.max(de, Math.min(ate, (f ?? (ev.key === "ArrowLeft" ? ate + 1 : de - 1)) + (ev.key === "ArrowLeft" ? -1 : 1))));
    } else if (ev.key === "Escape") setFoco(null);
  };
  const frasePico = series.map((s) => {
    const v = porHora[s.k][pico] || 0;
    return s.k === "pedidos" ? plural(v, "pedido", "pedidos") : s.k === "recebidos" ? plural(v, "e-mail recebido", "e-mails recebidos")
      : s.k === "enviados" ? plural(v, "e-mail enviado", "e-mails enviados") : `${v} NF`;
  }).join(", ");
  const descricao = ativos.map((s) => `${s.nome}: ${horas.map((h) => `${hh(h)} ${porHora[s.k][h] || 0}`).join(", ")}`).join("; ");
  const esquerda = foco != null ? Math.min(Math.max(m.l + (foco - de + 0.5) * faixa, 100), w - 100) : 0;

  return (
    <div className="mov hora">
      <div className="mov-legenda" role="group" aria-label="Mostrar ou esconder cada série">
        {series.map((s) => (
          <button key={s.k} type="button" aria-pressed={ligadas[s.k]} onClick={() => setLigadas({ ...ligadas, [s.k]: !ligadas[s.k] })}>
            <i style={{ background: s.cor }} />{s.nome}
          </button>
        ))}
      </div>
      <div className="mov-caixa" ref={caixa} onPointerMove={mover} onPointerLeave={() => setFoco(null)}>
        <svg className={`grafico-mov grafico-hora${ligado ? " ligado" : ""}`} viewBox={`0 0 ${w} ${H}`} role="img" aria-label={descricao} tabIndex={0} onKeyDown={tecla} onBlur={() => setFoco(null)}>
          {marcas.map((v) => (
            <g key={v}><line className="mov-grade" x1={m.l} x2={m.l + iw} y1={y(v)} y2={y(v)} /><text x={m.l - 8} y={y(v) + 4} textAnchor="end">{v}</text></g>
          ))}
          {horas.map((h, i) => {
            const x0 = m.l + i * faixa + (faixa - grossura * ativos.length) / 2;
            return (
              <g key={h}>
                {h === pico && <rect className="hora-pico" x={m.l + i * faixa + 1} width={faixa - 2} y={m.t} height={ih} />}
                {ativos.map((s, k) => {
                  const v = porHora[s.k][h] || 0;
                  return v > 0 ? <rect key={s.k} className="hora-coluna" x={x0 + k * grossura} width={Math.max(2, grossura - 1)} y={y(v)} height={y(0) - y(v)} rx="2" style={{ fill: s.cor, transitionDelay: `${i * 0.03}s` }} /> : null;
                })}
                {(faixa >= 30 || h % 2 === 0) && <text x={m.l + (i + 0.5) * faixa} y={H - 8} textAnchor="middle" className={h === foco || h === pico ? "foco" : ""}>{hh(h)}</text>}
              </g>
            );
          })}
          {foco != null && <line className="mov-guia" x1={m.l + (foco - de + 0.5) * faixa} x2={m.l + (foco - de + 0.5) * faixa} y1={m.t} y2={m.t + ih} />}
        </svg>
        {foco != null && (
          <div className="mov-dica" style={{ left: esquerda }} role="status">
            <b>Às {hh(foco)}{foco === pico ? " · pico do dia" : ""}</b>
            {series.map((s) => <span key={s.k}><i style={{ background: s.cor }} />{s.nome}<strong>{porHora[s.k][foco] || 0}</strong></span>)}
          </div>
        )}
      </div>
      <p className="resposta hora-pico-texto"><b>Pico às {hh(pico)}:</b> {frasePico}.</p>
    </div>
  );
}
