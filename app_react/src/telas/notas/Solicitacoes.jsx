// Solicitações por e-mail do Cecomtur (ADR-25): e-mails que pedem nota e não são o formulário. O Painel lê o que está ESCRITO
// (CPF/CNPJ, nome, estada, período, valor) e mostra o que falta. Só ajuda a preencher: quem confere e emite é o João.
import { useLoja } from "./loja.js";
import Botao from "../../componentes/Botao.jsx";
import Etiqueta from "../../componentes/Etiqueta.jsx";
import { carregarSolicitacoes } from "./acoes.js";
import { formatarDoc } from "./regras.js";
import { andamento, pedidoDaSolicitacao } from "./secoes.js";

const quando = (iso) => { const m = String(iso || "").match(/(\d{4})-(\d{2})-(\d{2})[ T](\d{2}:\d{2})/); return m ? `${m[3]}/${m[2]} ${m[4]}` : ""; };

export default function Solicitacoes({ abrir, excluir, chavesProntas, emitirVarias, hotelFiltro = "" }) {
  const loja = useLoja();
  const { solicitacoes, erroSolicitacoes, lendoSolicitacoes, escondidas } = loja;
  const lista = (solicitacoes?.lista || []).filter((s) => !escondidas.includes(s.chave) && !andamento(pedidoDaSolicitacao(s), loja).completo
    && (!hotelFiltro || (s.hotel_id || "cecomtur") === hotelFiltro));
  const comDados = lista.filter((s) => s.tem), semDados = lista.filter((s) => !s.tem);
  return (
    <section className="nf-solic" aria-label="Solicitações por e-mail">
      <div className="nf-solic-topo">
        <div>
          <h3>Solicitações por e-mail</h3>
          <p className="nf-sub">E-mails que pedem nota sem usar o formulário (QR code). O texto é livre, então pode faltar dado: o Painel lê só o que está escrito e o resto fica como “falta”.</p>
        </div>
        <Botao pequeno icone="atualizar" desligado={lendoSolicitacoes} onClick={carregarSolicitacoes}>
          {lendoSolicitacoes ? "Lendo os e-mails…" : solicitacoes ? "Ler de novo" : "Ler solicitações por e-mail"}
        </Botao>
      </div>
      {erroSolicitacoes && <p className="nf-situacao ruim" role="alert">{erroSolicitacoes}</p>}
      {lendoSolicitacoes && <p className="resposta" role="status"><i className="nf-gira" aria-hidden="true" /> Lendo o texto de cada e-mail no PC dele. Pode levar um minuto.</p>}
      {solicitacoes && !lendoSolicitacoes && (
        <>
          <p className="nf-pend-fonte">{solicitacoes.candidatos} {solicitacoes.candidatos === 1 ? "e-mail pede nota" : "e-mails pedem nota"}: {comDados.length} com dados lidos, {semDados.length} sem dados.
            {solicitacoes.falhas > 0 && <span className="aviso"> {solicitacoes.falhas} não puderam ser lidos agora (PC desligado ou sem rede).</span>}</p>
          <ul className="nf-pend-lista">
            {comDados.map((s) => {
              const p = pedidoDaSolicitacao(s);
              const a = andamento(p, loja);
              const pronta = a.faltam === 0 && a.conferidas > 0;   // conferida: a linha fica verde e ganha o Emitir, como as do formulário
              return (
                <li key={s.chave} className={`nf-pend${pronta ? " pronta" : s.completo ? "" : " parcial"}`}>
                  <div className="nf-pend-quem">
                    <b className="nf-pend-nome">{s.hotel_nome ? `${s.hotel_nome} · ` : ""}{s.remetente || s.de || "Sem remetente"}</b>
                    <span className="nf-pend-dados"><span><i>Assunto</i> {s.assunto || "—"}</span><span><i>Chegou</i> {quando(s.recebido) || "—"}</span>{s.estada && <span><i>Estada</i> {s.estada}</span>}
                      {s.checkin && <span><i>Período</i> {s.checkin} a {s.checkout}</span>}</span>
                    {s.pessoas.map((x) => (
                      <small key={x.parte} className="nf-pend-dica">{s.pessoas.length > 1 ? `NF ${x.parte}: ` : "Nota para: "}{x.nome || "sem nome"} · {x.doc ? formatarDoc(x.doc) : "sem documento"}{x.valor ? ` · R$ ${x.valor}` : ""}{x.confianca?.doc === "media" ? " · documento solto no texto, confira" : x.confianca?.doc === "baixa" ? " · documento não confere" : ""}</small>
                    ))}
                    {(s.avisos || []).map((a) => <small key={a} className="nf-pend-dica atencao">{a}</small>)}
                    {s.confianca_datas === "media" && <small className="nf-pend-dica">Datas lidas de uma frase solta: confira com a reserva.</small>}
                    {s.titular && <small className="nf-pend-dica">Titular da reserva escrito no e-mail: {s.titular}</small>}
                  </div>
                  <div className="nf-pend-sinais">
                    {pronta && <Etiqueta tipo="verde">{a.n > 1 ? `Conferida (${a.conferidas})` : "Conferida"}</Etiqueta>}
                    {!pronta && a.conferidas > 0 && <Etiqueta tipo="azul">{a.conferidas} de {a.n} conferidas</Etiqueta>}
                    <Etiqueta tipo={s.completo ? "verde" : "ambar"}>{s.completo ? "Dados completos" : `Falta: ${s.falta.filter((f) => f === "nome" || f === "documento" || f === "documento válido").join(", ") || "conferir"}`}</Etiqueta>
                    {s.completo && s.falta.length > 0 && <small className="nf-sub">Sem {s.falta.join(", ")} no e-mail.</small>}
                  </div>
                  <div className="nf-pend-acoes">
                    {pronta
                      ? <><Botao tipo="verde" icone="enviar" onClick={() => (a.n > 1 ? emitirVarias(chavesProntas(p)) : abrir(p, { emitir: true }))}>Emitir</Botao>
                        <Botao tipo="fantasma" onClick={() => abrir(p)}>Rever</Botao></>
                      : <Botao tipo="principal" icone="check" onClick={() => abrir(p)}>{loja.rascunhos[p.chave] ? "Continuar" : "Conferir"}</Botao>}
                    <Botao tipo="fantasma" icone="lixo" titulo="Excluir da Caixa de entrada" onClick={() => excluir(p)}><span className="so-leitor">Excluir</span></Botao>
                  </div>
                </li>
              );
            })}
          </ul>
          {semDados.length > 0 && (
            <details className="nf-solic-sem">
              <summary>{semDados.length} {semDados.length === 1 ? "e-mail sem dados para ler" : "e-mails sem dados para ler"} (conversa, encaminhamento ou anexo)</summary>
              <ul>{semDados.map((s) => <li key={s.chave}><b>{s.remetente || s.de}</b> · {s.assunto || "sem assunto"} · {quando(s.recebido)}</li>)}</ul>
              <p className="nf-sub">Abra esses e-mails na Caixa de entrada e use “Preencher à mão” se for pedido de nota.</p>
            </details>
          )}
        </>
      )}
    </section>
  );
}
