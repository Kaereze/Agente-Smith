// Pendentes: os pedidos de nota do formulário do Cecomtur que ainda não têm NF (ADR-22). Cada linha tem um botão pequeno
// "Conferir": abre a tela de emissão com os dados do hóspede já no lugar. Depois de conferida, a linha fica verde e ganha o
// botão "Emitir". Quem confere e quem emite é sempre o João; o valor vem do print (ou digitado), nunca do formulário.
import { useCallback, useEffect, useMemo, useState } from "react";
import Botao from "../../componentes/Botao.jsx";
import { api } from "../../api.js";
import { useAvisos } from "../../componentes/Avisos.jsx";
import Etiqueta from "../../componentes/Etiqueta.jsx";
import { Bolinha } from "../../componentes/Bloco.jsx";
import { carregarPendentes } from "./acoes.js";
import Solicitacoes from "./Solicitacoes.jsx";
import EmitirLote from "./EmitirLote.jsx";
import Icone from "../../componentes/Icone.jsx";
import { semAcento } from "../../dados/formulario.js";
import { formatarDoc, isoDe, noites, so } from "./regras.js";
import { compararComPrint } from "./comparar.js";
import { andamento, chaveSecao, criarSecoes, rascunhosCom, trabalhoDe } from "./secoes.js";
import { guardar, ler, mudar, useLoja } from "./loja.js";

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

export function abrirPedido(p, { emitir = false } = {}) {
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
  const { pendentes, erroPendentes, infoPendentes, novas, prontas, feitas, ativo, rascunhos, escondidas, leituras } = lojaTudo;
  const excluir = useExcluirPedido();
  const [busca, setBusca] = useState("");
  const [filtro, setFiltro] = useState("todas");   // todas · falta · conferidas
  const [lote, setLote] = useState(null);           // chaves das conferidas na janela de emitir todas
  useEffect(() => { carregarPendentes(); }, []);

  const lista = useMemo(() => (pendentes || []).filter((p) => !andamento(p, lojaTudo).completo && !escondidas.includes(p.chave)), [pendentes, feitas, escondidas, rascunhos]);   // eslint-disable-line react-hooks/exhaustive-deps
  const chavesProntas = (p) => { const a = andamento(p, lojaTudo); return Array.from({ length: a.n }, (_, i) => chaveSecao(p.chave, i)).filter((k) => prontas[k] && !feitas.includes(k)); };
  const pedidoPronto = (p) => { const a = andamento(p, lojaTudo); return a.faltam === 0 && a.conferidas > 0; };
  const confere = (p) => compararComPrint(p, leituras[p.chave] || rascunhos[p.chave]?.leitura);   // só avisa
  const pedeAtencao = (p) => !pedidoPronto(p) && (confere(p).estado === "confira" || p.partes > 1 || !!p.separar_estacionamento);
  const prontasN = lista.reduce((t, p) => t + chavesProntas(p).length, 0);   // notas conferidas, prontas para emitir
  const pedidosProntos = lista.filter(pedidoPronto).length
  const grupos = useMemo(() => {
    const procurado = semAcento(busca), numeros = so(busca);
    const vistas = lista.filter((p) => (filtro === "falta" ? !pedidoPronto(p) : filtro === "conferidas" ? pedidoPronto(p) : filtro === "atencao" ? pedeAtencao(p) : true))
      .filter((p) => !procurado || semAcento(p.nome).includes(procurado) || (numeros.length >= 3 && so(p.doc).includes(numeros)));
    const porDia = new Map();
    vistas.forEach((p) => { const d = p.data || ""; porDia.set(d, [...(porDia.get(d) || []), p]); });
    porDia.forEach((v, d) => porDia.set(d, [...v].sort((a, b) => Number(pedeAtencao(b)) - Number(pedeAtencao(a)))));   // quem pede atenção vem primeiro no dia
    return [...porDia.entries()];
  }, [lista, busca, filtro, prontas, rascunhos, feitas, leituras]);   // eslint-disable-line react-hooks/exhaustive-deps

  if (pendentes === null) {
    return (
      <section className="bloco vidro nf-vazio">
        <p className="resposta" role="status">{erroPendentes || "Procurando os pedidos do formulário…"}</p>
        {erroPendentes && <Botao icone="atualizar" onClick={carregarPendentes}>Tentar de novo</Botao>}
      </section>
    );
  }
  const faltam = lista.length - pedidosProntos;
  return (
    <section className="bloco vidro entra nf-pendentes">
      <div className="nf-pend-resumo" role="status">
        <div className={`nf-pend-contador${faltam ? " atencao" : ""}`}><b>{faltam}</b><span>{faltam === 1 ? "falta conferir" : "faltam conferir"}</span></div>
        <div className={`nf-pend-contador${prontasN ? " ok" : ""}`}><b>{prontasN}</b><span>{prontasN === 1 ? "nota pronta para emitir" : "notas prontas para emitir"}</span></div>
        <p className="nf-pend-passos">1. Toque em <b>Conferir</b> e cole o print · 2. Marque <b>Conferido</b> · 3. A linha fica <b className="verde">verde</b> e você toca em <b>Emitir</b>.</p>
        <Botao pequeno icone="atualizar" onClick={carregarPendentes}>Atualizar</Botao>
        <Botao tipo="verde" icone="enviar" desligado={prontasN === 0 || !base?.emissao}
          titulo={!base?.emissao ? "A emissão está desligada: a tela foi aberta sem o certificado" : prontasN === 0 ? "Confira ao menos uma nota" : "Emitir todas as conferidas, uma de cada vez"}
          onClick={() => setLote(lista.flatMap(chavesProntas))}>
          Emitir conferidas ({prontasN})
        </Botao>
      </div>
      {lote && <EmitirLote base={base} chaves={lote} aoFechar={() => setLote(null)} aoDesligar={aoDesligar} />}
      <div className="nf-pend-ferramentas">
        <label className="nf-busca">
          <Icone nome="busca" tamanho={15} />
          <span className="so-leitor">Procurar pedido</span>
          <input type="search" value={busca} placeholder="Nome ou CPF" onChange={(e) => setBusca(e.target.value)} />
        </label>
        <div className="abas-pilula" role="group" aria-label="Mostrar">
          {[["todas", `Todas (${lista.length})`], ["atencao", `Pedem atenção (${lista.filter(pedeAtencao).length})`], ["falta", `Falta conferir (${faltam})`], ["conferidas", `Conferidas (${pedidosProntos})`]].map(([v, t]) => (
            <button key={v} type="button" aria-pressed={filtro === v} onClick={() => setFiltro(v)}>{t}</button>
          ))}
        </div>
      </div>
      {erroPendentes && <p className="nf-situacao ruim" role="alert">{erroPendentes}</p>}
      <p className="nf-pend-fonte">Vem da <b>Caixa de entrada do Cecomtur</b>: {infoPendentes.emails} {infoPendentes.emails === 1 ? "e-mail de formulário" : "e-mails de formulário"} agora. Tirou o e-mail da caixa, o pedido sai daqui.
        {infoPendentes.sem_pedido > 0 && <span className="aviso"> {infoPendentes.sem_pedido} {infoPendentes.sem_pedido === 1 ? "e-mail não foi ligado" : "e-mails não foram ligados"} a um pedido da planilha: veja na Caixa de entrada.</span>}</p>
      {lista.length === 0 ? (
        <div className="nf-vazio">
          <Bolinha icone="nota" tamanho={56} />
          <p className="resposta">Nenhum formulário esperando na Caixa de entrada do Cecomtur. Quando chegar um, ele aparece aqui sozinho.</p>
        </div>
      ) : grupos.length === 0 ? <p className="resposta nf-pend-nada">Nenhum pedido com esse filtro.</p> : (
        <div className="nf-pend-grupos">
          {grupos.map(([dia, itens]) => (
            <section key={dia} className="nf-pend-dia" aria-label={diaDe(dia)}>
              <h3>{diaDe(dia)} <span>{itens.length} {itens.length === 1 ? "pedido" : "pedidos"}</span></h3>
              <ul className="nf-pend-lista">
                {itens.map((p) => {
                  const a = andamento(p, lojaTudo);
                  const pronta = pedidoPronto(p);
                  const c = confere(p);
                  return (
                    <li key={p.chave} tabIndex={0} onKeyDown={(ev) => { if (ev.key === "Delete" && ev.target === ev.currentTarget) { ev.preventDefault(); excluir(p); } }}
                      className={`nf-pend${pronta ? " pronta" : ""}${novas.includes(p.chave) ? " nova" : ""}${ativo === p.chave ? " aberta" : ""}`}>
                      <div className="nf-pend-quem">
                        <b className="nf-pend-nome">{p.nome || "Sem nome no formulário"}</b>
                        <span className="nf-pend-dados">
                          <span><i>CPF/CNPJ</i> {p.doc ? formatarDoc(p.doc) : "não informado"}</span>
                          {estadia(p) && <span><i>Estadia</i> {estadia(p)}</span>}
                          <span><i>Pediu às</i> {hora(p) || "—"}</span>
                        </span>
                        {c.motivos.map((t) => <small key={t} className="nf-pend-dica atencao">{t}</small>)}
                        {p.valor_informado && <small className="nf-pend-dica">O hóspede escreveu {p.valor_informado}. É só uma dica: o total vem do print.</small>}
                      </div>
                      <div className="nf-pend-sinais">
                        {novas.includes(p.chave) && <Etiqueta tipo="verde">Novo</Etiqueta>}
                        {!pronta && c.estado === "bate" && <Etiqueta tipo="verde">Bate com o print</Etiqueta>}
                        {!pronta && c.estado === "confira" && <Etiqueta tipo="ambar">Confira com o print</Etiqueta>}
                        {!pronta && c.estado === "sem_print" && <Etiqueta tipo="cinza">Falta o print</Etiqueta>}
                        {p.partes > 1 && <Etiqueta tipo="ambar">Dividida em {p.partes}</Etiqueta>}
                        {a.n > 1 && <Etiqueta tipo="azul">{a.n} notas{a.emitidas ? ` · ${a.emitidas} emitida${a.emitidas === 1 ? "" : "s"}` : ""}</Etiqueta>}
                        {p.em_tratamento && <Etiqueta tipo="azul">Alguém já está tratando</Etiqueta>}
                        <span className={`nf-pend-estado${pronta ? " ok" : ""}`}>{pronta ? (a.n > 1 ? `✓ ${a.conferidas} notas conferidas` : "✓ Conferida") : a.conferidas ? `${a.conferidas} de ${a.n} conferidas` : rascunhos[p.chave] ? "Em andamento" : "Falta conferir"}</span>
                      </div>
                      <div className="nf-pend-acoes">
                        {pronta
                          ? <><Botao tipo="verde" icone="enviar" onClick={() => (a.n > 1 ? setLote(chavesProntas(p)) : abrirPedido(p, { emitir: true }))}>{a.n > 1 ? `Emitir ${a.conferidas} notas` : "Emitir"}</Botao>
                            <Botao tipo="fantasma" onClick={() => abrirPedido(p)}>Rever</Botao></>
                          : <Botao tipo="principal" icone="check" onClick={() => abrirPedido(p)}>{rascunhos[p.chave] ? "Continuar" : "Conferir"}</Botao>}
                        <Botao tipo="fantasma" icone="lixo" titulo="Excluir da Caixa de entrada (tecla Delete)" onClick={() => excluir(p)}><span className="so-leitor">Excluir</span></Botao>
                      </div>
                    </li>
                  );
                })}
              </ul>
            </section>
          ))}
        </div>
      )}
      <Solicitacoes abrir={abrirPedido} excluir={excluir} />
    </section>
  );
}
