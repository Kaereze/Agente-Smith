// Enviar: as notas já emitidas, para mandar o PDF a quem pediu. Usa a mesma tela de escrever do Painel (sai pela caixa do hotel,
// pelo Outlook do PC dono) com a nota já anexada. Nada sai sozinho: quem clica em Enviar é o João.
import { useEffect, useState } from "react";
import { api } from "../../api.js";
import Botao from "../../componentes/Botao.jsx";
import Etiqueta from "../../componentes/Etiqueta.jsx";
import { useAvisos } from "../../componentes/Avisos.jsx";
import Escrever from "../correio/Escrever.jsx";
import { useEnvios } from "../correio/Envios.jsx";
import { carregarHistorico } from "./acoes.js";
import { useLoja } from "./loja.js";
import { brl, dataBR, valorDaNota } from "./regras.js";
import "../correio/Correio.css";

const nomeDaNota = (n, dados) => dados?.nome || `NF ${n.n_nfse} - ${String(n.tomador || "").toUpperCase()}`.trim();
// a mesma reserva = mesmo titular e estada no nome guardado ("NF 3314 - TITULAR - 410159")
const reservaDe = (dados) => { const p = String(dados?.nome || "").split(" - "); return p.length >= 3 ? p.slice(1).join(" - ") : ""; };

export default function Enviar() {
  const { historico, erroHistorico } = useLoja();
  const { recado } = useAvisos();
  const envios = useEnvios();
  const [dados, setDados] = useState(null);   // null = ainda lendo (para as já enviadas não piscarem na lista)
  const [marcadas, setMarcadas] = useState([]);
  const [escrita, setEscrita] = useState(null);   // { modo, email, extra, chaves }
  const [preparando, setPreparando] = useState(false);

  const lerDados = async (mudanca = {}) => {
    try { const r = await api("/api/nfse/envios", mudanca); setDados((d) => (r?.ok ? r.envios || {} : d || {})); } catch { setDados((d) => d || {}); }
  };
  const [doFormulario, setDoFormulario] = useState({});   // e-mail informado no formulário, para as notas sem um guardado
  useEffect(() => { carregarHistorico(); lerDados(); }, []);   // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => {
    if (!historico?.length) return;
    const lista = historico.filter((n) => n.chave).map((n) => ({ chave: n.chave, doc: n.documento || "", nome: n.tomador || "" }));
    api("/api/nfse/envios", { notas: lista }).then((r) => r?.ok && setDoFormulario(r.do_formulario || {})).catch(() => {});
  }, [historico]);
  const paraDe = (chave) => dados?.[chave]?.para || doFormulario[chave] || "";

  const emitidas = (historico || []).filter((n) => n.situacao === "emitida" && n.pdf && n.chave);
  const notas = dados === null ? [] : emitidas.filter((n) => !dados[n.chave]?.enviada);   // enviada some daqui e fica no Histórico
  const jaForam = emitidas.length - notas.length;
  // uma linha por e-mail: tudo que vai para a mesma pessoa sai junto; sem e-mail, junta só o que é da mesma reserva
  const grupos = [...notas.reduce((m, n) => {
    const k = paraDe(n.chave).toLowerCase() || reservaDe(dados[n.chave]) || n.chave;
    return m.set(k, [...(m.get(k) || []), n]);
  }, new Map())];
  const marcar = (chaves, sim) => setMarcadas((m) => (sim ? [...new Set([...m, ...chaves])] : m.filter((c) => !chaves.includes(c))));
  const escolhidasAgora = marcadas.filter((c) => notas.some((n) => n.chave === c));

  async function preparar(chaves) {
    setPreparando(true);
    try {
      const escolhidas = notas.filter((n) => chaves.includes(n.chave));
      const anexos = [];
      for (const n of escolhidas) {
        const r = await fetch(`/nfse/nota/${n.chave}.pdf`, { credentials: "same-origin" });
        if (!r.ok) throw new Error("pdf");
        const blob = await r.blob();
        const nome = `${nomeDaNota(n, dados?.[n.chave]).replace(/[\\/:*?"<>|]/g, " ")}.pdf`;
        anexos.push({ tipo: "arquivo", nome, file: blob, bytes: blob.size });
      }
      const paras = [...new Set(escolhidas.map((n) => paraDe(n.chave).toLowerCase()).filter(Boolean))];
      const misturou = paras.length > 1;   // pessoas diferentes: o Para fica em branco para ninguém receber a nota de outro sem querer
      if (misturou) recado("Atenção: você marcou notas de e-mails diferentes. Confira e digite o Para.", true);
      const d = misturou ? {} : escolhidas.map((n) => dados?.[n.chave]).find((x) => x?.para || x?.email_id) || {};
      const extra = { anexos, para: misturou ? "" : paras[0] || "", conta: d.conta || "" };
      if (d.email_id) {   // o pedido ainda está na caixa: responde a ele
        const o = await api(`/api/email/opcoes?id=${encodeURIComponent(d.email_id)}`).catch(() => null);
        if (o && !o.erro && o.ok !== false) { setEscrita({ modo: "resp", email: { ...o.email, id: d.email_id }, extra, chaves }); return; }
      }
      if (!extra.conta) {
        const o = await api("/api/email/novo").catch(() => null);
        extra.conta = o?.contas?.find((c) => /cecomtur/i.test(`${c.hotel} ${c.conta}`))?.conta || "";
      }
      setEscrita({ modo: "novo", extra, chaves });
    } catch {
      recado("Não consegui pegar o PDF. A tela de emissão está ligada?", true);
    } finally {
      setPreparando(false);
    }
  }

  function aoEnviado(r, ctx) {
    recado(r.aviso ? `Pedido de envio entregue · ${r.aviso}` : "Pedido de envio entregue");
    const { chaves, modo, extra } = escrita;
    setEscrita(null); setMarcadas([]);
    lerDados({ enviadas: chaves });
    envios.seguir(r.id, { oque: "a nota fiscal", modo, extra: { ...extra, rascunho: ctx.rascunho },
      aoFalhou: () => lerDados({ falharam: chaves }) });   // não saiu: a nota volta para esta lista
  }

  if (historico === null || dados === null) return <section className="bloco vidro nf-vazio"><p className="resposta" role="status">{erroHistorico || "Lendo as notas…"}</p></section>;

  return (
    <>
    <section className="bloco vidro entra nf-historico">
      <div className="nf-historico-topo">
        <p className="resposta">{notas.length === 0 ? "Nada para enviar." : `${notas.length} ${notas.length === 1 ? "nota" : "notas"} a enviar, ${grupos.length} ${grupos.length === 1 ? "e-mail" : "e-mails"}.`}
          {jaForam > 0 && ` ${jaForam} já ${jaForam === 1 ? "enviada está" : "enviadas estão"} no Histórico.`}</p>
        <Botao tipo="principal" icone="envelope" desligado={!escolhidasAgora.length || preparando} onClick={() => preparar(escolhidasAgora)}>
          {preparando ? "Preparando…" : escolhidasAgora.length ? `Enviar ${escolhidasAgora.length} ${escolhidasAgora.length === 1 ? "nota" : "notas"} por e-mail` : "Enviar por e-mail"}
        </Botao>
      </div>
      <ul className="nf-envios">
        {grupos.map(([k, itens]) => {
          const chaves = itens.map((n) => n.chave);
          return (
            <li key={k}>
              <label>
                <input type="checkbox" checked={chaves.every((c) => marcadas.includes(c))} onChange={(e) => marcar(chaves, e.target.checked)} />
                <span className="quem"><b>{paraDe(chaves[0]) || "Sem e-mail no pedido: você digita o Para"}</b>
                  {itens.map((n) => <small key={n.chave}>NF {n.n_nfse} · {n.tomador || "Não identificado"} · {brl(valorDaNota(n))} · {dataBR((n.emitida_em || "").slice(0, 10))}</small>)}</span>
              </label>
              <Botao pequeno icone="envelope" desligado={preparando} onClick={() => preparar(chaves)}>{itens.length > 1 ? `Enviar as ${itens.length}` : "Enviar"}</Botao>
            </li>
          );
        })}
      </ul>
    </section>
      {escrita && (   /* a mesma janela do "Novo e-mail" da Caixa de entrada */
        <div className="escrever-fundo">
          <div className="escrever-janela vidro">
            <Escrever key={escrita.chaves.join()} modo={escrita.modo} email={escrita.email} extra={escrita.extra} aoFechar={() => setEscrita(null)} aoEnviado={aoEnviado} />
          </div>
        </div>
      )}
    </>
  );
}
