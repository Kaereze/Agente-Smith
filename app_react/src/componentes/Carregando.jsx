// Tela de carregamento: um anel girando no meio do Painel em qualquer ação que passe de 3 s (a animação do K saiu em 03/12/2026,
// pesava). O cartão do canto (barra, PCs) só aparece quando a ação tem o que contar (ex.: Enviar/Receber dos 4 PCs). Enquanto roda,
// a tela TRAVA. Depois de 5 s a tela grande sai e o anel pequeno do rodapé segue. Escuta "painel:acao-longa" e "-fim" (api.js).
import { useEffect, useRef, useState } from "react";
import { aj } from "../ajustes.js";
import "./Carregando.css";

const STANDBY_MS = aj("tela.k_standby_segundos", 5) * 1000;
const DESTRAVA_MS = aj("tela.k_trava_maxima_segundos", 90) * 1000, MIN_VISIVEL_MS = 1200;

// O girador: um anel que só gira (transform), leve até em PC fraco. Terminou: fica verde (certo) ou vermelho (erro).
export function Girador({ classe = "" }) {
  return <span className={`cg-anel ${classe}`} aria-hidden="true" />;
}

// O girador pequeno do rodapé (do tamanho dos ícones)
export function GiradorPequeno() {
  return <span className="cg-mini" aria-hidden="true" />;
}

export default function Carregando() {
  const [vista, setVista] = useState({ on: false, trava: false, fase: "gira", cartao: null });
  const ativos = useRef(new Map()), espera = useRef(new Set()), timers = useRef({}), abriuEm = useRef(0), fim = useRef(false);

  useEffect(() => {
    const t = timers.current;
    const limpar = () => { ["tick", "fechar", "destrava", "standby"].forEach((k) => { clearInterval(t[k]); clearTimeout(t[k]); }); };
    const avisarEspera = () => window.dispatchEvent(new CustomEvent("painel:espera", { detail: { n: espera.current.size } }));
    const cartaoDe = (a) => {
      let itens = [], prog = null;
      try { itens = a.itens() || []; prog = a.progresso(); } catch { /* a ação pode ter sumido */ }
      return itens.length ? { titulo: a.titulo, itens, prog } : null;
    };
    const esconder = () => {
      limpar(); fim.current = false;
      setVista((v) => ({ ...v, on: false, trava: false, cartao: null }));
      if (espera.current.size) { espera.current.clear(); avisarEspera(); }
    };
    const abrir = (ev) => {
      const a = ev.detail;
      ativos.current.set(a.id, a);
      if (t.tick && !fim.current) return;   // já aberta: só soma a ação
      limpar(); fim.current = false; abriuEm.current = Date.now();
      setVista({ on: true, trava: true, fase: "gira", cartao: cartaoDe(a) });
      t.tick = setInterval(() => { const ult = [...ativos.current.values()].pop(); if (ult) setVista((v) => ({ ...v, cartao: cartaoDe(ult) })); }, 400);
      t.destrava = setTimeout(() => setVista((v) => ({ ...v, trava: false })), DESTRAVA_MS);   // nunca prende ninguém para sempre
      t.standby = setTimeout(() => {
        if (!ativos.current.has(a.id) || fim.current) return;
        clearInterval(t.tick); t.tick = null;
        setVista((v) => ({ ...v, on: false, trava: false, cartao: null }));
        espera.current.add(a.id); avisarEspera();
      }, a.standbyMs ?? STANDBY_MS);
    };
    const terminar = (ev) => {
      const { id, ok, texto } = ev.detail, a = ativos.current.get(id);
      ativos.current.delete(id);
      if (espera.current.delete(id)) avisarEspera();
      if (ativos.current.size) return;
      const emStandby = !t.tick;
      setTimeout(() => {
        fim.current = true; clearTimeout(t.standby); clearInterval(t.tick); t.tick = null; clearTimeout(t.destrava);
        const c = a ? cartaoDe(a) : null;
        if (emStandby && ok) return esconder();
        setVista((v) => ({ ...v, on: !emStandby, trava: false, fase: ok ? "ok" : "erro",
          cartao: !ok ? { titulo: c ? "Terminou com aviso" : "Não deu certo", detalhe: c ? "" : texto || "", itens: c?.itens || [], prog: 1, erro: true } : c && { ...c, prog: 1, pronto: true } }));
        t.fechar = setTimeout(esconder, ok ? 1500 : 6000);
      }, Math.max(0, MIN_VISIVEL_MS - (Date.now() - abriuEm.current)));
    };
    // tela travada: nenhuma tecla chega atrás (só o cartão do canto continua usável)
    const tecla = (e) => {
      const veu = document.querySelector(".cg-veu.trava");
      if (veu && !e.target.closest?.(".cg-info")) { e.stopImmediatePropagation(); e.preventDefault(); }
    };
    window.addEventListener("painel:acao-longa", abrir);
    window.addEventListener("painel:acao-longa-fim", terminar);
    document.addEventListener("keydown", tecla, true);
    return () => { limpar(); window.removeEventListener("painel:acao-longa", abrir); window.removeEventListener("painel:acao-longa-fim", terminar); document.removeEventListener("keydown", tecla, true); };
  }, []);

  const c = vista.cartao;
  const fechar = () => setVista((v) => ({ ...v, on: false, trava: false, cartao: null }));
  return (
    <>
      <div className={`cg-veu${vista.on ? " on" : ""}${vista.trava ? " trava" : ""}`} role="status" aria-label="Carregando" aria-hidden={!vista.on}>
        <Girador classe={vista.fase} />
      </div>
      <aside className={`cg-info vidro${c ? " on" : ""}${c?.erro ? " erro" : ""}`} aria-live="polite">
        {c && <>
          <div className="cg-tit">{c.titulo}</div>
          {c.detalhe && <div className="cg-det">{c.detalhe}</div>}
          {c.itens.length > 0 && <>
            <div className={`cg-bar${c.erro ? " erro" : ""}`}><i style={{ width: `${Math.round((c.prog ?? 0) * 100)}%` }} /></div>
            <div className="cg-meta"><span>{c.prog != null ? `${Math.round(c.prog * 100)}%` : ""}</span><span>{c.pronto ? "pronto" : c.erro ? "atenção" : ""}</span></div>
            <ul className="cg-pcs">{c.itens.map((p) => (
              <li key={p.pc} className={`${p.estado}${p.aviso ? " aviso" : ""}`}><span className="pt" /><span className="nm">{p.agente || p.pc}</span>
                <span className="rs">{p.estado === "andando" ? "trabalhando…" : p.res}</span></li>
            ))}</ul>
          </>}
          <div className="cg-rod"><button type="button" onClick={fechar}>Fechar</button></div>
        </>}
      </aside>
    </>
  );
}
