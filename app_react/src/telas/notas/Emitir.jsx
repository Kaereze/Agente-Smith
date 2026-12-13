// Emitir, em dois passos: primeiro o print (ou preencher à mão), depois o conferente, com a nota à vista.
// O teste no esquema oficial é automático e não envia nada; emitir pede o "Conferir" e ainda a confirmação numa janela
// com o resumo.
import { useEffect, useRef, useState } from "react";
import Botao from "../../componentes/Botao.jsx";
import Janela from "../../componentes/Janela.jsx";
import { useAvisos } from "../../componentes/Avisos.jsx";
import Conferente, { Lista } from "./Conferente.jsx";
import { useExcluirPedido } from "./Pendentes.jsx";
import Print from "./Print.jsx";
import { pedir, emitir, TelaDesligada } from "./conversa.js";
import { abrirPdf, carregarHistorico, copiar } from "./acoes.js";
import { guardar, ler, limpar, mudar, useLoja } from "./loja.js";
import { brl, contas, corpoDaNota, temAlgo, dataIncompleta, conferencia, marcaDaNota } from "./regras.js";

const incertaDe = (r) => !!r && !r.emitida && /NÃO sei se a nota/.test(`${r.erro || ""} ${r.relatorio || ""}`);

function Confirmacao({ pedido, real, aoCancelar, aoEmitir }) {
  const [liberado, setLiberado] = useState(false);   // um clique duplo em "Emitir nota" não atravessa a janela
  useEffect(() => { const t = setTimeout(() => setLiberado(true), 700); return () => clearTimeout(t); }, []);
  const { corpo, r, atencao } = pedido;
  return (
    <Janela titulo="Emitir esta nota?" largura={580} aoFechar={aoCancelar}
      rodape={<><Botao foco onClick={aoCancelar}>Cancelar</Botao><Botao tipo="verde" icone="enviar" desligado={!liberado} onClick={aoEmitir}>Emitir agora</Botao></>}>
      <p className={`nf-aviso${real ? " real" : ""}`}>{real ? "Nota real, com valor fiscal. Depois de emitida, só sai por cancelamento." : "Nota de teste (produção restrita), sem valor fiscal."}</p>
      <dl className="nf-resumo">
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
          <Botao tipo="principal" pequeno icone="nota" onClick={() => abrirPdf(r.chave, recado)}>Abrir o PDF</Botao>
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

export default function Emitir({ base, aoDesligar }) {
  const { etapa, form: f, leitura, print, resposta, emissao, emitidas, historico, conferido, empresa, ativo, emitirAoPronto } = useLoja();
  const { recado } = useAvisos();
  const [confirmar, setConfirmar] = useState(null);
  const [perguntarProxima, setPerguntarProxima] = useState(false);
  const [deNovo, setDeNovo] = useState(0);
  const excluirPedido = useExcluirPedido();
  const vez = useRef(0);

  const real = base.perfil === "producao";
  const c = contas(f);
  const chave = JSON.stringify(corpoDaNota(f));
  const incompleta = dataIncompleta(f.checkin) || dataIncompleta(f.checkout);
  const podeConferir = temAlgo(f) && !incompleta && !print?.lendo;
  const atual = podeConferir && resposta?.chave === chave ? resposta.r : null;
  const enviando = !!emissao?.enviando;
  const resultado = emissao && !enviando && (emissao.chave === chave || incertaDe(emissao.r)) ? emissao.r : null;
  const jaFoi = !!emissao?.r && emissao.chave === chave && (emissao.r.emitida || incertaDe(emissao.r));

  const lista = jaFoi ? [] : conferencia({ form: f, leitura, historico, resposta: atual, hoje: new Date().toLocaleDateString("sv-SE"), empresa, base });
  if (!jaFoi && f.referencia.trim() && emitidas.includes(f.referencia.trim())) {
    lista.unshift({ tom: "grave", texto: "Já emiti uma nota para esta reserva desde que o Painel abriu. Emitir de novo cria OUTRA nota." });
  }
  const erros = lista.filter((x) => x.tom === "erro").length;
  const atencao = lista.filter((x) => x.tom === "grave" || x.tom === "aviso");
  const conferida = conferido === marcaDaNota(f);
  const pronta = !!base.emissao && !!atual?.ok && !erros && conferida && !enviando && !jaFoi;

  // Pedido da lista de pendentes: conferida = a linha fica verde (e guarda a nota como está); mudou algo, deixa de estar.
  useEffect(() => {
    if (!ativo) return;
    const prontas = ler().prontas;
    if (conferida && !jaFoi) mudar({ prontas: { ...prontas, [ativo]: { form: f, marca: conferido, leitura } } });
    else if (!conferida && prontas[ativo] && !jaFoi) { const { [ativo]: _tira, ...resto } = prontas; mudar({ prontas: resto }); }
  }, [ativo, conferida, conferido, jaFoi, leitura]);   // eslint-disable-line react-hooks/exhaustive-deps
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
    const r = await emitir(pedido.corpo);                    // o que foi confirmado é exatamente o que vai
    const ref = pedido.corpo.referencia.trim();
    mudar((e) => ({ emissao: { chave: pedido.chave, enviando: false, r }, emitidas: r.emitida && ref ? [...e.emitidas, ref] : e.emitidas,
      feitas: r.emitida && e.ativo ? [...e.feitas, e.ativo] : e.feitas }));
    carregarHistorico();
  }
  // Voltar aos pendentes NÃO apaga nada: o que já foi feito neste pedido fica guardado e reabrir continua dali.
  const semRascunho = () => mudar((e) => { const { [ativo]: _tira, ...resto } = e.rascunhos; return { rascunhos: resto }; });
  const voltar = () => {
    if (ativo) {
      if (emissao?.r?.emitida) semRascunho();
      else if (temAlgo(f)) mudar((e) => ({ rascunhos: { ...e.rascunhos, [ativo]: { form: f, leitura, conferido } } }));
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
    if (!ativo || !p || ler().emissao?.enviando || (ler().emissao?.r && ler().emissao.r.emitida)) return;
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
        <p className={`nf-situacao ${situacao[0]}`} role="status">{enviando && <i className="nf-gira" aria-hidden="true" />}{situacao[1]}</p>
        {!jaFoi && !base.emissao && <small>Emissão desligada: a tela foi aberta sem o certificado.</small>}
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
      {etapa === "conferente"
        ? <Conferente base={base} c={c} atual={atual} lista={lista} travado={enviando || jaFoi} emitida={!!emissao?.r?.emitida && jaFoi}
            conferindo={podeConferir && !atual} aviso={resultado && <Resultado key={emissao.chave} r={resultado} recado={recado} />}
            barra={barra} aoDesligar={aoDesligar} />
        : <Inicio aoDesligar={aoDesligar} />}

      {confirmar && <Confirmacao pedido={confirmar} real={real} aoCancelar={() => setConfirmar(null)} aoEmitir={() => enviar(confirmar)} />}
      {perguntarProxima && (
        <Janela titulo="Apagar esta reserva?" sub="A nota ainda não foi emitida." largura={440} aoFechar={() => setPerguntarProxima(false)}
          rodape={<><Botao foco onClick={() => setPerguntarProxima(false)}>Continuar nesta</Botao><Botao tipo="perigo" icone="lixo" onClick={() => { setPerguntarProxima(false); voltar(); }}>Apagar e começar a próxima</Botao></>}>
          Os dados preenchidos vão ser apagados.
        </Janela>
      )}
    </>
  );
}
