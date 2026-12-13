// Pendentes: os pedidos de nota do formulário do Cecomtur que ainda não têm NF (ADR-22). Cada linha tem um botão pequeno
// "Conferir": abre a tela de emissão com os dados do hóspede já no lugar. Depois de conferida, a linha fica verde e ganha o
// botão "Emitir". Quem confere e quem emite é sempre o João; o valor vem do print (ou digitado), nunca do formulário.
import { useEffect } from "react";
import Botao from "../../componentes/Botao.jsx";
import Etiqueta from "../../componentes/Etiqueta.jsx";
import { Bolinha } from "../../componentes/Bloco.jsx";
import { carregarPendentes } from "./acoes.js";
import { formVazio, formatarDoc } from "./regras.js";
import { ler, mudar, useLoja } from "./loja.js";

const quando = (p) => (p.carimbo ? p.carimbo.slice(0, 16) : p.data);

// O que o formulário já sabe do hóspede. O resto (valores, diárias) vem do print.
export function formDoPedido(p) {
  return { ...formVazio(), tomador_nome: String(p.nome || "").trim().toUpperCase(), tomador_doc: formatarDoc(p.doc || ""),
    tomador_cep: p.cep || "", checkin: p.checkin || "", checkout: p.checkout || "" };
}

export function abrirPedido(p, { emitir = false } = {}) {
  const pronta = ler().prontas[p.chave];
  mudar({ aba: "emitir", etapa: "conferente", ativo: p.chave, form: pronta ? pronta.form : formDoPedido(p), leitura: null, print: null,
    resposta: null, emissao: null, conferido: pronta ? pronta.marca : "", empresa: null, emitirAoPronto: emitir && !!pronta,
    novas: [] });
}

export default function Pendentes() {
  const { pendentes, erroPendentes, novas, prontas, feitas, ativo } = useLoja();
  useEffect(() => { carregarPendentes(); }, []);

  if (pendentes === null) {
    return (
      <section className="bloco vidro nf-vazio">
        <p className="resposta" role="status">{erroPendentes || "Procurando os pedidos do formulário…"}</p>
        {erroPendentes && <Botao icone="atualizar" onClick={carregarPendentes}>Tentar de novo</Botao>}
      </section>
    );
  }
  const lista = pendentes.filter((p) => !feitas.includes(p.chave));
  const prontasN = lista.filter((p) => prontas[p.chave]).length;
  return (
    <section className="bloco vidro entra nf-pendentes">
      <div className="nf-historico-topo">
        <p className="resposta">
          {lista.length === 0 ? "Nenhum pedido esperando nota."
            : <><b>{lista.length} {lista.length === 1 ? "pedido esperando" : "pedidos esperando"}</b>{prontasN > 0 && <> · <b>{prontasN} pronto{prontasN === 1 ? "" : "s"} para emitir</b></>}.</>}
        </p>
        <Botao pequeno icone="atualizar" onClick={carregarPendentes}>Atualizar</Botao>
      </div>
      {erroPendentes && <p className="nf-situacao ruim" role="alert">{erroPendentes}</p>}
      {lista.length === 0 ? (
        <div className="nf-vazio">
          <Bolinha icone="nota" tamanho={56} />
          <p className="resposta">Quando um hóspede do Cecomtur preencher o formulário, o pedido aparece aqui sozinho.</p>
        </div>
      ) : (
        <ul className="nf-pend-lista" aria-label="Pedidos esperando nota">
          {lista.map((p) => {
            const pronta = !!prontas[p.chave];
            return (
              <li key={p.chave} className={`nf-pend${pronta ? " pronta" : ""}${novas.includes(p.chave) ? " nova" : ""}${ativo === p.chave ? " aberta" : ""}`}>
                <div className="nf-pend-quem">
                  <b>{p.nome || "Sem nome no formulário"}</b>
                  <small className="nf-sub">{p.doc ? formatarDoc(p.doc) : "sem documento"} · pediu em {quando(p)}{p.checkin && p.checkout ? ` · ${p.checkin} a ${p.checkout}` : ""}</small>
                  {p.valor_informado && <small className="nf-sub">Valor que o hóspede escreveu: {p.valor_informado} (só uma dica; o total vem do print)</small>}
                </div>
                <div className="nf-pend-sinais">
                  {p.partes > 1 && <Etiqueta tipo="ambar">Dividida em {p.partes}</Etiqueta>}
                  {p.em_tratamento && <Etiqueta tipo="azul">Alguém já está tratando</Etiqueta>}
                  {novas.includes(p.chave) && <Etiqueta tipo="verde">Novo</Etiqueta>}
                  {pronta && <Etiqueta tipo="verde" icone="check">Conferida</Etiqueta>}
                </div>
                <div className="nf-botoes fim">
                  <Botao pequeno tipo={pronta ? "contorno" : "principal"} icone="check" onClick={() => abrirPedido(p)}>{pronta ? "Rever" : "Conferir"}</Botao>
                  {pronta && <Botao pequeno tipo="verde" icone="enviar" onClick={() => abrirPedido(p, { emitir: true })}>Emitir</Botao>}
                </div>
              </li>
            );
          })}
        </ul>
      )}
    </section>
  );
}
