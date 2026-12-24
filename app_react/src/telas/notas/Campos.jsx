// Os campos da emissão. Data e dinheiro são campos de texto com máscara (o calendário do navegador não tem a cara do Painel).
import Icone from "../../componentes/Icone.jsx";
import { isoDe, mascaraData, numero, virgula, dataIncompleta, formatarDoc, documentoLimpo, seloDoDoc } from "./regras.js";

export function Campo({ id, rotulo, col = 12, dica, children }) {
  return (
    <div className={`nf-c${col}`}>
      <label className="campo-rot" htmlFor={id}>{rotulo}</label>
      {children}
      {dica}
    </div>
  );
}

export function Texto({ id, valor, aoMudar, aoSair, ...resto }) {
  return <input id={id} className="campo" autoComplete="off" spellCheck={false} value={valor} onChange={(e) => aoMudar(e.target.value)} onBlur={aoSair} {...resto} />;
}

export function Data({ id, valor, aoMudar }) {
  const ruim = dataIncompleta(valor) && valor.length === 10;
  return (
    <>
      <input id={id} className="campo" inputMode="numeric" autoComplete="off" placeholder="dd/mm/aaaa" value={valor} aria-invalid={ruim || undefined}
        onChange={(e) => aoMudar(mascaraData(e.target.value))} />
      {ruim && <span className="nf-selo ruim">Essa data não existe</span>}
      {!ruim && isoDe(valor) && <span className="nf-selo">{new Date(isoDe(valor) + "T12:00").toLocaleDateString("pt-BR", { weekday: "long" }).replace("-feira", "")}</span>}
    </>
  );
}

export function Documento({ id, valor, aoMudar }) {
  const selo = seloDoDoc(valor);
  const mostrar = selo && (selo.ok || valor.replace(/\D/g, "").length >= 11);
  return (
    <>
      <input id={id} className="campo" inputMode="numeric" autoComplete="off" placeholder="000.000.000-00" value={valor} aria-invalid={(mostrar && !selo.ok) || undefined}
        onChange={(e) => aoMudar(e.target.value)} onBlur={() => aoMudar(formatarDoc(valor))}
        onCopy={(e) => {   // Ctrl+C leva só os números
          const t = e.target, trecho = t.value.slice(t.selectionStart ?? 0, t.selectionEnd ?? 0) || t.value;
          const limpo = documentoLimpo(trecho);
          if (limpo && e.clipboardData) { e.clipboardData.setData("text/plain", limpo); e.preventDefault(); }
        }} />
      {mostrar && <span className={`nf-selo ${selo.ok ? "ok" : "ruim"}`}><Icone nome={selo.ok ? "check" : "alerta"} tamanho={13} />{selo.texto}</span>}
    </>
  );
}

// aoDigitar: quem digitou um valor quer o item na nota. aoArrumar: só ajeita "13,8" -> "13,80" ao sair do campo.
export function Dinheiro({ id, rotulo, valor, aoDigitar, aoArrumar }) {
  const v = numero(valor);
  function sair() {
    if (!String(valor).trim() || Number.isNaN(v) || Math.round(v * 100) / 100 !== v) return;
    if (virgula(v) !== valor) aoArrumar(virgula(v));
  }
  return (
    <span className="nf-dinheiro">
      <span aria-hidden="true">R$</span>
      <input id={id} className="campo" inputMode="decimal" autoComplete="off" placeholder="0,00" aria-label={rotulo} value={valor}
        aria-invalid={Number.isNaN(v) || undefined} onChange={(e) => aoDigitar(e.target.value)} onBlur={sair} />
    </span>
  );
}

export function Marca({ marcado, aoMudar, rotulo }) {
  return (
    <label className="nf-marca">
      <input type="checkbox" checked={marcado} onChange={(e) => aoMudar(e.target.checked)} />
      <span aria-hidden="true"><Icone nome="check" tamanho={14} /></span>
      <b>{rotulo}</b>
    </label>
  );
}
