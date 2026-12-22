// Um pedido do formulário na lista: tudo o que o hóspede escreveu, em quatro partes sempre no mesmo lugar (quem recebe a nota, a reserva, o que
// ele pediu e a situação). Um clique no dado copia. Teclado na linha: Enter abre, ↑ ↓ andam, Delete descarta.
import Icone from "../../componentes/Icone.jsx";
import Copiar from "./Copiar.jsx";
import { cepPontuado, telefone } from "./previa.js";
import { brl, documentoLimpo, ehCnpj, formatarDoc, isoDe, noites, so } from "./regras.js";
import { itensPorExtenso, quandoPediu } from "./organizar.js";

const curta = (t) => String(t).slice(0, 5);   // "10/12/2026" -> "10/12"
function periodo(p) {
  const n = noites(isoDe(p.checkin), isoDe(p.checkout));
  if (p.checkin && p.checkout) return `${curta(p.checkin)} a ${curta(p.checkout)}${n > 0 ? ` · ${n} ${n === 1 ? "noite" : "noites"}` : ""}`;
  return p.checkin ? `Entrada ${curta(p.checkin)}` : p.checkout ? `Saída ${curta(p.checkout)}` : "Período não informado";
}
// endereço comprido quebra no @, nunca no meio de uma palavra
export const emailInteiro = (t) => { const i = String(t).lastIndexOf("@"); return i > 0 ? <>{t.slice(0, i)}<wbr />{t.slice(i)}</> : t; };

const Par = ({ nome, children }) => <span className="nf-par"><small>{nome}</small>{children}</span>;
const Doc = ({ doc }) => <Copiar texto={formatarDoc(doc)} copia={documentoLimpo(doc)} oque={ehCnpj(doc) ? "CNPJ" : "CPF"} />;

export default function FichaPedido({ p, hoje, estada, motivos, sinais, situacao, classe, acoes, aoAbrir, aoExcluir }) {
  const mesmaPessoa = p.doc_titular ? so(p.doc_titular) === so(p.doc) : !p.titular || p.titular === p.nome;
  function tecla(ev) {
    if (ev.target !== ev.currentTarget) return;
    if (ev.key === "Delete") { ev.preventDefault(); aoExcluir(); }
    else if (ev.key === "Enter") { ev.preventDefault(); aoAbrir(); }
    else if (ev.key === "ArrowDown" || ev.key === "ArrowUp") {
      const linhas = [...document.querySelectorAll(".nf-pend")], alvo = linhas[linhas.indexOf(ev.currentTarget) + (ev.key === "ArrowDown" ? 1 : -1)];
      if (alvo) { ev.preventDefault(); alvo.focus(); }
    }
  }
  return (
    <li tabIndex={0} data-chave={p.chave} className={`nf-pend${classe}`} onKeyDown={tecla}>
      <div className="nf-z">
        <b className="nf-pend-nome">{p.nome || "Sem nome no formulário"}</b>
        <p>{p.doc ? <Par nome={ehCnpj(p.doc) ? "CNPJ" : "CPF"}><Doc doc={p.doc} /></Par> : <span className="nf-falta">CPF/CNPJ não informado</span>}
          {p.cep && <Par nome="CEP"><Copiar texto={cepPontuado(p.cep)} copia={so(p.cep)} oque="CEP" /></Par>}</p>
        {(p.telefone || p.email) && <p>{p.telefone && <Copiar texto={telefone(p.telefone)} copia={so(p.telefone)} oque="Telefone" />}{p.email && <Copiar texto={emailInteiro(p.email)} copia={p.email} oque="E-mail" />}</p>}
      </div>
      <div className="nf-z">
        <small className="nf-z-rot">Reserva</small>
        <b>{periodo(p)}</b>
        <p><Par nome="Nº da estada">{estada ? <Copiar texto={estada} oque="Nº da estada" /> : <span className="nf-falta">falta</span>}</Par></p>
        {p.origem !== "manual" && <p><Par nome="Titular">{mesmaPessoa ? "a mesma pessoa" : p.titular || "sem nome"}</Par>{!mesmaPessoa && p.doc_titular && <Par nome="CPF"><Doc doc={p.doc_titular} /></Par>}</p>}
      </div>
      <div className="nf-z">
        <small className="nf-z-rot">Pediu na nota</small>
        {p.origem === "manual" ? <b>Nota sem formulário</b> : <b>{itensPorExtenso(p)}</b>}
        {p.valor_informado && <p title="Só uma dica: o valor da nota vem do print da reserva"><Par nome="Valor que escreveu">{p.valor_num ? brl(p.valor_num) : p.valor_informado}</Par></p>}
        {p.partes > 1 && <p>Dividir em {p.partes} notas</p>}
        {!!p.separar_estacionamento && <p>Estacionamento em outra nota</p>}
        {p.acompanhantes && <p><Par nome="Acompanhantes">{p.acompanhantes}</Par></p>}
      </div>
      <div className="nf-z nf-pend-fim">
        <div className="nf-pend-situacao">{situacao}<time>{quandoPediu(p.carimbo, hoje)}</time></div>
        <div className="nf-pend-acoes">{acoes}</div>
      </div>
      {(p.descricao || motivos.length > 0 || sinais) && (
        <div className="nf-pend-notas">
          {sinais}
          {motivos.map((t) => <p key={t} className="nf-atencao"><Icone nome="alerta" tamanho={14} />{t}</p>)}
          {p.descricao && <p><small>Escreveu para a descrição</small> {p.descricao}</p>}
        </div>
      )}
    </li>
  );
}
