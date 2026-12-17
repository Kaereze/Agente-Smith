// Emitir, em dois passos: primeiro o print (ou preencher à mão), depois o conferente, com a nota à vista.
// O teste no esquema oficial é automático e não envia nada; emitir pede o "Conferir" e ainda a confirmação numa janela
// com o resumo.
import { GiradorPequeno } from "../../componentes/Carregando.jsx";
import { useEffect, useRef, useState } from "react";
import Botao from "../../componentes/Botao.jsx";
import Janela from "../../componentes/Janela.jsx";
import { useAvisos } from "../../componentes/Avisos.jsx";
import Conferente, { Lista } from "./Conferente.jsx";
import { useExcluirPedido } from "./Pendentes.jsx";
import Print from "./Print.jsx";
import NotaFornecedor from "./NotaFornecedor.jsx";
import SenhaDoHotel from "./SenhaDoHotel.jsx";
import { pedir, emitir, TelaDesligada } from "./conversa.js";
import { baixarPdf, carregarHistorico, copiar, guardarNome } from "./acoes.js";
import { guardar, ler, limpar, mudar, useLoja, hotelDaTela } from "./loja.js";
import { rotulo } from "./status.js";
import { adicionarNota, tirarNota, titularEEstada, chaveSecao, envioDaNota, dividirTotal, emitidaSecao, conservacao, juntar, rascunhosCom, secoesAtuais, separar, separarOutroTomador, trabalhoDe } from "./secoes.js";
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
      <NotaFornecedor />
      <div className="nf-inicio-acoes">
        {temAlgo(f) && <Botao tipo="principal" icone="check" onClick={irConferir}>Continuar conferindo{f.tomador_nome ? `: ${f.tomador_nome}` : ""}</Botao>}
        {!print?.lendo && <Botao icone="formulario" onClick={irConferir}>Preencher à mão</Botao>}
      </div>
      <p className="nf-dica">Depois da leitura você vê a nota inteira, toca em Conferir e só então emite.</p>
    </div>
  );
}

// A tira "NF 1 → NF 2": as notas deste pedido, a aberta em destaque. Trocar de nota guarda esta e abre a outra.
function FaixaDeNotas({ aoAviso }) {
  const e = useLoja();
  const todas = secoesAtuais(e);
  if (todas.length < 2 && !(e.ativo && todas.length === 1)) return null;
  const feita = (s, i) => emitidaSecao(s) || e.feitas.includes(chaveSecao(e.ativo, i));
  const algumaFeita = todas.some(feita);
  const estado = (s, i) => (feita(s, i) ? "emitida" : e.prontas[chaveSecao(e.ativo, i)] || (i === e.secao && e.conferido) ? "conferida" : "falta");
  const ir = (i) => {
    if (i === e.secao || e.emissao?.enviando) return;
    guardar("Outra nota do pedido");
    mudar((x) => { const t = secoesAtuais(x); return { secoes: t, secao: i, ...trabalhoDe(t[i]), print: x.print, emitirAoPronto: false }; });
  };
  const separarAgora = () => {
    const u = todas[0];
    guardar("Estacionamento separado");
    const nova = separar({ ...u, form: e.form });
    mudar({ secoes: nova, secao: 0, ...trabalhoDe(nova[0]), conferido: "", resposta: null });
    aoAviso("Separei em duas notas: diárias e estacionamento, para a mesma pessoa.");
  };
  const separarOutro = () => {
    const u = todas[0];
    guardar("Estacionamento para outro tomador");
    const nova = separarOutroTomador({ ...u, form: e.form });
    mudar({ secoes: nova, secao: 0, ...trabalhoDe(nova[0]), conferido: "", resposta: null });
    aoAviso("Separei em duas notas. A do estacionamento está sem tomador: abra a NF 2 e digite o nome e o CPF/CNPJ de quem pagou.");
  };
  const juntarAgora = () => {
    guardar("Notas juntadas");
    const nova = juntar(todas[0], todas[1]);
    mudar({ secoes: [nova], secao: 0, ...trabalhoDe(nova), conferido: "", resposta: null });
  };
  const dividir = () => {
    const r = dividirTotal(e);
    if (r.erro) { aoAviso(r.erro); return; }
    guardar("Total dividido");
    mudar((x) => { const at = r.secoes[x.secao]; return { secoes: r.secoes, ...trabalhoDe(at), resposta: null }; });
    aoAviso(r.aviso);
  };
  const adicionar = () => {
    if (e.emissao?.enviando) return;
    guardar("Nota adicionada");
    const novas = adicionarNota(e), ultima = novas.length - 1;
    mudar({ secoes: novas, secao: ultima, ...trabalhoDe(novas[ultima]), conferido: "", resposta: null, emitirAoPronto: false });
    aoAviso(`NF ${novas.length} adicionada, com a mesma estada da primeira. Digite o nome, o documento e o valor dela.`);
  };
  const tirar = () => {
    const r = tirarNota(e);
    if (!r) return;
    guardar("Nota tirada");
    mudar({ secoes: r.secoes, secao: r.secao, prontas: r.prontas, ...trabalhoDe(r.secoes[r.secao]), conferido: "", resposta: null });
  };
  const podeTirar = todas.length > 1 && e.secao === todas.length - 1 && !feita(todas[e.secao], e.secao);
  const unica = todas.length === 1 && todas[0].tipo === "unica";
  const separada = todas.length === 2 && todas[0].tipo === "diarias" && todas[1].tipo === "estacionamento";
  const dividida = todas.some((s) => s.tipo === "dividida");
  const cons = conservacao(todas, e.leitura);
  const pedeEst = unica && e.form.inc?.estacionamento && e.form.inc?.diarias;
  return (
    <div className={`nf-faixa${pedeEst ? " dica" : ""}`}>
      <div className="nf-faixa-topo">
      {todas.length > 1 && (
        <ol className="nf-faixa-notas" aria-label="Notas deste pedido">
          {todas.map((s, i) => (
            <li key={i}>
              <button type="button" className={`nf-faixa-nota ${estado(s, i)}${i === e.secao ? " aberta" : ""}`} aria-current={i === e.secao ? "step" : undefined} onClick={() => ir(i)}>
                <b>{s.rotulo}</b>
                <small>{rotulo(estado(s, i) === "falta" ? "a_conferir" : estado(s, i))}</small>
              </button>
              {i < todas.length - 1 && <span className="nf-faixa-seta" aria-hidden="true">→</span>}
            </li>
          ))}
        </ol>
      )}
      <button type="button" className="nf-faixa-mais" onClick={adicionar} disabled={!!e.emissao?.enviando} title="Adicionar outra nota a este pedido (nota dividida)" aria-label="Adicionar outra nota a este pedido">+</button>
      {podeTirar && <Botao pequeno tipo="fantasma" onClick={tirar}>Tirar esta nota</Botao>}
      </div>
      {cons && (
        <p className={`nf-faixa-soma${cons.diferenca === 0 ? " ok" : " ruim"}`} role="status">
          Total da reserva {brl(cons.total / 100)} · Soma das notas {brl(cons.soma / 100)} · {cons.diferenca === 0 ? "fecha" : `${cons.diferenca > 0 ? "faltam" : "sobram"} ${brl(Math.abs(cons.diferenca) / 100)}`}
        </p>
      )}
      <div className="nf-faixa-acoes">
        {dividida && <Botao pequeno onClick={dividir}>Dividir o total da reserva por {todas.filter((s) => s.tipo === "dividida").length}</Botao>}
        {unica && !algumaFeita && <Botao pequeno tipo={pedeEst ? "principal" : "fantasma"} onClick={separarAgora}>Separar estacionamento em outra nota</Botao>}
        {unica && !algumaFeita && e.form.inc?.estacionamento && <Botao pequeno tipo="fantasma" onClick={separarOutro}>Estacionamento em nome de outra pessoa</Botao>}
        {separada && !algumaFeita && <Botao pequeno tipo="fantasma" onClick={juntarAgora}>Juntar de novo numa nota só</Botao>}
      </div>
    </div>
  );
}

export default function Emitir({ base, aoDesligar }) {
  const { etapa, form: f, leitura, print, resposta, emissao, emitidas, historico, conferido, empresa, ativo, emitirAoPronto, secoes, secao, feitas } = useLoja();
  const { recado } = useAvisos();
  const faixaAviso = (t) => recado(t);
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
  const conferida = conferido === marcaDaNota(f);
  const pronta = !!base.emissao && !!atual?.ok && (atual.hotel || "cecomtur") === hotel && !erros && conferida && !enviando && !jaFoi;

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

  const situacao = enviando ? ["", "Enviando ao governo… pode levar até um minuto e meio."]
    : jaFoi ? (emissao.r.emitida ? ["ok", "Nota emitida."] : ["ruim", "Consulte antes de emitir de novo."])
      : print?.lendo ? ["", "Lendo o print…"]
        : !temAlgo(f) ? ["", "Preencha os dados ou cole o print."]
          : incompleta ? ["ruim", "Complete as datas para conferir."]
            : !atual ? ["", "Conferindo no esquema oficial…"]
              : erros ? ["ruim", `${erros} ${erros === 1 ? "coisa precisa" : "coisas precisam"} de ajuste.`]
                : !conferida ? ["atencao", "Olhe a nota e toque em Conferir."]
                  : atencao.length ? ["atencao", `Conferido. Há ${atencao.length} ${atencao.length === 1 ? "ponto" : "pontos"} para olhar.`]
                    : ["ok", "Conferido. Nada foi enviado ainda."];

  const barra = (
    <div className="nf-acao">
      <div className="nf-acao-situacao">
        <b className="nf-acao-valor">{c.valido && c.total > 0 ? brl(c.total) : "R$ —"}</b>
        <p className={`nf-situacao ${situacao[0]}`} role="status">{enviando && <GiradorPequeno />}{situacao[1]}</p>
        {!jaFoi && !base.emissao && <small>Emissão desligada: {base.motivo || "a tela foi aberta sem o certificado"}.</small>}
        {!jaFoi && !base.emissao && base.id && <SenhaDoHotel hotel={base.id} nome={base.nome} aoLigar={aoDesligar} />}
      </div>
      <div className="nf-acao-botoes">
        {atual?.falhou && <Botao icone="atualizar" onClick={() => { mudar({ resposta: null }); setDeNovo((n) => n + 1); }}>Tentar de novo</Botao>}
        <Botao tipo={jaFoi ? "principal" : "fantasma"} desligado={enviando} onClick={proxima}>{ativo ? "Voltar aos pendentes" : "Próxima reserva"}</Botao>
        {!jaFoi && (
          <Botao tipo={conferida ? "contorno" : "principal"} icone={conferida ? "check" : undefined} desligado={enviando || !atual?.ok || erros > 0}
            titulo={conferida ? "Conferido. Toque para desmarcar" : "Confirma todos os dados de uma vez"}
            onClick={() => { guardar(conferida ? "Conferido tirado" : "Conferido"); mudar({ conferido: conferida ? "" : marcaDaNota(f) }); }}>
            {conferida ? "Conferido" : "Conferir"}
          </Botao>
        )}
        {!jaFoi && <Botao tipo="verde" icone="enviar" desligado={!pronta} onClick={abrirConfirmacao}>{real ? "Emitir nota" : "Emitir nota de teste"}</Botao>}
      </div>
    </div>
  );

  return (
    <>
      {etapa === "conferente" && ativo && <FaixaDeNotas aoAviso={faixaAviso} />}
      {etapa === "conferente" && !jaFoi && <NotaFornecedor />}
      {etapa === "conferente"
        ? <Conferente base={base} c={c} atual={atual} lista={lista} travado={enviando || jaFoi} emitida={!!emissao?.r?.emitida && jaFoi}
            conferindo={podeConferir && !atual} aviso={resultado && <Resultado key={emissao.chave} r={resultado} recado={recado} />}
            barra={barra} aoDesligar={aoDesligar} />
        : <Inicio aoDesligar={aoDesligar} />}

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
