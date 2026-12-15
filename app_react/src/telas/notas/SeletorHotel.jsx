// Escolher o hotel: até 6 hotéis ficam em botões (como sempre foi); com mais, vira uma lista com busca (nome, cidade, CNPJ).
import { useEffect, useMemo, useRef, useState } from "react";
import { AbasPilula } from "../../componentes/Bloco.jsx";
import Icone from "../../componentes/Icone.jsx";
import { MUITOS_HOTEIS, filtrarHoteis } from "./hoteis.js";

export default function SeletorHotel({ hoteis, valor, aoEscolher, rotulo = "Hotel da nota" }) {
  const [aberto, setAberto] = useState(false);
  const [busca, setBusca] = useState("");
  const caixa = useRef(null);
  const achados = useMemo(() => filtrarHoteis(hoteis, busca), [hoteis, busca]);
  useEffect(() => {
    if (!aberto) return undefined;
    const fora = (e) => { if (caixa.current && !caixa.current.contains(e.target)) setAberto(false); };
    document.addEventListener("mousedown", fora);
    return () => document.removeEventListener("mousedown", fora);
  }, [aberto]);

  if ((hoteis || []).length <= MUITOS_HOTEIS) {
    return <AbasPilula rotulo={rotulo} valor={valor} aoEscolher={aoEscolher} opcoes={(hoteis || []).map((h) => [h.id, h.nome])} />;
  }
  const atual = hoteis.find((h) => h.id === valor);
  const escolher = (id) => { setAberto(false); setBusca(""); aoEscolher(id); };
  return (
    <div className="nf-hotel-seletor" ref={caixa} onKeyDown={(e) => { if (e.key === "Escape") setAberto(false); }}>
      <button type="button" className="nf-hotel-botao" aria-haspopup="listbox" aria-expanded={aberto} aria-label={`${rotulo}: ${atual?.nome || "escolher"}`} onClick={() => setAberto(!aberto)}>
        {atual?.nome || "Escolher o hotel"}
      </button>
      {aberto && (
        <div className="nf-hotel-painel vidro">
          <label className="nf-busca">
            <Icone nome="busca" tamanho={15} />
            <span className="so-leitor">Procurar hotel</span>
            <input type="search" autoFocus value={busca} placeholder="Nome, cidade ou CNPJ" onChange={(e) => setBusca(e.target.value)}
              onKeyDown={(e) => { if (e.key === "Enter" && achados.length === 1) { e.preventDefault(); escolher(achados[0].id); } }} />
          </label>
          <ul role="listbox" aria-label={rotulo}>
            {achados.map((h) => (
              <li key={h.id} role="option" aria-selected={h.id === valor}>
                <button type="button" onClick={() => escolher(h.id)}>{h.nome}{h.municipio ? <small> · {h.municipio}</small> : null}</button>
              </li>
            ))}
            {achados.length === 0 && <li className="nf-hotel-nada">Nenhum hotel com esse nome.</li>}
          </ul>
        </div>
      )}
    </div>
  );
}
