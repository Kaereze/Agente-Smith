// O conferente: abre depois de ler o print. À esquerda os dados, em três blocos; à direita a nota como vai (ou o print,
// para comparar). Embaixo dos dados, sempre à vista, o que falta, o Conferir e o botão de emitir.
import { useEffect, useLayoutEffect, useRef, useState } from "react";
import Botao from "../../componentes/Botao.jsx";
import Icone from "../../componentes/Icone.jsx";
import Janela from "../../componentes/Janela.jsx";
import { AbasPilula } from "../../componentes/Bloco.jsx";
import { useAvisos } from "../../componentes/Avisos.jsx";
import { Campo, Texto, Data, Documento, Dinheiro, Marca } from "./Campos.jsx";
import Print from "./Print.jsx";
import Previa from "./Previa.jsx";
import NotaPrevista, { Danfse } from "./NotaPrevista.jsx";
import { composicao, modeloDaNota, modeloDoForm } from "./previa.js";
import { copiar } from "./acoes.js";
import { buscarEmpresa, useCadastroDaEmpresa } from "./cnpj.js";
import { guardar, mudar, useLoja } from "./loja.js";
import { herdarEstada } from "./secoes.js";
import { ITENS, ENDERECO, so, brl, numero, aposMudarCampo, garantirCifrao, doRascunho, textoDoRascunho, referenciaDe,
  ehCnpj, emailValido, marcaDaNota, detalheDasDiarias, formatarDoc } from "./regras.js";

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

function Grupo({ titulo, ok, travado, children }) {
  return (
    <section className={`bloco vidro entra nf-grupo${ok ? " ok" : ""}`} aria-label={titulo}>
      <h3 className="nf-titulo">{titulo}</h3>
      <fieldset disabled={travado}>{children}</fieldset>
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
  const obrigatorio = ehCnpj(f.tomador_doc);
  const [aberto, setAberto] = useState(() => !!so(f.tomador_cep));
  const [recado, setRecado] = useState({ texto: "", ruim: false });
  const buscando = useRef("");

  async function buscar(cep) {
    buscando.current = cep;
    setRecado({ texto: "Buscando o endereço…", ruim: false });
    try {
      const j = await (await fetch(`https://viacep.com.br/ws/${cep}/json/`)).json();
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
      <p className={`nf-endereco-titulo${obrigatorio ? " obrigatorio" : ""}`}>{obrigatorio ? "Endereço (obrigatório para CNPJ)" : "Endereço (opcional)"}</p>
      <div className="nf-campos">
        <Campo id="nf-cep" rotulo="CEP" col={3}>
          <Texto id="nf-cep" valor={f.tomador_cep} aoMudar={mudarCep} inputMode="numeric" placeholder="00000-000" />
        </Campo>
        <Campo id="nf-logradouro" rotulo="Rua" col={6}><Texto id="nf-logradouro" valor={f.tomador_logradouro} aoMudar={definir("tomador_logradouro")} /></Campo>
        <Campo id="nf-numero" rotulo="Número" col={3}><Texto id="nf-numero" valor={f.tomador_numero} aoMudar={definir("tomador_numero")} placeholder="S/N" /></Campo>
        <Campo id="nf-complemento" rotulo="Complemento" col={4}><Texto id="nf-complemento" valor={f.tomador_complemento} aoMudar={definir("tomador_complemento")} /></Campo>
        <Campo id="nf-bairro" rotulo="Bairro" col={4}><Texto id="nf-bairro" valor={f.tomador_bairro} aoMudar={definir("tomador_bairro")} /></Campo>
        <Campo id="nf-municipio" rotulo="Cidade" col={4}><input id="nf-municipio" className="campo" readOnly value={f.municipio} placeholder="Vem do CEP" /></Campo>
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
function Descricao({ f, travado }) {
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
      <label className="campo-rot" htmlFor="nf-descricao">Descrição do serviço (dá para escrever aqui)</label>
      <textarea id="nf-descricao" ref={area} className="nf-descricao" rows={3} spellCheck={false} value={texto} disabled={travado}
        placeholder="Monta sozinha a partir dos campos." onChange={escrever} />
      <div className="nf-botoes">
        {f.manual && <Botao pequeno icone="atualizar" desligado={travado} onClick={() => mudar((e) => ({ form: { ...e.form, manual: false, rascunho: "" } }))}>Refazer pelos campos</Botao>}
        {texto.trim() && <Botao pequeno tipo="fantasma" icone="copiar" onClick={() => copiar(texto, "Descrição copiada", recado)}>Copiar</Botao>}
      </div>
    </div>
  );
}

const NOMES_ITENS = { diarias: "diárias", consumo: "consumo", estacionamento: "estacionamento" };
// O que o hóspede escreveu no formulário (para a pessoa conferir contra o print). O valor só vira campo por um clique, e o clique é dela.
function DoFormulario({ pedido, c, f }) {
  const pediu = pedido.itens ? Object.keys(NOMES_ITENS).filter((i) => pedido.itens[i]).map((i) => NOMES_ITENS[i]) : [];
  const valor = pedido.valor_num;
  const n = c.n || c.pelasDatas || 0;
  const porNoite = valor && n > 1 && Math.round(valor * 100) % n === 0 ? valor / n : null;   // só quando dá certo, sem arredondar
  const pondo = (v) => escreverForm((a) => ({ ...a, valor_diaria: Number(v).toLocaleString("pt-BR", { minimumFractionDigits: 2, maximumFractionDigits: 2 }), inc: { ...a.inc, diarias: true } }));
  return (
    <div className="bloco vidro nf-olhar nf-formulario">
      <h3 className="nf-titulo">O que o hóspede escreveu no formulário</h3>
      <ul className="nf-form-dados">
        <li><b>Pediu na nota:</b> {pediu.length ? pediu.join(", ") : "não respondeu"}{pedido.partes > 1 ? ` · nota dividida em ${pedido.partes}` : ""}</li>
        {pedido.valor_informado && <li><b>Valor que escreveu:</b> {pedido.valor_num ? brl(pedido.valor_num) : pedido.valor_informado}</li>}
        {pedido.descricao && <li><b>Descrição pedida:</b> {pedido.descricao}</li>}
        {pedido.acompanhantes && <li><b>Acompanhantes:</b> {pedido.acompanhantes}</li>}
        {pedido.telefone && <li><b>Telefone:</b> {pedido.telefone}</li>}
      </ul>
      {valor > 0 && f.inc.diarias && n >= 1 && (
        <div className="nf-botoes">
          <Botao pequeno onClick={() => pondo(valor)}>Usar como valor de uma diária</Botao>
          {porNoite && <Botao pequeno onClick={() => pondo(porNoite)}>É o total: {brl(porNoite)} por noite</Botao>}
        </div>
      )}
      <small className="nf-sub">O que vale é o print. O que está aqui é o que o hóspede pediu; você pode mudar tudo.</small>
    </div>
  );
}

export default function Conferente({ base, c, atual, lista, travado, emitida, conferindo, aviso, barra, aoDesligar }) {
  const { form: f, conferido, print, pedido, secoes } = useLoja();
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
  const podeVer = !!(atual?.ok && atual.xml);        // a pré-visualização sai do XML que passou na conferência
  const comum = { ok: conferido === marcaDaNota(f), travado };

  return (
    <div className={`nf-conf vista-${vista}`}>
      <div className="nf-vista">
        <AbasPilula rotulo="Dados ou nota" valor={vista} aoEscolher={setVista} opcoes={[["dados", "Dados"], ["nota", "Nota"]]} />
      </div>

      <div className="nf-dados">
        <Print aoDesligar={aoDesligar} />
        {pedido && pedido.origem !== "manual" && (pedido.titular || pedido.doc_titular) && (
          <div className="bloco vidro nf-olhar nf-formulario">
            <h3 className="nf-titulo">Hóspede da reserva</h3>
            <ul className="nf-form-dados">
              {pedido.titular && <li><b>Nome:</b> {String(pedido.titular).toUpperCase()}</li>}
              {pedido.doc_titular && <li><b>CPF:</b> <span className="nf-nunca-quebra">{String(pedido.doc_titular).replace(/[^0-9A-Za-z]/g, "").toUpperCase()}</span></li>}
            </ul>
            <small className="nf-sub">Só para achar a reserva. Não entra na nota.</small>
          </div>
        )}
        {aviso}
        {pedido && pedido.origem !== "manual" && <DoFormulario pedido={pedido} c={c} f={f} />}
        {lista.length > 0 && <div className="bloco vidro nf-olhar"><h3 className="nf-titulo">Pontos para olhar</h3><Lista itens={lista} /></div>}

        <Grupo titulo="Para quem é a nota?" {...comum}>
          <div className="nf-campos">
            <Campo id="nf-nome" rotulo="Nome do hóspede ou empresa" col={12}><Texto id="nf-nome" valor={f.tomador_nome} aoMudar={definirQuem("tomador_nome")} placeholder="Como está no documento" /></Campo>
            <Campo id="nf-doc" rotulo="CPF ou CNPJ" col={6} dica={<DaReceita empresa={empresa} />}><Documento id="nf-doc" valor={f.tomador_doc} aoMudar={definir("tomador_doc")} /></Campo>
            <Campo id="nf-estada" rotulo="Nº da estada" col={6}><Texto id="nf-estada" inputMode="numeric" valor={f.estada} aoMudar={(v) => definirEstada(so(v).slice(0, 12))} placeholder="Do canto do print" /></Campo>
          </div>
          {secoes.length > 1 && (
            <div className="nf-campos">
              <Campo id="nf-envio" rotulo="E-mail para enviar esta nota (só se for outro)" col={12}
                dica={emailValido(f.envio_email) || !String(f.envio_email || "").trim() ? "Em branco: a nota vai para o e-mail do pedido. Preencha quando esta nota é de outra pessoa que quer receber no e-mail dela." : "Esse e-mail não parece válido."}>
                <Texto id="nf-envio" type="email" valor={f.envio_email || ""} aoMudar={definir("envio_email")} placeholder="nome@exemplo.com" />
              </Campo>
            </div>
          )}
          <Endereco key={print?.url || "sem-print"} f={f} />
        </Grupo>

        <Grupo titulo="Quando foi a estadia?" {...comum}>
          <div className="nf-campos">
            <Campo id="nf-checkin" rotulo="Check-in" col={3}><Data id="nf-checkin" valor={f.checkin} aoMudar={definir("checkin")} /></Campo>
            <Campo id="nf-checkout" rotulo="Check-out" col={3}><Data id="nf-checkout" valor={f.checkout} aoMudar={definir("checkout")} /></Campo>
            <Campo id="nf-diarias" rotulo="Diárias (noites)" col={3}>
              <Texto id="nf-diarias" inputMode="numeric" valor={f.diarias} aoMudar={(v) => definir("diarias")(so(v).slice(0, 3))} placeholder={c.pelasDatas >= 0 && c.pelasDatas !== null ? `pelas datas: ${c.pelasDatas}` : "pelas datas"} />
            </Campo>
            <Campo id="nf-aptos" rotulo="Apartamentos" col={3}><Texto id="nf-aptos" inputMode="numeric" valor={f.apartamentos} aoMudar={(v) => definir("apartamentos")(so(v).slice(0, 2))} placeholder="1" /></Campo>
          </div>
        </Grupo>

        <Grupo titulo="O que entra na nota?" {...comum}>
          <div className="nf-itens">
            {ITENS.map(({ item, campo, nome }) => (
              <div key={item} className={`nf-item${f.inc[item] ? "" : " fora"}`}>
                <div>
                  <Marca marcado={f.inc[item]} rotulo={nome} aoMudar={(sim) => { guardar(`${nome} ${sim ? "incluído" : "tirado"}`); escreverForm((a) => ({ ...a, inc: { ...a.inc, [item]: sim } })); }} />
                  {item === "diarias" && (
                    <small>{f.inc.diarias && c.valido && c.diaria > 0
                      ? `${detalheDasDiarias(c)} = ${brl(c.diarias)}`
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
          <Descricao f={f} travado={travado} />
        </Grupo>
      </div>

      <aside className="nf-nota" aria-label="Prévia da nota">
        <div className="nf-nota-topo">
          {print ? <AbasPilula rotulo="Ver a nota ou o print" valor={lado} aoEscolher={setLado} opcoes={[["nota", "Nota"], ["print", "Print da reserva"]]} /> : <span />}
          {verPrint && <Botao pequeno tipo="fantasma" icone="busca" onClick={() => setAmpliada(true)}>Ver grande</Botao>}
          {!verPrint && !emitida && (
            <Botao pequeno tipo="contorno" icone="nota" desligado={!podeVer} onClick={() => setPrevista(true)}
              titulo={podeVer ? "Abrir a nota em tamanho grande (sem valor fiscal)" : "A nota igual à do governo aparece quando os dados passarem na conferência"}>Ampliar a nota</Botao>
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

      {barra}

      {ampliada && print && (
        <Janela titulo="Print da reserva" largura={1200} aoFechar={() => setAmpliada(false)}>
          <img className="nf-ampliado" src={print.url} alt="Print da reserva colado" />
        </Janela>
      )}
      {prevista && podeVer && <NotaPrevista xml={atual.xml} base={base} cidade={cidade} aoFechar={() => setPrevista(false)} />}
    </div>
  );
}
