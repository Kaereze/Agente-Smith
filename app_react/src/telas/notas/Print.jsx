// O print da reserva: colar (Ctrl+V), arrastar ou escolher. Depois de lido vira uma faixa pequena com a miniatura, para conferir com os
// olhos ("Ampliar") e, no menu, corrigir o texto se o leitor errou. Na demonstração há um print de exemplo, inventado.
import { useEffect, useRef, useState } from "react";
import Botao from "../../componentes/Botao.jsx";
import Icone from "../../componentes/Icone.jsx";
import Janela from "../../componentes/Janela.jsx";
import MenuLinha from "./MenuLinha.jsx";
import { pedir, TelaDesligada } from "./conversa.js";
import { emDemo } from "./demo.js";
import { lerPrintDemo, printDeExemplo } from "./demoNota.js";
import { lerPrint } from "./ocr.js";
import { daReserva } from "./regras.js";
import { reaplicarFornecedor } from "./fornecedor.js";
import { aplicarLeitura, incDoPedido } from "./secoes.js";
import { guardar, ler, mudar, useLoja } from "./loja.js";

// Quando o pedido veio da lista de pendentes, nome, documento e CEP são os que o hóspede escreveu no formulário (o print traz
// o titular da reserva, que pode ser outra pessoa). Se o print diz outra coisa, o conferente avisa; nada é trocado em silêncio.
function comOHospedeDoFormulario(e, lido) {
  if (!e.ativo) return lido;
  const f = e.form;
  return { ...lido, tomador_nome: f.tomador_nome || lido.tomador_nome, tomador_doc: f.tomador_doc || lido.tomador_doc,
    tomador_cep: f.tomador_cep || lido.tomador_cep, checkin: lido.checkin || f.checkin, checkout: lido.checkout || f.checkout,
    inc: (e.pedido && incDoPedido(e.pedido)) || lido.inc };   // o que o hóspede pediu para entrar na nota; os valores são os do print
}

let vez = 0;   // um segundo print colado no meio da leitura vale mais que o primeiro

async function conferirTexto(texto, minhaVez) {
  const r = await pedir("api/ler_reserva", { texto });
  if (minhaVez !== vez) return;
  guardar("Leitura do print");
  mudar((e) => e.secoes.length
    ? { ...aplicarLeitura(e, r), leitura: r, leituras: e.ativo ? { ...e.leituras, [e.ativo]: r } : e.leituras, etapa: "conferente" }   // pedido com várias notas: o print vale para todas, cada uma com o seu valor
    : { form: comOHospedeDoFormulario(e, daReserva(e.form, r)), leitura: r, leituras: e.ativo ? { ...e.leituras, [e.ativo]: r } : e.leituras, emissao: null, resposta: null, conferido: "", empresa: null, etapa: "conferente" });
  reaplicarFornecedor();   // o valor da nota do intermediador vale mais que o do print
}

async function receber(arquivo, aoDesligar) {
  if (!arquivo || !arquivo.type?.startsWith("image/") || ler().emissao?.enviando) return;
  const minha = ++vez;
  const antigo = ler().print?.url;
  if (antigo) URL.revokeObjectURL(antigo);
  const url = URL.createObjectURL(arquivo);
  const meu = (parte) => { if (minha === vez) mudar((e) => ({ print: { ...e.print, ...parte } })); };
  mudar({ aba: "emitir", leitura: null, print: { url, arquivo, lendo: true, etapa: "Preparando o leitor…", progresso: 0, texto: "", confianca: null, erro: "" } });
  try {
    const { texto, confianca } = await (emDemo() ? lerPrintDemo(ler().pedido, meu) : lerPrint(arquivo, meu));
    meu({ texto, confianca });
    if (minha === vez) await conferirTexto(texto, minha);
    meu({ lendo: false });
  } catch (e) {
    if (e instanceof TelaDesligada) aoDesligar();
    meu({ lendo: false, erro: "Não consegui ler o print" + (navigator.onLine ? ". Tente de novo ou preencha à mão." : ": sem internet (o leitor precisa dela na primeira vez).") });
  }
}

export default function Print({ aoDesligar }) {
  const { print, leitura } = useLoja();
  const [sobre, setSobre] = useState(false);
  const [ampliado, setAmpliado] = useState(false);
  const [texto, setTexto] = useState(null);        // null = janela do texto fechada
  const escolha = useRef(null);
  const desligar = useRef(aoDesligar);
  desligar.current = aoDesligar;

  // vale para a tela toda: Ctrl+V em qualquer lugar e arquivo solto em qualquer canto (senão a janela abriria a imagem)
  useEffect(() => {
    const colar = (ev) => {
      const item = [...(ev.clipboardData?.items || [])].find((i) => i.type.startsWith("image/"));
      if (item) { ev.preventDefault(); receber(item.getAsFile(), desligar.current); }
    };
    const temArquivo = (ev) => ev.dataTransfer?.types?.includes("Files");
    const arrasta = (ev) => { if (temArquivo(ev)) ev.preventDefault(); };
    const solta = (ev) => { if (temArquivo(ev)) { ev.preventDefault(); setSobre(false); receber(ev.dataTransfer.files[0], desligar.current); } };
    document.addEventListener("paste", colar);
    window.addEventListener("dragover", arrasta);
    window.addEventListener("drop", solta);
    return () => { document.removeEventListener("paste", colar); window.removeEventListener("dragover", arrasta); window.removeEventListener("drop", solta); };
  }, []);

  const escolher = () => escolha.current?.click();
  const lerDeNovo = () => receber(print.arquivo, aoDesligar);
  async function conferirCorrigido() {
    const t = texto;
    setTexto(null);
    mudar((e) => ({ print: { ...e.print, texto: t, erro: "" } }));
    try { await conferirTexto(t, ++vez); } catch (e) {
      if (e instanceof TelaDesligada) aoDesligar();
      else mudar((s) => ({ print: { ...s.print, erro: "Não consegui conferir o texto." } }));
    }
  }

  return (
    <section className={`nf-print${sobre ? " sobre" : ""}`} aria-label="Print da reserva"
      onDragEnter={() => setSobre(true)} onDragLeave={(e) => { if (!e.currentTarget.contains(e.relatedTarget)) setSobre(false); }}>
      <input ref={escolha} type="file" accept="image/*" hidden onChange={(e) => { receber(e.target.files[0], aoDesligar); e.target.value = ""; }} />
      {!print ? (
        <button type="button" className="nf-solta" onClick={escolher}>
          <Icone nome="colar" tamanho={22} />
          <span><b>Cole o print da reserva <span className="nf-atalho"><kbd>Ctrl</kbd> + <kbd>V</kbd></span></b>
            <small>ou arraste, ou clique para escolher. A imagem não sai deste computador.</small></span>
        </button>
      ) : (
        <div className="nf-lido">
          <button type="button" className="nf-miniatura" onClick={() => setAmpliado(true)} aria-label="Ampliar o print"><img src={print.url} alt="" /></button>
          <div className="nf-lido-texto" role="status">
            {print.lendo ? <b>{print.etapa}</b> : print.erro ? <b className="ruim">{print.erro}</b> : (
              <b>Print lido{print.confianca != null && <span> · leitura {print.confianca >= 80 ? "boa" : "fraca, confira com atenção"} ({print.confianca}%)</span>}</b>
            )}
            {print.lendo
              ? <span className="nf-barra" role="progressbar" aria-label="Leitura do print"><i style={{ width: `${Math.round(print.progresso * 100)}%` }} /></span>
              : <span>{leitura ? "Confira os dados com o print." : "Preencha os dados à mão."}</span>}
          </div>
          <div className="nf-lido-acoes">
            {print.erro ? <Botao pequeno icone="atualizar" onClick={lerDeNovo}>Ler de novo</Botao> : <Botao pequeno onClick={() => setAmpliado(true)}>Ampliar</Botao>}
            {!print.lendo && <MenuLinha itens={[{ texto: "Escolher outro print", aoEscolher: escolher }, { texto: "Ver o texto lido", aoEscolher: () => setTexto(print.texto) },
              { texto: "Ler de novo", aoEscolher: lerDeNovo }]} />}
          </div>
        </div>
      )}
      {!print && emDemo() && (
        <p className="nf-exemplo">Demonstração: <button type="button" className="nf-link" onClick={() => receber(printDeExemplo(ler().pedido), aoDesligar)}>usar um print de exemplo</button></p>
      )}
      {ampliado && print && (
        <Janela titulo="Print da reserva" largura={1200} aoFechar={() => setAmpliado(false)}>
          <img className="nf-ampliado" src={print.url} alt="Print da reserva colado" />
        </Janela>
      )}
      {texto !== null && (
        <Janela titulo="Texto lido no print" sub="Se o leitor errou alguma coisa, corrija aqui e confira de novo." largura={760} fecharFora={false}
          aoFechar={() => setTexto(null)}
          rodape={<><Botao tipo="fantasma" onClick={() => setTexto(null)}>Cancelar</Botao><Botao tipo="principal" icone="busca" onClick={conferirCorrigido}>Conferir o texto</Botao></>}>
          <textarea className="campo nf-texto-lido" rows={18} spellCheck={false} aria-label="Texto lido pelo leitor" value={texto} onChange={(e) => setTexto(e.target.value)} />
        </Janela>
      )}
    </section>
  );
}
