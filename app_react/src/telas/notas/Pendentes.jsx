// Pendentes: os pedidos de nota do formulário (Cecomtur e os outros hotéis do projeto de NFS-e) sem NF (ADR-22). Cada linha tem um botão pequeno
// "Conferir": abre a tela de emissão com os dados do hóspede já no lugar. Depois de conferida, a linha fica verde e ganha o
// botão "Emitir". Quem confere e quem emite é sempre o João; o valor vem do print (ou digitado), nunca do formulário.
import { useCallback, useEffect, useMemo, useState } from "react";
import Botao from "../../componentes/Botao.jsx";
import { api } from "../../api.js";
import { useAvisos } from "../../componentes/Avisos.jsx";
import Etiqueta from "../../componentes/Etiqueta.jsx";
import { Bolinha } from "../../componentes/Bloco.jsx";
import { carregarPendentes } from "./acoes.js";
import EmitirLote from "./EmitirLote.jsx";
import Icone from "../../componentes/Icone.jsx";
import { GiradorPequeno } from "../../componentes/Carregando.jsx";
import Janela from "../../componentes/Janela.jsx";
import { semAcento } from "../../dados/formulario.js";
import { contas, formatarDoc, isoDe, noites, so } from "./regras.js";
import { pedir } from "./conversa.js";
import { compararComPrint } from "./comparar.js";
import { novoPedidoManual, andamento, chaveSecao, criarSecoes, rascunhosCom, trabalhoDe } from "./secoes.js";
import { guardar, ler, mudar, useLoja } from "./loja.js";
import { rotulo, tom } from "./status.js";
import { hotelDoPedido, nomeDoHotel } from "./hoteis.js";
import HoteisLateral from "./HoteisLateral.jsx";
import MenuLinha from "./MenuLinha.jsx";
import { LIMITE_PEDIDOS, cortar, gravarFixados, lerFixados } from "./lateral.js";

const armazemLocal = (() => { try { return window.localStorage; } catch { return null; } })();

const hora = (p) => (p.carimbo || "").slice(11, 16);
const curta = (txt) => String(txt || "").slice(0, 5);   // "10/12/2026" -> "10/12"
const HOJE = () => new Date().toLocaleDateString("sv-SE");
const ONTEM = () => new Date(Date.now() - 864e5).toLocaleDateString("sv-SE");
const diaDe = (iso) => (iso === HOJE() ? "Hoje" : iso === ONTEM() ? "Ontem" : iso ? iso.split("-").reverse().join("/") : "Sem data");
function estadia(p) {
  const n = noites(isoDe(p.checkin), isoDe(p.checkout));
  return p.checkin && p.checkout ? `${curta(p.checkin)} → ${curta(p.checkout)}${n ? ` · ${n} ${n === 1 ? "noite" : "noites"}` : ""}` : "";
}

// Delete: exclui o(s) e-mail(s) do pedido da Caixa de entrada (vão para Itens Excluídos do Outlook, como o Excluir da Caixa de entrada), com
// 10 s de Desfazer (e Ctrl+Z). O pedido some da lista na hora. Se o Outlook não fizer, ele volta e o Painel avisa.
export function useExcluirPedido() {
  const { desfazer, recado } = useAvisos();
  return useCallback((p) => {
    const mails = p?.na_caixa?.emails || [];
    if (!mails.length) { recado("Este pedido não tem e-mail na Caixa de entrada para excluir.", true); return false; }
    const tirar = (sim) => mudar((e) => ({ escondidas: sim ? [...e.escondidas, p.chave] : e.escondidas.filter((c) => c !== p.chave) }));
    tirar(true);
    desfazer(`Pedido de ${p.nome || "hóspede"} excluído da Caixa de entrada`, () => tirar(false), async () => {
      let falhou = "";
      for (const m of mails) {
        try { const r = await api("/api/correio/excluir", m); if (r?.ok === false) falhou = r.motivo || r.erro || "Não deu certo agora."; }
        catch { falhou = "O Painel deste PC não respondeu."; }
      }
      if (falhou) { tirar(false); recado(falhou, true); }
      carregarPendentes();
    }, "Exclusão desfeita");
    return true;
  }, [desfazer, recado]);
}

// Abriu para conferir: o e-mail do formulário fica "lido" na Caixa de Entrada do hotel (o PC dono da caixa marca no Outlook), para o João
// ver ali o que já foi aberto. Só muda a marca de lido; se já estava lido, não faz nada.
function marcarEmailsComoLidos(p) {
  const ids = (p?.na_caixa?.emails || []).map((m) => m.id).filter(Boolean);
  if (!ids.length || p.na_caixa.lido) return;
  Promise.resolve(api("/api/correio/evento", { ids, acao: "LIDO" })).catch(() => {});
}

export function abrirPedido(p, { emitir = false } = {}) {
  marcarEmailsComoLidos(p);
  const e = ler();
  guardar("Pedido aberto");
  const rascunhos = e.ativo && e.ativo !== p.chave ? rascunhosCom(e) : e.rascunhos;   // o pedido que estava aberto não perde o andamento
  const salvo = rascunhos[p.chave];
  const secoes = salvo?.secoes || criarSecoes(p);
  const i = Math.min(salvo?.secao ?? 0, secoes.length - 1);
  const s = secoes[i];
  const marca = s.conferido;
  mudar({ aba: "emitir", etapa: "conferente", ativo: p.chave, pedido: p, rascunhos, secoes, secao: i, ...trabalhoDe(s),
    leitura: salvo?.leitura || e.leituras[p.chave] || null, print: null, emitirAoPronto: emitir && secoes.length === 1 && !!marca, novas: [] });
}

export default function Pendentes({ base, aoDesligar }) {
  const lojaTudo = useLoja();
  const { pendentes, erroPendentes, infoPendentes, novas, prontas, feitas, ativo, rascunhos, escondidas, leituras, duvidosas, lidaEm, lendoLista } = lojaTudo;
  const excluirEmail = useExcluirPedido();
  const { desfazer, recado } = useAvisos();
  const excluir = (p) => {
    if (p.origem !== "manual") return excluirEmail(p);
    const tirar = (sim) => mudar((e) => ({ escondidas: sim ? [...e.escondidas, p.chave] : e.escondidas.filter((c) => c !== p.chave) }));
    tirar(true);
    desfazer("Nota sem e-mail descartada", () => tirar(false), () => mudar((e) => {
      const { [p.chave]: _tira, ...resto } = e.rascunhos;
      return { rascunhos: resto, escondidas: e.escondidas.filter((c) => c !== p.chave) };
    }), "Nota de volta");
    return true;
  };
  const [busca, setBusca] = useState("");
  const [filtro, setFiltro] = useState("todas");   // todas · falta · conferidas
  const hotelFiltro = lojaTudo.hotelLista || "";   // "" = todos os hotéis (escolhido na lateral; o cabeçalho da tela segue ele)
  const setHotelFiltro = (id) => mudar({ hotelLista: id });
  const [fixados, setFixados] = useState(() => lerFixados(armazemLocal));
  const [maisNovoPrimeiro, setMaisNovoPrimeiro] = useState(false);   // padrão: o pedido mais antigo primeiro (quem espera há mais tempo)
  const [verTudo, setVerTudo] = useState(false);   // "Mostrar mais": passa do limite de pedidos de uma vez
  const fixar = (id) => setFixados((f) => { const novo = f.includes(id) ? f.filter((x) => x !== id) : [...f, id]; gravarFixados(armazemLocal, novo); return novo; });
  useEffect(() => { setVerTudo(false); }, [hotelFiltro, busca, filtro]);
  const [liberando, setLiberando] = useState(null);   // pedido com nota em dúvida: "ela saiu?" (a resposta é dele)
  const duvidasDe = (p) => Array.from({ length: andamento(p, lojaTudo).n }, (_, i) => chaveSecao(p.chave, i)).concat(p.chave).filter((k) => duvidosas.includes(k));
  const resolverDuvida = async (p, saiu) => {   // saiu: vira "emitida" (some da fila); não saiu: volta a poder ser emitida
    const ks = duvidasDe(p);
    // O servidor de emissão também guarda a dúvida e recusa a mesma nota até ela ser resolvida: avisa lá primeiro.
    const salvo = ler();
    for (const k of ks) {
      const i = k.includes("#") ? Number(k.split("#")[1]) : 0;
      const form = salvo.prontas[k]?.form || salvo.rascunhos[p.chave]?.secoes?.[i]?.form || salvo.secoes?.[i]?.form;
      if (!form) continue;
      try {
        await pedir("api/duvida/resolver", { hotel: p.hotel_id || "cecomtur", documento: so(form.tomador_doc), valor: String(contas(form).total) });
      } catch (e) {
        if (e?.status !== 404) { recado("Não consegui avisar o servidor de emissão. A nota continua em dúvida: tente de novo com a tela de emissão ligada.", true); return; }
        // 404 = Painel antigo, sem essa rota: só o aviso daqui vale
      }
    }
    mudar((e) => ({ duvidosas: e.duvidosas.filter((k) => !ks.includes(k)), feitas: saiu ? [...new Set([...e.feitas, ...ks])] : e.feitas }));
    setLiberando(null);
  };
  const [lote, setLote] = useState(null);           // chaves das conferidas na janela de emitir todas
  useEffect(() => { carregarPendentes(); }, []);
  const [demora, setDemora] = useState(false);   // a primeira leitura passou de 12 s: avisa e oferece "Tentar de novo"
  useEffect(() => {
    if (pendentes !== null) { setDemora(false); return undefined; }
    const t = setTimeout(() => setDemora(true), 12000);
    return () => clearTimeout(t);
  }, [pendentes]);

  const manuais = useMemo(() => Object.entries(rascunhos).filter(([k, r]) => k.startsWith("manual:") && r.pedido).map(([, r]) => {
    const f = r.secoes?.[0]?.form || {};
    return { ...r.pedido, nome: f.tomador_nome || "Nota sem nome", doc: f.tomador_doc || "", checkin: f.checkin || "", checkout: f.checkout || "" };
  }), [rascunhos]);
  const lista = useMemo(() => [...manuais, ...(pendentes || [])].filter((p) => !andamento(p, lojaTudo).completo && !escondidas.includes(p.chave)), [pendentes, manuais, feitas, escondidas, rascunhos]);   // eslint-disable-line react-hooks/exhaustive-deps
  const chavesProntas = (p) => { const a = andamento(p, lojaTudo); return Array.from({ length: a.n }, (_, i) => chaveSecao(p.chave, i)).filter((k) => prontas[k] && !feitas.includes(k) && !duvidosas.includes(k)); };
  const pedidoPronto = (p) => { const a = andamento(p, lojaTudo); return a.faltam === 0 && a.conferidas > 0; };
  // O formulário não traz o nº da estada: ele vem do print (ou do e-mail) e é obrigatório para emitir.
  const estadaDe = (p) => so(p.estada || rascunhos[p.chave]?.secoes?.[0]?.form?.estada || prontas[chaveSecao(p.chave, 0)]?.form?.estada || "");
  const confere = (p) => compararComPrint(p, leituras[p.chave] || rascunhos[p.chave]?.leitura);   // só avisa
  const pedeAtencao = (p) => !pedidoPronto(p) && (confere(p).estado === "confira" || p.partes > 1 || !!p.separar_estacionamento || !!p.pede_divisao);
  const doHotelEscolhido = (p) => !hotelFiltro || hotelDoPedido(p) === hotelFiltro;
  // Esta tela emite só os pedidos do formulário (QR code). Os e-mails são lidos só para ajudar a ver o que chegou: não entram na conta nem no lote.
  const paraEmitir = lista.filter(doHotelEscolhido).flatMap(chavesProntas);
  const prontasN = paraEmitir.length;   // notas conferidas, prontas para emitir
  const listaDoHotel = lista.filter(doHotelEscolhido);
  const pedidosProntos = listaDoHotel.filter(pedidoPronto).length;
  const nHoteis = base?.hoteis?.length || 0;
  const comLateral = nHoteis > 1;
  // Quantos pedidos cada hotel tem (formulário + e-mail), quantos já estão conferidos e quantos pedem atenção: alimenta a lateral.
  const contagem = {};
  lista.forEach((p) => {
    const c = (contagem[hotelDoPedido(p)] ||= { n: 0, prontas: 0, aten: 0 });
    c.n += 1;
    if (pedidoPronto(p)) c.prontas += 1;
    if (pedeAtencao(p)) c.aten += 1;
  });
  const { grupos, total, resta } = (() => {
    const procurado = semAcento(busca), numeros = so(busca);
    const vistas = listaDoHotel.filter((p) => (filtro === "falta" ? !pedidoPronto(p) : filtro === "conferidas" ? pedidoPronto(p) : filtro === "atencao" ? pedeAtencao(p) : true))
      .filter((p) => !procurado || semAcento(p.nome).includes(procurado) || (numeros.length >= 3 && so(p.doc).includes(numeros)));
    const sentido = maisNovoPrimeiro ? -1 : 1;
    vistas.sort((a, b) => sentido * String(a.carimbo || "").localeCompare(String(b.carimbo || "")));
    const porDia = new Map();
    vistas.forEach((p) => { const d = p.data || ""; porDia.set(d, [...(porDia.get(d) || []), p]); });
    porDia.forEach((v, d) => porDia.set(d, [...v].sort((a, b) => Number(pedeAtencao(b)) - Number(pedeAtencao(a)))));   // quem pede atenção vem primeiro no dia
    // Muitos pedidos: mostra os primeiros (dia a dia, os mais novos antes) e deixa o resto atrás de "Mostrar mais".
    const ordem = [...porDia.entries()].sort((a, b) => sentido * String(a[0]).localeCompare(String(b[0])));
    const corte = cortar(ordem.flatMap(([, v]) => v), LIMITE_PEDIDOS, verTudo);
    const mostrados = new Set(corte.itens.map((p) => p.chave));
    const grupos = ordem.map(([d, v]) => [d, v.filter((p) => mostrados.has(p.chave))]).filter(([, v]) => v.length);
    return { grupos, total: vistas.length, resta: corte.resta };
  })();

  if (pendentes === null) {
    return (
      <section className="bloco vidro nf-vazio" aria-busy={!erroPendentes}>
        {!erroPendentes && <GiradorPequeno />}
        <p className="resposta" role="status">{erroPendentes || (demora ? "Está demorando mais que o normal. O Painel ainda está procurando…" : "Procurando os pedidos do formulário…")}</p>
        {(erroPendentes || demora) && <Botao icone="atualizar" desligado={lendoLista} onClick={carregarPendentes}>Tentar de novo</Botao>}
        {erroPendentes && <p className="nf-sub">O Painel tenta de novo sozinho. Se a internet caiu, a lista volta quando ela voltar.</p>}
      </section>
    );
  }
  const faltam = listaDoHotel.length - pedidosProntos;
  const nomeEscolhido = hotelFiltro ? nomeDoHotel(base?.hoteis, hotelFiltro) : "";
  const doEscolhido = lista.filter(doHotelEscolhido);
  const atencaoN = doEscolhido.filter(pedeAtencao).length;
  const conferidosN = doEscolhido.filter(pedidoPronto).length;
  return (
    <section className="bloco vidro entra nf-pendentes">
      <div className={comLateral ? "nf-pend-duas" : ""}>
      {comLateral && <HoteisLateral hoteis={base.hoteis} contagem={contagem} escolhido={hotelFiltro} aoEscolher={setHotelFiltro} fixados={fixados} aoFixar={fixar} />}
      <div className="nf-pend-principal">
      {comLateral && (
        <header className="nf-pend-hotel">
          <h2>{nomeEscolhido || "Todos os hotéis"}</h2>
          <p className="nf-sub">{doEscolhido.length} {doEscolhido.length === 1 ? "pedido" : "pedidos"} · {conferidosN} {conferidosN === 1 ? "conferido" : "conferidos"} · {atencaoN} {atencaoN === 1 ? "pede atenção" : "pedem atenção"}</p>
        </header>
      )}
      <div className="nf-pend-topo" role="status">
        <div className="nf-pend-progresso">
          <p><b>{pedidosProntos}</b> de {listaDoHotel.length} {listaDoHotel.length === 1 ? "conferida" : "conferidas"}{prontasN > pedidosProntos ? ` · ${prontasN} notas prontas` : ""}</p>
          <div className="nf-barra" aria-hidden="true"><i style={{ width: `${listaDoHotel.length ? Math.round((pedidosProntos / listaDoHotel.length) * 100) : 0}%` }} /></div>
        </div>
        <Botao pequeno tipo="contorno" icone="mais" titulo="Emitir uma nota que não está no e-mail (por exemplo, pedido por telefone)" onClick={() => abrirPedido({ ...novoPedidoManual(), hotel_id: hotelFiltro || ler().hotel })}>{nomeEscolhido ? `Nova nota fiscal em ${nomeEscolhido}` : "Nova nota fiscal"}</Botao>
        <Botao pequeno icone="atualizar" titulo="Atualizar a lista" onClick={carregarPendentes}><span className="so-leitor">Atualizar</span></Botao>
        <Botao tipo="verde" icone="enviar" desligado={prontasN === 0 || !base?.emissao}
          titulo={!base?.emissao ? "A emissão está desligada: a tela foi aberta sem o certificado" : prontasN === 0 ? "Confira ao menos uma nota" : `Emitir todas as conferidas${nomeEscolhido ? ` de ${nomeEscolhido}` : ""}, uma de cada vez`}
          onClick={() => setLote(paraEmitir)}>
          {nomeEscolhido ? `Emitir conferidas de ${nomeEscolhido}` : "Emitir conferidas"} ({prontasN})
        </Botao>
      </div>
      {lote && <EmitirLote base={base} chaves={lote} aoFechar={() => setLote(null)} aoDesligar={aoDesligar} />}
      <div className="nf-pend-ferramentas">
        <label className="nf-busca">
          <Icone nome="busca" tamanho={15} />
          <span className="so-leitor">Procurar pedido</span>
          <input type="search" value={busca} placeholder="Nome ou CPF" onChange={(e) => setBusca(e.target.value)} />
        </label>
        <button type="button" className="nf-ordem" title="Trocar a ordem da lista" onClick={() => setMaisNovoPrimeiro((v) => !v)}>
          Ordem: {maisNovoPrimeiro ? "mais novo" : "mais antigo"} primeiro ▾
        </button>
        <div className="abas-pilula" role="group" aria-label="Mostrar">
          {[["todas", `Todas (${listaDoHotel.length})`], ["atencao", `Pedem atenção (${listaDoHotel.filter(pedeAtencao).length})`], ["falta", `${rotulo("a_conferir")} (${faltam})`], ["conferidas", `Conferidas (${pedidosProntos})`]].map(([v, t]) => (
            <button key={v} type="button" aria-pressed={filtro === v} onClick={() => setFiltro(v)}>{t}</button>
          ))}
        </div>
      </div>
      {erroPendentes && (
        <div className="nf-offline" role="alert">
          <span>
            <b>{erroPendentes}</b> A lista abaixo é a das {lidaEm ? new Date(lidaEm).toLocaleTimeString("pt-BR", { hour: "2-digit", minute: "2-digit" }) : "última leitura"}
            : pedido novo pode ter chegado e ainda não apareceu. O Painel tenta de novo sozinho.
          </span>
          <Botao pequeno icone="atualizar" desligado={lendoLista} onClick={carregarPendentes}>{lendoLista ? "Tentando…" : "Tentar agora"}</Botao>
        </div>
      )}
      {(() => {
        const dele = hotelFiltro && infoPendentes.por_hotel ? infoPendentes.por_hotel[hotelFiltro] || { emails: 0, sem_pedido: 0 } : null;
        const n = dele ? dele.sem_pedido : infoPendentes.sem_pedido;
        if (dele && dele.emails === 0 && listaDoHotel.length === 0) {
          return <p className="nf-pend-fonte"><span className="aviso">Nenhum e-mail de formulário de {nomeEscolhido} chegou ao Painel. A caixa dele precisa estar no Cadastro_Hoteis e aberta no Outlook de algum PC.</span></p>;
        }
        return n > 0 && <p className="nf-pend-fonte"><span className="aviso">{n} {n === 1 ? "e-mail" : "e-mails"} {dele ? `de ${nomeEscolhido} ` : ""}{n === 1 ? "não foi ligado" : "não foram ligados"} a um pedido da planilha. <button type="button" className="nf-link" onClick={() => { window.location.hash = "correio"; }}>Ver na Caixa de entrada</button></span></p>;
      })()}
      {listaDoHotel.length === 0 ? (
        <div className="nf-vazio">
          <Bolinha icone="nota" tamanho={56} />
          <p className="resposta">{nomeEscolhido ? `Nenhum formulário esperando de ${nomeEscolhido}.` : "Nenhum formulário esperando na Caixa de entrada."} Quando chegar um, ele aparece aqui sozinho.</p>
        </div>
      ) : grupos.length === 0 ? <p className="resposta nf-pend-nada">Nenhum pedido com esse filtro.</p> : (
        <div className="nf-pend-grupos">
          <div className="nf-pend-cab" aria-hidden="true"><span>Hóspede</span><span>CPF/CNPJ</span><span>Nº da estada</span><span>Período</span><span>Pediu às</span><span>Situação</span><span /></div>
          {grupos.map(([dia, itens]) => (
            <section key={dia} className="nf-pend-dia" aria-label={diaDe(dia)}>
              <h3>{diaDe(dia)} <span>{itens.length} {itens.length === 1 ? "pedido" : "pedidos"}</span></h3>
              <ul className="nf-pend-lista">
                {itens.map((p, pos) => {
                  const a = andamento(p, lojaTudo);
                  const pronta = pedidoPronto(p);
                  const c = confere(p);
                  return (
                    <li key={p.chave} tabIndex={0} style={{ "--i": Math.min(pos, 10) }} onKeyDown={(ev) => { if (ev.key === "Delete" && ev.target === ev.currentTarget) { ev.preventDefault(); excluir(p); } }}
                      className={`nf-pend${pronta ? " pronta" : ""}${novas.includes(p.chave) ? " nova" : ""}${ativo === p.chave ? " aberta" : ""}`}>
                      <b className="nf-pend-nome">{p.nome || "Sem nome no formulário"}
                        {c.motivos.map((t) => <small key={t} className="nf-pend-dica atencao">{t}</small>)}
                        {p.valor_informado && <small className="nf-pend-dica">O hóspede escreveu {p.valor_informado} (só uma dica).</small>}
                      </b>
                      <span className="nf-pend-doc">{p.doc ? formatarDoc(p.doc) : "não informado"}</span>
                      <span className={`nf-pend-nest${estadaDe(p) ? "" : " falta"}`}>{estadaDe(p) || "falta"}</span>
                      <span className="nf-pend-est">{estadia(p) || "—"}</span>
                      <span className="nf-pend-hora">{hora(p) || "—"}</span>
                      <span className={`nf-pend-estado${pronta ? " ok" : ""}`}>
                        {novas.includes(p.chave) && <Etiqueta tipo="verde">Novo</Etiqueta>}
                        {base?.hoteis?.length > 1 && p.origem !== "manual" && <Etiqueta tipo={p.hotel_id ? "azul" : "cinza"}>{p.hotel_nome || "Cecomtur"}</Etiqueta>}
                        {p.em_tratamento && <Etiqueta tipo="azul">Em tratamento</Etiqueta>}
                        {duvidasDe(p).length > 0 && <Etiqueta tipo={tom("em_duvida")}>{rotulo("em_duvida")}</Etiqueta>}
                        {p.pede_divisao && !pronta && <Etiqueta tipo="ambar">Pediu nota dividida</Etiqueta>}
                        {c.estado === "confira" && !pronta && <Etiqueta tipo="ambar">Confira</Etiqueta>}
                        {pronta ? (a.n > 1 ? `${rotulo("conferida")} (${a.conferidas})` : rotulo("conferida")) : a.conferidas ? `${a.conferidas} de ${a.n}` : rascunhos[p.chave] ? rotulo("em_andamento") : rotulo("a_conferir")}
                      </span>
                      <div className="nf-pend-acoes">
                        {duvidasDe(p).length > 0
                          ? <><Botao pequeno tipo="principal" onClick={() => mudar({ aba: "historico" })}>Consultar</Botao>
                            <Botao pequeno tipo="fantasma" onClick={() => setLiberando(p)}>Já consultei</Botao></>
                          : pronta
                          ? <><Botao pequeno tipo="verde" icone="enviar" onClick={() => (a.n > 1 ? setLote(chavesProntas(p)) : abrirPedido(p, { emitir: true }))}>Emitir</Botao>
                            <Botao pequeno tipo="fantasma" onClick={() => abrirPedido(p)}>Rever</Botao></>
                          : <Botao pequeno tipo="principal" onClick={() => abrirPedido(p)}>{rascunhos[p.chave] ? "Continuar" : "Conferir"}</Botao>}
                        <MenuLinha itens={[{ texto: "Descartar (Delete)", perigo: true, aoEscolher: () => excluir(p) }]} />
                      </div>
                    </li>
                  );
                })}
              </ul>
            </section>
          ))}
          {resta > 0 && <Botao tipo="fantasma" onClick={() => setVerTudo(true)}>Mostrar mais ({resta} de {total})</Botao>}
        </div>
      )}
      {liberando && (
        <Janela titulo="A nota saiu?" sub={liberando.nome || "Nota em dúvida"} largura={520} aoFechar={() => setLiberando(null)}
          rodape={<>
            <Botao tipo="fantasma" onClick={() => setLiberando(null)}>Ainda não sei</Botao>
            <Botao onClick={() => resolverDuvida(liberando, false)}>Não saiu: voltar para emitir</Botao>
            <Botao tipo="principal" onClick={() => resolverDuvida(liberando, true)}>Saiu: tirar da fila</Botao>
          </>}>
          <p className="resposta">O governo não respondeu quando esta nota foi enviada. Olhe no Histórico (situação “Em dúvida”) ou no portal antes de escolher. Emitir outra vez uma nota que já saiu cria uma nota em duplicidade.</p>
        </Janela>
      )}
      </div>
      </div>
    </section>
  );
}
