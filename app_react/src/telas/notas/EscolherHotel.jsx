// "Nova nota fiscal" com todos os hotéis na tela: pergunta de qual hotel é, para a nota nunca nascer no hotel errado.
import { Fragment, useState } from "react";
import Icone from "../../componentes/Icone.jsx";
import Janela from "../../componentes/Janela.jsx";
import { filtrarHoteis } from "./hoteis.js";

export default function EscolherHotel({ hoteis, aoEscolher, aoFechar }) {
  const [busca, setBusca] = useState("");
  const achados = filtrarHoteis(hoteis, busca);
  return (
    <Janela titulo="Nova nota fiscal" sub="De qual hotel é esta nota?" largura={520} aoFechar={aoFechar}>
      <label className="nf-busca">
        <Icone nome="busca" tamanho={15} />
        <span className="so-leitor">Procurar hotel</span>
        <input type="search" value={busca} placeholder="Hotel, cidade ou CNPJ" onChange={(e) => setBusca(e.target.value)}
          onKeyDown={(e) => { if (e.key === "Enter" && achados.length === 1) { e.preventDefault(); aoEscolher(achados[0].id); } }} />
      </label>
      <ul className="nf-lat-lista nf-escolher">
        {achados.map((h, i) => (
          <Fragment key={h.id}>
            {h.agente !== achados[i - 1]?.agente && h.agente && <li className="nf-lat-titulo">{h.agente}</li>}
            <li><button type="button" className="nf-lat-item" onClick={() => aoEscolher(h.id)}>
              <span className="nf-lat-nome"><b>{h.nome}</b><small>{h.municipio}</small></span><Icone nome="direita" tamanho={15} />
            </button></li>
          </Fragment>
        ))}
        {achados.length === 0 && <li className="nf-lat-nada">Nenhum hotel com esse nome.</li>}
      </ul>
    </Janela>
  );
}
