// Lateral dos Pendentes: todos os hotéis, com busca, fixados (estrela) e a conta de pedidos de cada um.
import { useMemo, useState } from "react";
import Icone from "../../componentes/Icone.jsx";
import { organizarLateral, totalDe } from "./lateral.js";

const validade = (h) => (typeof h.certificado_dias === "number" && h.certificado_dias <= 30
  ? (h.certificado_dias < 0 ? "certificado vencido" : `certificado vence em ${h.certificado_dias} d`) : "");

export default function HoteisLateral({ hoteis, contagem, escolhido, aoEscolher, fixados, aoFixar }) {
  const [busca, setBusca] = useState("");
  const [outros, setOutros] = useState(false);
  const itens = useMemo(() => organizarLateral({ hoteis, contagem, fixados, busca, mostrarOutros: outros }), [hoteis, contagem, fixados, busca, outros]);
  const total = totalDe(contagem);
  return (
    <nav className="nf-lateral" aria-label="Hotéis">
      <label className="nf-busca nf-lateral-busca">
        <Icone nome="busca" tamanho={15} />
        <span className="so-leitor">Procurar hotel</span>
        <input type="search" value={busca} placeholder="Hotel, cidade ou CNPJ" onChange={(e) => setBusca(e.target.value)} />
      </label>
      <button type="button" className="nf-lat-item todos" aria-pressed={escolhido === ""} onClick={() => aoEscolher("")}>
        <span className="nf-lat-nome">Todos os hotéis</span>
        {total.aten > 0 && <i className="nf-lat-aten" title="Pedem atenção">{total.aten}</i>}
        <b className="nf-lat-n">{total.n}</b>
      </button>
      <ul className="nf-lat-lista">
        {itens.map((it, i) => {
          if (it.tipo === "titulo") return <li key={`t${it.texto}`} className="nf-lat-titulo">{it.texto}</li>;
          if (it.tipo === "nada") return <li key="nada" className="nf-lat-nada">Nenhum hotel com esse nome.</li>;
          if (it.tipo === "mais") {
            return (
              <li key="mais"><button type="button" className="nf-lat-mais" aria-expanded={it.aberto} onClick={() => setOutros(!it.aberto)}>
                {it.aberto ? "Esconder os hotéis sem pedidos" : `Mostrar os outros ${it.n} ${it.n === 1 ? "hotel" : "hotéis"} (sem pedidos)`}
              </button></li>
            );
          }
          const h = it.hotel, aviso = validade(h);
          return (
            <li key={h.id || i} className="nf-lat-linha">
              <button type="button" className={`nf-lat-item${it.n === 0 ? " vazio" : ""}`} aria-pressed={escolhido === h.id} onClick={() => aoEscolher(h.id)}>
                <span className="nf-lat-nome">{h.nome}
                  <small>{[h.municipio, aviso].filter(Boolean).join(" · ")}</small>
                </span>
                {it.aten > 0 && <i className="nf-lat-aten" title="Pedem atenção">{it.aten}</i>}
                <b className="nf-lat-n">{it.n}</b>
              </button>
              <button type="button" className={`nf-lat-estrela${it.fixado ? " on" : ""}`} aria-pressed={it.fixado} title={it.fixado ? "Tirar dos fixados" : "Fixar no alto"} onClick={() => aoFixar(h.id)}>
                <span aria-hidden="true">{it.fixado ? "★" : "☆"}</span><span className="so-leitor">{it.fixado ? "Tirar de fixados" : "Fixar"} {h.nome}</span>
              </button>
            </li>
          );
        })}
      </ul>
    </nav>
  );
}
