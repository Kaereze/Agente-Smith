// A lista de escolha do Painel, no lugar do <select> do navegador (que ignora o desenho e ficava ilegível no tema escuro).
// Uma peça só para todas as telas: ordem da lista, caixa que envia, agente do cadastro, "Ir para" do mapa.
// Teclado: Enter/Espaço/↓ abrem, ↑ ↓ Home End andam, Enter escolhe, Esc fecha. opcoes = [[valor, texto], …]
// resumo: texto curto para o botão fechado, quando o da opção é mais comprido ("Agente" no lugar de "Todos os agentes")
import { useEffect, useRef, useState } from "react";
import Icone from "./Icone.jsx";
import "./Escolha.css";

export default function Escolha({ valor, opcoes, aoEscolher, rotulo, icone, placeholder = "Escolher…", classe = "", desligado, resumo }) {
  const [aberto, setAberto] = useState(false), [marcado, setMarcado] = useState(-1);
  const caixa = useRef(null);
  const atual = opcoes.findIndex(([v]) => v === valor);
  useEffect(() => {
    if (!aberto) return undefined;
    const fora = (ev) => { if (!caixa.current?.contains(ev.target)) setAberto(false); };
    document.addEventListener("mousedown", fora);
    return () => document.removeEventListener("mousedown", fora);
  }, [aberto]);
  const abrir = () => { setMarcado(atual >= 0 ? atual : 0); setAberto(true); };
  const escolher = (i) => { setAberto(false); if (opcoes[i]) aoEscolher(opcoes[i][0]); };
  const tecla = (ev) => {
    if (!aberto) { if (["Enter", " ", "ArrowDown", "ArrowUp"].includes(ev.key)) { ev.preventDefault(); abrir(); } return; }
    const n = opcoes.length;
    if (ev.key === "Escape") { ev.preventDefault(); ev.stopPropagation(); setAberto(false); }
    else if (ev.key === "ArrowDown") { ev.preventDefault(); setMarcado((m) => (m + 1) % n); }
    else if (ev.key === "ArrowUp") { ev.preventDefault(); setMarcado((m) => (m - 1 + n) % n); }
    else if (ev.key === "Home") { ev.preventDefault(); setMarcado(0); }
    else if (ev.key === "End") { ev.preventDefault(); setMarcado(n - 1); }
    else if (ev.key === "Enter" || ev.key === " ") { ev.preventDefault(); escolher(marcado); }
    else if (ev.key === "Tab") setAberto(false);
  };
  return (
    <span className={`escolha ${classe}`} ref={caixa}>
      <button type="button" className="escolha-botao" role="combobox" aria-haspopup="listbox" aria-expanded={aberto} aria-label={rotulo} title={rotulo}
        disabled={desligado} onClick={() => (aberto ? setAberto(false) : abrir())} onKeyDown={tecla}
        aria-activedescendant={aberto && marcado >= 0 ? `escolha-${rotulo}-${marcado}` : undefined}>
        {icone && <Icone nome={icone} tamanho={14} />}
        <span className="escolha-texto">{resumo ?? (atual >= 0 ? opcoes[atual][1] : placeholder)}</span>
        <Icone nome="seta" tamanho={13} />
      </button>
      {aberto && (
        <div className="escolha-menu" role="listbox" aria-label={rotulo}>
          {opcoes.map(([v, t], i) => (
            <div key={v} id={`escolha-${rotulo}-${i}`} role="option" aria-selected={i === atual} className={`escolha-opcao${i === marcado ? " marcada" : ""}`}
              onMouseEnter={() => setMarcado(i)} onMouseDown={(ev) => ev.preventDefault()} onClick={() => escolher(i)}>
              <span>{t}</span>{i === atual && <Icone nome="check" tamanho={14} />}
            </div>
          ))}
        </div>
      )}
    </span>
  );
}
