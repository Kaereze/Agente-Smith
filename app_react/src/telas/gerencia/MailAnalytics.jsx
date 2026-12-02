// Gerência, aba Mail Analytics: tudo o que a planilha do Mail Analytics tem, para a gerência ver (só leitura, o Mail Analytics não é
// mexido) e o envio do relatório aos chefes (EnviarRelatorio.jsx, pelo caminho que já existe: Outlook do PC principal, conta do CECOMTUR).
import { useMemo, useState } from "react";
import Botao from "../../componentes/Botao.jsx";
import Escolha from "../../componentes/Escolha.jsx";
import Icone from "../../componentes/Icone.jsx";
import Tabela from "../../componentes/Tabela.jsx";
import Variacao from "../../componentes/Variacao.jsx";
import { GraficoLinhas } from "../../componentes/Graficos.jsx";
import { Pergunta, ComoLer } from "../../componentes/Bloco.jsx";
import { dataBR, frescorDoDado } from "../../dados/gerencia.js";

const ORDEM_HOTEIS = [["recebidos", "Mais e-mails recebidos"], ["nfs", "Mais NF emitidas"], ["nome", "Nome do hotel"]];
const LIMITE_HOTEIS = 12;

export default function MailAnalytics({ rel, ligado, admin, aoEnviar }) {
  const [busca, setBusca] = useState(""), [ordem, setOrdem] = useState("recebidos"), [todos, setTodos] = useState(false);
  const dias = rel.por_dia || [];
  const agentes = useMemo(() => Object.entries(rel.por_agente || {}).map(([nome, v]) => ({ chave: nome, nome, ...v, ant: (rel.anterior || {})[nome] || {} }))
    .sort((a, b) => (b.nfs || 0) - (a.nfs || 0)), [rel]);
  const hoteis = useMemo(() => {
    const q = busca.trim().toLowerCase();
    const lista = (rel.hoteis_todos || []).filter((h) => !q || h.hotel.toLowerCase().includes(q) || String(h.agente).toLowerCase().includes(q));
    return [...lista].sort((a, b) => (ordem === "nome" ? a.hotel.localeCompare(b.hotel, "pt") : (b[ordem] || 0) - (a[ordem] || 0) || a.hotel.localeCompare(b.hotel, "pt")));
  }, [rel, busca, ordem]);
  const vistos = todos || busca ? hoteis : hoteis.slice(0, LIMITE_HOTEIS);
  const series = [
    { nome: "E-mails recebidos", cor: "var(--linha-grafico)", valores: dias.map((d) => d.recebidos) },
    { nome: "E-mails enviados", cor: "var(--azul-texto)", valores: dias.map((d) => d.enviados) },
    { nome: "NF emitidas", cor: "var(--verde)", valores: dias.map((d) => d.nfs) },
  ];
  const frescor = Object.entries(rel.ultimo_dia || {}).map(([nome, dia]) => ({ nome, ...frescorDoDado(dia) }));
  return (
    <div className="ger-grade ma-grade">
      <section className="bloco vidro entra ma-topo">
        <div className="ma-topo-texto">
          <Pergunta assunto="Mail Analytics">Os números que o Mail Analytics gravou</Pergunta>
          <p className="resposta">De {dataBR(rel.ini)} a {dataBR(rel.ate || rel.fim)}. O Painel só lê a planilha dele: nada é gravado nem alterado.</p>
          <div className="ma-frescor" aria-label="Até que dia cada agente tem dados">
            {frescor.map((f) => <span key={f.nome} className={f.atrasado ? "atrasado" : ""}><i />{f.nome} · {f.texto}</span>)}
          </div>
        </div>
        <Botao tipo="verde" icone="enviar" desligado={!admin} titulo={admin ? "Enviar este relatório aos chefes, pelo e-mail do CECOMTUR" : "Só o administrador envia o relatório"} onClick={aoEnviar}>
          Enviar relatório…</Botao>
      </section>

      <section className="bloco vidro entra ma-largo" style={{ "--i": 1 }}>
        <Pergunta assunto="Dia a dia">Como foi o movimento em cada dia?</Pergunta>
        {dias.length < 2 ? <p className="resposta">Só há um dia neste período; escolha o mês ou a semana para ver a evolução.</p>
          : <GraficoLinhas dias={dias.map((d) => d.dia)} series={series} ligado={ligado} rotuloFinal={null} unidade="e-mail" />}
        <div className="legenda">{series.map((s) => <span key={s.nome}><i style={{ background: s.cor }} />{s.nome}</span>)}</div>
      </section>

      <section className="bloco vidro entra ma-largo" style={{ "--i": 2 }}>
        <Pergunta assunto="Equipe">Quanto cada agente fez?</Pergunta>
        <Tabela rotulo="Números por agente" linhas={agentes} vazio="Ainda não há números por agente neste período." colunas={[
          { chave: "nome", titulo: "Agente" },
          { chave: "pedidos", titulo: "Pedidos", direita: true },
          { chave: "recebidos", titulo: "Recebidos", direita: true },
          { chave: "enviados", titulo: "Enviados", direita: true },
          { chave: "nfs", titulo: "NF", direita: true },
          { chave: "subst_canc", titulo: "Subst./canc.", direita: true },
          { chave: "ligacoes", titulo: "Ligações", direita: true },
          { chave: "var", titulo: "NF contra o anterior", direita: true, render: (l) => <Variacao agora={l.nfs} antes={l.ant.nfs} /> },
        ]} />
      </section>

      <section className="bloco vidro entra ma-largo" style={{ "--i": 3 }}>
        <Pergunta assunto="Hotéis">Como foi cada hotel?</Pergunta>
        <div className="ma-filtros">
          <label className="ma-busca"><Icone nome="busca" tamanho={15} />
            <input type="search" value={busca} onChange={(ev) => setBusca(ev.target.value)} placeholder="Procurar hotel ou agente" aria-label="Procurar hotel ou agente" /></label>
          <Escolha valor={ordem} opcoes={ORDEM_HOTEIS} aoEscolher={setOrdem} rotulo="Ordem dos hotéis" icone="ordem" />
          <span className="ma-conta">{hoteis.length} hotéis</span>
        </div>
        <Tabela rotulo="Números por hotel" linhas={vistos.map((h) => ({ ...h, chave: h.hotel }))} vazio="Nenhum hotel com esse nome." colunas={[
          { chave: "hotel", titulo: "Hotel" },
          { chave: "agente", titulo: "Agente" },
          { chave: "recebidos", titulo: "Recebidos", direita: true },
          { chave: "nfs", titulo: "NF", direita: true },
          { chave: "subst_canc", titulo: "Subst./canc.", direita: true },
          { chave: "var", titulo: "Recebidos contra o anterior", direita: true, render: (l) => <Variacao agora={l.recebidos} antes={l.recebidos_ant} /> },
        ]} />
        {!busca && hoteis.length > LIMITE_HOTEIS && (
          <Botao tipo="fantasma" onClick={() => setTodos(!todos)}>{todos ? "Ver só os primeiros" : `Ver todos os ${hoteis.length} hotéis`}</Botao>
        )}
        <ComoLer>O período anterior é cortado no mesmo dia, para a comparação ser justa. Fim de semana de João e Cristian entra pela contagem do Painel até o Mail Analytics gravar.</ComoLer>
      </section>
    </div>
  );
}
