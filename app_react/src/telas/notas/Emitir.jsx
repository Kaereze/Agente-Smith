// Emitir, em dois passos: primeiro o print (ou preencher à mão), depois o conferente, com a nota à vista. Embaixo, de ponta a ponta, a barra
// com o valor, o que falta, o Conferir e o Emitir: sempre no mesmo lugar.
// O teste no esquema oficial é automático e não envia nada; emitir pede o "Conferir" e ainda a confirmação numa janela
// com o resumo.
import { GiradorPequeno } from "../../componentes/Carregando.jsx";
import { useEffect, useRef, useState } from "react";
import Botao from "../../componentes/Botao.jsx";
import Icone from "../../componentes/Icone.jsx";
import { CabecalhoTela } from "../../componentes/Bloco.jsx";
import Janela from "../../componentes/Janela.jsx";
import { useAvisos } from "../../componentes/Avisos.jsx";
import Conferente, { Lista } from "./Conferente.jsx";
import { abrirPedido, useExcluirPedido } from "./Pendentes.jsx";
import EmitirConferidas, { chavesConferidas } from "./EmitirConferidas.jsx";
import { naFila } from "./organizar.js";
import Print from "./Print.jsx";
import BaseDoHotel from "./BaseDoHotel.jsx";
import FaixaDeNotas from "./FaixaDeNotas.jsx";
import SenhaDoHotel from "./SenhaDoHotel.jsx";
import { emDemo } from "./demo.js";
import { quandoPediu } from "./organizar.js";
import { comTransicao } from "./transicao.js";
import { pedir, emitir, TelaDesligada } from "./conversa.js";
import { baixarPdf, carregarHistorico, copiar, guardarNome } from "./acoes.js";
import { guardar, ler, limpar, mudar, useLoja, hotelDaTela } from "./loja.js";
import { rotulo } from "./status.js";
import { titularEEstada, chaveSecao, envioDaNota, emitidaSecao, conservacao, rascunhosCom, saindoPara, secoesAtuais, andamento } from "./secoes.js";
import { so, brl, contas, corpoDaNota, temAlgo, dataIncompleta, conferencia, marcaDaNota } from "./regras.js";

const incertaDe = (r) => !!r && !r.emitida && /NÃO sei se a nota/.test(`${r.erro || ""} ${r.relatorio || ""}`);

function Confirmacao({ pedido, real, hotel, aoCancelar, aoEmitir }) {
  const [liberado, setLiberado] = useState(false);   // um clique duplo em "Emitir nota" não atravessa a janela
  useEffect(() => { const t = setTimeout(() => setLiberado(true), 700); return () => clearTimeout(t); }, []);
  const { corpo, r, atencao } = pedido;
  return (
    <Janela titulo="Emitir esta nota?" largura={580} aoFechar={aoCancelar}
      rodape={<><Botao foco onClick={aoCancelar}>Cancelar</Botao><Botao tipo="verde" icone="enviar" desligado={!liberado} onClick={aoEmitir}>Emitir agora</Botao></>}>
      <p className={`nf-aviso${real ? " real" : ""}`}>{real ? "Nota real, com valor fiscal. Depois de emitida, só sai por cancelamento." : "Nota de teste (produção restrita), sem valor fiscal."}</p>
      <dl className="nf-resumo">
        {hotel && <div><dt>Hotel</dt><dd>{hotel}</dd></div>}
        <div><dt>Valor</dt><dd className="valor">{brl(r.valor)}</dd></div>
        <div><dt>Hóspede</dt><dd>{corpo.tomador_nome.trim() ? `${corpo.tomador_nome.trim()} (${corpo.tomador_doc.trim()})` : "NÃO IDENTIFICADO"}</dd></div>
        <div><dt>Reserva</dt><dd>{corpo.referencia.trim() || "—"}</dd></div>
        <div><dt>Descrição</dt><dd>{r.descricao}</dd></div>
      </dl>
      {atencao.length > 0 && <Lista itens={atencao} />}
    </Janela>
  );
}

function Resultado({ r, recado }) {
  const incerta = incertaDe(r);
  const [verRelatorio, setVerRelatorio] = useState(!r.emitida);
  const relatorio = [r.relatorio || "", ...(r.problemas || [])].join("\n").trim();
  return (
    <div className={`nf-resultado ${r.emitida ? "ok" : "erro"}`} role="status">
      <b>{r.emitida ? `Nota emitida · DPS ${r.n_dps} · ${brl(r.valor)}` : incerta ? "Não sei se a nota saiu. Não emita de novo: consulte antes." : (r.erro || "A nota não foi emitida. Veja o motivo abaixo.")}</b>
      {incerta && r.erro && <p>{r.erro}</p>}
      {incerta && <div className="nf-botoes"><Botao tipo="principal" pequeno icone="busca" onClick={() => mudar(saindoPara("historico"))}>Ver no Histórico</Botao></div>}
      {r.emitida && <code>{r.chave}</code>}
      {r.emitida && (
        <div className="nf-botoes">
          <Botao tipo="principal" pequeno icone="baixar" onClick={() => baixarPdf(r.chave, recado)}>Baixar o PDF</Botao>
          <Botao pequeno icone="copiar" onClick={() => copiar(r.chave, "Chave copiada", recado)}>Copiar chave</Botao>
        </div>
      )}
      {relatorio && (
        <>
          <button type="button" className="nf-ligacao" aria-expanded={verRelatorio} onClick={() => setVerRelatorio((v) => !v)}>{verRelatorio ? "Esconder o relatório" : "Ver o relatório da emissão"}</button>
          {verRelatorio && <pre>{relatorio}</pre>}
        </>
      )}
    </div>
  );
}

// Primeiro passo: só o print. Quem prefere digitar (ou não tem print) vai direto para o conferente.
function Inicio({ aoDesligar }) {
  const { form: f, print } = useLoja();
  const irConferir = () => mudar({ etapa: "conferente" });
  return (
    <div className="nf-inicio">
      <Print aoDesligar={aoDesligar} />
      <div className="nf-inicio-acoes">
        {temAlgo(f) && <Botao tipo="principal" icone="check" onClick={irConferir}>Continuar conferindo{f.tomador_nome ? `: ${f.tomador_nome}` : ""}</Botao>}
        {!print?.lendo && <Botao icone="formulario" onClick={irConferir}>Preencher à mão</Botao>}
      </div>
      <p className="nf-dica">Depois da leitura você vê a nota inteira, toca em Conferir e só então emite.</p>
    </div>
  );
}

// O alto da conferência: voltar, de quem é o pedido e quem emite (o município de prestação à mão, para copiar).
const DE_ONDE = { manual: "Nota sem formulário", email: "Pedido que veio por e-mail" };
function Cabeca({ base, pedido, nome, etiquetas, travado, aoVoltar, conferidas }) {
  const quando = quandoPediu(pedido, new Date().toLocaleDateString("sv-SE"));
  return (
    <header className="nf-cab-pedido">
      <Botao icone="esquerda" titulo="Voltar para a lista. O que você preencheu fica guardado" desligado={travado} onClick={aoVoltar}>Pendentes</Botao>
      <div className="nf-cab-quem">
        <h2>{nome || "Nota nova"}</h2>
        <div className="nf-cab-linha"><p>{DE_ONDE[pedido?.origem] || "Pedido do formulário"}{quando && ` · ${quando}`}</p>{etiquetas}</div>
      </div>
      <div className="nf-cab-emite">
        <span className="nf-par"><Icone nome="hotel" tamanho={16} /><small>Quem emite</small><b>{base.nome}</b></span>
        <BaseDoHotel hotel={base} />
      </div>
      {conferidas}
    </header>
  );
}

export default function Emitir({ base, geral = base, etiquetas, aoDesligar }) {
  const { etapa, form: f, leitura, print, resposta, emissao, emitidas, historico, conferido, empresa, ativo, pedido, emitirAoPronto, secoes, secao, feitas, duvidosas } = useLoja();
  const { recado } = useAvisos();
  const [confirmar, setConfirmar] = useState(null);
  const [perguntarProxima, setPerguntarProxima] = useState(false);
  const [deNovo, setDeNovo] = useState(0);
  const excluirPedido = useExcluirPedido();
  const vez = useRef(0);

  const real = base.perfil === "producao";
  const c = contas(f);
  const hotel = hotelDaTela(useLoja());
  // "hotel" só vai quando não é o Cecomtur: o corpo dos pedidos continua igual ao de sempre.
  const chave = JSON.stringify(hotel === "cecomtur" ? corpoDaNota(f) : { ...corpoDaNota(f), hotel });
  const incompleta = dataIncompleta(f.checkin) || dataIncompleta(f.checkout);
  const podeConferir = temAlgo(f) && !incompleta && !print?.lendo;
  const atual = podeConferir && resposta?.chave === chave ? resposta.r : null;
  const enviando = !!emissao?.enviando;
  const resultado = emissao && !enviando && (emissao.chave === chave || incertaDe(emissao.r)) ? emissao.r : null;
  const jaFoi = !!emissao?.r && emissao.chave === chave && (emissao.r.emitida || incertaDe(emissao.r));

  const grupo = conservacao(secoesAtuais(useLoja()), leitura);   // soma das notas do pedido x total da reserva
  const lista = jaFoi ? [] : conferencia({ form: f, leitura, historico, resposta: atual, hoje: new Date().toLocaleDateString("sv-SE"), empresa, base, grupo });
  if (!jaFoi && f.referencia.trim() && emitidas.includes(f.referencia.trim())) {
    lista.unshift({ tom: "grave", texto: "Já emiti uma nota para esta reserva desde que o Painel abriu. Emitir de novo cria OUTRA nota." });
  }
  const erros = lista.filter((x) => x.tom === "erro").length;
  const atencao = lista.filter((x) => x.tom === "grave" || x.tom === "aviso");
  const tudo = useLoja();
  const fila = naFila(tudo);
  const faltamConferir = fila.filter((p) => { if (p.chave === ativo) return false; const a = andamento(p, tudo); return a.faltam > 0; });
  const k = ativo ? (secoes.length ? chaveSecao(ativo, secao) : ativo) : "";
  const saiuNoLote = !!k && feitas.includes(k);   // emitida pelo "Emitir conferidas" enquanto estava aberta
  const emDuvida = !!k && duvidosas.includes(k);   // ficou sem resposta do governo: pode ter saído
  const fechada = jaFoi || saiuNoLote || emDuvida;   // não se mexe e não se emite de novo, nem pelo Ctrl + Enter
  const conferida = conferido === marcaDaNota(f);
  const pronta = !!base.emissao && !!atual?.ok && (atual.hotel || "cecomtur") === hotel && !erros && conferida && !enviando && !fechada;

  // Pedido da lista de pendentes: conferida = a linha fica verde (e guarda a nota como está); mudou algo, deixa de estar.
  useEffect(() => {
    if (!ativo) return;
    const prontas = ler().prontas;
    const k = secoes.length ? chaveSecao(ativo, secao) : ativo;
    if (conferida && !jaFoi) mudar({ prontas: { ...prontas, [k]: { form: f, marca: conferido, leitura, rotulo: secoes[secao]?.rotulo || "" } } });
    else if (!conferida && prontas[k] && !jaFoi) { const { [k]: _tira, ...resto } = prontas; mudar({ prontas: resto }); }
  }, [ativo, secao, conferida, conferido, jaFoi, leitura]);   // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => {   // "Emitir" da linha verde: abre a janela de confirmação assim que a nota está pronta (o clique final é dele)
    if (emitirAoPronto && pronta) { mudar({ emitirAoPronto: false }); abrirConfirmacao(); }
  }, [emitirAoPronto, pronta]);   // eslint-disable-line react-hooks/exhaustive-deps

  // Conferir sozinho, um pouco depois da última mudança. Só monta e testa o XML: nada é gravado nem enviado.
  useEffect(() => {
    if (!podeConferir || ler().resposta?.chave === chave) return undefined;
    const minha = ++vez.current;
    const t = setTimeout(async () => {
      let r;
      try { r = await pedir("api/conferir", JSON.parse(chave)); }
      catch (e) {
        if (e instanceof TelaDesligada) { aoDesligar(); return; }
        r = { ok: false, falhou: true, erro: "Não consegui falar com a tela (o programa foi fechado?)." };
      }
      if (minha === vez.current) mudar({ resposta: { chave, r } });
    }, 600);
    return () => clearTimeout(t);
  }, [chave, podeConferir, deNovo]);   // eslint-disable-line react-hooks/exhaustive-deps

  function abrirConfirmacao() {
    if (pronta && etapa === "conferente") setConfirmar({ corpo: JSON.parse(chave), chave, r: atual, atencao });
  }
  async function enviar(pedido) {
    setConfirmar(null);
    if (ler().emissao?.enviando) return;
    mudar({ emissao: { chave: pedido.chave, enviando: true } });
    const eu = ler();
    // identificador do pedido (e da nota dentro dele): o mesmo identificador não vira duas notas, nem se a tela for recarregada
    const idDoPedido = eu.ativo ? (eu.secoes.length ? chaveSecao(eu.ativo, eu.secao) : eu.ativo) : "";
    const r = await emitir(idDoPedido ? { ...pedido.corpo, pedido_id: idDoPedido } : pedido.corpo);   // o que foi confirmado é exatamente o que vai
    const ref = pedido.corpo.referencia.trim();
    mudar((e) => ({ emissao: { chave: pedido.chave, enviando: false, r }, emitidas: r.emitida && ref ? [...e.emitidas, ref] : e.emitidas,
      feitas: (r.emitida || r.ja_emitida) && e.ativo ? [...e.feitas, e.secoes.length ? chaveSecao(e.ativo, e.secao) : e.ativo] : e.feitas,
      duvidosas: incertaDe(r) && e.ativo ? [...new Set([...e.duvidosas, e.secoes.length ? chaveSecao(e.ativo, e.secao) : e.ativo])] : e.duvidosas }));
    if (r.emitida && r.chave) { const e = ler(); const q = titularEEstada(e, ref); guardarNome(r.chave, q.titular, q.estada, envioDaNota(e.pedido, e.form)); }   // nome do PDF: NF n - TITULAR - ESTADA
    carregarHistorico();
  }
  // Voltar aos pendentes NÃO apaga nada: o que já foi feito neste pedido fica guardado e reabrir continua dali.
  const semRascunho = () => mudar((e) => { const { [ativo]: _tira, ...resto } = e.rascunhos; return { rascunhos: resto }; });
  const voltar = () => {
    if (ativo) {
      mudar((e) => ({ rascunhos: rascunhosCom(e) }));   // todas as notas do pedido ficam guardadas como estão
      guardar("Voltar aos pendentes"); limpar(); mudar({ aba: "pendentes" });
      return;
    }
    if (temAlgo(f) || f.referencia) guardar("Reserva apagada");
    limpar();
  };
  function proxima() {
    if (ativo) voltar();
    else if ((temAlgo(f) || f.referencia) && !emissao?.r?.emitida) setPerguntarProxima(true);
    else voltar();
  }
  function excluirEste() {   // tecla Delete na tela de um pedido: exclui o e-mail da Caixa de entrada e volta para a lista
    const p = ler().pedido;
    if (!ativo || !p || p.origem === "manual" || ler().emissao?.enviando || secoesAtuais(ler()).some(emitidaSecao) || feitas.some((k) => k.startsWith(`${ativo}#`))) return;
    if (excluirPedido(p)) { guardar("Pedido excluído"); semRascunho(); limpar(); mudar({ aba: "pendentes" }); }
  }

  useEffect(() => {
    const tecla = (ev) => {
      if (ev.ctrlKey && ev.key === "Enter") { ev.preventDefault(); abrirConfirmacao(); return; }
      if (ev.key === "Delete" && !ev.ctrlKey && !ev.altKey && !ev.shiftKey && !confirmar && !perguntarProxima
        && !ev.target?.closest?.("input, textarea, select, [contenteditable='true'], [role='dialog']")) { ev.preventDefault(); excluirEste(); }
    };
    window.addEventListener("keydown", tecla);
    return () => window.removeEventListener("keydown", tecla);
  });

  const proximaAConferir = () => { const p = faltamConferir[0]; if (p) comTransicao(() => abrirPedido(p)); };
  const situacao = enviando ? ["", `${rotulo("enviando")} ao governo… pode levar até um minuto e meio.`]
    : saiuNoLote ? ["ok", "Nota emitida."]
    : jaFoi ? (emissao.r.emitida ? ["ok", "Nota emitida."] : ["ruim", "Consulte antes de emitir de novo."])
    : emDuvida ? ["ruim", "Consulte antes de emitir de novo."]
      : print?.lendo ? ["", "Lendo o print…"]
        : !temAlgo(f) ? ["", "Preencha os dados ou cole o print."]
          : incompleta ? ["ruim", "Complete as datas para conferir."]
            : !atual ? ["", "Conferindo no esquema oficial…"]
              : erros ? ["ruim", `${erros} ${erros === 1 ? "coisa precisa" : "coisas precisam"} de ajuste.`]
                : !conferida ? ["atencao", "Olhe a nota e toque em Conferir."]
                  : atencao.length ? ["atencao", `Conferido. Há ${atencao.length} ${atencao.length === 1 ? "ponto" : "pontos"} para olhar.`]
                    : faltamConferir.length ? ["ok", "Conferido. Nada foi enviado ainda."]
                      : ["ok", "Tudo conferido. Agora é “Emitir conferidas”, lá em cima."];

  const barra = (
    <section className="nf-acao" aria-label="Conferir e emitir">
      <p className="nf-acao-total"><small>Total da nota</small><b>{c.valido && c.total > 0 ? brl(c.total) : "R$ —"}</b></p>
      <div className="nf-acao-situacao">
        <p className={`nf-situacao ${situacao[0]}`} role="status">{enviando && <GiradorPequeno />}{situacao[1]}</p>
        {!fechada && !base.emissao && <small>Emissão desligada: {base.motivo || "a tela foi aberta sem o certificado"}.</small>}
      </div>
      <div className="nf-acao-botoes">
        {atual?.falhou && <Botao icone="atualizar" onClick={() => { mudar({ resposta: null }); setDeNovo((n) => n + 1); }}>Tentar de novo</Botao>}
        {!ativo && <Botao tipo={jaFoi ? "principal" : "fantasma"} desligado={enviando} onClick={proxima}>Próxima reserva</Botao>}
        {!fechada && (
          <Botao tipo={conferida ? "contorno" : "principal"} icone="check" desligado={enviando || !atual?.ok || erros > 0}
            titulo={conferida ? "Conferido. Toque para desmarcar" : "Confirma todos os dados de uma vez"}
            onClick={() => { guardar(conferida ? "Conferido tirado" : "Conferido"); mudar({ conferido: conferida ? "" : marcaDaNota(f) }); }}>
            {conferida ? "Conferido" : "Conferir"}
          </Botao>
        )}
        {!fechada && <Botao tipo="verde" icone="enviar" titulo="Emitir (Ctrl + Enter)" desligado={!pronta} onClick={abrirConfirmacao}>{real ? "Emitir nota" : "Emitir nota de teste"}</Botao>}
        {ativo && (fechada || conferida) && (faltamConferir.length
          ? <Botao tipo="principal" desligado={enviando} onClick={proximaAConferir}>Próxima a conferir ({faltamConferir.length})</Botao>
          : <Botao tipo="principal" desligado={enviando} onClick={() => comTransicao(voltar)}>Voltar aos pendentes</Botao>)}
      </div>
    </section>
  );

  return (
    <>
      {etapa === "conferente"
        ? <Cabeca base={base} pedido={pedido} nome={pedido?.origem === "manual" ? f.tomador_nome : pedido?.nome || f.tomador_nome} etiquetas={etiquetas} travado={enviando} aoVoltar={() => comTransicao(proxima)}
            conferidas={<EmitirConferidas base={geral} aoDesligar={aoDesligar} />} />
        : <CabecalhoTela icone="nota" titulo="Notas fiscais" explica={`Nota nova de ${base.nome}`}>{etiquetas}<EmitirConferidas base={geral} aoDesligar={aoDesligar} /></CabecalhoTela>}
      {etapa === "conferente"
        ? <Conferente base={base} c={c} atual={atual} lista={fechada ? [] : lista} travado={enviando || fechada} emitida={(!!emissao?.r?.emitida && jaFoi) || saiuNoLote}
            conferindo={podeConferir && !atual} faixa={<FaixaDeNotas />} aoDesligar={aoDesligar}
            aviso={<>
              {resultado && <Resultado key={emissao.chave} r={resultado} recado={recado} />}
              {!jaFoi && !base.emissao && base.id && !emDemo() && <SenhaDoHotel hotel={base.id} nome={base.nome} aoLigar={aoDesligar} />}
            </>} />
        : <div className="nf-rola"><Inicio aoDesligar={aoDesligar} /></div>}
      {etapa === "conferente" && barra}

      {confirmar && <Confirmacao pedido={confirmar} real={real} hotel={base.nome} aoCancelar={() => setConfirmar(null)} aoEmitir={() => enviar(confirmar)} />}
      {perguntarProxima && (
        <Janela titulo="Apagar esta reserva?" sub="A nota ainda não foi emitida." largura={440} aoFechar={() => setPerguntarProxima(false)}
          rodape={<><Botao foco onClick={() => setPerguntarProxima(false)}>Continuar nesta</Botao><Botao tipo="perigo" icone="lixo" onClick={() => { setPerguntarProxima(false); voltar(); }}>Apagar e começar a próxima</Botao></>}>
          Os dados preenchidos vão ser apagados.
        </Janela>
      )}
    </>
  );
}
