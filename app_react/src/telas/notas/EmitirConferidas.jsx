// "Emitir conferidas (N)": o mesmo botão em toda a aba Notas fiscais (lista, conferência, Histórico e Enviar). Leva as conferidas de TODOS os
// hotéis, qualquer que seja o filtro da lista (João, 23/12/2026). Só abre a janela de revisão: nada sai sem o clique dele lá dentro.
import { useState } from "react";
import Botao from "../../componentes/Botao.jsx";
import EmitirLote from "./EmitirLote.jsx";
import { useLoja } from "./loja.js";
import { naFila } from "./organizar.js";
import { andamento, chaveSecao } from "./secoes.js";

export function chavesConferidas(loja) {
  const { prontas, feitas, duvidosas } = loja;
  return naFila(loja).flatMap((p) => Array.from({ length: andamento(p, loja).n }, (_, i) => chaveSecao(p.chave, i))
    .filter((k) => prontas[k] && !feitas.includes(k) && !duvidosas.includes(k)));
}

export default function EmitirConferidas({ base, aoDesligar, numero }) {
  const chaves = chavesConferidas(useLoja());
  const [lote, setLote] = useState(null);
  const motivo = !base?.emissao ? "Emissão desligada: sem o certificado" : chaves.length === 0 ? "Confira uma nota para liberar" : "";
  return (
    <div className="nf-conferidas">
      {motivo && <small>{motivo}</small>}
      <Botao tipo="verde" icone={numero ? undefined : "enviar"} desligado={!!motivo} titulo={motivo || "Abre a lista das conferidas, de todos os hotéis, para você revisar"}
        onClick={() => setLote(chaves)}>{numero && <span className="nf-num" aria-hidden="true">{numero}</span>}Emitir conferidas ({chaves.length})</Botao>
      {lote && <EmitirLote base={base} chaves={lote} aoFechar={() => setLote(null)} aoDesligar={aoDesligar} />}
    </div>
  );
}
