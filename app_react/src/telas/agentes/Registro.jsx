// Registro de tudo (07/12/2026, pedido do João: "quero ver o log de tudo... uma faxina... ver onde está o erro").
// O log de todos os programas deste PC numa lista só, sem movimento:
//   1. em cima, os números (erros e avisos no período) e cada arquivo de log com os seus;
//   2. "Onde está dando erro": o que se repete, agrupado (quantas vezes, a primeira e a última), do pior para o menor;
//   3. a lista inteira, do mais novo para o mais antigo, com filtros (nível, arquivo, parte do código, busca) e o detalhe
//      técnico (traceback) aberto no clique. Clicar num grupo ou numa parte do código filtra a lista.
import { useEffect, useRef, useState } from "react";
import Icone from "../../componentes/Icone.jsx";
import Etiqueta from "../../componentes/Etiqueta.jsx";
import Botao from "../../componentes/Botao.jsx";
import Escolha from "../../componentes/Escolha.jsx";
import { AbasPilula, ComoLer } from "../../componentes/Bloco.jsx";
import { useAvisos } from "../../componentes/Avisos.jsx";
import { api } from "../../api.js";
import { NIVEL_NOME, NIVEL_TIPO, quandoCurto, pista } from "./registro.js";

const PERIODOS = [["1", "Última hora"], ["24", "24 horas"], ["168", "7 dias"]];
const NIVEIS = [["", "Tudo"], ["erro", "Erros"], ["aviso", "Avisos"], ["info", "Informações"]];

export default function Registro({ filtroInicial = {}, nomeDoBloco }) {
  const [horas, setHoras] = useState("24"), [nivel, setNivel] = useState(filtroInicial.nivel || "");
  const [arquivo, setArquivo] = useState(""), [modulo, setModulo] = useState(filtroInicial.modulo || "");
  const [busca, setBusca] = useState(""), [termo, setTermo] = useState("");
  const [dados, setDados] = useState(null), [erro, setErro] = useState(""), [aberto, setAberto] = useState({});
  const campoBusca = useRef(null);
  const { recado } = useAvisos();
  // "/" vai para a busca (atalho de quem já usa visualizadores de log; Nielsen 7)
  useEffect(() => {
    const tecla = (ev) => { if (ev.key === "/" && !ev.target.closest?.("input, textarea, [contenteditable]")) { ev.preventDefault(); campoBusca.current?.focus(); } };
    document.addEventListener("keydown", tecla);
    return () => document.removeEventListener("keydown", tecla);
  }, []);
  const copiar = async (t) => { try { await navigator.clipboard.writeText(t); recado("Copiado"); } catch { recado("Não deu para copiar agora", true); } };

  useEffect(() => { setModulo(filtroInicial.modulo || ""); setNivel(filtroInicial.nivel || ""); }, [filtroInicial.modulo, filtroInicial.nivel]);
  useEffect(() => { const t = setTimeout(() => setTermo(busca.trim()), 300); return () => clearTimeout(t); }, [busca]);
  useEffect(() => {
    let vivo = true;
    const ler = () => {
      const q = new URLSearchParams({ horas, nivel, arquivo, modulo, q: termo, limite: "400" });
      api(`/api/agentes/registro?${q}`).then((j) => { if (!vivo) return; if (j?.linhas) { setDados(j); setErro(""); } else setErro(j?.erro || "O servidor não mandou o registro."); })
        .catch(() => vivo && setErro("O Painel deste PC não respondeu."));
    };
    ler();
    const t = setInterval(() => { if (!document.hidden) ler(); }, 20000);
    return () => { vivo = false; clearInterval(t); };
  }, [horas, nivel, arquivo, modulo, termo]);

  if (erro && !dados) return <div className="ag-vazio vidro"><Icone nome="alerta" tamanho={20} /><p>Não deu para ler o registro: {erro}</p></div>;
  if (!dados) return <div className="ag-vazio vidro"><p>Lendo o registro de todos os programas deste PC…</p></div>;

  const t = dados.totais, nome = (m) => (nomeDoBloco?.(m) ? `${nomeDoBloco(m)} (${m})` : m), simples = (m) => nomeDoBloco?.(m) || m;
  const modulos = Object.entries(dados.por_modulo).sort((a, b) => b[1].erros - a[1].erros || b[1].avisos - a[1].avisos || a[0].localeCompare(b[0]));
  const limpar = () => { setNivel(""); setArquivo(""); setModulo(""); setBusca(""); };
  const filtrando = nivel || arquivo || modulo || termo;

  return (
    <div className="rg">
      <ComoLer>Vermelho = <b>erro</b> (algo falhou) · âmbar = <b>aviso</b> (algo estranho, mas seguiu) · cinza = informação. Comece pelo topo de “Onde está dando erro”: é o que mais se repete. Tecla <kbd>/</kbd> procura.</ComoLer>
      <section className="rg-topo vidro">
        <div className="rg-numeros">
          <div className={t.erros ? "ruim" : ""}><b>{t.erros}</b><small>erros</small></div>
          <div className={t.avisos ? "meio" : ""}><b>{t.avisos}</b><small>avisos</small></div>
          <div><b>{t.linhas}</b><small>linhas no período</small></div>
        </div>
        <div className="rg-arquivos">
          {dados.arquivos.filter((a) => a.existe).map((a) => (
            <button key={a.nome} type="button" className={`rg-arq${arquivo === a.nome ? " sel" : ""}`} aria-pressed={arquivo === a.nome}
              onClick={() => setArquivo(arquivo === a.nome ? "" : a.nome)} title={`logs\\${a.nome}`}>
              <b>{a.rotulo}</b>
              <small>{a.erros ? <em className="e">{a.erros} erro{a.erros > 1 ? "s" : ""}</em> : null}{a.avisos ? <em className="a">{a.avisos} aviso{a.avisos > 1 ? "s" : ""}</em> : null}
                {!a.erros && !a.avisos ? "sem problema" : ""} · última {quandoCurto(a.ultima)}</small>
            </button>
          ))}
        </div>
        <AbasPilula rotulo="Período" valor={horas} aoEscolher={setHoras} opcoes={PERIODOS} />
      </section>

      <div className="rg-grade">
        <section className="rg-bloco vidro" aria-label="Onde está dando erro">
          <h3>Onde está dando erro</h3>
          <p className="rg-explica">O que se repete, agrupado. Clique para ver só aquilo na lista.</p>
          {dados.grupos.length === 0 && <p className="rg-nada"><Icone nome="check" tamanho={16} />Nenhum erro nem aviso no período{filtrando ? " com esse filtro" : ""}.</p>}
          <div className="rg-grupos">
            {dados.grupos.map((g, i) => {
              const p = pista(g.texto, g.detalhe);
              return (
                <div key={i} className={`rg-grupo n-${g.nivel}`}>
                  <button type="button" className="rg-g-filtro" title="Ver só este na lista" onClick={() => { setModulo(g.modulo); setNivel(g.nivel); setBusca(""); }}>
                    <span className="rg-vezes">{g.vezes}×</span>
                    <span className="rg-g-texto"><b>{g.texto}</b><small>{nome(g.modulo)} · {g.vezes > 1 ? `de ${quandoCurto(g.primeiro)} a ${quandoCurto(g.ultimo)}` : quandoCurto(g.ultimo)}</small></span>
                    <Etiqueta tipo={NIVEL_TIPO[g.nivel]}>{NIVEL_NOME[g.nivel]}</Etiqueta>
                  </button>
                  {(p.significa || p.codigo || p.passos) && (
                    <div className="rg-pista">
                      {p.significa && <p><b>O que quer dizer:</b> {p.significa}</p>}
                      {p.passos && <ol>{p.passos.map((x) => <li key={x}>{x}</li>)}</ol>}
                      {p.codigo && <p className="rg-onde"><b>Onde no código:</b> <code>{p.codigo}</code>
                        <button type="button" onClick={() => copiar(p.codigo)} title="Copiar o arquivo e a linha"><Icone nome="copiar" tamanho={13} />Copiar</button></p>}
                    </div>
                  )}
                </div>
              );
            })}
          </div>
          <h3 className="rg-sub">Cada parte do código</h3>
          <div className="rg-modulos">
            {modulos.map(([m, s]) => (
              <button key={m} type="button" className={`rg-mod${modulo === m ? " sel" : ""}`} aria-pressed={modulo === m} onClick={() => setModulo(modulo === m ? "" : m)}>
                <span>{nome(m)}</span>
                <small>{s.erros ? <em className="e">{s.erros}</em> : null}{s.avisos ? <em className="a">{s.avisos}</em> : null}<i>{quandoCurto(s.ultimo)}</i></small>
              </button>
            ))}
          </div>
        </section>

        <section className="rg-bloco vidro rg-lista" aria-label="Todas as linhas do registro">
          <div className="rg-filtros">
            <AbasPilula rotulo="Nível" valor={nivel} aoEscolher={setNivel} opcoes={NIVEIS} />
            <Escolha valor={modulo} rotulo="Parte do código" placeholder="Toda parte do código" classe="rg-escolha"
              opcoes={[["", "Toda parte do código"], ...modulos.map(([m]) => [m, nome(m)])]} aoEscolher={setModulo} />
            <label className="busca-pilula rg-busca"><Icone nome="busca" tamanho={16} />
              <input ref={campoBusca} type="search" value={busca} onChange={(e) => setBusca(e.target.value)} placeholder="Procurar no registro  ( / )" aria-label="Procurar no registro" /></label>
            {filtrando && <Botao pequeno tipo="fantasma" icone="fechar" onClick={limpar}>Limpar filtros</Botao>}
          </div>
          <p className="rg-explica">{dados.achadas} linha{dados.achadas === 1 ? "" : "s"}{dados.achadas > dados.linhas.length ? ` (mostrando as ${dados.linhas.length} mais novas)` : ""} · do mais novo para o mais antigo · atualiza sozinho a cada 20 s</p>
          <div className="rg-linhas">
            {dados.linhas.length === 0 && <p className="rg-nada">Nada no registro com esse filtro.</p>}
            {dados.linhas.map((l, i) => {
              const k = `${l.quando}${l.modulo}${i}`;
              return (
                <div key={k} className={`rg-linha n-${l.nivel}`}>
                  <span className="rg-hora" title={l.quando}>{l.quando.slice(8, 10)}/{l.quando.slice(5, 7)} {l.quando.slice(11)}</span>
                  <span className={`rg-nivel n-${l.nivel}`}>{NIVEL_NOME[l.nivel]}</span>
                  <button type="button" className="rg-quem" title={`Ver só esta parte do código (${l.modulo})`} onClick={() => setModulo(l.modulo)}>{simples(l.modulo)}{simples(l.modulo) !== l.modulo && <small>{l.modulo}</small>}</button>
                  <span className="rg-msg">{l.texto}
                    {l.detalhe.length > 0 && <button type="button" className="rg-mais" onClick={() => setAberto((x) => ({ ...x, [k]: !x[k] }))}>{aberto[k] ? "esconder detalhe" : `detalhe técnico (${l.detalhe.length} linhas)`}</button>}
                    {aberto[k] && <pre className="rg-detalhe">{l.detalhe.join("\n")}</pre>}
                  </span>
                </div>
              );
            })}
          </div>
        </section>
      </div>
    </div>
  );
}
