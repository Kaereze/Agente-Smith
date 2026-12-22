// A folha da prévia: tudo o que vai na nota, na ordem de quem lê (quem emite, quem recebe, o serviço, o valor, os tributos).
// Curta de propósito: tem de caber inteira ao lado dos dados.
import Etiqueta from "../../componentes/Etiqueta.jsx";
import { brl, dataBR, formatarDoc } from "./regras.js";
import { cepPontuado, codigoDoServico, nbsPontuado, telefone } from "./previa.js";

const Dado = ({ rotulo, children, falta }) => (
  <div className="nf-dado"><dt>{rotulo}</dt><dd className={falta ? "falta" : undefined}>{children}</dd></div>
);

export default function Previa({ modelo: m, itens, base, cidade, estada, selo, emitida }) {
  const t = m.tomador, e = t?.endereco;
  const percentual = (v) => (v === "" ? "-" : `${String(v).replace(".", ",")}%`);
  const vai = itens.filter((x) => x.entra);
  const naoVai = itens.filter((x) => !x.entra).map((x) => x.nome.toLowerCase());
  const endereco = e ? [
    [e.rua, e.numero, e.complemento].filter(Boolean).join(", "),
    [e.bairro, cidade || (e.cmun ? `município IBGE ${e.cmun}` : ""), e.cep ? `CEP ${cepPontuado(e.cep)}` : ""].filter(Boolean).join(" · "),
  ].filter(Boolean) : [];
  return (
    <article className="nf-folha" aria-label="Prévia da nota">
      <header className="nf-folha-topo">
        <h3>Nota de serviço (NFS-e)</h3>
        <Etiqueta tipo={selo.tipo}>{selo.texto}</Etiqueta>
        <p>
          {m.numero ? `DPS nº ${m.numero}${emitida ? "" : " (previsto)"} · ` : ""}série {m.serie}
          {m.competencia ? ` · competência ${dataBR(m.competencia)}` : ""} · {base.municipio}
        </p>
      </header>

      <section className="nf-curta">
        <h4>Quem emite</h4>
        <p>
          CNPJ {formatarDoc(m.prestador.doc)}
          {m.prestador.fone ? ` · telefone ${telefone(m.prestador.fone)}` : ""}
          {m.prestador.im ? ` · inscrição municipal ${m.prestador.im}` : ""}
        </p>
      </section>

      <section>
        <h4>Quem recebe</h4>
        {t ? (
          <dl>
            <Dado rotulo="Nome" falta={!t.nome}>{t.nome || "Sem nome"}</Dado>
            <Dado rotulo={t.doc.replace(/\W/g, "").length === 14 ? "CNPJ" : "CPF"} falta={!t.doc}>{t.doc ? formatarDoc(t.doc) : "Sem documento"}</Dado>
            <Dado rotulo="Endereço">
              {endereco.length ? endereco.map((linha) => <div key={linha}>{linha}</div>) : <span className="nf-apagado">Não vai na nota</span>}
            </Dado>
          </dl>
        ) : <p className="nf-apagado">Hóspede não identificado: a nota sai sem nome e sem documento.</p>}
        {estada && <p className="nf-fora">Estada nº {estada} (não vai na nota, só no nome do arquivo)</p>}
      </section>

      <section>
        <h4>Serviço, como vai escrito</h4>
        <p className={m.descricao ? "nf-servico" : "nf-apagado"}>{m.descricao || "A descrição se monta com os dados preenchidos."}</p>
        <p className="nf-fora">Hospedagem, código {codigoDoServico(m.codigo)}{m.nbs ? ` · NBS ${nbsPontuado(m.nbs)}` : ""}</p>
      </section>

      <section>
        <h4>Valor</h4>
        <ul className="nf-composicao">
          {vai.map((x) => (
            <li key={x.item}>
              <span>{x.nome}{x.detalhe && <small>{x.detalhe}</small>}</span>
              <b>{brl(x.valor)}</b>
            </li>
          ))}
        </ul>
        <p className="nf-fora">{vai.length === 0 ? "Nada entra na nota ainda." : naoVai.length ? `Não entra: ${naoVai.join(", ")}.` : "Todos os itens entram."}</p>
        <div className="nf-total"><span>Total da nota</span><b>{Number.isFinite(m.valor) ? brl(m.valor) : "R$ —"}</b></div>
        <p className="nf-fora">O governo recebe o total e a descrição; a divisão por item só aparece dentro da descrição.</p>
      </section>

      <section className="nf-curta">
        <h4>Tributos aproximados</h4>
        <p>{m.simples ? `Simples Nacional ${percentual(m.simples)}` : `Federais ${percentual(m.tributos[0])} · estaduais ${percentual(m.tributos[1])} · municipais ${percentual(m.tributos[2])}`}</p>
      </section>
    </article>
  );
}
