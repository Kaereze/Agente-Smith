// Emitir: à esquerda o que se preenche (print, hóspede, estadia, itens), à direita a nota como vai sair, a conferência e o
// botão. Conferir é automático e não envia nada; emitir pede sempre a confirmação numa janela com o resumo.
import { useEffect, useLayoutEffect, useRef, useState } from "react";
import Botao from "../../componentes/Botao.jsx";
import Icone from "../../componentes/Icone.jsx";
import Janela from "../../componentes/Janela.jsx";
import { useAvisos } from "../../componentes/Avisos.jsx";
import { Campo, Texto, Data, Documento, Dinheiro, Marca } from "./Campos.jsx";
import Print from "./Print.jsx";
import { pedir, emitir, TelaDesligada } from "./conversa.js";
import { abrirPdf, carregarHistorico, copiar } from "./acoes.js";
import { ler, limpar, mudar, useLoja } from "./loja.js";
import { ITENS, ENDERECO, so, brl, numero, contas, corpoDaNota, temAlgo, dataIncompleta, conferencia, aposMudarCampo,
  garantirCifrao, doRascunho, textoDoRascunho } from "./regras.js";

const ICONE_DO_TOM = { erro: "fechar", grave: "alerta", aviso: "alerta", ok: "check" };
const NOME_DO_TOM = { erro: "Ajustar", grave: "Atenção", aviso: "Conferir", ok: "Certo" };
const escreverForm = (muda) => mudar((e) => ({ form: aposMudarCampo(muda(e.form)) }));
const definir = (campo) => (valor) => escreverForm((f) => ({ ...f, [campo]: valor }));

function Lista({ itens }) {
  return (
    <ul className="nf-lista" aria-label="O que conferir">
      {itens.map((x, i) => (
        <li key={i + x.texto} className={`t-${x.tom}`}>
          <span><Icone nome={ICONE_DO_TOM[x.tom]} tamanho={13} titulo={NOME_DO_TOM[x.tom]} /></span>
          <p>{x.texto}</p>
        </li>
      ))}
    </ul>
  );
}

function Endereco({ f }) {
  const [aberto, setAberto] = useState(() => !!so(f.tomador_cep));
  const [recado, setRecado] = useState({ texto: "", ruim: false });
  const buscando = useRef("");

  async function buscar(cep) {
    if (cep.length !== 8) { setRecado({ texto: "O CEP tem 8 números.", ruim: true }); return; }
    buscando.current = cep;
    setRecado({ texto: "Buscando o endereço…", ruim: false });
    try {
      const j = await (await fetch(`https://viacep.com.br/ws/${cep}/json/`)).json();
      if (buscando.current !== cep) return;
      if (j.erro) { setRecado({ texto: "CEP não encontrado. Preencha à mão.", ruim: true }); return; }
      escreverForm((a) => ({ ...a, tomador_logradouro: j.logradouro || "", tomador_bairro: j.bairro || "", tomador_cmun: j.ibge || "", municipio: `${j.localidade} / ${j.uf} (IBGE ${j.ibge})` }));
      setRecado({ texto: j.logradouro ? "Endereço preenchido. Confira e ponha o número." : "CEP geral da cidade: escreva a rua e o bairro.", ruim: false });
    } catch { setRecado({ texto: "Não consegui consultar o CEP (internet?). Preencha à mão.", ruim: true }); }
  }
  function mudarCep(v) {
    const d = so(v).slice(0, 8);
    escreverForm((a) => ({ ...a, tomador_cep: d.length > 5 ? d.slice(0, 5) + "-" + d.slice(5) : d,
      ...(d ? {} : { tomador_logradouro: "", tomador_bairro: "", tomador_cmun: "", municipio: "" }) }));
    if (d.length === 8) buscar(d); else { buscando.current = ""; setRecado({ texto: "", ruim: false }); }
  }

  if (!aberto && !so(f.tomador_cep)) {
    return <button type="button" className="nf-ligacao" onClick={() => setAberto(true)}>Adicionar endereço do hóspede <span>(só se ele pedir)</span></button>;
  }
  return (
    <div className="nf-campos nf-endereco">
      <Campo id="nf-cep" rotulo="CEP" col={3} dica={recado.texto && <span className={`nf-selo${recado.ruim ? " ruim" : ""}`} role="status">{recado.texto}</span>}>
        <Texto id="nf-cep" valor={f.tomador_cep} aoMudar={mudarCep} inputMode="numeric" placeholder="00000-000" autoFocus />
      </Campo>
      <Campo id="nf-logradouro" rotulo="Rua" col={6}><Texto id="nf-logradouro" valor={f.tomador_logradouro} aoMudar={definir("tomador_logradouro")} /></Campo>
      <Campo id="nf-numero" rotulo="Número" col={3}><Texto id="nf-numero" valor={f.tomador_numero} aoMudar={definir("tomador_numero")} placeholder="S/N" /></Campo>
      <Campo id="nf-complemento" rotulo="Complemento" col={4}><Texto id="nf-complemento" valor={f.tomador_complemento} aoMudar={definir("tomador_complemento")} /></Campo>
      <Campo id="nf-bairro" rotulo="Bairro" col={4}><Texto id="nf-bairro" valor={f.tomador_bairro} aoMudar={definir("tomador_bairro")} /></Campo>
      <Campo id="nf-municipio" rotulo="Município" col={4}><input id="nf-municipio" className="campo" readOnly value={f.municipio} placeholder="Vem do CEP" /></Campo>
      <div className="nf-c12">
        <button type="button" className="nf-ligacao" onClick={() => { escreverForm((a) => ({ ...a, ...Object.fromEntries([...ENDERECO, "municipio"].map((c) => [c, ""])) })); setAberto(false); }}>
          Tirar o endereço da nota
        </button>
      </div>
    </div>
  );
}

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
  const incerta = !r.emitida && /NÃO sei se a nota/.test(`${r.erro || ""} ${r.relatorio || ""}`);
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

export default function Emitir({ base, aoDesligar }) {
  const { form: f, leitura, print, resposta, emissao, emitidas, historico } = useLoja();
  const { recado } = useAvisos();
  const [confirmar, setConfirmar] = useState(null);
  const [perguntarProxima, setPerguntarProxima] = useState(false);
  const [verXml, setVerXml] = useState(false);
  const [deNovo, setDeNovo] = useState(0);
  const area = useRef(null), cursor = useRef(null), vez = useRef(0);

  const real = base.perfil === "producao";
  const c = contas(f);
  const corpo = corpoDaNota(f);
  const chave = JSON.stringify(corpo);
  const incompleta = dataIncompleta(f.checkin) || dataIncompleta(f.checkout);
  const podeConferir = temAlgo(f) && !incompleta && !print?.lendo;
  const atual = podeConferir && resposta?.chave === chave ? resposta.r : null;
  const enviando = !!emissao?.enviando;
  const resultado = emissao && !enviando && (emissao.chave === chave || (!emissao.r.emitida && /NÃO sei se a nota/.test(`${emissao.r.erro || ""} ${emissao.r.relatorio || ""}`))) ? emissao.r : null;
  const jaFoi = !!emissao?.r && emissao.chave === chave && (emissao.r.emitida || /NÃO sei se a nota/.test(`${emissao.r.erro || ""} ${emissao.r.relatorio || ""}`));

  const lista = conferencia({ form: f, leitura, historico, resposta: atual, hoje: new Date().toLocaleDateString("sv-SE") });
  if (!jaFoi && f.referencia.trim() && emitidas.includes(f.referencia.trim())) {
    lista.unshift({ tom: "grave", texto: "Já emiti uma nota para esta reserva desde que o Painel abriu. Emitir de novo cria OUTRA nota." });
  }
  const erros = lista.filter((x) => x.tom === "erro").length;
  const atencao = lista.filter((x) => x.tom === "grave" || x.tom === "aviso");
  const pronta = !!base.emissao && !!atual?.ok && !erros && !enviando && !jaFoi;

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
    if (pronta) setConfirmar({ corpo, chave, r: atual, atencao });
  }
  async function enviar(pedido) {
    setConfirmar(null);
    if (ler().emissao?.enviando) return;
    mudar({ emissao: { chave: pedido.chave, enviando: true } });
    const r = await emitir(pedido.corpo);                    // o que foi confirmado é exatamente o que vai
    const ref = pedido.corpo.referencia.trim();
    mudar((e) => ({ emissao: { chave: pedido.chave, enviando: false, r }, emitidas: r.emitida && ref ? [...e.emitidas, ref] : e.emitidas }));
    carregarHistorico();
  }
  function proxima() {
    if ((temAlgo(f) || f.referencia) && !emissao?.r?.emitida) setPerguntarProxima(true);
    else limpar();
  }

  useEffect(() => {
    const tecla = (ev) => { if (ev.ctrlKey && ev.key === "Enter") { ev.preventDefault(); abrirConfirmacao(); } };
    window.addEventListener("keydown", tecla);
    return () => window.removeEventListener("keydown", tecla);
  });

  const texto = textoDoRascunho(f);
  useLayoutEffect(() => {   // a descrição cresce com o texto (sem barra de rolagem) e o cursor fica onde estava
    const t = area.current;
    if (!t) return;
    t.style.height = "auto";
    t.style.height = t.scrollHeight + 2 + "px";
    if (cursor.current !== null) { t.setSelectionRange(cursor.current, cursor.current); cursor.current = null; }
  });
  function escrever(ev) {
    const g = garantirCifrao(ev.target.value, ev.target.selectionStart);
    if (g.texto !== ev.target.value) cursor.current = g.cursor;
    mudar((e) => ({ form: doRascunho(e.form, g.texto) }));
  }

  const situacao = print?.lendo ? ["", "Lendo o print…"]
    : !temAlgo(f) ? ["", "Cole o print ou preencha os campos."]
    : incompleta ? ["ruim", "Complete as datas para conferir."]
    : !atual ? ["", "Conferindo no esquema oficial…"]
    : erros ? ["ruim", `${erros} ${erros === 1 ? "coisa precisa" : "coisas precisam"} de ajuste antes da nota.`]
    : atencao.length ? ["atencao", `Pode emitir. Antes, confira ${atencao.length} ${atencao.length === 1 ? "ponto" : "pontos"}.`]
    : ["ok", "Conferida no esquema oficial. Nada foi enviado ainda."];

  return (
    <div className="nf-grade">
      <div className="nf-form">
        <Print aoDesligar={aoDesligar} />
        <fieldset disabled={enviando}>
          <section className="bloco vidro entra" style={{ "--i": 1 }}>
            <h3 className="nf-titulo">Para quem é a nota?</h3>
            <div className="nf-campos">
              <Campo id="nf-nome" rotulo="Nome do hóspede ou empresa" col={8}><Texto id="nf-nome" valor={f.tomador_nome} aoMudar={definir("tomador_nome")} placeholder="Como está no documento" /></Campo>
              <Campo id="nf-doc" rotulo="CPF ou CNPJ" col={4}><Documento id="nf-doc" valor={f.tomador_doc} aoMudar={definir("tomador_doc")} /></Campo>
              <Campo id="nf-referencia" rotulo="Reserva (nome - estada)" col={12} dica={<p className="nf-dica">Não vai na nota: só dá nome ao arquivo. Sem CPF/CNPJ e nome, a nota sai sem identificar o hóspede.</p>}>
                <Texto id="nf-referencia" valor={f.referencia} placeholder="NOME DO HÓSPEDE - Nº DA ESTADA"
                  aoMudar={(v) => escreverForm((a) => { const m = v.match(/^(.*?)\s*-\s*\d+\s*$/); return { ...a, referencia: v, ...(m ? { tomador_nome: m[1].trim().toUpperCase() } : {}) }; })} />
              </Campo>
            </div>
            <Endereco key={print?.url || "sem-print"} f={f} />
          </section>

          <section className="bloco vidro entra" style={{ "--i": 2 }}>
            <h3 className="nf-titulo">Quando foi a estadia?</h3>
            <div className="nf-campos">
              <Campo id="nf-checkin" rotulo="Check-in" col={3}><Data id="nf-checkin" valor={f.checkin} aoMudar={definir("checkin")} /></Campo>
              <Campo id="nf-checkout" rotulo="Check-out" col={3}><Data id="nf-checkout" valor={f.checkout} aoMudar={definir("checkout")} /></Campo>
              <Campo id="nf-diarias" rotulo="Diárias (noites)" col={3}>
                <Texto id="nf-diarias" inputMode="numeric" valor={f.diarias} aoMudar={(v) => definir("diarias")(so(v).slice(0, 3))} placeholder={c.pelasDatas >= 0 && c.pelasDatas !== null ? `pelas datas: ${c.pelasDatas}` : "pelas datas"} />
              </Campo>
              <Campo id="nf-aptos" rotulo="Apartamentos" col={3}><Texto id="nf-aptos" inputMode="numeric" valor={f.apartamentos} aoMudar={(v) => definir("apartamentos")(so(v).slice(0, 2))} placeholder="1" /></Campo>
            </div>
          </section>

          <section className="bloco vidro entra" style={{ "--i": 3 }}>
            <h3 className="nf-titulo">O que entra na nota?</h3>
            <div className="nf-itens">
              {ITENS.map(({ item, campo, nome }) => (
                <div key={item} className={`nf-item${f.inc[item] ? "" : " fora"}`}>
                  <div>
                    <Marca marcado={f.inc[item]} rotulo={nome} aoMudar={(sim) => escreverForm((a) => ({ ...a, inc: { ...a.inc, [item]: sim } }))} />
                    {item === "diarias" && (
                      <small>{f.inc.diarias && c.valido && c.diaria > 0
                        ? `${c.n} ${c.n === 1 ? "diária" : "diárias"}${c.aptos > 1 ? ` × ${c.aptos} apartamentos` : ""} × ${brl(c.diaria)} = ${brl(c.diarias)}`
                        : "Escreva o valor de uma diária"}</small>
                    )}
                    {Number.isNaN(numero(f[campo])) && <small className="ruim">Valor não entendido: use 0,00</small>}
                  </div>
                  <Dinheiro id={`nf-${campo}`} rotulo={item === "diarias" ? "Valor de uma diária" : nome} valor={f[campo]}
                    aoDigitar={(v) => escreverForm((a) => ({ ...a, [campo]: v, inc: { ...a.inc, [item]: v.trim() ? true : a.inc[item] } }))}
                    aoArrumar={definir(campo)} />
                </div>
              ))}
            </div>
          </section>
        </fieldset>
      </div>

      <aside className="nf-lado">
        <section className="nf-papel entra" style={{ "--i": 1 }} aria-label="Como a nota vai sair">
          <h3 className="nf-titulo">Como a nota vai sair</h3>
          <div className="nf-tomador">
            <span>Hóspede</span>
            <b>{f.tomador_nome.trim() || "Não identificado"}</b>
            {f.tomador_doc.trim() && <small>{f.tomador_doc}</small>}
          </div>
          <div>
            <label className="campo-rot" htmlFor="nf-descricao">Descrição do serviço (dá para escrever aqui)</label>
            <textarea id="nf-descricao" ref={area} className="nf-descricao" rows={3} spellCheck={false} value={texto} disabled={enviando}
              placeholder="Monta sozinha a partir dos campos." onChange={escrever} />
            <div className="nf-botoes">
              {f.manual && <Botao pequeno icone="atualizar" desligado={enviando} onClick={() => mudar((e) => ({ form: { ...e.form, manual: false, rascunho: "" } }))}>Refazer pelos campos</Botao>}
              {texto.trim() && <Botao pequeno tipo="fantasma" icone="copiar" onClick={() => copiar(texto, "Descrição copiada", recado)}>Copiar</Botao>}
            </div>
          </div>
          <div className="nf-valor">
            <span>Valor da nota{atual?.n_dps && !jaFoi && !enviando ? <small>DPS nº {atual.n_dps} (previsto)</small> : null}</span>
            <b>{c.valido && c.total > 0 ? brl(c.total) : "R$ —"}</b>
          </div>

          {enviando && <p className="nf-situacao" role="status"><i className="nf-gira" aria-hidden="true" />Enviando ao governo… pode levar até um minuto e meio.</p>}
          {resultado && <Resultado key={emissao.chave} r={resultado} recado={recado} />}
          {!enviando && !jaFoi && (
            <>
              <p className={`nf-situacao ${situacao[0]}`} role="status">{situacao[1]}</p>
              {atual?.falhou && <Botao pequeno icone="atualizar" onClick={() => { mudar({ resposta: null }); setDeNovo((n) => n + 1); }}>Conferir de novo</Botao>}
              <div className="nf-emitir">
                <Botao tipo="verde" icone="enviar" desligado={!pronta} onClick={abrirConfirmacao}>{real ? "Emitir nota" : "Emitir nota de teste"}</Botao>
              </div>
              {!base.emissao && <p className="nf-dica">Emissão desligada: a tela foi aberta sem o certificado.</p>}
            </>
          )}
          {/* o que conferir fica junto do botão: quem vai emitir vê o que falta sem procurar */}
          {!jaFoi && lista.length > 0 && <div className="nf-conferencia"><Lista itens={lista} /></div>}
          <div className="nf-botoes nf-rodape">
            <Botao pequeno tipo={jaFoi ? "principal" : "fantasma"} desligado={enviando} onClick={proxima}>Próxima reserva</Botao>
            {!jaFoi && atual?.xml && (
              <button type="button" className="nf-ligacao" aria-expanded={verXml} onClick={() => setVerXml((v) => !v)}>{verXml ? "Esconder o XML" : "Ver o XML (detalhe técnico)"}</button>
            )}
          </div>
          {!jaFoi && atual?.xml && verXml && (
            <>
              <pre>{atual.xml.replace(/></g, ">\n<")}</pre>
              <div className="nf-botoes">
                <Botao pequeno icone="copiar" onClick={() => copiar(atual.xml, "XML copiado", recado)}>Copiar XML</Botao>
              </div>
            </>
          )}
        </section>
      </aside>

      {confirmar && <Confirmacao pedido={confirmar} real={real} aoCancelar={() => setConfirmar(null)} aoEmitir={() => enviar(confirmar)} />}
      {perguntarProxima && (
        <Janela titulo="Apagar esta reserva?" sub="A nota ainda não foi emitida." largura={440} aoFechar={() => setPerguntarProxima(false)}
          rodape={<><Botao foco onClick={() => setPerguntarProxima(false)}>Continuar nesta</Botao><Botao tipo="perigo" icone="lixo" onClick={() => { setPerguntarProxima(false); limpar(); }}>Apagar e começar a próxima</Botao></>}>
          Os dados preenchidos vão ser apagados.
        </Janela>
      )}
    </div>
  );
}
