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
import EmitirLote from "./EmitirLote.jsx";
import Icone from "../../componentes/Icone.jsx";
import { semAcento } from "../../dados/formulario.js";
import { formVazio, formatarDoc, isoDe, noites, so } from "./regras.js";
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

// O que o formulário já sabe do hóspede. O resto (valores, diárias) vem do print.
// Os itens que ele marcou no formulário ("Valor Diárias Hospedagem, Valor Estacionamento") já vêm marcados. O valor que ele escreveu só
// entra quando não há dúvida de onde vai: um item só (estacionamento, consumo) ou diária de uma noite. Sem conta: o que está no
// formulário é o que aparece. Tudo pode ser mudado.
const dinheiro = (n) => Number(n).toLocaleString("pt-BR", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
export function incDoPedido(p) {
  return p.itens ? { diarias: p.itens.diarias, consumo: p.itens.consumo, estacionamento: p.itens.estacionamento, despesas: false } : null;
}
export function formDoPedido(p) {
  const base = { ...formVazio(), tomador_nome: String(p.nome || "").trim().toUpperCase(), tomador_doc: formatarDoc(p.doc || ""),
    tomador_cep: p.cep || "", checkin: p.checkin || "", checkout: p.checkout || "" };
  const inc = incDoPedido(p);
  if (!inc) return base;
  const f = { ...base, inc };
  const escolhidos = ["diarias", "consumo", "estacionamento"].filter((i) => inc[i]);
  if (p.valor_num && escolhidos.length === 1) {
    if (escolhidos[0] === "estacionamento") f.valor_estacionamento = dinheiro(p.valor_num);
    else if (escolhidos[0] === "consumo") f.valor_consumo = dinheiro(p.valor_num);
    else if (noites(isoDe(p.checkin), isoDe(p.checkout)) === 1) f.valor_diaria = dinheiro(p.valor_num);
  }
  return f;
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
  const pronta = ler().prontas[p.chave];
  const salvo = ler().rascunhos[p.chave];   // o que ele deixou quando tocou em Voltar
  guardar("Pedido aberto");
  const salvoOuPronta = salvo || pronta;
  mudar({ aba: "emitir", etapa: "conferente", ativo: p.chave, pedido: p, form: salvoOuPronta ? salvoOuPronta.form : formDoPedido(p),
    leitura: salvoOuPronta ? salvoOuPronta.leitura || null : null, print: null,
    resposta: null, emissao: null, conferido: salvoOuPronta ? (salvoOuPronta.conferido ?? salvoOuPronta.marca ?? "") : "", empresa: null, emitirAoPronto: emitir && !!pronta,
    novas: [] });
}

export default function Pendentes({ base, aoDesligar }) {
  const { pendentes, erroPendentes, infoPendentes, novas, prontas, feitas, ativo, rascunhos, escondidas } = useLoja();
  const excluir = useExcluirPedido();
  const [busca, setBusca] = useState("");
  const [filtro, setFiltro] = useState("todas");   // todas · falta · conferidas
  const [lote, setLote] = useState(null);           // chaves das conferidas na janela de emitir todas
  useEffect(() => { carregarPendentes(); }, []);

  const lista = useMemo(() => (pendentes || []).filter((p) => !feitas.includes(p.chave) && !escondidas.includes(p.chave)), [pendentes, feitas, escondidas]);
  const prontasN = lista.filter((p) => prontas[p.chave]).length;
  const grupos = useMemo(() => {
    const procurado = semAcento(busca), numeros = so(busca);
    const vistas = lista.filter((p) => (filtro === "falta" ? !prontas[p.chave] : filtro === "conferidas" ? !!prontas[p.chave] : true))
      .filter((p) => !procurado || semAcento(p.nome).includes(procurado) || (numeros.length >= 3 && so(p.doc).includes(numeros)));
    const porDia = new Map();
    vistas.forEach((p) => { const d = p.data || ""; porDia.set(d, [...(porDia.get(d) || []), p]); });
    return [...porDia.entries()];
  }, [lista, busca, filtro, prontas]);

  if (pendentes === null) {
    return (
      <section className="bloco vidro nf-vazio">
        <p className="resposta" role="status">{erroPendentes || "Procurando os pedidos do formulário…"}</p>
        {erroPendentes && <Botao icone="atualizar" onClick={carregarPendentes}>Tentar de novo</Botao>}
      </section>
    );
  }
  const faltam = lista.length - prontasN;
  return (
    <section className="bloco vidro entra nf-pendentes">
      <div className="nf-pend-resumo" role="status">
        <div className={`nf-pend-contador${faltam ? " atencao" : ""}`}><b>{faltam}</b><span>{faltam === 1 ? "falta conferir" : "faltam conferir"}</span></div>
        <div className={`nf-pend-contador${prontasN ? " ok" : ""}`}><b>{prontasN}</b><span>{prontasN === 1 ? "pronta para emitir" : "prontas para emitir"}</span></div>
        <p className="nf-pend-passos">1. Toque em <b>Conferir</b> e cole o print · 2. Marque <b>Conferido</b> · 3. A linha fica <b className="verde">verde</b> e você toca em <b>Emitir</b>.</p>
        <Botao pequeno icone="atualizar" onClick={carregarPendentes}>Atualizar</Botao>
        <Botao tipo="verde" icone="enviar" desligado={prontasN === 0 || !base?.emissao}
          titulo={!base?.emissao ? "A emissão está desligada: a tela foi aberta sem o certificado" : prontasN === 0 ? "Confira ao menos uma nota" : "Emitir todas as conferidas, uma de cada vez"}
          onClick={() => setLote(lista.filter((p) => prontas[p.chave]).map((p) => p.chave))}>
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
          {[["todas", `Todas (${lista.length})`], ["falta", `Falta conferir (${faltam})`], ["conferidas", `Conferidas (${prontasN})`]].map(([v, t]) => (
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
                  const pronta = !!prontas[p.chave];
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
                        {p.valor_informado && <small className="nf-pend-dica">O hóspede escreveu {p.valor_informado}. É só uma dica: o total vem do print.</small>}
                      </div>
                      <div className="nf-pend-sinais">
                        {novas.includes(p.chave) && <Etiqueta tipo="verde">Novo</Etiqueta>}
                        {p.partes > 1 && <Etiqueta tipo="ambar">Dividida em {p.partes}</Etiqueta>}
                        {p.em_tratamento && <Etiqueta tipo="azul">Alguém já está tratando</Etiqueta>}
                        <span className={`nf-pend-estado${pronta ? " ok" : ""}`}>{pronta ? "✓ Conferida" : rascunhos[p.chave] ? "Em andamento" : "Falta conferir"}</span>
                      </div>
                      <div className="nf-pend-acoes">
                        {pronta
                          ? <><Botao tipo="verde" icone="enviar" onClick={() => abrirPedido(p, { emitir: true })}>Emitir</Botao>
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
    </section>
  );
}
