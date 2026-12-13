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
  const [dados, setDados] = useState({});
  const [marcadas, setMarcadas] = useState([]);
  const [escrita, setEscrita] = useState(null);   // { modo, email, extra, chaves }
  const [preparando, setPreparando] = useState(false);

  const lerDados = async (enviadas) => {
    try { const r = await api("/api/nfse/envios", enviadas ? { enviadas } : {}); if (r?.ok) setDados(r.envios || {}); } catch { /* lista sem os dados de envio */ }
  };
  const [doFormulario, setDoFormulario] = useState({});   // e-mail informado no formulário, para as notas sem um guardado
  useEffect(() => { carregarHistorico(); lerDados(); }, []);   // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => {
    if (!historico?.length) return;
    const lista = historico.filter((n) => n.chave).map((n) => ({ chave: n.chave, doc: n.documento || "", nome: n.tomador || "" }));
    api("/api/nfse/envios", { notas: lista }).then((r) => r?.ok && setDoFormulario(r.do_formulario || {})).catch(() => {});
  }, [historico]);
  const paraDe = (chave) => dados[chave]?.para || doFormulario[chave] || "";

  const notas = (historico || []).filter((n) => n.situacao === "emitida" && n.pdf && n.chave);
  const marcar = (n, sim) => {
    const reserva = reservaDe(dados[n.chave]);
    const juntas = reserva ? notas.filter((x) => reservaDe(dados[x.chave]) === reserva).map((x) => x.chave) : [n.chave];
    setMarcadas((m) => (sim ? [...new Set([...m, ...juntas])] : m.filter((c) => !juntas.includes(c))));
  };

  async function preparar(chaves) {
    setPreparando(true);
    try {
      const escolhidas = notas.filter((n) => chaves.includes(n.chave));
      const anexos = [];
      for (const n of escolhidas) {
        const r = await fetch(`/nfse/nota/${n.chave}.pdf`, { credentials: "same-origin" });
        if (!r.ok) throw new Error("pdf");
        const blob = await r.blob();
        const nome = `${nomeDaNota(n, dados[n.chave]).replace(/[\\/:*?"<>|]/g, " ")}.pdf`;
        anexos.push({ tipo: "arquivo", nome, file: blob, bytes: blob.size });
      }
      const d = escolhidas.map((n) => dados[n.chave]).find((x) => x?.para || x?.email_id) || {};
      const extra = { anexos, para: escolhidas.map((n) => paraDe(n.chave)).find(Boolean) || "", conta: d.conta || "" };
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
    lerDados(chaves);
    envios.seguir(r.id, { oque: "a nota fiscal", modo, extra: { ...extra, rascunho: ctx.rascunho } });
  }

  if (historico === null) return <section className="bloco vidro nf-vazio"><p className="resposta" role="status">{erroHistorico || "Lendo as notas…"}</p></section>;

  return (
    <>
    <section className="bloco vidro entra nf-historico">
      <div className="nf-historico-topo">
        <p className="resposta">{notas.length === 0 ? "Nenhuma nota para enviar." : "Marque as notas e envie. Notas da mesma reserva são marcadas juntas e vão num e-mail só."}</p>
        <Botao tipo="principal" icone="envelope" desligado={!marcadas.length || preparando} onClick={() => preparar(marcadas)}>
          {preparando ? "Preparando…" : marcadas.length ? `Enviar ${marcadas.length} ${marcadas.length === 1 ? "nota" : "notas"} por e-mail` : "Enviar por e-mail"}
        </Botao>
      </div>
      <ul className="nf-envios">
        {notas.map((n) => {
          const d = dados[n.chave];
          return (
            <li key={n.chave}>
              <label>
                <input type="checkbox" checked={marcadas.includes(n.chave)} onChange={(e) => marcar(n, e.target.checked)} />
                <b>NF {n.n_nfse}</b>
                <span className="quem">{n.tomador || "Não identificado"}<small>{paraDe(n.chave) || "sem e-mail no pedido: você digita o Para"}</small></span>
                <span>{brl(valorDaNota(n))}</span>
                <small>{dataBR((n.emitida_em || "").slice(0, 10))}</small>
                {d?.enviada ? <Etiqueta tipo="verde">Enviada {dataBR(d.enviada.slice(0, 10))}</Etiqueta> : <Etiqueta tipo="cinza">A enviar</Etiqueta>}
              </label>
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
