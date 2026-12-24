// Emitir conferidas: as notas que o João já conferiu, numa janela só e com UM clique dele no final.
// 1) a tela testa cada nota no esquema oficial (nada é enviado); 2) ele vê cada nota e o total em reais; 3) as notas saem UMA DE CADA
// VEZ, e a primeira que falhar ou ficar na dúvida PARA o lote (as seguintes não são enviadas, e nada é repetido sozinho).
import { GiradorPequeno } from "../../componentes/Carregando.jsx";
import { Fragment, useEffect, useRef, useState } from "react";
import Botao from "../../componentes/Botao.jsx";
import Etiqueta from "../../componentes/Etiqueta.jsx";
import Janela from "../../componentes/Janela.jsx";
import { Lista } from "./Conferente.jsx";
import { pedir, emitir, TelaDesligada } from "./conversa.js";
import { carregarHistorico, guardarNome } from "./acoes.js";
import { ler, mudar } from "./loja.js";
import { baseDoHotel } from "./hoteis.js";
import { retomaveis, mantidas, jaSaiu } from "./lote.js";
import { titularDaNota, envioDaNota, pedidoDaSolicitacao } from "./secoes.js";
import { brl, conferencia, corpoDaNota, estadaDaReferencia, formatarDoc } from "./regras.js";

const incerta = (r) => !!r && !r.emitida && /NÃO sei se a nota/.test(`${r.erro || ""} ${r.relatorio || ""}`);
const soma = (itens) => Math.round(itens.reduce((a, x) => a + Number(x.valor || 0), 0) * 100) / 100;

// Teste de cada nota (api/conferir): ok = passou e não tem "erro" na conferência.
async function preparar(chaves, base, duvidosas = []) {
  const { prontas, pendentes, historico, emitidas } = ler();
  const saida = [];
  for (const chave of chaves) {
    const { form, leitura, rotulo } = prontas[chave];
    if (jaSaiu(chave, ler().feitas, [...ler().duvidosas, ...duvidosas])) { saida.push({ chave, rotulo: rotulo || "", nome: form.tomador_nome.trim() || "Não identificado", doc: form.tomador_doc.trim(), ref: "", estado: "fora", motivo: "Esta nota já foi emitida (ou ficou em dúvida): não é enviada de novo.", atencao: [], valor: 0, hotel: "" }); continue; }
    const nome = form.tomador_nome.trim() || "Não identificado";
    const ref = form.referencia.trim();
    const doPedido = chave.split("#")[0], pedidoDe = pendentes?.find((p) => p.chave === doPedido) || ler().solicitacoes?.lista?.map(pedidoDaSolicitacao).find((p) => p.chave === doPedido)
      || ler().rascunhos[doPedido]?.pedido || (ler().pedido?.chave === doPedido ? ler().pedido : null);
    const hotel = pedidoDe?.hotel_id || "cecomtur", dele = baseDoHotel(base, hotel);
    const corpo = hotel === "cecomtur" ? corpoDaNota(form) : { ...corpoDaNota(form), hotel };
    const item = { titular: titularDaNota(form, leitura, pedidoDe), envio: envioDaNota(pedidoDe, form), estada: String(form.estada || "") || estadaDaReferencia(ref), chave, rotulo: rotulo || "", hotel: base.hoteis?.length > 1 ? dele.nome : "", nome, doc: form.tomador_doc.trim(), ref, corpo, estado: "pronta", motivo: "", atencao: [], valor: 0, descricao: "" };
    if (ref && emitidas.includes(ref)) {
      saida.push({ ...item, estado: "fora", motivo: "Já emiti uma nota para esta reserva desde que o Painel abriu." });
      continue;
    }
    if (hotel !== "cecomtur" && (dele === base || !dele.emissao)) {
      saida.push({ ...item, estado: "fora", motivo: `Sem certificado ligado para este hotel. ${dele.motivo || ""}`.trim() });
      continue;
    }
    let r;
    try { r = await pedir("api/conferir", corpo); }
    catch (e) { if (e instanceof TelaDesligada) throw e; saida.push({ ...item, estado: "fora", motivo: "Não consegui testar esta nota." }); continue; }
    const lista = conferencia({ form, leitura, historico, resposta: r, hoje: new Date().toLocaleDateString("sv-SE"), empresa: null, base: dele });
    const erros = lista.filter((x) => x.tom === "erro");
    const atencao = lista.filter((x) => x.tom === "grave" || x.tom === "aviso");
    if (!r.ok || erros.length) saida.push({ ...item, estado: "fora", motivo: erros[0]?.texto || r.erro || "A nota não passou na conferência.", atencao });
    else saida.push({ ...item, valor: r.valor, descricao: r.descricao || "", atencao });
  }
  return saida;
}

export default function EmitirLote({ base, chaves, aoFechar, aoDesligar }) {
  const [fase, setFase] = useState("preparando");   // preparando · revisar · emitindo · fim
  const [notas, setNotas] = useState([]);
  const [liberado, setLiberado] = useState(false);   // um clique duplo não atravessa a janela
  const [parou, setParou] = useState(null);
  const vivo = useRef(true);
  const real = base.perfil === "producao";

  useEffect(() => {
    vivo.current = true;
    preparar(chaves, base).then((r) => { if (vivo.current) { setNotas(r); setFase("revisar"); } })
      .catch((e) => { if (e instanceof TelaDesligada) { aoDesligar(); } if (vivo.current) aoFechar(); });
    return () => { vivo.current = false; };
  }, []);   // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => { if (fase !== "revisar") return undefined; const t = setTimeout(() => setLiberado(true), 900); return () => clearTimeout(t); }, [fase]);

  const emitiveis = notas.filter((n) => n.estado === "pronta");
  const faltam = retomaveis(notas);
  async function retomar() {   // só as que faltam: testa de novo e volta para a revisão; o clique final continua sendo dele
    const chavesFaltam = faltam.map((n) => n.chave);
    const manter = mantidas(notas);
    setParou(null); setLiberado(false); setFase("preparando");
    try {
      const novas = await preparar(chavesFaltam, base, manter.filter((n) => n.estado === "duvida").map((n) => n.chave));
      if (vivo.current) { setNotas([...manter, ...novas]); setFase("revisar"); }
    } catch (e) { if (e instanceof TelaDesligada) aoDesligar(); if (vivo.current) aoFechar(); }
  }
  const alteraNota = (chave, parte) => setNotas((l) => l.map((n) => (n.chave === chave ? { ...n, ...parte } : n)));

  async function emitirTodas() {
    if (fase !== "revisar" || !liberado || ler().emissao?.enviando) return;
    setFase("emitindo");
    for (const n of emitiveis) {
      alteraNota(n.chave, { estado: "enviando" });
      const r = await emitir({ ...n.corpo, pedido_id: n.chave });
      if (r.emitida) {
        if (r.chave) guardarNome(r.chave, n.titular, n.estada, n.envio);
        alteraNota(n.chave, { estado: "emitida", dps: r.n_dps, chave_nfse: r.chave, valor: r.valor ?? n.valor });
        mudar((e) => ({ emitidas: n.ref ? [...e.emitidas, n.ref] : e.emitidas, feitas: [...e.feitas, n.chave] }));
      } else {
        const duvida = incerta(r);
        if (duvida) mudar((e) => ({ duvidosas: [...new Set([...e.duvidosas, n.chave])] }));
        alteraNota(n.chave, { estado: duvida ? "duvida" : "falhou", motivo: r.erro || "A nota não foi emitida." });
        setParou({ nome: n.nome, duvida, motivo: r.erro || "A nota não foi emitida." });
        // as que sobraram NÃO são enviadas
        setNotas((l) => l.map((x) => (x.estado === "pronta" ? { ...x, estado: "nao_enviada" } : x)));
        break;
      }
    }
    carregarHistorico();
    if (vivo.current) setFase("fim");
  }

  const emitidas = notas.filter((n) => n.estado === "emitida");
  const titulo = fase === "fim" ? "Resultado" : fase === "emitindo" ? "Emitindo as notas…" : "Emitir as notas conferidas?";
  const rodape = fase === "revisar" ? (
    <>
      <Botao foco onClick={aoFechar}>Cancelar</Botao>
      <Botao tipo="verde" icone="enviar" desligado={!liberado || emitiveis.length === 0} onClick={emitirTodas}>
        {emitiveis.length === 1 ? `Emitir 1 nota (${brl(soma(emitiveis))})` : `Emitir ${emitiveis.length} notas (${brl(soma(emitiveis))})`}
      </Botao>
    </>
  ) : fase === "fim" ? (
    <>
      {faltam.length > 0 && <Botao icone="atualizar" onClick={retomar}>{faltam.length === 1 ? "Retomar a nota que falta" : `Retomar as ${faltam.length} notas que faltam`}</Botao>}
      <Botao tipo="principal" onClick={aoFechar}>Fechar</Botao>
    </>
  ) : null;

  return (
    <Janela titulo={titulo} sub={real ? "Notas reais, com valor fiscal" : "Notas de teste, sem valor fiscal"} largura={720}
      aoFechar={fase === "preparando" || fase === "revisar" || fase === "fim" ? aoFechar : undefined} fecharFora={false} rodape={rodape}>
      {fase === "preparando" && <p className="resposta" role="status"><GiradorPequeno /> Testando cada nota no esquema oficial… nada é enviado ainda.</p>}
      {fase !== "preparando" && (
        <>
          {fase === "revisar" && <p className={`nf-aviso${real ? " real" : ""}`}>{real ? "Nota real: depois de emitida, só sai por cancelamento. As notas saem uma de cada vez e o lote para na primeira que falhar." : "Notas de teste (produção restrita), sem valor fiscal."}</p>}
          {fase === "emitindo" && <p className="nf-aviso" role="status"><GiradorPequeno /> Cada nota pode levar até um minuto e meio. Não feche o Painel.</p>}
          {parou && (
            <div className="nf-resultado erro" role="alert">
              <b>{parou.duvida ? `Parei na nota de ${parou.nome}: não sei se ela saiu. Consulte antes de tentar de novo.` : `Parei na nota de ${parou.nome}: ela não foi emitida.`}</b>
              <p>{parou.motivo}</p>
              <p>As notas seguintes <b>não foram enviadas</b>. Nada foi repetido. {parou.duvida ? "Consulte a nota em dúvida antes de retomar as outras: ela não é refeita." : "As notas já emitidas não são refeitas: dá para retomar só as que faltam."}</p>
            </div>
          )}
          <ul className="nf-lote">
            {[...new Set(notas.map((n) => n.hotel))].map((hotel) => {
              const dele = notas.filter((n) => n.hotel === hotel), vale = dele.filter((n) => n.estado !== "fora");
              return (
                <Fragment key={hotel || "-"}>
                  {hotel && <li className="nf-lote-hotel"><b>{hotel}</b><span>{dele.length} {dele.length === 1 ? "nota" : "notas"} · {brl(soma(vale))}</span></li>}
                  {dele.map((n) => (
              <li key={n.chave} className={`nf-lote-nota ${n.estado}`}>
                <div className="nf-lote-quem"><b>{n.nome}</b><small className="nf-sub">{n.rotulo ? `${n.rotulo} · ` : ""}{n.doc ? formatarDoc(n.doc) : "sem documento"}{n.ref ? ` · ${n.ref}` : ""}</small></div>
                <b className="nf-lote-valor">{n.estado === "fora" ? "—" : brl(n.valor)}</b>
                <span className="nf-lote-estado">
                  {n.estado === "pronta" && <Etiqueta tipo="verde">Pronta</Etiqueta>}
                  {n.estado === "enviando" && <Etiqueta tipo="azul"><GiradorPequeno /> Enviando</Etiqueta>}
                  {n.estado === "emitida" && <Etiqueta tipo="verde" icone="check">{n.dps ? `Emitida · DPS ${n.dps}` : "Emitida"}</Etiqueta>}
                  {n.estado === "fora" && <Etiqueta tipo="vermelho">Fica de fora</Etiqueta>}
                  {n.estado === "falhou" && <Etiqueta tipo="vermelho">Não emitida</Etiqueta>}
                  {n.estado === "duvida" && <Etiqueta tipo="ambar">Consultar</Etiqueta>}
                  {n.estado === "nao_enviada" && <Etiqueta tipo="cinza">Não enviada</Etiqueta>}
                </span>
                {(n.estado === "fora" || n.estado === "falhou" || n.estado === "duvida") && n.motivo && <p className="nf-lote-motivo">{n.motivo}{n.estado === "fora" ? " Abra a nota em “Rever” para ajustar." : ""}</p>}
                {fase === "revisar" && n.estado === "pronta" && n.descricao && <small className="nf-sub nf-lote-desc">{n.descricao}</small>}
                {fase === "revisar" && n.estado === "pronta" && n.atencao.length > 0 && <Lista itens={n.atencao} />}
              </li>
                  ))}
                </Fragment>
              );
            })}
          </ul>
          <dl className="nf-resumo nf-lote-total">
            {fase === "fim"
              ? <div><dt>Emitidas</dt><dd className="valor">{emitidas.length} de {notas.length} · {brl(soma(emitidas))}</dd></div>
              : <div><dt>Total a emitir</dt><dd className="valor">{emitiveis.length} {emitiveis.length === 1 ? "nota" : "notas"} · {brl(soma(emitiveis))}</dd></div>}
          </dl>
        </>
      )}
    </Janela>
  );
}
