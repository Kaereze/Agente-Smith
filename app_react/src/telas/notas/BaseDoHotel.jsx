// O que se digita fora do Painel (portal da prefeitura, sistema do hotel): município de prestação e CNPJ de quem emite. Um clique copia.
// Aparece igual na lista (em cada hotel) e na conferência (no alto).
import Icone from "../../componentes/Icone.jsx";
import Copiar from "./Copiar.jsx";
import { documentoLimpo, formatarDoc } from "./regras.js";

export default function BaseDoHotel({ hotel: h }) {
  return (
    <div className="nf-hotel-base">
      {h.municipio && <span className="nf-par"><Icone nome="mapa" tamanho={15} /><small>Município de prestação</small><Copiar texto={h.municipio} copia={h.municipio.split("/")[0].trim()} oque="Município" /></span>}
      {h.prestador_cnpj && <span className="nf-par"><small>CNPJ</small><Copiar texto={formatarDoc(h.prestador_cnpj)} copia={documentoLimpo(h.prestador_cnpj)} oque="CNPJ do hotel" /></span>}
    </div>
  );
}
