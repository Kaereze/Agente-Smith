// Em cima da janela de envio: em qual conversa do hóspede a nota vai como RESPOSTA, para ficar junto das tratativas.
// O Painel sugere; quem confere, troca e envia é o João. Só vira e-mail novo se não achar nada ou se ele pedir.
import { useEffect, useState } from "react";
import { api } from "../../api.js";
import Botao from "../../componentes/Botao.jsx";
import Etiqueta from "../../componentes/Etiqueta.jsx";
import { dataLonga } from "../correio/Leitura.jsx";
import { dataBR } from "./regras.js";

const quem = (e) => (e.pasta === "enviado" ? `enviado para ${e.para}` : `de ${e.nome || e.de}`);
const linha = (e) => `${e.motivo ? `${e.motivo} · ` : ""}${quem(e)} · ${dataBR(String(e.quando || "").slice(0, 10))} · ${e.hotel || e.caixa}`;

// Como na Caixa de entrada: a conversa inteira logo abaixo do que vai ser enviado (é o que o Outlook leva junto).
export function Tratativa({ email }) {
  const [t, setT] = useState(null);
  useEffect(() => {
    let vivo = true;
    api("/api/correio/texto?" + new URLSearchParams({ id: email.id, pc: email.pc || "", entry: email.entry || "" }))
      .then((r) => vivo && setT(r.erro || r.ok === false ? { erro: r.erro || r.motivo } : r))
      .catch(() => vivo && setT({ erro: "O PC dono da caixa não respondeu agora." }));
    return () => { vivo = false; };
  }, [email.id]);   // eslint-disable-line react-hooks/exhaustive-deps
  return (
    <>
      <div className="cit-cab"><b>De:</b> {email.pasta === "enviado" ? email.caixa : `${email.nome || email.de} <${email.de}>`}<br />
        <b>Enviado em:</b> {dataLonga(email.quando)}<br /><b>Assunto:</b> {email.assunto || "(sem assunto)"}</div>
      {!t ? <p>Abrindo a conversa no Outlook do PC dono…</p>
        : t.erro ? <p>Não consegui mostrar a conversa aqui ({t.erro}). Ela vai junto no e-mail do mesmo jeito.</p>
        : <><div className="c-texto">{t.texto || "(sem texto)"}</div>{t.citado && <div className="c-texto">{t.citado}</div>}</>}
    </>
  );
}

export default function Conversa({ para, escolhida, lista, busca, procurando, aviso, aoEscolher, aoProcurar }) {
  const [trocando, setTrocando] = useState(false);
  const [texto, setTexto] = useState(busca);
  const pegar = (e) => { setTrocando(false); aoEscolher(e); };
  return (
    <div className={`nf-conversa${escolhida ? "" : " sem"}`} role="region" aria-label="Conversa do hóspede">
      <div className="nf-conversa-topo">
        {escolhida ? (
          <div className="nf-conversa-qual">
            <span><Etiqueta tipo="verde">Vai como resposta</Etiqueta> <b>{escolhida.assunto || "(sem assunto)"}</b></span>
            <small>{linha(escolhida)}</small>
            {escolhida.previa && <small className="previa">{escolhida.previa}</small>}
          </div>
        ) : (
          <div className="nf-conversa-qual">
            <span><Etiqueta tipo="ambar">E-mail novo</Etiqueta> <b>Não vai dentro de uma conversa</b></span>
            <small>{aviso || "Procure a conversa do hóspede em \"Escolher conversa\"."}</small>
          </div>
        )}
        <Botao pequeno onClick={() => setTrocando(!trocando)}>{trocando ? "Fechar" : "Escolher conversa"}</Botao>
      </div>
      {escolhida && para && !`${escolhida.de} ${escolhida.para}`.toLowerCase().includes(para.toLowerCase()) && (
        <p className="nf-conversa-atencao" role="note">A nota vai para <b>{para}</b>, o e-mail informado no pedido. A conversa abaixo é de outro endereço e vai junto: confira.</p>
      )}
      {trocando && (
        <div className="nf-conversa-lista">
          <form onSubmit={(ev) => { ev.preventDefault(); aoProcurar(texto); }}>
            <input value={texto} onChange={(ev) => setTexto(ev.target.value)} aria-label="Procurar a conversa" placeholder="E-mail, nome do hóspede ou nº da reserva" />
            <Botao pequeno tipo="principal" desligado={procurando || texto.trim().length < 3} onClick={() => aoProcurar(texto)}>{procurando ? "Procurando…" : "Procurar"}</Botao>
          </form>
          {!procurando && !lista.length && <small>Nenhum e-mail encontrado nas caixas da Cecomtur.</small>}
          <ul>
            {lista.map((e) => (
              <li key={e.id}><button type="button" aria-pressed={e.id === escolhida?.id} onClick={() => pegar(e)}>
                <b>{e.assunto || "(sem assunto)"}</b><small>{linha(e)}</small></button></li>
            ))}
          </ul>
          {escolhida && <Botao pequeno tipo="fantasma" onClick={() => pegar(null)}>Enviar como e-mail novo</Botao>}
        </div>
      )}
    </div>
  );
}
