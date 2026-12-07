// Agentes do Smith: o mapa do sistema e o estado ao vivo de cada agente que roda sozinho. Só o administrador vê:
// os blocos do mapa (/api/agentes/mapa, app_ui/agentes/mapa.json) e o estado (/api/agentes) só saem do servidor para ele.
// 07/12/2026 (João: "uma faxina... ver onde está o erro... o log de tudo"): duas abas. Mapa, parado, com os erros do registro
// em cada bloco; e Registro de tudo, o log de todos os programas deste PC (/api/agentes/registro), agrupado e com filtros.
import { useEffect, useMemo, useState } from "react";
import Icone from "../componentes/Icone.jsx";
import Etiqueta from "../componentes/Etiqueta.jsx";
import { CabecalhoTela, AbasPilula } from "../componentes/Bloco.jsx";
import { api } from "../api.js";
import Mapa from "./agentes/Mapa.jsx";
import Registro from "./agentes/Registro.jsx";
import { saudePorBloco } from "./agentes/registro.js";
import { IconeMapa } from "./agentes/icones.jsx";
import { NOMES, TIPO, ICONE, montarAgentes, contar, fraseResumo, ordenados } from "./agentes/estado.js";
import "./agentes/Agentes.css";

const A_CADA_MS = 15000;

export default function Agentes() {
  const [mapa, setMapa] = useState(null), [erroMapa, setErroMapa] = useState("");
  const [resposta, setResposta] = useState(null), [falhou, setFalhou] = useState(false), [quando, setQuando] = useState(0);
  const [agora, setAgora] = useState(Date.now());
  const [sel, setSel] = useState(null);
  const [aba, setAba] = useState("mapa"), [filtroLog, setFiltroLog] = useState({});
  const [log, setLog] = useState(null);   // resumo do registro (24 h) para pintar o mapa

  useEffect(() => {
    api("/api/agentes/mapa").then((j) => (j?.N ? setMapa(j) : setErroMapa(j?.erro || "O servidor não mandou o mapa.")))
      .catch(() => setErroMapa("O Painel deste PC não respondeu."));
  }, []);
  useEffect(() => {
    let vivo = true;
    const ler = () => {
      if (document.hidden) return;
      api("/api/agentes").then((j) => {
        if (!vivo) return;
        if (j?.agentes) { setResposta(j); setQuando(Date.now()); setFalhou(false); } else setFalhou(true);
      }).catch(() => vivo && setFalhou(true));
    };
    const lerLog = () => { if (!document.hidden) api("/api/agentes/registro?horas=24&limite=1").then((j) => vivo && j?.por_modulo && setLog(j)).catch(() => {}); };
    ler(); lerLog();
    const t = setInterval(() => { ler(); lerLog(); }, A_CADA_MS), r = setInterval(() => setAgora(Date.now()), 1000);
    return () => { vivo = false; clearInterval(t); clearInterval(r); };
  }, []);

  const vivo = useMemo(() => montarAgentes(mapa?.AG, resposta), [mapa, resposta]);
  const ids = useMemo(() => new Set((mapa?.N || []).map((n) => n.id)), [mapa]);
  const saude = useMemo(() => saudePorBloco(log?.por_modulo, ids), [log, ids]);
  const nomeDoBloco = (modulo) => { const n = (mapa?.N || []).find((x) => x.id === modulo || x.id === String(modulo).split(".").pop()); return n?.t || ""; };
  const blocosComErro = Object.entries(saude).filter(([, s]) => s.erros).sort((a, b) => b[1].erros - a[1].erros);
  const verRegistro = (modulo, nivel = "") => { setFiltroLog({ modulo, nivel }); setAba("registro"); };
  const c = contar(vivo), lista = ordenados(vivo);
  const problemas = lista.filter((a) => a.g.est === "atencao" || a.g.est === "parado");
  const ha = quando ? Math.max(0, Math.round((agora - quando) / 1000)) : null;

  return (
    <main className="principal vidro ag-tela">
      <CabecalhoTela icone="rede" titulo="Agentes do Smith" explica={mapa ? fraseResumo(vivo, resposta, falhou) : "O mapa do sistema e o que cada agente está fazendo agora"}>
        <span className={`ag-ao${falhou ? " falhou" : ""}`} role="status"><i />{falhou ? "Sem resposta agora" : ha == null ? "Lendo…" : `Atualizado há ${ha} s`}</span>
        <AbasPilula rotulo="Parte dos Agentes" valor={aba} aoEscolher={(v) => { setAba(v); if (v === "registro") setFiltroLog({}); }}
          opcoes={[["mapa", "Mapa"], ["registro", `Registro de tudo${log?.totais?.erros ? ` · ${log.totais.erros} erros` : ""}`]]} />
      </CabecalhoTela>

      {aba === "mapa" && (blocosComErro.length > 0 || problemas.length > 0) && (
        <div className="ag-precisa" role="status" aria-label="O que precisa de você">
          {blocosComErro.length > 0 && (
            <div className="ag-faixa vermelha">
              <Icone nome="alerta" tamanho={16} />
              <b>Erros no registro (24 h):</b>
              {blocosComErro.slice(0, 4).map(([id, s]) => <button key={id} type="button" onClick={() => setSel(id)}>{nomeDoBloco(id) || id} · {s.erros}</button>)}
              <button type="button" className="forte" onClick={() => verRegistro("", "erro")}>Ver todos os erros</button>
            </div>
          )}
          {problemas.length > 0 && (
            <div className={`ag-faixa ${c.parado ? "vermelha" : "ambar"}`}>
              <Icone nome="alerta" tamanho={16} />
              <b>{c.parado ? "Parado agora:" : "Atenção agora:"}</b>
              {problemas.slice(0, 3).map((a) => <button key={a.id} type="button" onClick={() => setSel(a.id)}>{a.nome} · ver no mapa</button>)}
            </div>
          )}
        </div>
      )}
      {aba === "registro" ? <Registro filtroInicial={filtroLog} nomeDoBloco={nomeDoBloco} /> : <>

      {erroMapa ? (
        <div className="ag-vazio vidro"><Icone nome="alerta" tamanho={20} /><p>Não deu para abrir o mapa: {erroMapa}</p></div>
      ) : !mapa ? (
        <div className="ag-vazio vidro"><p>Abrindo o mapa…</p></div>
      ) : (
        <div className="ag-grade">
          <Mapa dados={mapa} vivo={vivo} saude={saude} selecionado={sel} aoEscolher={setSel} aoVerRegistro={(m) => verRegistro(m)} />
          <aside className="ag-lista vidro" aria-label="Agentes que rodam sozinhos">
            <div className="ag-lista-cab">
              <b>Agentes que rodam sozinhos</b>
              <small>{c.ok} em dia{c.atencao ? ` · ${c.atencao} em atenção` : ""}{c.parado ? ` · ${c.parado} parado${c.parado > 1 ? "s" : ""}` : ""}{c.semdado ? ` · ${c.semdado} sem sinal` : ""}</small>
            </div>
            <div className="ag-lista-itens">
              {lista.map((a) => (
                <button key={a.id} type="button" className={`ag-item${a.id === sel ? " sel" : ""}`} aria-pressed={a.id === sel} title={a.g.resumo} onClick={() => setSel(a.id === sel ? null : a.id)}>
                  <span className={`ag-item-icone ${TIPO[a.g.est]}`}><IconeMapa nome={mapa.N.find((n) => n.id === a.id)?.icon} tamanho={17} /></span>
                  <span className="ag-item-texto">
                    <b>{a.nome}</b>
                    <small>{a.g.est === "atencao" || a.g.est === "parado" ? a.g.resumo : `${a.cada} · ${a.onde}`}</small>
                  </span>
                  <Etiqueta tipo={TIPO[a.g.est]} icone={ICONE[a.g.est] || undefined}>{NOMES[a.g.est]}</Etiqueta>
                </button>
              ))}
            </div>
          </aside>
        </div>
      )}
      </>}
    </main>
  );
}
