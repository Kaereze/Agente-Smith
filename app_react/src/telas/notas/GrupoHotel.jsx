// Um hotel na lista de pendentes: o nome, o que se digita fora do Painel (município de prestação e CNPJ, um clique copia), o agente, a região
// e, em "Dados do hotel", o resto do cadastro da nota. Os pedidos dele vêm embaixo.
import Etiqueta from "../../componentes/Etiqueta.jsx";
import Icone from "../../componentes/Icone.jsx";
import BaseDoHotel from "./BaseDoHotel.jsx";
import { codigoDoServico, nbsPontuado, telefone } from "./previa.js";

const por100 = (v) => (v === null || v === undefined || v === "" ? "—" : `${String(v).replace(".", ",")}%`);
const dias = (n) => `${n} ${n === 1 ? "dia" : "dias"}`;
const validade = (n) => (n < 0 ? "Certificado vencido" : `Certificado vence em ${dias(n)}`);

function cadastro(h) {
  const tributos = h.p_tot_trib_sn ? `Simples Nacional, ${por100(h.p_tot_trib_sn)}` : h.p_tot_trib?.length ? `${h.p_tot_trib.map(por100).join(" / ")} (federal / estadual / municipal)` : "";
  return [["Série da nota", h.serie], ["Código do serviço", h.cod_trib_nac && codigoDoServico(h.cod_trib_nac)], ["NBS", h.nbs && nbsPontuado(h.nbs)],
    ["Tributos aproximados", tributos], ["Telefone", h.prestador_fone && telefone(h.prestador_fone)], ["Caixa de e-mail", h.email],
    ["Certificado", Number.isInteger(h.certificado_dias) ? (h.certificado_dias < 0 ? "vencido" : `vence em ${dias(h.certificado_dias)}`) : ""]].filter(([, v]) => v);
}

export default function GrupoHotel({ hotel: h, total, aberto, aoAbrir, children }) {
  const dados = cadastro(h);
  return (
    <section className="nf-hotel" aria-label={h.nome}>
      <header className="nf-hotel-cab">
        <h3>{h.nome} <span>{total} {total === 1 ? "pedido" : "pedidos"}</span></h3>
        <BaseDoHotel hotel={h} />
        <div className="nf-hotel-fim">
          {Number.isInteger(h.certificado_dias) && h.certificado_dias <= 30 && <Etiqueta tipo={h.certificado_dias < 0 ? "vermelho" : "ambar"} icone="alerta">{validade(h.certificado_dias)}</Etiqueta>}
          {(h.agente || h.regiao) && (
            <span className="nf-hotel-quem">
              {h.agente && <span className="nf-par"><Icone nome="pessoa" tamanho={15} /><small>Agente</small>{h.agente}</span>}
              {h.regiao && <span className="nf-par"><small>Região</small>{h.regiao}</span>}
            </span>
          )}
          {dados.length > 0 && <button type="button" className="nf-hotel-mais" aria-expanded={aberto} onClick={aoAbrir}>Dados do hotel<Icone nome="seta" tamanho={14} /></button>}
        </div>
      </header>
      {aberto && dados.length > 0 && (
        <dl className="nf-hotel-dados">{dados.map(([nome, valor]) => <div key={nome}><dt>{nome}</dt><dd>{valor}</dd></div>)}</dl>
      )}
      <ul className="nf-pend-lista">{children}</ul>
    </section>
  );
}
