// Gerência, aba Mail Analytics: o relatório do dia anterior (ou da semana / do mês) com os números que a planilha do Mail Analytics gravou.
// Só leitura: o Mail Analytics não é mexido. O envio aos chefes está em EnviarRelatorio.jsx (Outlook do PC principal, conta do CECOMTUR).
// Ordem da tela (de cima para baixo): QUANDO é (data) -> o que importa (6 cartões) -> em palavras -> evolução -> quem fez / quanto rendeu -> hotéis.
import { useMemo, useState } from "react";
import Botao from "../../componentes/Botao.jsx";
import Conta from "../../componentes/Conta.jsx";
import Escolha from "../../componentes/Escolha.jsx";
import Icone from "../../componentes/Icone.jsx";
import Sparkline from "../../componentes/Sparkline.jsx";
import Tabela from "../../componentes/Tabela.jsx";
import Variacao from "../../componentes/Variacao.jsx";
import GraficoMovimento from "../../componentes/GraficoMovimento.jsx";
import GraficoHoraAHora from "../../componentes/GraficoHoraAHora.jsx";
import { Rosca, Barra } from "../../componentes/Graficos.jsx";
import { Pergunta } from "../../componentes/Bloco.jsx";
import EnvioAutomatico from "./EnvioAutomatico.jsx";
import { usePuxar } from "./Controle.jsx";
import { dataBR } from "../../dados/gerencia.js";
import { dataCompleta, frases, nomeDoDia, pct, semDados, taxas } from "../../dados/analytics.js";

const ORDEM_HOTEIS = [["recebidos", "Mais e-mails recebidos"], ["nfs", "Mais NF emitidas"], ["nome", "Nome do hotel"]];
const LIMITE_HOTEIS = 12;
const CARTOES = [["recebidos", "E-mails recebidos", "var(--linha-grafico)"], ["enviados", "E-mails enviados", "var(--azul-texto)"], ["nfs", "NF emitidas", "var(--verde)"],
                 ["subst_canc", "Substituídas ou canceladas", "var(--ambar-texto)"], ["ligacoes", "Ligações", "var(--azul-texto)"], ["pedidos", "Pedidos pelo formulário", "var(--verde)"]];
const AJUDA = { recebidos: "E-mails que chegaram às caixas dos agentes", enviados: "E-mails que os agentes enviaram", nfs: "Notas fiscais emitidas",
               subst_canc: "NF trocadas ou canceladas (quanto menos, melhor)", ligacoes: "Ligações registradas pelos agentes", pedidos: "Pedidos que chegaram pelo formulário do Painel" };
const CORES_AGENTES = ["var(--verde)", "var(--azul-texto)", "var(--ambar-texto)", "var(--linha-grafico)", "var(--vermelho)"];
const MAIS_DE_UM_DIA = 2;

// "Ontem", "Hoje" ou o nome do dia, para a data ser entendida sem fazer conta
function quando(iso) {
  const dias = Math.round((new Date(new Date().toDateString()) - new Date(`${iso}T00:00:00`)) / 864e5);
  return dias === 0 ? "Hoje" : dias === 1 ? "Ontem" : dias > 1 && dias < 7 ? `Há ${dias} dias` : "";
}

export default function MailAnalytics({ rel, tipo, ligado, admin, aoEnviar }) {
  const [busca, setBusca] = useState(""), [ordem, setOrdem] = useState("recebidos"), [todos, setTodos] = useState(false), [foco, setFoco] = useState(null);
  const total = rel.total || {}, antes = rel.total_anterior || {};
  const puxar = usePuxar(rel, admin);
  const serie = rel.serie || [];
  const nd = rel.nf_dropbox && rel.nf_dropbox.disponivel ? rel.nf_dropbox : null;   // NF salvas na pasta de cada agente (Dropbox): vale mais que a conta do Mail Analytics
  const dias = serie.slice(-14);
  const ehDia = tipo === "dia";
  const agentes = useMemo(() => Object.entries(rel.por_agente || {}).map(([nome, v]) => ({ chave: nome, nome, ...v, ant: (rel.anterior || {})[nome] || {} }))
    .sort((a, b) => (b.nfs || 0) - (a.nfs || 0)), [rel]);
  const hoteis = useMemo(() => {
    const q = busca.trim().toLowerCase();
    const lista = (rel.hoteis_todos || []).filter((h) => !q || h.hotel.toLowerCase().includes(q) || String(h.agente).toLowerCase().includes(q));
    return [...lista].sort((a, b) => (ordem === "nome" ? a.hotel.localeCompare(b.hotel, "pt") : (b[ordem] || 0) - (a[ordem] || 0) || a.hotel.localeCompare(b.hotel, "pt")));
  }, [rel, busca, ordem]);
  const vistos = todos || busca ? hoteis : hoteis.slice(0, LIMITE_HOTEIS);
  const maxHotel = Math.max(1, ...(rel.hoteis_todos || []).map((h) => h.recebidos || 0));
  const frescor = Object.entries(rel.ultimo_dia || {}).map(([nome, dia]) => ({ nome, texto: dia ? `até ${dataBR(dia)}` : "sem dados", atrasado: !dia || dia < (rel.ref_dia || "") }));
  const atrasados = frescor.filter((f) => f.atrasado).map((f) => f.nome);
  const comparaCom = ehDia ? (rel.contra === "semana" ? `${nomeDoDia(rel.ini_anterior)} passada` : "o dia anterior") : tipo === "mes" ? "o mês anterior" : "a semana anterior";
  const resumoFalado = frases({ total, antes, agentes, hoteis: rel.hoteis_todos || [], atrasados, comparaCom });
  const nfDe = (nome) => (nd ? (nd.por_agente[nome] || {}).total || 0 : (agentes.find((a) => a.nome === nome) || {}).nfs || 0);
  const nomesNF = [...new Set([...agentes.map((a) => a.nome), ...Object.keys((nd || {}).por_agente || {})])].sort((a, b) => nfDe(b) - nfDe(a));
  const totalNF = nd ? nd.total : total.nfs || 0;
  const fatias = nomesNF.map((nome, i) => ({ nome, total: nfDe(nome), ant: nd ? (nd.por_agente[nome] || {}).anterior : null,
    cor: nfDe(nome) > 0 ? CORES_AGENTES[i % CORES_AGENTES.length] : "var(--apagado)" }));   // todos os agentes na lista, até quem emitiu 0
  const corDe = (nome) => (fatias.find((f) => f.nome === nome) || {}).cor || "var(--apagado)";
  const n = (l, k) => (semDados(l) ? <span className="ma-sem">sem dados</span> : l[k] || 0);
  const fds = !!rel.bloco;   // domingo = relatório do fim de semana (sábado + domingo; Bernardo e Clara também a sexta)
  const titulo = ehDia && !fds ? dataCompleta(rel.ref_dia || rel.ini) : `${dataBR(rel.ini)} a ${dataBR(rel.ate || rel.fim)}`;
  const curto = ehDia && !fds ? `${nomeDoDia(rel.ref_dia || rel.ini).split("-")[0]} ${dataBR(rel.ref_dia || rel.ini)}` : `${dataBR(rel.ini)} a ${dataBR(rel.ate || rel.fim)}`;   // a data em todo bloco: ao rolar a tela ela não se perde
  const aviso = ehDia && rel.ref_dia && rel.ref_dia !== rel.ini;   // o dia pedido ainda não foi gravado: a tela mostra o último que foi

  return (
    <div className="ger-grade ma-grade">
      <section className="bloco vidro entra ma-topo">
        <div className="ma-topo-texto">
          <span className="ma-quando">{fds ? "Relatório do fim de semana" : ehDia ? (quando(rel.ref_dia || rel.ini) || "Relatório do dia") : tipo === "mes" ? "Relatório do mês" : "Relatório da semana"}</span>
          <h2 className="ma-data">{titulo}</h2>
          <span className="ma-contra">Comparado com {ehDia && !fds ? dataCompleta(rel.ini_anterior) : `${dataBR(rel.ini_anterior)} a ${dataBR(rel.fim_anterior)}`}</span>
          <div className="ma-frescor" aria-label="Até que dia cada agente tem dados" title="O Mail Analytics grava um dia depois; em amarelo, quem ainda não gravou o dia mostrado">
            {frescor.map((f) => {
              const nota = admin ? puxar.nota(f.nome) : null;
              return <span key={f.nome} className={f.atrasado ? "atrasado" : ""} title={nota?.dica}><i />{f.nome} · {f.texto}{nota ? ` · ${nota.texto}` : f.atrasado && f.texto !== "sem dados" ? " · atrasado" : ""}</span>;
            })}
          </div>
          {puxar.aviso && <span className="ma-contra" role="status">{puxar.aviso}</span>}
        </div>
        <div className="ma-acoes">
        {admin && <EnvioAutomatico />}
        <div className="ma-acoes-bts">
        {admin && <Botao icone="atualizar" titulo="Pede ao PC de cada agente atrasado que puxe os dias que faltam (PC ligado e Outlook aberto)"
          desligado={puxar.pedindo || !puxar.atrasados.length} onClick={() => puxar.puxar(puxar.atrasados)}>
          {puxar.pedindo ? "Pedindo…" : puxar.atrasados.length ? `Puxar atrasados (${puxar.atrasados.length})` : "Ninguém atrasado"}</Botao>}
        <Botao tipo="verde" icone="enviar" titulo="Ver como o e-mail vai chegar e enviar aos chefes, pelo e-mail do CECOMTUR" onClick={aoEnviar}>
          Enviar relatório…</Botao>
        </div>
        </div>
      </section>
      {aviso && <p className="ma-nota" role="status">O dia {dataBR(rel.ini)} ainda não foi gravado pelo Mail Analytics.</p>}

      <section className="ma-cartoes" aria-label="Números do período">
        {CARTOES.map(([k, nome, cor], i) => (
          <article key={k} className="bloco vidro entra ma-cartao" style={{ "--i": i }} title={AJUDA[k]}>
            <small>{nome}</small>
            <b><Conta valor={total[k] || 0} /></b>
            <Sparkline valores={dias.map((d) => d[k] || 0)} cor={cor} ligado={ligado} rotulo={`${nome} nos últimos ${dias.length} dias: ${dias.map((d) => d[k] || 0).join(", ")}`} />
            <span className="ma-cartao-var"><Variacao agora={total[k]} antes={antes[k]} ruim={k === "subst_canc"} contra={ehDia ? `vs ${nomeDoDia(rel.ini_anterior).slice(0, 3)} ${dataBR(rel.ini_anterior)}` : "vs anterior"} /></span>
          </article>
        ))}
      </section>

      <section className="bloco vidro entra ma-largo" style={{ "--i": 6 }}>
        <Pergunta assunto={`Em poucas palavras · ${curto}`}>O que {ehDia ? "este dia" : "este período"} teve de importante?</Pergunta>
        <ul className="ma-frases">
          {resumoFalado.map((t) => <li key={t}>{t}</li>)}
        </ul>
      </section>

      <section className="bloco vidro entra ma-largo" style={{ "--i": 7 }}>
        <Pergunta assunto={`Últimos ${dias.length} dias · até ${dataBR(rel.ref_dia || rel.ini)}`}>Como foi o movimento até aqui?</Pergunta>
        {dias.length < MAIS_DE_UM_DIA ? <p className="resposta">Ainda só há um dia gravado.</p> : <GraficoMovimento dias={dias} ligado={ligado} />}
      </section>

      {ehDia && (
        <section className="bloco vidro entra ma-largo" style={{ "--i": 7.5 }}>
          <Pergunta assunto={`Hora a hora · ${curto}`}>Em que horas o dia pesou mais?</Pergunta>
          <GraficoHoraAHora porHora={rel.por_hora || {}} ligado={ligado} />
          {!!(rel.por_hora_sem || []).length && <p className="ma-nota" role="status">Faltou a contagem de e-mails por hora de {rel.por_hora_sem.join(", ")}.</p>}
        </section>
      )}

      <section className="bloco vidro entra ma-metade" style={{ "--i": 8 }}>
        <Pergunta assunto={`Equipe · ${curto}`}>Quem emitiu as NF?</Pergunta>
        {nd && <p className="ma-fonte">Notas salvas na pasta de cada agente, no Dropbox</p>}
        {!totalNF ? <p className="resposta">Nenhuma NF emitida neste período.</p> : (
          <div className="ma-rosca">
            <Rosca partes={fatias} ligado={ligado} rotulo="NF emitidas" foco={foco} aoFocar={setFoco} />
            <ul className="ma-fatias">
              {fatias.map((f) => (
                <li key={f.nome} className={foco === f.nome ? "foco" : ""} onPointerEnter={() => setFoco(f.nome)} onPointerLeave={() => setFoco(null)}>
                  <i style={{ background: f.cor }} /><span>{f.nome}</span><b>{pct(f.total, totalNF)}%</b><small>{f.total} NF{f.ant != null && <> · <Variacao agora={f.total} antes={f.ant} /></>}</small>
                </li>
              ))}
            </ul>
          </div>
        )}
      </section>

      <section className="bloco vidro entra ma-metade" style={{ "--i": 9 }}>
        <Pergunta assunto={`Em porcentagem · ${curto}`}>Quanto do que chegou virou resultado?</Pergunta>
        <div className="ma-taxas">
          {taxas(total).map((t, i) => (
            <div key={t.chave} className="ma-taxa" title={t.ajuda}>
              <span>{t.nome}</span>
              <b>{t.valor == null ? "—" : `${t.valor}%`}</b>
              <Barra parte={Math.min(100, t.valor || 0)} todo={100} ligado={ligado} atraso={i * 120} />
              <small>{t.ajuda}</small>
            </div>
          ))}
        </div>
      </section>

      <section className="bloco vidro entra ma-largo" style={{ "--i": 10 }}>
        <Pergunta assunto={`Equipe · ${curto}`}>Quanto cada agente fez?</Pergunta>
        <Tabela rotulo="Números por agente" linhas={agentes} vazio="Ainda não há números por agente neste período." colunas={[
          { chave: "nome", titulo: "Agente", render: (l) => <span className="ma-agente"><i style={{ background: corDe(l.nome) }} />{l.nome}</span> },
          { chave: "pedidos", titulo: "Pedidos", direita: true },
          { chave: "recebidos", titulo: "Recebidos", direita: true, render: (l) => n(l, "recebidos") },
          { chave: "enviados", titulo: "Enviados", direita: true, render: (l) => n(l, "enviados") },
          { chave: "nfs", titulo: "NF emitidas", direita: true, render: (l) => (nd ? nfDe(l.nome) : n(l, "nfs")) },
          { chave: "parte", titulo: "% das NF", direita: true, render: (l) => ((!nd && semDados(l)) || !totalNF ? "—" : `${pct(nfDe(l.nome), totalNF)}%`) },
          { chave: "subst_canc", titulo: "Subst./canc.", direita: true, render: (l) => n(l, "subst_canc") },
          { chave: "ligacoes", titulo: "Ligações", direita: true, render: (l) => n(l, "ligacoes") },
          { chave: "var", titulo: "NF contra o anterior", direita: true, render: (l) => (!nd && semDados(l) ? "—" : <Variacao agora={l.nfs} antes={l.ant.nfs} />) },
        ]} />
      </section>

      <section className="bloco vidro entra ma-largo" style={{ "--i": 11 }}>
        <Pergunta assunto={`Hotéis · ${curto}`}>Como foi cada hotel?</Pergunta>
        <div className="ma-filtros">
          <label className="ma-busca"><Icone nome="busca" tamanho={15} />
            <input type="search" value={busca} onChange={(ev) => setBusca(ev.target.value)} placeholder="Procurar hotel ou agente" aria-label="Procurar hotel ou agente" /></label>
          <Escolha valor={ordem} opcoes={nd ? ORDEM_HOTEIS.filter(([v]) => v !== "nfs") : ORDEM_HOTEIS} aoEscolher={setOrdem} rotulo="Ordem dos hotéis" icone="ordem" />
          <span className="ma-conta">{hoteis.length} hotéis</span>
        </div>
        <Tabela rotulo="Números por hotel" linhas={vistos.map((h) => ({ ...h, chave: h.hotel }))} vazio="Nenhum hotel com esse nome." colunas={[
          { chave: "hotel", titulo: "Hotel" },
          { chave: "agente", titulo: "Agente" },
          { chave: "recebidos", titulo: "Recebidos", direita: true, render: (l) => (
            <span className="ma-celula-barra"><Barra parte={l.recebidos || 0} todo={maxHotel} ligado={ligado} /><b>{l.recebidos || 0}</b></span>) },
          { chave: "parte", titulo: "% do total", direita: true, render: (l) => (total.recebidos ? `${pct(l.recebidos || 0, total.recebidos)}%` : "—") },
          ...(nd ? [] : [{ chave: "nfs", titulo: "NF", direita: true }]),   // por hotel não há pasta: com as pastas, a coluna sai
          { chave: "subst_canc", titulo: "Subst./canc.", direita: true },
          { chave: "var", titulo: "Recebidos contra o anterior", direita: true, render: (l) => <Variacao agora={l.recebidos} antes={l.recebidos_ant} /> },
        ]} />
        {!busca && hoteis.length > LIMITE_HOTEIS && (
          <Botao tipo="fantasma" onClick={() => setTodos(!todos)}>{todos ? "Ver só os primeiros" : `Ver todos os ${hoteis.length} hotéis`}</Botao>
        )}
      </section>
    </div>
  );
}
