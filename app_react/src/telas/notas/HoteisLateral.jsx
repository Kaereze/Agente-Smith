// Os hotéis dos Pendentes, com a cara das pastas da Caixa de entrada: busca, todos, fixados (alfinete) e, por agente, quem tem pedido.
import { useMemo, useState } from "react";
import Escolha from "../../componentes/Escolha.jsx";
import Icone from "../../componentes/Icone.jsx";
import { organizarLateral, totalDe } from "./lateral.js";
import { noFiltro, opcoesDe } from "./organizar.js";

const validade = (h) => (typeof h.certificado_dias === "number" && h.certificado_dias <= 30
  ? (h.certificado_dias < 0 ? "Certificado vencido" : `Certificado vence em ${h.certificado_dias} ${h.certificado_dias === 1 ? "dia" : "dias"}`) : "");

// Agente e região: escolhem quais hotéis aparecem aqui do lado e na lista. Cada um só oferece o que existe no outro (nunca uma escolha vazia).
export function FiltrosDeHotel({ hoteis, contagem, filtros, aoFiltrar }) {
  const um = (campo, nome, rotulo) => {
    const valor = filtros[campo], opcoes = opcoesDe(campo, hoteis.filter((h) => noFiltro(h, { ...filtros, [campo]: "" })), contagem);
    return (
      <Escolha rotulo={rotulo} valor={valor} opcoes={opcoes} classe={`nf-filtro${valor ? " on" : ""}`} aoEscolher={(v) => aoFiltrar({ [campo]: v })}
        resumo={valor ? (opcoes.find(([v]) => v === valor)?.[1] || valor).replace(/ \(\d+\)$/, "") : nome} />
    );
  };
  return <>{um("agente", "Agente", "Filtrar por agente")}{um("regiao", "Região", "Filtrar por região")}</>;
}

export default function HoteisLateral({ hoteis, contagem, escolhido, aoEscolher, fixados, aoFixar }) {
  const [busca, setBusca] = useState("");
  const [outros, setOutros] = useState(false);
  const itens = useMemo(() => organizarLateral({ hoteis, contagem, fixados, busca, mostrarOutros: outros }), [hoteis, contagem, fixados, busca, outros]);
  const total = totalDe(Object.fromEntries(hoteis.map((h) => [h.id, contagem[h.id]]).filter(([, c]) => c)));
  let parte = "";   // o hotel fixado aparece duas vezes (no alto e no lugar dele): a chave leva o título de cima
  return (
    <nav className="nf-lateral" aria-label="Hotéis">
      <label className="nf-busca">
        <Icone nome="busca" tamanho={15} />
        <span className="so-leitor">Procurar hotel</span>
        <input type="search" value={busca} placeholder="Hotel, cidade ou CNPJ" onChange={(e) => setBusca(e.target.value)} />
      </label>
      <button type="button" className="nf-lat-item" aria-pressed={escolhido === ""} onClick={() => aoEscolher("")}>
        <Icone nome="hotel" tamanho={17} /><span className="nf-lat-nome"><b>Todos os hotéis</b></span>
        {total.n > 0 && <span className="nf-n">{total.n}</span>}
      </button>
      <ul className="nf-lat-lista">
        {itens.map((it) => {
          if (it.tipo === "titulo") { parte = it.texto; return <li key={`t-${parte}`} className="nf-lat-titulo">{it.texto}</li>; }
          if (it.tipo === "nada") return <li key="nada" className="nf-lat-nada">Nenhum hotel com esse nome.</li>;
          if (it.tipo === "mais") {
            return (
              <li key="mais"><button type="button" className="nf-lat-mais" aria-expanded={it.aberto} onClick={() => setOutros(!it.aberto)}>
                {it.aberto ? "Esconder os hotéis sem pedidos" : `Mostrar ${it.n === 1 ? "o outro hotel" : `os outros ${it.n} hotéis`}`}
              </button></li>
            );
          }
          const h = it.hotel, aviso = it.n ? "" : validade(h);   // com pedido, o aviso está no quadro do hotel, na lista
          return (
            <li key={`${parte}-${h.id}`} className="nf-lat-linha">
              <button type="button" className="nf-lat-item" aria-pressed={escolhido === h.id} onClick={() => aoEscolher(escolhido === h.id ? "" : h.id)}>
                <span className="nf-lat-nome"><b>{h.nome}</b><small>{h.municipio}</small>{aviso && <small className="nf-atencao">{aviso}</small>}</span>
                {it.n > 0 && <span className="nf-n">{it.n}</span>}
              </button>
              <button type="button" className={`nf-lat-estrela${it.fixado ? " on" : ""}`} aria-pressed={it.fixado} title={it.fixado ? "Tirar dos fixados" : "Fixar no alto"} onClick={() => aoFixar(h.id)}>
                <Icone nome="alfinete" tamanho={16} /><span className="so-leitor">{it.fixado ? "Tirar dos fixados" : "Fixar no alto"}: {h.nome}</span>
              </button>
            </li>
          );
        })}
      </ul>
    </nav>
  );
}
