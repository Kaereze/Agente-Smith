// O mapa do sistema: blocos, quadros e ligações num "mundo" que se arrasta e aproxima. Clique num bloco para ver o que ele faz,
// de quem recebe, para quem entrega e o registro (log) dele; escolha um caminho em cima para acender só ele. Esc fecha, + e − aproximam, 0 mostra tudo.
// 07/12/2026 (João): tudo parado, sem animação; setas fixas. Bloco com erro no registro fica vermelho, com o número, e as setas
// que saem e entram nele também: dá para ver onde o fluxo trava.
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { api } from "../../api.js";
import { quandoCurto, NIVEL_NOME } from "./registro.js";
import Icone from "../../componentes/Icone.jsx";
import Etiqueta from "../../componentes/Etiqueta.jsx";
import { IconeMapa } from "./icones.jsx";
import { W, H, montarGeometria, destaque } from "./geometria.js";
import { NOMES, TIPO, ICONE, agregado } from "./estado.js";
import Escolha from "../../componentes/Escolha.jsx";

const CURTO = { prod: "Produção", p: "Pedido", m: "E-mails e telas", n: "Nota e envio", c: "4 PCs", g: "Código e testes", ge: "Gerência",
  mt: "Faxina e saúde", ins: "Instalação", ap: "Quem usa quem" };
const cor = (f) => `var(--f-${f})`;
const MIN = 0.08, MAX = 2.2, LEGIVEL = 0.42;
const estreito = () => window.innerWidth <= 760;

export default function Mapa({ dados, vivo, saude = {}, selecionado, aoEscolher, aoVerRegistro }) {
  const geo = useMemo(() => montarGeometria(dados), [dados]);
  const [caminho, setCaminho] = useState("prod");
  const palco = useRef(null), mundo = useRef(null);
  const vista = useRef({ tx: 0, ty: 0, sc: 1, alvo: null, primeira: true });
  const nomeDoCaminho = useMemo(() => Object.fromEntries(dados.FLOWS.map((f) => [f.id, f.nome])), [dados]);

  const aplicar = useCallback(() => {
    const { tx, ty, sc } = vista.current, m = mundo.current, p = palco.current;
    if (!m || !p) return;
    m.style.transform = `translate(${tx}px,${ty}px) scale(${sc})`;
    let passo = 26 * sc;
    while (passo < 14) passo *= 2;   // afastado, os pontinhos não viram um borrão cinza
    const r = Math.max(1, 1.3 * Math.min(sc, 1));
    p.style.backgroundSize = `${passo}px ${passo}px`;
    p.style.backgroundPosition = `${tx}px ${ty}px`;
    p.style.setProperty("--ponto", `${r}px`);
  }, []);
  const animar = useCallback((fn) => { fn(); aplicar(); }, [aplicar]);   // sem transição: o mapa pula direto para o lugar
  const espacoUtil = useCallback(() => {
    const r = palco.current.getBoundingClientRect(), aberto = !!selecionado;
    return { w: r.width - (aberto && !estreito() ? 360 : 0), h: r.height - (aberto && estreito() ? r.height * 0.62 : 0) };
  }, [selecionado]);
  // Enquadra uma caixa do mundo. minimo: abaixo desse zoom o texto não se lê; aí fica nesse zoom, começando do canto de cima.
  const enquadrar = useCallback((caixa, margem = 40, minimo = MIN) => {
    const v = vista.current, u = espacoUtil();
    v.alvo = [caixa, margem, minimo];
    const cabe = Math.min((u.w - margem * 2) / caixa.w, (u.h - margem * 2) / caixa.h);
    v.sc = Math.max(minimo, Math.min(MAX, cabe));
    if (cabe < minimo) { v.tx = margem - caixa.x * v.sc; v.ty = margem - caixa.y * v.sc; return; }
    v.tx = (u.w - caixa.w * v.sc) / 2 - caixa.x * v.sc;
    v.ty = (u.h - caixa.h * v.sc) / 2 - caixa.y * v.sc;
  }, [espacoUtil]);
  const inicio = useCallback(() => animar(() => enquadrar(geo.producao, 24, LEGIVEL)), [geo, animar, enquadrar]);
  const verTudo = useCallback(() => animar(() => enquadrar(geo.tudo, 16)), [geo, animar, enquadrar]);
  const zoomEm = useCallback((cx, cy, fator) => {
    const v = vista.current, ns = Math.max(MIN, Math.min(MAX, v.sc * fator)), f = ns / v.sc;
    v.tx = cx - (cx - v.tx) * f; v.ty = cy - (cy - v.ty) * f; v.sc = ns;
  }, []);
  const zoomBotao = useCallback((fator) => { const u = espacoUtil(); animar(() => zoomEm(u.w / 2, u.h / 2, fator)); }, [espacoUtil, animar, zoomEm]);

  // primeiro enquadramento e quando a janela muda de tamanho
  useEffect(() => {
    inicio();
    const ro = new ResizeObserver(() => { const v = vista.current; if (!selecionado && v.alvo) { enquadrar(...v.alvo); aplicar(); } });
    ro.observe(palco.current);
    return () => ro.disconnect();
  }, [geo]);   // de propósito só ao montar o mapa: o resto lê a vista do momento

  // escolheu um bloco (no mapa ou na lista ao lado): aproxima e centraliza
  useEffect(() => {
    if (!selecionado) return;
    const n = geo.porId[selecionado]; if (!n) return;
    const v = vista.current;
    if (v.sc < 0.7) v.sc = 0.9;
    const u = espacoUtil();
    animar(() => { v.tx = u.w / 2 - (n.x + W / 2) * v.sc; v.ty = u.h / 2 - (n.y + H / 2) * v.sc; });
  }, [selecionado, geo, espacoUtil, animar]);

  // roda do mouse = zoom no ponto do cursor
  useEffect(() => {
    const p = palco.current;
    const roda = (ev) => {
      if (ev.target.closest(".ag-painel")) return;
      ev.preventDefault();
      const r = p.getBoundingClientRect();
      zoomEm(ev.clientX - r.left, ev.clientY - r.top, Math.exp(-ev.deltaY * (ev.ctrlKey ? 0.01 : 0.0016))); aplicar();
    };
    p.addEventListener("wheel", roda, { passive: false });
    return () => p.removeEventListener("wheel", roda);
  }, [zoomEm, aplicar]);

  // teclas: Esc fecha o detalhe, + e − aproximam, 0 mostra tudo (fora de campos de texto)
  useEffect(() => {
    const tecla = (ev) => {
      if (ev.ctrlKey || ev.altKey || ev.metaKey || ev.target.closest?.("input, textarea, select, [contenteditable]")) return;
      if (ev.key === "Escape" && selecionado) aoEscolher(null);
      else if (ev.key === "+" || ev.key === "=") zoomBotao(1.3);
      else if (ev.key === "-") zoomBotao(1 / 1.3);
      else if (ev.key === "0") verTudo();
    };
    document.addEventListener("keydown", tecla);
    return () => document.removeEventListener("keydown", tecla);
  }, [selecionado, aoEscolher, zoomBotao, verTudo]);

  // arrastar (um dedo ou mouse) e pinça (dois dedos)
  const toque = useRef({ ptrs: {}, arrastou: false, ult: null, pinca: null, alvo: null });
  const fora = (ev) => ev.target.closest(".ag-painel, .ag-dica");
  const aoApertar = (ev) => {
    if (fora(ev)) return;
    const t = toque.current;
    t.ptrs[ev.pointerId] = { x: ev.clientX, y: ev.clientY };
    t.alvo = ev.target.closest(".ag-no")?.dataset.id || null;
    t.arrastou = false; t.ult = { x: ev.clientX, y: ev.clientY };
    const ids = Object.keys(t.ptrs);
    if (ids.length === 2) { const [a, b] = ids.map((i) => t.ptrs[i]); t.pinca = Math.hypot(a.x - b.x, a.y - b.y); t.arrastou = true; }
    try { palco.current.setPointerCapture(ev.pointerId); } catch { /* sem captura */ }
  };
  const aoMover = (ev) => {
    const t = toque.current;
    if (!t.ptrs[ev.pointerId]) return;
    t.ptrs[ev.pointerId] = { x: ev.clientX, y: ev.clientY };
    const ids = Object.keys(t.ptrs);
    if (ids.length === 2 && t.pinca) {
      const [a, b] = ids.map((i) => t.ptrs[i]), d = Math.hypot(a.x - b.x, a.y - b.y), r = palco.current.getBoundingClientRect();
      zoomEm((a.x + b.x) / 2 - r.left, (a.y + b.y) / 2 - r.top, d / t.pinca); t.pinca = d; aplicar(); return;
    }
    const dx = ev.clientX - t.ult.x, dy = ev.clientY - t.ult.y;
    if (!t.arrastou && Math.hypot(dx, dy) < 5) return;
    if (!t.arrastou) { t.arrastou = true; palco.current.classList.add("arrastando"); }
    vista.current.tx += dx; vista.current.ty += dy; t.ult = { x: ev.clientX, y: ev.clientY }; aplicar();
  };
  const aoSoltar = (ev) => {
    const t = toque.current;
    if (!t.ptrs[ev.pointerId]) return;
    delete t.ptrs[ev.pointerId]; t.pinca = null; palco.current.classList.remove("arrastando");
    if (ev.type === "pointerup" && !t.arrastou && !fora(ev)) aoEscolher(t.alvo || null);
    t.alvo = null;
  };

  const { ligadas, nosAtivos, filtro } = useMemo(() => destaque(geo, selecionado, caminho), [geo, selecionado, caminho]);
  const noSel = selecionado ? geo.porId[selecionado] : null;

  return (
    <section className="ag-mapa vidro" aria-label="Mapa do sistema">
      <header className="ag-barra">
        <div className="ag-chips" role="group" aria-label="Acender um caminho">
          <button type="button" className="ag-chip" aria-pressed={!caminho} onClick={() => setCaminho(null)}>Tudo</button>
          {dados.FLOWS.map((f) => (
            <button key={f.id} type="button" className="ag-chip" aria-pressed={caminho === f.id} title={f.nome} style={{ "--c": cor(f.id) }}
              onClick={() => setCaminho(caminho === f.id ? null : f.id)}><i />{CURTO[f.id] || f.nome}</button>
          ))}
        </div>
        <Escolha valor="" rotulo="Ir para uma parte do mapa" placeholder="Ir para…" classe="ag-ir"
          opcoes={[["inicio", "Início: a produção"], ...geo.quadros.filter((q) => q.z).map((q) => [q.id, q.z])]}
          aoEscolher={(v) => {
            if (v === "inicio") inicio();
            else { const q = geo.quadros.find((x) => x.id === v); if (q) animar(() => enquadrar(q.caixa, 24, 0.3)); }
          }} />
        <div className="ag-zoom" role="group" aria-label="Zoom">
          <button type="button" aria-label="Afastar" title="Afastar (−)" onClick={() => zoomBotao(1 / 1.3)}>−</button>
          <button type="button" aria-label="Aproximar" title="Aproximar (+)" onClick={() => zoomBotao(1.3)}>+</button>
          <button type="button" className="ag-tudo" title="Ver tudo (0)" onClick={verTudo}>Ver tudo</button>
        </div>
      </header>

      <div className={`ag-palco${noSel ? " com-painel" : ""}`} ref={palco} onPointerDown={aoApertar} onPointerMove={aoMover} onPointerUp={aoSoltar}
        onPointerCancel={aoSoltar} aria-label="Diagrama do sistema: arraste para mover, role para aproximar">
        <div className="ag-mundo" ref={mundo} style={{ width: geo.largura, height: geo.altura }}>
          {geo.quadros.map((q) => (
            <div key={q.id} className="ag-quadro" style={{ left: q.caixa.x, top: q.caixa.y, width: q.caixa.w, height: q.caixa.h }}><b>{q.t}</b></div>
          ))}
          <svg className="ag-linhas" width={geo.largura} height={geo.altura} aria-hidden="true">
            <defs>
              {dados.FLOWS.map((f) => (
                <marker key={f.id} id={`ag-seta-${f.id}`} viewBox="0 0 10 10" refX="8" refY="5" markerWidth="9" markerHeight="9" markerUnits="userSpaceOnUse" orient="auto-start-reverse">
                  <path d="M1 1 L9 5 L1 9 z" style={{ fill: cor(f.id) }} />
                </marker>
              ))}
              <marker id="ag-seta-erro" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="11" markerHeight="11" markerUnits="userSpaceOnUse" orient="auto-start-reverse">
                <path d="M1 1 L9 5 L1 9 z" style={{ fill: "var(--vermelho)" }} />
              </marker>
            </defs>
            {geo.ligacoes.map((l) => {
              const quente = ligadas.has(l.i), comErro = !!(saude[l.de]?.erros || saude[l.para]?.erros) && (quente || !filtro) && (l.f !== "ap" || caminho === "ap");   // só as setas à vista: o "quem usa quem" não polui
              const seta = comErro ? "ag-seta-erro" : `ag-seta-${l.f}`;
              return (
                <g key={l.i} className={`ag-lig${quente ? " quente" : ""}${filtro && !quente && !comErro ? " apagada" : ""}${comErro ? " com-erro" : ""}`} style={{ "--c": cor(l.f) }}>
                  <path d={l.d} markerEnd={`url(#${seta})`} markerStart={l.duas ? `url(#${seta})` : undefined} />
                </g>
              );
            })}
          </svg>
          {geo.ligacoes.filter((l) => l.texto && ligadas.has(l.i)).map((l) => (
            <span key={l.i} className="ag-rotulo" style={{ left: l.meio.x, top: l.meio.y, "--c": cor(l.f) }}>{l.texto}</span>
          ))}
          {geo.nos.map((n) => {
            const a = vivo[n.id], g = a ? agregado(a) : null, s = saude[n.id];
            return (
              <button key={n.id} type="button" data-id={n.id}
                className={`ag-no${n.id === selecionado ? " sel" : ""}${filtro && !nosAtivos.has(n.id) && !s?.erros ? " apagado" : ""}${s?.erros ? " com-erro" : s?.avisos ? " com-aviso" : ""}`}
                style={{ left: n.x, top: n.y, width: W, height: H }} aria-label={`${n.t}. ${n.s}`}
                onClick={(ev) => { if (ev.detail === 0) aoEscolher(n.id); }}>
                <span className="ag-no-icone"><IconeMapa nome={n.icon} tamanho={20} /></span>
                <span className="ag-no-texto">
                  <small>{n.kind}{n.tag && <em>{n.tag}</em>}</small>
                  <b>{n.t}</b>
                  <span>{n.s}</span>
                </span>
                {g && g.est !== "semdado" && (
                  <span className={`ag-no-estado ${TIPO[g.est]}`} title={`${NOMES[g.est]}: ${g.resumo}`}><Icone nome={ICONE[g.est]} tamanho={12} /></span>
                )}
                {s && (s.erros || s.avisos) ? (
                  <span className={`ag-no-log ${s.erros ? "e" : "a"}`} title={`No registro (24 h): ${s.erros} erros, ${s.avisos} avisos`}>
                    {s.erros ? `${s.erros} erro${s.erros > 1 ? "s" : ""}` : `${s.avisos} aviso${s.avisos > 1 ? "s" : ""}`}</span>
                ) : null}
                {(geo.portasDe[n.id] || []).map((lado) => <i key={lado} className={`ag-porta ${lado}`} />)}
              </button>
            );
          })}
          {dados.NOTAS.map((n, i) => (
            <div key={i} className="ag-nota" style={{ left: n.x, top: n.y }}><b>{n.t}</b><p>{n.s}</p></div>
          ))}
        </div>

        {!noSel && <p className="ag-dica">Arraste para mover e role para aproximar. Clique num bloco para ver o que ele faz.</p>}
        {noSel && <Detalhe n={noSel} geo={geo} vivo={vivo[noSel.id]} saude={saude[noSel.id]} nomeDoCaminho={nomeDoCaminho} aoEscolher={aoEscolher} aoVerRegistro={aoVerRegistro} />}
      </div>
    </section>
  );
}

// Os registros mais novos deste bloco (o que ele escreveu no log), com os erros em vermelho
function RegistroDoBloco({ saude, aoVerRegistro }) {
  const [linhas, setLinhas] = useState(null);
  const modulo = saude?.modulos?.[0] || "";
  useEffect(() => {
    if (!modulo) { setLinhas([]); return undefined; }
    let vivo = true;
    api(`/api/agentes/registro?modulo=${encodeURIComponent(modulo)}&horas=168&limite=8`).then((j) => vivo && setLinhas(j?.linhas || [])).catch(() => vivo && setLinhas([]));
    return () => { vivo = false; };
  }, [modulo]);
  return (
    <section>
      <h4>Registro (log) deste bloco</h4>
      {!saude ? <p>Este bloco não escreveu nada no registro deste PC.</p> : <>
        <p className="ag-log-resumo">
          <b className={saude.erros ? "e" : ""}>{saude.erros} erro{saude.erros === 1 ? "" : "s"}</b> · <b className={saude.avisos ? "a" : ""}>{saude.avisos} aviso{saude.avisos === 1 ? "" : "s"}</b> nas últimas 24 h · última linha {quandoCurto(saude.ultimo)}
        </p>
        {saude.ultimo_erro && <p className="ag-log-erro"><b>Último erro, {quandoCurto(saude.ultimo_erro.quando)}:</b> {saude.ultimo_erro.texto}</p>}
        {linhas === null ? <p>Lendo…</p> : linhas.length > 0 && (
          <ul className="ag-log-linhas">{linhas.map((l, i) => <li key={i} className={`n-${l.nivel}`}><span>{l.quando.slice(11, 16)} · {NIVEL_NOME[l.nivel]}</span>{l.texto}</li>)}</ul>
        )}
        <button type="button" className="ag-log-ver" onClick={() => aoVerRegistro?.(modulo)}>Ver tudo deste bloco no Registro de tudo →</button>
      </>}
    </section>
  );
}

function Detalhe({ n, geo, vivo, saude, nomeDoCaminho, aoEscolher, aoVerRegistro }) {
  const recebe = geo.ligacoes.filter((l) => l.para === n.id), entrega = geo.ligacoes.filter((l) => l.de === n.id);
  const lista = (titulo, itens, seta) => itens.length > 0 && (
    <section>
      <h4>{titulo}</h4>
      <div className="ag-liga">
        {itens.map((l) => {
          const outro = geo.porId[seta === "←" ? l.de : l.para];
          return (
            <button key={l.i} type="button" onClick={() => aoEscolher(outro.id)}>
              <i style={{ "--c": cor(l.f) }}>{seta}</i>
              <span>{outro.t}<small>{l.texto ? `${l.texto} · ` : ""}{nomeDoCaminho[l.f]}</small></span>
            </button>
          );
        })}
      </div>
    </section>
  );
  return (
    <aside className="ag-painel" aria-live="polite" aria-label={`Detalhes: ${n.t}`}>
      <header>
        <span className="ag-no-icone"><IconeMapa nome={n.icon} tamanho={22} /></span>
        <div><h3>{n.t}</h3><p>{n.kind} · {n.s}</p></div>
        <button type="button" className="ag-fechar" aria-label="Fechar detalhes" title="Fechar (Esc)" onClick={() => aoEscolher(null)}><Icone nome="fechar" tamanho={16} /></button>
      </header>
      <div className="ag-painel-corpo">
        {vivo && (
          <section>
            <h4>Agora</h4>
            <div className="ag-agora">
              {vivo.pcs.map((x, i) => (
                <div key={i}>
                  <b>{vivo.pcs.length > 1 ? x.pc : x.est === "semdado" ? "Agora" : `Neste PC (${x.pc})`}</b>
                  <Etiqueta tipo={TIPO[x.est]} icone={ICONE[x.est] || undefined}>{NOMES[x.est]}</Etiqueta>
                  <small>{x.texto}</small>
                </div>
              ))}
            </div>
            <p className="ag-ritmo">Ritmo esperado: {vivo.cada}.</p>
          </section>
        )}
        <RegistroDoBloco saude={saude} aoVerRegistro={aoVerRegistro} />
        <section><h4>O que faz</h4><p>{n.det}</p></section>
        {n.tag && <section><h4>Quando</h4><p>{n.tag}</p></section>}
        {n.roda && <section><h4>Onde roda</h4><p>{n.roda}</p></section>}
        {n.regras?.length > 0 && <section><h4>Regras e limites</h4><ul>{n.regras.map((r, i) => <li key={i}>{r}</li>)}</ul></section>}
        {lista("Recebe de", recebe, "←")}
        {lista("Entrega para", entrega, "→")}
        {n.code && <section><h4>No código</h4><p className="ag-codigo">{n.code}</p></section>}
      </div>
    </aside>
  );
}
