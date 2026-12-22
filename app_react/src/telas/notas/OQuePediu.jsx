// O que o hóspede escreveu, na coluna da esquerda da conferência, ao lado do campo que ele preenche (não é preciso lembrar nem rolar para
// comparar). Tudo em MAIÚSCULAS e documento só com números, como o João pediu; um clique copia. Nada daqui muda a nota sozinho.
import Botao from "../../componentes/Botao.jsx";
import Copiar from "./Copiar.jsx";
import { emailInteiro } from "./FichaPedido.jsx";
import { itensPorExtenso } from "./organizar.js";
import { telefone } from "./previa.js";
import { brl, documentoLimpo, ehCnpj, isoDe, noites, so } from "./regras.js";

const Linha = ({ nome, copia, comoEsta, children }) => (children ? (
  <div className={comoEsta ? "como-esta" : undefined}><dt>{nome}</dt><dd>{copia ? <Copiar texto={children} copia={copia} oque={nome} /> : children}</dd></div>
) : null);
const Doc = ({ doc }) => { const d = documentoLimpo(doc); return <Linha nome={ehCnpj(doc) ? "CNPJ" : "CPF"} copia={d}>{d}</Linha>; };

export function PediuQuem({ p }) {
  const mesma = p.doc_titular ? so(p.doc_titular) === so(p.doc) : !p.titular || p.titular === p.nome;
  return (
    <>
      <dl className="nf-pediu">
        <Linha nome="Nome">{p.nome}</Linha>
        <Doc doc={p.doc} />
        <Linha nome="CEP" copia={so(p.cep)}>{so(p.cep)}</Linha>
        <Linha nome="Telefone" copia={so(p.telefone)}>{p.telefone && telefone(p.telefone)}</Linha>
        <Linha nome="E-mail" copia={p.email} comoEsta>{p.email && emailInteiro(p.email)}</Linha>
      </dl>
      {(p.titular || p.doc_titular) && (
        <div className="nf-titular">
          <h4>Hóspede da reserva</h4>
          <dl className="nf-pediu">{mesma ? <Linha nome="Nome">A mesma pessoa</Linha> : <><Linha nome="Nome">{p.titular}</Linha><Doc doc={p.doc_titular} /></>}</dl>
          <p>Só para achar a reserva. Não entra na nota.</p>
        </div>
      )}
    </>
  );
}

export function PediuEstadia({ p }) {
  const n = noites(isoDe(p.checkin), isoDe(p.checkout));
  return (
    <dl className="nf-pediu">
      <Linha nome="Check-in">{p.checkin}</Linha>
      <Linha nome="Check-out">{p.checkout}</Linha>
      <Linha nome="Noites">{n > 0 && String(n)}</Linha>
      <Linha nome="Acompanhantes">{p.acompanhantes}</Linha>
    </dl>
  );
}

// O valor só vira campo por um clique, e o clique é dele.
export function PediuItens({ p, c, f, aoUsar }) {
  const valor = p.valor_num, n = c.n || c.pelasDatas || 0;
  const porNoite = valor && n > 1 && Math.round(valor * 100) % n === 0 ? valor / n : null;   // só quando dá certo, sem arredondar
  return (
    <>
      <dl className="nf-pediu">
        <Linha nome="Pediu na nota">{itensPorExtenso(p)}</Linha>
        <Linha nome="Dividir">{p.partes > 1 && `Em ${p.partes} notas`}</Linha>
        <Linha nome="Estacionamento">{p.separar_estacionamento && "Em outra nota"}</Linha>
        <Linha nome="Valor que escreveu">{p.valor_informado && (valor ? brl(valor) : p.valor_informado)}</Linha>
      </dl>
      {valor > 0 && f.inc.diarias && n >= 1 && (
        <div className="nf-botoes">
          <Botao pequeno onClick={() => aoUsar(valor)}>Usar como 1 diária</Botao>
          {porNoite && <Botao pequeno onClick={() => aoUsar(porNoite)}>É o total: {brl(porNoite)} por noite</Botao>}
        </div>
      )}
      {p.valor_informado && <p>Só uma dica: o que vale é o print.</p>}
    </>
  );
}

export const PediuDescricao = ({ p }) => <dl className="nf-pediu"><Linha nome="Descrição pedida">{p.descricao || "Não pediu nada"}</Linha></dl>;
