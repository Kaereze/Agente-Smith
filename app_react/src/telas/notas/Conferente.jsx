// O conferente: à esquerda os dados, com o que o hóspede pediu ao lado do campo que vai na nota; à direita a nota como vai (ou o print, para
// comparar). Cada lado rola sozinho. A barra de Conferir e Emitir fica embaixo dos dois (Emitir.jsx).
import { useEffect, useLayoutEffect, useRef, useState } from "react";
import Botao from "../../componentes/Botao.jsx";
import Icone from "../../componentes/Icone.jsx";
import Janela from "../../componentes/Janela.jsx";
import { AbasPilula } from "../../componentes/Bloco.jsx";
import { useAvisos } from "../../componentes/Avisos.jsx";
import { Campo, Texto, Data, Documento, Dinheiro, Marca } from "./Campos.jsx";
import NotaFornecedor from "./NotaFornecedor.jsx";
import { PediuEstadia, PediuItens, PediuQuem } from "./OQuePediu.jsx";
import Print from "./Print.jsx";
import Previa from "./Previa.jsx";
import NotaPrevista, { Danfse } from "./NotaPrevista.jsx";
import { composicao, modeloDaNota, modeloDoForm } from "./previa.js";
import { copiar } from "./acoes.js";
import { buscarEmpresa, useCadastroDaEmpresa } from "./cnpj.js";
import { buscarCep } from "./cep.js";
import { guardar, mudar, useLoja } from "./loja.js";
import { herdarEstada } from "./secoes.js";
import { ITENS, ENDERECO, so, brl, numero, aposMudarCampo, garantirCifrao, doRascunho, textoDoRascunho, referenciaDe,
  ehCnpj, emailValido, faltaEndereco, marcaDaNota, detalheDasDiarias, virgula } from "./regras.js";
import "./Conferente.css";

const ICONE_DO_TOM = { erro: "fechar", grave: "alerta", aviso: "alerta", ok: "check" };
const NOME_DO_TOM = { erro: "Ajustar", grave: "Atenção", aviso: "Conferir", ok: "Certo" };
const escreverForm = (muda) => mudar((e) => ({ form: aposMudarCampo(muda(e.form)) }));
const definir = (campo) => (valor) => escreverForm((f) => ({ ...f, [campo]: valor }));
// nome e nº da estada formam a referência (o nome do arquivo)
const definirQuem = (campo) => (valor) => escreverForm((f) => {
  const g = { ...f, [campo]: campo === "tomador_nome" ? String(valor).toUpperCase() : valor };   // o nome do tomador sai sempre em MAIÚSCULAS, mesmo colado em minúsculas
  return { ...g, referencia: referenciaDe(g.tomador_nome, g.estada, g.parte) };
});
// Estada digitada na primeira nota: as outras que não foram mexidas acompanham (secoes.js, herdarEstada)
const definirEstada = (valor) => mudar((e) => {
  const g = { ...e.form, estada: valor };
  const f = aposMudarCampo({ ...g, referencia: referenciaDe(g.tomador_nome, g.estada, g.parte) });
  return e.secao === 0 && e.secoes.length > 1 ? { form: f, ...herdarEstada(e, valor) } : { form: f };
});

export function Lista({ itens }) {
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

// O que já bate não disputa atenção com o que falta olhar: fica atrás de um clique.
function Pontos({ itens }) {
  const [verTudo, setVerTudo] = useState(false);
  const certos = itens.filter((x) => x.tom === "ok"), olhar = itens.filter((x) => x.tom !== "ok");
  if (!itens.length) return null;
  return (
    <section className="nf-quadro nf-olhar" aria-label="Pontos para olhar">
      <div className="nf-olhar-cab">
        <h3 className="nf-titulo">{olhar.length ? "Pontos para olhar" : "Nada para corrigir"}</h3>
        {certos.length > 0 && <button type="button" className="nf-ligacao" aria-expanded={verTudo} onClick={() => setVerTudo((v) => !v)}>
          {verTudo ? "Esconder" : "Ver"} o que já bate ({certos.length})</button>}
      </div>
      {olhar.length > 0 && <Lista itens={olhar} />}
      {verTudo && <Lista itens={certos} />}
    </section>
  );
}

// Uma parte da nota: à esquerda o que ele pediu, à direita os campos que vão.
function Secao({ titulo, travado, children }) {
  return (
    <section className="nf-sec" aria-label={titulo}>
      <div className="nf-sec-vai">
        <h4>{titulo}</h4>
        <fieldset disabled={travado}>{children}</fieldset>
      </div>
    </section>
  );
}

// Embaixo do CNPJ: o que aconteceu com a consulta na Receita.
function DaReceita({ empresa }) {
  if (!empresa) return null;
  const texto = { buscando: "Buscando nome e endereço na Receita…", nao: "Não achei este CNPJ na Receita. Preencha à mão.",
    falhou: "Não consegui consultar a Receita agora.",
    ok: empresa.dados?.endereco.tomador_cep ? "Nome e endereço vieram da Receita. Confira." : "O nome veio da Receita; o endereço não." }[empresa.estado];
  return (
    <p className="nf-dica" role="status">
      {texto}{empresa.estado === "falhou" && <> <button type="button" className="nf-ligacao" onClick={() => buscarEmpresa(empresa.doc)}>Tentar de novo</button></>}
    </p>
  );
}

function Endereco({ f }) {
  const obrigatorio = ehCnpj(f.tomador_doc), falta = obrigatorio && faltaEndereco(f);   // o âmbar é só para o que falta: completo, não chama atenção
  const [aberto, setAberto] = useState(() => !!so(f.tomador_cep));
  const [recado, setRecado] = useState({ texto: "", ruim: false });
  const buscando = useRef("");

  async function buscar(cep) {
    buscando.current = cep;
    setRecado({ texto: "Buscando o endereço…", ruim: false });
    try {
      const j = await buscarCep(cep);
      if (buscando.current !== cep) return;
      if (j.erro) { setRecado({ texto: "CEP não encontrado. Preencha à mão.", ruim: true }); return; }
      escreverForm((a) => ({ ...a, tomador_logradouro: j.logradouro || "", tomador_bairro: j.bairro || "", tomador_cmun: j.ibge || "", municipio: `${j.localidade} / ${j.uf}` }));
      setRecado({ texto: j.logradouro ? "Endereço preenchido. Confira e ponha o número." : "CEP geral da cidade: escreva a rua e o bairro.", ruim: false });
    } catch { setRecado({ texto: "Não consegui consultar o CEP (internet?). Preencha à mão.", ruim: true }); }
  }
  function mudarCep(v) {
    const d = so(v).slice(0, 8);
    escreverForm((a) => ({ ...a, tomador_cep: d.length > 5 ? d.slice(0, 5) + "-" + d.slice(5) : d,
      ...(d ? {} : { tomador_logradouro: "", tomador_bairro: "", tomador_cmun: "", municipio: "" }) }));
    if (d.length === 8) buscar(d); else { buscando.current = ""; setRecado({ texto: "", ruim: false }); }
  }

  if (!obrigatorio && !aberto && !so(f.tomador_cep)) {
    return <button type="button" className="nf-ligacao" onClick={() => setAberto(true)}>Adicionar endereço <span>(opcional para CPF)</span></button>;
  }
  return (
    <div className="nf-endereco">
      <p className={`nf-endereco-titulo${falta ? " falta" : ""}`}>{falta ? "Falta o endereço (obrigatório para CNPJ)" : obrigatorio ? "Endereço" : "Endereço (opcional)"}</p>
      <div className="nf-campos">
        <Campo id="nf-cep" rotulo="CEP" col={3}>
          <Texto id="nf-cep" valor={f.tomador_cep} aoMudar={mudarCep} inputMode="numeric" placeholder="00000-000" />
        </Campo>
        <Campo id="nf-logradouro" rotulo="Rua" col={6}><Texto id="nf-logradouro" valor={f.tomador_logradouro} aoMudar={definir("tomador_logradouro")} /></Campo>
        <Campo id="nf-numero" rotulo="Número" col={3}><Texto id="nf-numero" valor={f.tomador_numero} aoMudar={definir("tomador_numero")} placeholder="S/N" /></Campo>
        <Campo id="nf-complemento" rotulo="Complemento" col={3}><Texto id="nf-complemento" valor={f.tomador_complemento} aoMudar={definir("tomador_complemento")} /></Campo>
        <Campo id="nf-bairro" rotulo="Bairro" col={4}><Texto id="nf-bairro" valor={f.tomador_bairro} aoMudar={definir("tomador_bairro")} /></Campo>
        <Campo id="nf-municipio" rotulo="Cidade" col={5}><input id="nf-municipio" className="campo" readOnly value={f.municipio} placeholder="Vem do CEP" /></Campo>
      </div>
      {recado.texto && <p className={`nf-dica nf-recado${recado.ruim ? " ruim" : ""}`} role="status">{recado.texto}</p>}
      {!obrigatorio && (
        <button type="button" className="nf-ligacao" onClick={() => { escreverForm((a) => ({ ...a, ...Object.fromEntries([...ENDERECO, "municipio"].map((c) => [c, ""])) })); setAberto(false); }}>
          Tirar o endereço da nota
        </button>
      )}
    </div>
  );
}

// A descrição cresce com o texto (sem barra de rolagem) e o cursor fica onde estava.
function Descricao({ f, travado, pedido }) {
  const { recado } = useAvisos();
  const area = useRef(null), cursor = useRef(null);
  const texto = textoDoRascunho(f);
  useLayoutEffect(() => {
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
  return (
    <div className="nf-escrever">
      <div className="nf-sec-cab">
        <h4>Descrição que vai na nota</h4>
        {pedido && <p className={pedido.descricao ? "pediu" : undefined}>{pedido.descricao ? <>O hóspede pediu: <b>{pedido.descricao}</b></> : "O hóspede não pediu nada"}</p>}
        {f.manual && <button type="button" className="nf-ligacao" disabled={travado} onClick={() => mudar((e) => ({ form: { ...e.form, manual: false, rascunho: "" } }))}>Refazer pelos campos</button>}
        {texto.trim() && <button type="button" className="nf-ligacao" onClick={() => copiar(texto, "Descrição copiada", recado)}>Copiar</button>}
      </div>
      <label className="so-leitor" htmlFor="nf-descricao">Descrição que vai na nota (dá para escrever aqui)</label>
      <textarea id="nf-descricao" ref={area} className="nf-descricao" rows={3} spellCheck={false} value={texto} disabled={travado}
        placeholder="Monta sozinha a partir dos campos." onChange={escrever} />
    </div>
  );
}

// Diárias, consumo e estacionamento estão sempre à mão; os outros, menos usados, entram por um botão.
const SEMPRE = ["diarias", "consumo", "estacionamento"];
function Itens({ f, c }) {
  const [focar, setFocar] = useState("");
  useEffect(() => { if (focar) { document.getElementById(`nf-${focar}`)?.focus(); setFocar(""); } }, [focar]);
  const incluir = (item, nome, sim) => { guardar(`${nome} ${sim ? "incluído" : "tirado"}`); escreverForm((a) => ({ ...a, inc: { ...a.inc, [item]: sim } })); };
  const usado = ({ item, campo }) => SEMPRE.includes(item) || f.inc[item] || numero(f[campo]) > 0;
  const outros = ITENS.filter((x) => !usado(x));
  return (
    <>
      <div className="nf-itens">
        {ITENS.filter(usado).map(({ item, campo, nome }) => (
          <div key={item} className={`nf-item${f.inc[item] ? "" : " fora"}`}>
            <div>
              <Marca marcado={!!f.inc[item]} rotulo={nome} aoMudar={(sim) => incluir(item, nome, sim)} />
              {item === "diarias" && f.inc.diarias && (
                <small>{c.valido && c.diaria > 0 ? <>{detalheDasDiarias(c)} <span className="nf-nunca-quebra">= {brl(c.diarias)}</span></> : "Escreva o valor de uma diária"}</small>
              )}
              {Number.isNaN(numero(f[campo])) && <small className="ruim">Valor não entendido: use 0,00</small>}
            </div>
            <Dinheiro id={`nf-${campo}`} rotulo={item === "diarias" ? "Valor de uma diária" : nome} valor={f[campo]}
              aoDigitar={(v) => escreverForm((a) => ({ ...a, [campo]: v, inc: { ...a.inc, [item]: v.trim() ? true : a.inc[item] } }))}
              aoArrumar={definir(campo)} />
          </div>
        ))}
      </div>
      {outros.length > 0 && (
        <div className="nf-botoes nf-outros">
          {outros.map(({ item, campo, nome }) => <Botao key={item} pequeno tipo="fantasma" icone="somar" onClick={() => { incluir(item, nome, true); setFocar(campo); }}>{nome}</Botao>)}
        </div>
      )}
    </>
  );
}

export default function Conferente({ base, c, atual, lista, travado, emitida, conferindo, aviso, faixa, aoDesligar }) {
  const { form: f, print, pedido, secoes, conferido } = useLoja();
  const { recado } = useAvisos();
  const empresa = useCadastroDaEmpresa();
  const [lado, setLado] = useState("nota");          // o que aparece à direita: a nota ou o print
  const [vista, setVista] = useState("dados");       // tela estreita: um de cada vez
  const [ampliada, setAmpliada] = useState(false);   // o print em tamanho grande
  const [prevista, setPrevista] = useState(false);   // "como fica a nota"
  const [verXml, setVerXml] = useState(false);
  useEffect(() => { if (!print) setLado("nota"); }, [print]);

  // Igual ao que será enviado só quando a conferência passou; antes disso é rascunho, e a folha diz isso.
  const modelo = atual?.xml ? modeloDaNota(atual.xml) : modeloDoForm(f, base);
  const selo = emitida ? { tipo: "verde", texto: "Emitida" }
    : atual?.ok ? { tipo: "verde", texto: "É isto que vai ser enviado" }
      : conferindo ? { tipo: "cinza", texto: "Conferindo…" } : { tipo: "ambar", texto: "Rascunho: ainda não passou" };
  const cidade = modelo.tomador?.endereco && so(f.tomador_cep) === modelo.tomador.endereco.cep ? f.municipio : "";
  const folha = <Previa modelo={modelo} itens={composicao(f)} base={base} cidade={cidade} estada={so(f.estada)} selo={selo} emitida={emitida} />;
  const verPrint = lado === "print" && !!print;
  const podeVer = !!(atual?.ok && atual.xml) && !emitida;   // a pré-visualização sai do XML que passou na conferência; depois de emitida, vale o PDF oficial
  const p = pedido && pedido.origem !== "manual" ? pedido : null;   // nota sem formulário: não há coluna do que o hóspede pediu
  const usarValor = (v) => escreverForm((a) => ({ ...a, valor_diaria: virgula(v), inc: { ...a.inc, diarias: true } }));

  return (
    <div className={`nf-conf vista-${vista}`}>
      <div className="nf-vista">
        <AbasPilula rotulo="Dados ou nota" valor={vista} aoEscolher={setVista} opcoes={[["dados", "Dados"], ["nota", "Nota"]]} />
      </div>

      <div className="nf-dados">
        {aviso}
        {(print || !emitida) && <div className="nf-entrada"><Print aoDesligar={aoDesligar} />{!travado && <NotaFornecedor />}</div>}
        <Pontos itens={lista} />

        <section className={`nf-quadro nf-da-nota${conferido === marcaDaNota(f) ? " conferida" : ""}`} aria-label="Dados da nota">
          {faixa}
          {p && <p className="nf-secs-cab" aria-hidden="true"><span>O hóspede pediu</span><span>Vai na nota</span></p>}

          <div className={p ? "nf-lados" : "nf-lados sozinha"}>
          {p && (   // o que o hóspede informou: uma faixa só, do tamanho do que tem (não estica para acompanhar o lado da nota)
            <div className="nf-hosp">
              <div className="nf-hosp-parte de-quem" role="group" aria-label="O que o hóspede pediu: para quem é a nota"><PediuQuem p={p} /></div>
              <div className="nf-hosp-parte de-estadia" role="group" aria-label="O que o hóspede pediu: estadia"><PediuEstadia p={p} /></div>
              <div className="nf-hosp-parte de-itens" role="group" aria-label="O que o hóspede pediu: o que entra na nota"><PediuItens p={p} c={c} f={f} aoUsar={usarValor} /></div>
            </div>
          )}
          <div className="nf-form">
          <Secao titulo="Para quem é a nota" travado={travado}>
            <div className="nf-campos">
              <Campo id="nf-nome" rotulo="Nome do hóspede ou empresa" col={12}><Texto id="nf-nome" valor={f.tomador_nome} aoMudar={definirQuem("tomador_nome")} placeholder="Como está no documento" /></Campo>
              <Campo id="nf-doc" rotulo="CPF ou CNPJ" col={6} dica={<DaReceita empresa={empresa} />}><Documento id="nf-doc" valor={f.tomador_doc} aoMudar={definir("tomador_doc")} /></Campo>
              <Campo id="nf-estada" rotulo="Nº da estada" col={6}><Texto id="nf-estada" inputMode="numeric" valor={f.estada} aoMudar={(v) => definirEstada(so(v).slice(0, 12))} placeholder="Do canto do print" /></Campo>
              {secoes.length > 1 && (
                <Campo id="nf-envio" rotulo="E-mail para enviar esta nota (só se for outro)" col={12}
                  dica={<p className="nf-dica">{emailValido(f.envio_email) || !String(f.envio_email || "").trim() ? "Em branco: a nota vai para o e-mail do pedido." : "Esse e-mail não parece válido."}</p>}>
                  <Texto id="nf-envio" type="email" valor={f.envio_email || ""} aoMudar={definir("envio_email")} placeholder="nome@exemplo.com" />
                </Campo>
              )}
            </div>
            <Endereco key={print?.url || "sem-print"} f={f} />
          </Secao>

          <Secao titulo="Estadia" travado={travado}>
            <div className="nf-campos">
              <Campo id="nf-checkin" rotulo="Check-in" col={3}><Data id="nf-checkin" valor={f.checkin} aoMudar={definir("checkin")} /></Campo>
              <Campo id="nf-checkout" rotulo="Check-out" col={3}><Data id="nf-checkout" valor={f.checkout} aoMudar={definir("checkout")} /></Campo>
              <Campo id="nf-diarias" rotulo="Diárias (noites)" col={3} dica={!String(f.diarias || "").trim() && <span className="nf-selo">pelas datas</span>}>
                <Texto id="nf-diarias" inputMode="numeric" valor={f.diarias} aoMudar={(v) => definir("diarias")(so(v).slice(0, 3))} placeholder={c.pelasDatas !== null && c.pelasDatas >= 0 ? String(c.pelasDatas) : ""} />
              </Campo>
              <Campo id="nf-aptos" rotulo="Apartamentos" col={3}><Texto id="nf-aptos" inputMode="numeric" valor={f.apartamentos} aoMudar={(v) => definir("apartamentos")(so(v).slice(0, 2))} placeholder="1" /></Campo>
            </div>
          </Secao>

          <Secao titulo="O que entra na nota" travado={travado}>
            <Itens f={f} c={c} />
          </Secao>
          </div>
          </div>

          <section className="nf-sec sozinha nf-sec-desc" aria-label="Descrição">
            <div className="nf-sec-vai"><fieldset disabled={travado}><Descricao f={f} travado={travado} pedido={p} /></fieldset></div>
          </section>
        </section>
      </div>

      <aside className="nf-nota" aria-label="Prévia da nota">
        <div className="nf-nota-topo">
          {print ? <AbasPilula rotulo="Ver a nota ou o print" valor={lado} aoEscolher={setLado} opcoes={[["nota", "Nota"], ["print", "Print da reserva"]]} /> : <h3 className="nf-titulo">{emitida ? "A nota emitida" : "Como a nota vai"}</h3>}
          {verPrint && <Botao pequeno icone="busca" onClick={() => setAmpliada(true)}>Ampliar</Botao>}
          {!verPrint && !emitida && (
            <Botao pequeno icone="busca" desligado={!podeVer} onClick={() => setPrevista(true)}
              titulo={podeVer ? "Abrir a nota em tamanho grande (sem valor fiscal)" : "A nota igual à do governo aparece quando os dados passarem na conferência"}>Ampliar</Botao>
          )}
        </div>
        {verPrint ? <img className="nf-comparar" src={print.url} alt="Print da reserva colado" /> : podeVer ? <Danfse xml={atual.xml} base={base} cidade={cidade} /> : folha}
        {atual?.xml && lado === "nota" && (
          <>
            <button type="button" className="nf-ligacao" aria-expanded={verXml} onClick={() => setVerXml((v) => !v)}>{verXml ? "Esconder o XML" : "Ver o XML (detalhe técnico)"}</button>
            {verXml && (
              <>
                <pre>{atual.xml.replace(/></g, ">\n<")}</pre>
                <div className="nf-botoes"><Botao pequeno icone="copiar" onClick={() => copiar(atual.xml, "XML copiado", recado)}>Copiar XML</Botao></div>
              </>
            )}
          </>
        )}
      </aside>

      {ampliada && print && (
        <Janela titulo="Print da reserva" largura={1200} aoFechar={() => setAmpliada(false)}>
          <img className="nf-ampliado" src={print.url} alt="Print da reserva colado" />
        </Janela>
      )}
      {prevista && podeVer && <NotaPrevista xml={atual.xml} base={base} cidade={cidade} aoFechar={() => setPrevista(false)} />}
    </div>
  );
}
