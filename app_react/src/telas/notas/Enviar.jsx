// Enviar: as notas já emitidas, para mandar o PDF a quem pediu. Usa a mesma tela de escrever do Painel (sai pela caixa do hotel,
// pelo Outlook do PC dono) com a nota já anexada. Nada sai sozinho: quem clica em Enviar é o João.
import { useEffect, useState } from "react";
import { createPortal } from "react-dom";
import { api } from "../../api.js";
import Botao from "../../componentes/Botao.jsx";
import Etiqueta from "../../componentes/Etiqueta.jsx";
import { useAvisos } from "../../componentes/Avisos.jsx";
import Escrever from "../correio/Escrever.jsx";
import { useEnvios } from "../correio/Envios.jsx";
import { carregarHistorico } from "./acoes.js";
import { useLoja } from "./loja.js";
import { brl, cnpjDaNota, dataBR, hotelDe, valorDaNota } from "./regras.js";
import Conversa, { Tratativa } from "./Conversa.jsx";
import { emailInteiro } from "./FichaPedido.jsx";
import "../correio/Correio.css";

const nomeDaNota = (n, dados) => dados?.nome || `NF ${n.n_nfse} - ${String(n.tomador || "").toUpperCase()}`.trim();
// a mesma reserva = mesmo titular e estada no nome guardado ("NF 3314 - TITULAR - 410159")
const reservaDe = (dados) => { const p = String(dados?.nome || "").split(" - "); return p.length >= 3 ? p.slice(1).join(" - ") : ""; };

// Cada hotel envia pela própria caixa. Sem lista de hotéis (projeto de NFS-e de um hotel só), tudo é do Cecomtur.
export default function Enviar({ hoteis }) {
  const { historico, erroHistorico } = useLoja();
  const { recado } = useAvisos();
  const envios = useEnvios();
  const [dados, setDados] = useState(null);   // null = ainda lendo (para as já enviadas não piscarem na lista)
  const [marcadas, setMarcadas] = useState([]);
  const [escrita, setEscrita] = useState(null);   // { chaves, extra, email (a conversa; null = novo), lista, busca, aviso }
  const [preparando, setPreparando] = useState(false);
  const idDoHotel = (n) => (hoteis ? hotelDe(n, hoteis)?.id || cnpjDaNota(n) : "cecomtur");
  const nomeDoHotel = (n) => (hoteis ? hotelDe(n, hoteis)?.nome || "Hotel não cadastrado" : "");

  const lerDados = async (mudanca = {}) => {
    try { const r = await api("/api/nfse/envios", mudanca); setDados((d) => (r?.ok ? r.envios || {} : d || {})); } catch { setDados((d) => d || {}); }
  };
  const [doFormulario, setDoFormulario] = useState({});   // e-mail informado no formulário, para as notas sem um guardado
  useEffect(() => { carregarHistorico(); lerDados(); }, []);   // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => {
    if (!historico?.length) return;
    // o e-mail do formulário é do Cecomtur: nota de outro hotel não pega endereço de lá
    const lista = historico.filter((n) => n.chave && idDoHotel(n) === "cecomtur").map((n) => ({ chave: n.chave, doc: n.documento || "", nome: n.tomador || "" }));
    api("/api/nfse/envios", { notas: lista }).then((r) => r?.ok && setDoFormulario(r.do_formulario || {})).catch(() => {});
  }, [historico]);
  const paraDe = (chave) => dados?.[chave]?.para || doFormulario[chave] || "";

  const emitidas = (historico || []).filter((n) => n.situacao === "emitida" && n.pdf && n.chave);
  const notas = dados === null ? [] : emitidas.filter((n) => !dados[n.chave]?.enviada);   // enviada some daqui e fica no Histórico
  const jaForam = emitidas.length - notas.length;
  // uma linha por e-mail: tudo que vai para a mesma pessoa sai junto; sem e-mail, junta só o que é da mesma reserva
  const grupos = [...notas.reduce((m, n) => {
    const k = `${idDoHotel(n)}|${paraDe(n.chave).toLowerCase() || reservaDe(dados[n.chave]) || n.chave}`;
    return m.set(k, [...(m.get(k) || []), n]);
  }, new Map())];
  const marcar = (chaves, sim) => setMarcadas((m) => (sim ? [...new Set([...m, ...chaves])] : m.filter((c) => !chaves.includes(c))));
  const escolhidasAgora = marcadas.filter((c) => notas.some((n) => n.chave === c));

  async function procurarConversa(pedido) {
    const r = await api("/api/nfse/conversas", pedido).catch(() => null);
    if (!r?.ok) return { lista: [], sugerido: "", aviso: r?.motivo || "Não consegui procurar a conversa agora." };
    return { ...r, aviso: r.sugerido ? "" : r.lista.length ? "Achei e-mails parecidos, mas não tenho certeza de qual é o dele: escolha." : "Não achei a conversa deste hóspede." };
  }
  const [procurando, setProcurando] = useState(false);
  const [trocando, setTrocando] = useState(false);   // só abre a escolha da conversa se ele disser que não é aquela
  async function procurarDeNovo(termo) {
    setProcurando(true);
    const achado = await procurarConversa({ ...escrita.nota, termo });
    setEscrita((x) => x && { ...x, busca: termo, lista: achado.lista, aviso: achado.aviso });   // a escolhida só muda no clique
    setProcurando(false);
  }

  async function preparar(chaves) {
    setPreparando(true);
    try {
      const escolhidas = notas.filter((n) => chaves.includes(n.chave));
      if (new Set(escolhidas.map(idDoHotel)).size > 1) { recado("Marque notas de um hotel só: cada hotel envia pelo próprio e-mail.", true); return; }
      // a caixa do hotel da nota; sem ela a nota não sai (nunca vai pelo e-mail de outro hotel)
      const id = idDoHotel(escolhidas[0]), doCecomtur = id === "cecomtur";
      const caixa = doCecomtur ? "" : hotelDe(escolhidas[0], hoteis)?.email || "";
      const contas = (await api("/api/email/novo").catch(() => null))?.contas || [];
      const contaDoHotel = contas.find((c) => (doCecomtur ? /cecomtur/i.test(`${c.hotel} ${c.conta}`) : c.conta === caixa))?.conta || "";
      if (!doCecomtur && !contaDoHotel) {
        recado(`Não achei a caixa de e-mail de ${nomeDoHotel(escolhidas[0])} em nenhum PC. Nada foi enviado.`, true);
        return;
      }
      // o e-mail do pedido sai da Caixa quando a resposta é enviada: se outra nota do mesmo pedido (para outro e-mail) ainda não foi, avisa
      const emailsDoPedido = new Set(escolhidas.map((n) => dados?.[n.chave]?.email_id).filter(Boolean));
      const faltaOutra = notas.some((n) => !chaves.includes(n.chave) && emailsDoPedido.has(dados?.[n.chave]?.email_id));
      if (faltaOutra) recado("Este pedido tem outra nota ainda sem enviar (para outro e-mail). Ao enviar esta, o e-mail do hóspede sai da Caixa de Entrada: envie a outra também.", true);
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
      const extra = { anexos, para: misturou ? "" : paras[0] || "", conta: (doCecomtur && d.conta) || contaDoHotel };
      // a conversa do hóspede: pelo e-mail informado, CPF/CNPJ, nº da reserva e nome (o titular e a estada estão no nome do PDF)
      const n = escolhidas[0], partes = reservaDe(dados?.[n.chave]).split(" - ");
      const nota = { para: extra.para, documento: misturou ? "" : n.documento || "", estada: partes.length > 1 ? partes.at(-1) : "",
        titular: partes[0] || n.tomador || "", caixa };
      const achado = await procurarConversa({ ...nota, email_id: misturou ? "" : d.email_id });
      const email = achado.lista.find((e) => e.id === achado.sugerido) || null;
      setEscrita({ chaves, extra, email, nota, busca: nota.para || nota.titular, lista: achado.lista, aviso: achado.aviso });
    } catch {
      recado("Não consegui pegar o PDF. A tela de emissão está ligada?", true);
    } finally {
      setPreparando(false);
    }
  }

  // ele mandou direto pelo Outlook: só anota como enviada (sai daqui e fica no Histórico); dá para desfazer
  const [naMao, setNaMao] = useState([]);
  function jaEnviei(chaves) {
    setNaMao(chaves);
    setMarcadas((m) => m.filter((c) => !chaves.includes(c)));
    lerDados({ enviadas: chaves });
  }
  function desfazer() {
    lerDados({ falharam: naMao });
    setNaMao([]);
  }

  function aoEnviado(r, ctx) {
    recado(r.aviso ? `Pedido de envio entregue · ${r.aviso}` : "Pedido de envio entregue");
    const { chaves, extra } = escrita;
    const modo = ctx.modo;
    setEscrita(null); setTrocando(false); setMarcadas([]);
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
        {escolhidasAgora.length > 0 && <Botao tipo="fantasma" icone="check" onClick={() => jaEnviei(escolhidasAgora)}>Já enviei pelo e-mail</Botao>}
        <Botao tipo="principal" icone="envelope" desligado={!escolhidasAgora.length || preparando} onClick={() => preparar(escolhidasAgora)}>
          {preparando ? "Preparando…" : escolhidasAgora.length ? `Enviar ${escolhidasAgora.length} ${escolhidasAgora.length === 1 ? "nota" : "notas"} por e-mail` : "Enviar por e-mail"}
        </Botao>
      </div>
      {naMao.length > 0 && (
        <p className="nf-envios-desfazer" role="status">{naMao.length === 1 ? "1 nota marcada como enviada." : `${naMao.length} notas marcadas como enviadas.`}
          <Botao pequeno onClick={desfazer}>Desfazer</Botao></p>
      )}
      <ul className="nf-envios">
        {grupos.map(([k, itens]) => {
          const chaves = itens.map((n) => n.chave);
          return (
            <li key={k}>
              <label>
                <input type="checkbox" checked={chaves.every((c) => marcadas.includes(c))} onChange={(e) => marcar(chaves, e.target.checked)} />
                <span className="quem"><b>{paraDe(chaves[0]) ? emailInteiro(paraDe(chaves[0])) : "Sem e-mail no pedido: você digita o Para"}</b>
                  {itens.map((n) => <small key={n.chave}>NF {n.n_nfse} · {hoteis && `${nomeDoHotel(n)} · `}{n.tomador || "Não identificado"} · <span className="nf-nunca-quebra">{brl(valorDaNota(n))}</span> · {dataBR((n.emitida_em || "").slice(0, 10))}</small>)}</span>
              </label>
              <Botao pequeno tipo="fantasma" icone="check" titulo="Já mandei esta nota direto pelo e-mail: só marcar como enviada" onClick={() => jaEnviei(chaves)}>Já enviei</Botao>
              <Botao pequeno icone="envelope" desligado={preparando} onClick={() => preparar(chaves)}>{itens.length > 1 ? `Enviar as ${itens.length}` : "Enviar"}</Botao>
            </li>
          );
        })}
      </ul>
    </section>
      {escrita && createPortal(   /* a mesma janela do "Novo e-mail"; no body para o topo não ficar cortado pelo quadro da página */
        <div className="escrever-fundo">
          <div className="escrever-janela vidro nf-envio-janela">
            {escrita.email && !trocando ? (
              <p className="nf-envio-achou" role="status">
                Respondendo ao pedido deste hóspede, achado pelo e-mail e pelo nome. Ao enviar, o pedido sai da Caixa de entrada.{" "}
                <button type="button" className="nf-link" onClick={() => setTrocando(true)}>Não é este e-mail</button>
              </p>
            ) : (
              <Conversa para={escrita.extra.para} escolhida={escrita.email} lista={escrita.lista} busca={escrita.busca} aviso={escrita.aviso} procurando={procurando}
                aoEscolher={(email) => setEscrita({ ...escrita, email })} aoProcurar={procurarDeNovo} />
            )}
            <Escrever key={`${escrita.chaves.join()}|${escrita.email?.id || "novo"}`} modo={escrita.email ? "resp" : "novo"} email={escrita.email || undefined}
              extra={escrita.extra} aoFechar={() => { setEscrita(null); setTrocando(false); }} aoEnviado={aoEnviado}
              citacao={escrita.email ? <Tratativa key={escrita.email.id} email={escrita.email} /> : null} />
          </div>
        </div>, document.body,
      )}
    </>
  );
}
