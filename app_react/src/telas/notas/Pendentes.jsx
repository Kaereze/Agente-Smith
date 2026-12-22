// Pendentes: os pedidos de nota do formulário sem NF (ADR-22), separados por hotel, na ordem da Caixa de entrada, com tudo o que o hóspede
// escreveu. "Conferir" abre a tela de emissão com os dados já no lugar; depois de conferida, a linha fica verde e ganha o "Emitir". Quem
// confere e quem emite é sempre o João; o valor vem do print (ou digitado), nunca do formulário.
import { useCallback, useEffect, useLayoutEffect, useMemo, useRef, useState } from "react";
import Botao from "../../componentes/Botao.jsx";
import { api } from "../../api.js";
import { useAvisos } from "../../componentes/Avisos.jsx";
import Escolha from "../../componentes/Escolha.jsx";
import Etiqueta from "../../componentes/Etiqueta.jsx";
import { Bolinha, CabecalhoTela } from "../../componentes/Bloco.jsx";
import { carregarPendentes } from "./acoes.js";
import EmitirLote from "./EmitirLote.jsx";
import Icone from "../../componentes/Icone.jsx";
import { GiradorPequeno } from "../../componentes/Carregando.jsx";
import Janela from "../../componentes/Janela.jsx";
import { semAcento } from "../../dados/formulario.js";
import { contas, so } from "./regras.js";
import { pedir } from "./conversa.js";
import { emDemo } from "./demo.js";
import { compararComPrint } from "./comparar.js";
import { novoPedidoManual, andamento, chaveSecao, consultadaNaoSaiu, criarSecoes, rascunhosCom, trabalhoDe } from "./secoes.js";
import { SEM_FILTRO, guardar, ler, mudar, useLoja } from "./loja.js";
import { rotulo, tom } from "./status.js";
import { hotelDoPedido } from "./hoteis.js";
import HoteisLateral, { FiltrosDeHotel } from "./HoteisLateral.jsx";
import GrupoHotel from "./GrupoHotel.jsx";
import FichaPedido from "./FichaPedido.jsx";
import EscolherHotel from "./EscolherHotel.jsx";
import MenuLinha from "./MenuLinha.jsx";
import { LIMITE_PEDIDOS, gravarFixados, lerFixados } from "./lateral.js";
import { cortarPorHotel, momentoDoPedido, naFila, noFiltro, porHotel, semFormulario } from "./organizar.js";
import { comTransicao } from "./transicao.js";
import "./Pendentes.css";

const armazemLocal = (() => { try { return window.localStorage; } catch { return null; } })();
const plural = (n, um, varios) => `${n} ${n === 1 ? um : varios}`;

// Delete: exclui o(s) e-mail(s) do pedido da Caixa de entrada (vão para Itens Excluídos do Outlook, como o Excluir da Caixa de entrada), com
// 10 s de Desfazer (e Ctrl+Z). O pedido some da lista na hora. Se o Outlook não fizer, ele volta e o Painel avisa.
export function useExcluirPedido() {
  const { desfazer, recado } = useAvisos();
  return useCallback((p) => {
    const mails = p?.na_caixa?.emails || [];
    if (!mails.length && !emDemo()) { recado("Este pedido não tem e-mail na Caixa de entrada para excluir.", true); return false; }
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
  const rascunhos = e.ativo ? rascunhosCom(e) : e.rascunhos;   // o pedido que estava aberto (outro ou este mesmo) não perde o andamento
  const salvo = rascunhos[p.chave];
  const secoes = salvo?.secoes || criarSecoes(p);
  const i = Math.min(salvo?.secao ?? 0, secoes.length - 1);
  const s = secoes[i];
  const marca = s.conferido;
  mudar({ aba: "emitir", etapa: "conferente", ativo: p.chave, ultimo: p.chave, pedido: p, rascunhos, secoes, secao: i, ...trabalhoDe(s),
    leitura: salvo?.leitura || e.leituras[p.chave] || null, print: null, emitirAoPronto: emitir && secoes.length === 1 && !!marca, novas: [] });
}

export default function Pendentes({ base, hoteis, etiquetas, aoDesligar }) {
  const lojaTudo = useLoja();
  const { pendentes, erroPendentes, infoPendentes, novas, prontas, feitas, ativo, rascunhos, escondidas, leituras, duvidosas, lidaEm, lendoLista, filtros, ultimo } = lojaTudo;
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
  const hotelFiltro = lojaTudo.hotelLista || "";   // "" = todos os hotéis
  const { busca, situacao, novoPrimeiro } = filtros;
  const porId = useMemo(() => new Map(hoteis.map((h) => [h.id, h])), [hoteis]);
  // Trocou o agente ou a região: o hotel escolhido que não é de lá deixa de valer (senão a lista ficaria vazia sem motivo à vista).
  const filtrar = (parte) => mudar((e) => {
    const novos = { ...e.filtros, ...parte }, h = porId.get(e.hotelLista);
    return { filtros: novos, hotelLista: h && !noFiltro(h, novos) ? "" : e.hotelLista };
  });
  const escolherHotel = (id) => mudar({ hotelLista: id });
  const limparFiltros = () => mudar((e) => ({ hotelLista: "", filtros: { ...e.filtros, ...SEM_FILTRO } }));
  const filtrado = !!(hotelFiltro || filtros.agente || filtros.regiao || busca.trim() || situacao !== "todas");
  const [fixados, setFixados] = useState(() => lerFixados(armazemLocal));
  const [verTudo, setVerTudo] = useState(false);   // "Mostrar mais": passa do limite de pedidos de uma vez
  const [fichas, setFichas] = useState({});        // "Dados do hotel" abertos ou fechados à mão
  const [lote, setLote] = useState(null);          // chaves das conferidas na janela de emitir todas
  const [novaNota, setNovaNota] = useState(false); // a janela "de qual hotel?"
  const [listaDeHoteis, setListaDeHoteis] = useState(false);   // tela estreita: os hotéis abrem numa janela
  const fixar = (id) => setFixados((f) => { const novo = f.includes(id) ? f.filter((x) => x !== id) : [...f, id]; gravarFixados(armazemLocal, novo); return novo; });
  useEffect(() => { setVerTudo(false); }, [hotelFiltro, filtros]);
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
    mudar((e) => ({ duvidosas: e.duvidosas.filter((k) => !ks.includes(k)), ...(saiu ? { feitas: [...new Set([...e.feitas, ...ks])] } : consultadaNaoSaiu(e, p.chave, ks)) }));
    setLiberando(null);
  };
  useEffect(() => { carregarPendentes(); }, []);
  const [demora, setDemora] = useState(false);   // a primeira leitura passou de 12 s: avisa e oferece "Tentar de novo"
  useEffect(() => {
    if (pendentes !== null) { setDemora(false); return undefined; }
    const t = setTimeout(() => setDemora(true), 12000);
    return () => clearTimeout(t);
  }, [pendentes]);
  const rolagem = useRef(null);
  useLayoutEffect(() => {   // voltou da conferência: a lista para no pedido de onde ele saiu
    const linha = ler().ultimo && [...(rolagem.current?.querySelectorAll(".nf-pend") || [])].find((li) => li.dataset.chave === ler().ultimo);
    if (linha) { linha.scrollIntoView({ block: "center" }); linha.focus({ preventScroll: true }); }
  }, []);

  const lista = useMemo(() => naFila(lojaTudo), [pendentes, feitas, escondidas, rascunhos]);   // eslint-disable-line react-hooks/exhaustive-deps
  const chavesProntas = (p) => { const a = andamento(p, lojaTudo); return Array.from({ length: a.n }, (_, i) => chaveSecao(p.chave, i)).filter((k) => prontas[k] && !feitas.includes(k) && !duvidosas.includes(k)); };
  const pedidoPronto = (p) => { const a = andamento(p, lojaTudo); return a.faltam === 0 && a.conferidas > 0; };
  // O formulário não traz o nº da estada: ele vem do print (ou do e-mail) e é obrigatório para emitir.
  const estadaDe = (p) => so(p.estada || rascunhos[p.chave]?.secoes?.[0]?.form?.estada || prontas[chaveSecao(p.chave, 0)]?.form?.estada || "");
  const confere = (p) => compararComPrint(p, leituras[p.chave] || rascunhos[p.chave]?.leitura);   // só avisa
  const pedeAtencao = (p) => !pedidoPronto(p) && (confere(p).estado === "confira" || p.partes > 1 || !!p.separar_estacionamento || !!p.pede_divisao);

  // Quantos pedidos cada hotel tem, quantos já estão conferidos e quantos pedem atenção: alimenta a lateral e os filtros.
  const contagem = {};
  lista.forEach((p) => {
    const c = (contagem[hotelDoPedido(p)] ||= { n: 0, prontas: 0, aten: 0 });
    c.n += 1;
    if (pedidoPronto(p)) c.prontas += 1;
    if (pedeAtencao(p)) c.aten += 1;
  });
  const vistos = hoteis.filter((h) => noFiltro(h, filtros));   // os hotéis do agente e da região escolhidos
  const daEscolha = lista.filter((p) => (hotelFiltro ? hotelDoPedido(p) === hotelFiltro : noFiltro(porId.get(hotelDoPedido(p)) || {}, filtros)));
  const paraEmitir = daEscolha.flatMap(chavesProntas);         // segue o hotel, o agente e a região; a busca e a situação só mudam o que se vê
  const conferidos = lista.filter(pedidoPronto).length;
  const abas = [["todas", "Todas", () => true], ["falta", rotulo("a_conferir"), (p) => !pedidoPronto(p)], ["atencao", "Pedem atenção", pedeAtencao], ["conferidas", "Conferidas", pedidoPronto]];
  const { grupos, resta } = (() => {
    const procurado = semAcento(busca), numeros = so(busca), daAba = abas.find(([v]) => v === situacao)?.[2] || (() => true);
    const vistas = daEscolha.filter(daAba).filter((p) => !procurado || semAcento(p.nome).includes(procurado) || (numeros.length >= 3 && so(p.doc).includes(numeros)));
    const sentido = novoPrimeiro ? -1 : 1;
    vistas.sort((a, b) => Number(pedeAtencao(b)) - Number(pedeAtencao(a)) || sentido * momentoDoPedido(a).localeCompare(momentoDoPedido(b)));   // dentro do hotel, quem pede atenção vem primeiro
    return cortarPorHotel(porHotel(vistas, hoteis), LIMITE_PEDIDOS, verTudo);
  })();

  const comLateral = hoteis.length > 1;
  const nomeEscolhido = hotelFiltro ? porId.get(hotelFiltro)?.nome || hotelFiltro : "";
  const abrir = (p, opcoes) => { mudar({ ultimo: p.chave }); comTransicao(() => abrirPedido(p, opcoes)); };
  const nova = (id) => { setNovaNota(false); abrir({ ...novoPedidoManual(), hotel_id: id, hotel_nome: porId.get(id)?.nome }); };
  const pedirNova = () => (hotelFiltro ? nova(hotelFiltro) : comLateral ? setNovaNota(true) : nova(hoteis[0]?.id || "cecomtur"));
  const doFormulario = lista.filter((p) => !semFormulario(p)), aMao = lista.length - doFormulario.length;
  const quantos = [doFormulario.length > 0 && `${plural(doFormulario.length, "pedido", "pedidos")} do formulário em ${plural(new Set(doFormulario.map(hotelDoPedido)).size, "hotel", "hotéis")}`,
    aMao > 0 && `${plural(aMao, "nota", "notas")} sem formulário`].filter(Boolean).join(" e ");
  const cabecalho = (
    <CabecalhoTela icone="nota" titulo="Notas fiscais"
      explica={pendentes === null ? "Pedidos do formulário" : (
        <span className="nf-andamento">{quantos || "Nenhum pedido do formulário esperando"}
          {lista.length > 0 && <span className="nf-andamento-feitos"><span className="nf-barra" aria-hidden="true"><i style={{ width: `${Math.round((conferidos / lista.length) * 100)}%` }} /></span>{plural(conferidos, "conferido", "conferidos")}</span>}</span>
      )}>
      {etiquetas}
      <div className="nf-cab-acoes">
        <Botao tipo="contorno" icone="notaNova" titulo="Uma nota que não veio do formulário (por exemplo, um pedido por telefone)" onClick={pedirNova}>Nova nota fiscal</Botao>
        <Botao tipo="verde" icone="enviar" desligado={paraEmitir.length === 0 || !base?.emissao}
          titulo={!base?.emissao ? "A emissão está desligada: a tela foi aberta sem o certificado" : paraEmitir.length === 0 ? "Confira ao menos uma nota" : `Emitir todas as conferidas${nomeEscolhido ? ` de ${nomeEscolhido}` : ""}, uma de cada vez`}
          onClick={() => setLote(paraEmitir)}>Emitir conferidas ({paraEmitir.length})</Botao>
      </div>
    </CabecalhoTela>
  );

  if (pendentes === null) {
    return (
      <>
        {cabecalho}
        <section className="nf-rola nf-vazio" aria-busy={!erroPendentes}>
          {!erroPendentes && <GiradorPequeno />}
          <p className="resposta" role="status">{erroPendentes || (demora ? "Está demorando mais que o normal. O Painel ainda está procurando…" : "Procurando os pedidos do formulário…")}</p>
          {(erroPendentes || demora) && <Botao icone="atualizar" desligado={lendoLista} onClick={carregarPendentes}>Tentar de novo</Botao>}
          {erroPendentes && <p className="nf-sub">O Painel tenta de novo sozinho. Se a internet caiu, a lista volta quando ela voltar.</p>}
        </section>
      </>
    );
  }

  const ficha = (p) => {
    const a = andamento(p, lojaTudo), pronta = pedidoPronto(p), duvida = duvidasDe(p).length > 0, c = confere(p), comecado = !!rascunhos[p.chave];
    const situacaoDele = duvida ? <Etiqueta tipo={tom("em_duvida")} icone="alerta">{rotulo("em_duvida")}</Etiqueta>
      : pronta ? <Etiqueta tipo={tom("conferida")} icone="check">{a.n > 1 ? `${rotulo("conferida")} (${a.conferidas})` : rotulo("conferida")}</Etiqueta>
        : a.conferidas ? <Etiqueta tipo="azul">{a.conferidas} de {a.n} conferidas</Etiqueta>
          : <Etiqueta tipo={tom(comecado ? "em_andamento" : "a_conferir")}>{rotulo(comecado ? "em_andamento" : "a_conferir")}</Etiqueta>;
    const sinais = [novas.includes(p.chave) && <Etiqueta key="novo" tipo="verde">Novo</Etiqueta>, p.em_tratamento && <Etiqueta key="tratamento" tipo="azul">Em tratamento</Etiqueta>,
      p.pede_divisao && !pronta && <Etiqueta key="divisao" tipo="ambar">Pediu nota dividida</Etiqueta>, c.estado === "confira" && !pronta && <Etiqueta key="confira" tipo="ambar">Confira com o print</Etiqueta>].filter(Boolean);
    return (
      <FichaPedido key={p.chave} p={p} hoje={new Date().toLocaleDateString("sv-SE")} estada={estadaDe(p)} motivos={c.motivos} sinais={sinais.length ? sinais : null} situacao={situacaoDele}
        classe={`${pronta ? " pronta" : ""}${novas.includes(p.chave) ? " nova" : ""}${ativo === p.chave ? " aberta" : ""}${ultimo === p.chave ? " ultima" : ""}`}
        aoAbrir={() => abrir(p)} aoExcluir={() => excluir(p)}
        acoes={<>
          {duvida
            ? <><Botao pequeno tipo="principal" onClick={() => mudar({ aba: "historico" })}>Consultar</Botao><Botao pequeno onClick={() => setLiberando(p)}>Já consultei</Botao></>
            : pronta
              ? <><Botao pequeno tipo="verde" icone="enviar" onClick={() => (a.n > 1 ? setLote(chavesProntas(p)) : abrir(p, { emitir: true }))}>Emitir</Botao><Botao pequeno onClick={() => abrir(p)}>Rever</Botao></>
              : <Botao pequeno tipo="principal" onClick={() => abrir(p)}>{comecado ? "Continuar" : "Conferir"}</Botao>}
          <MenuLinha itens={[{ texto: "Descartar (Delete)", perigo: true, aoEscolher: () => excluir(p) }]} />
        </>} />
    );
  };
  const semLigacao = (() => {   // e-mails de formulário que não viraram pedido
    const dele = hotelFiltro && infoPendentes.por_hotel ? infoPendentes.por_hotel[hotelFiltro] || { emails: 0, sem_pedido: 0 } : null;
    const n = dele ? dele.sem_pedido : infoPendentes.sem_pedido;
    if (dele && dele.emails === 0 && daEscolha.length === 0) return <p className="nf-aviso-lista">Nenhum e-mail de formulário de {nomeEscolhido} chegou ao Painel. A caixa dele precisa estar no Cadastro_Hoteis e aberta no Outlook de algum PC.</p>;
    return n > 0 && <p className="nf-aviso-lista">{plural(n, "e-mail", "e-mails")} {dele ? `de ${nomeEscolhido} ` : ""}{n === 1 ? "não foi ligado" : "não foram ligados"} a um pedido da planilha. <button type="button" className="nf-link" onClick={() => { window.location.hash = "correio"; }}>Ver na Caixa de entrada</button></p>;
  })();

  const lateral = (aoEscolher) => <HoteisLateral hoteis={vistos} contagem={contagem} escolhido={hotelFiltro} aoEscolher={aoEscolher} fixados={fixados} aoFixar={fixar} />;
  const filtrosDeHotel = <FiltrosDeHotel hoteis={hoteis} contagem={contagem} filtros={filtros} aoFiltrar={filtrar} />;
  return (
    <>
      {cabecalho}
      <div className={`nf-mesa${ultimo ? "" : " entra"}${comLateral ? "" : " sozinha"}`}>
        {comLateral && <aside className="nf-lado vidro"><div className="nf-lado-filtros">{filtrosDeHotel}</div>{lateral(escolherHotel)}</aside>}
        <section className="nf-pendentes" aria-label="Pedidos do formulário">
          <div className="nf-ferr">
            {comLateral && (
              <div className="nf-ferr-hoteis">
                <button type="button" className={`nf-qual-hotel${hotelFiltro ? " on" : ""}`} aria-haspopup="dialog" onClick={() => setListaDeHoteis(true)}><span>{nomeEscolhido || "Hotel"}</span><Icone nome="seta" tamanho={13} /></button>
                {filtrosDeHotel}
              </div>
            )}
            <div className="nf-abas" role="group" aria-label="Situação dos pedidos">
              {abas.map(([v, t, bate]) => <button key={v} type="button" aria-pressed={situacao === v} onClick={() => filtrar({ situacao: v })}>{t}<span className="nf-n">{daEscolha.filter(bate).length}</span></button>)}
            </div>
            <div className="nf-ferr-lista">
              <label className="nf-busca">
                <Icone nome="busca" tamanho={15} />
                <span className="so-leitor">Procurar pedido</span>
                <input type="search" value={busca} placeholder="Nome ou CPF" onChange={(e) => filtrar({ busca: e.target.value })} />
              </label>
              <Escolha rotulo="Ordem da lista" icone="ordem" classe="nf-filtro" resumo={novoPrimeiro ? "Mais novo" : "Mais antigo"} valor={novoPrimeiro ? "novo" : "antigo"} aoEscolher={(v) => filtrar({ novoPrimeiro: v === "novo" })}
                opcoes={[["antigo", "Mais antigo primeiro"], ["novo", "Mais novo primeiro"]]} />
              <Botao pequeno tipo="fantasma" icone="atualizar" titulo="Atualizar a lista" desligado={lendoLista} onClick={carregarPendentes} />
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
          {grupos.length > 0 && <p className="nf-cols" aria-hidden="true"><span>Quem recebe a nota</span><span>Reserva</span><span>Pediu na nota</span><span>Situação</span></p>}
          <div className="nf-rola nf-grupos" ref={rolagem}>
            {semLigacao}
            {grupos.map(({ hotel, pedidos }) => (
              <GrupoHotel key={hotel.id} hotel={hotel} total={pedidos.length} aberto={fichas[hotel.id] ?? hotelFiltro === hotel.id}
                aoAbrir={() => setFichas((f) => ({ ...f, [hotel.id]: !(f[hotel.id] ?? hotelFiltro === hotel.id) }))}>{pedidos.map(ficha)}</GrupoHotel>
            ))}
            {resta > 0 && <Botao tipo="fantasma" onClick={() => setVerTudo(true)}>Mostrar mais {plural(resta, "pedido", "pedidos")}</Botao>}
            {grupos.length === 0 && (
              <div className="nf-vazio">
                <Bolinha icone={filtrado ? "busca" : "nota"} tamanho={56} />
                <p className="resposta">{filtrado ? "Nenhum pedido com esses filtros." : "Nenhum formulário esperando na Caixa de entrada. Quando chegar um, ele aparece aqui sozinho."}</p>
              </div>
            )}
            {filtrado && <Botao tipo={grupos.length ? "fantasma" : "vidro"} onClick={limparFiltros}>Tirar os filtros e ver tudo</Botao>}
          </div>
        </section>
      </div>
      {lote && <EmitirLote base={base} chaves={lote} aoFechar={() => setLote(null)} aoDesligar={aoDesligar} />}
      {novaNota && <EscolherHotel hoteis={vistos} aoEscolher={nova} aoFechar={() => setNovaNota(false)} />}
      {listaDeHoteis && <Janela titulo="Hotéis" largura={460} aoFechar={() => setListaDeHoteis(false)}>{lateral((id) => { escolherHotel(id); setListaDeHoteis(false); })}</Janela>}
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
    </>
  );
}
