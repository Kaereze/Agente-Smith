// Controle do Mail Analytics (João, 05/12/2026): pede aos PCs dos agentes que rodem o Mail Analytics e mostra a situação.
// Só o administrador. O PC precisa estar ligado e com o Outlook aberto; repetir um dia atualiza a linha, não duplica.
import { useCallback, useEffect, useState } from "react";
import Botao from "../../componentes/Botao.jsx";
import Icone from "../../componentes/Icone.jsx";
import Tabela from "../../componentes/Tabela.jsx";
import { Pergunta } from "../../componentes/Bloco.jsx";
import { dataBR } from "../../dados/gerencia.js";
import { api } from "../../api.js";

const OLHAR_MS = 10000;
const iso = (d) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
const diaDeOntem = () => { const d = new Date(); d.setDate(d.getDate() - 1); return iso(d); };
const periodoTexto = (p) => (p.de === p.ate ? dataBR(p.de) : `${dataBR(p.de)} a ${dataBR(p.ate)}`);
const hora = (q) => `${dataBR(q)} ${q.slice(11, 16)}`;
const emAndamento = (p) => p && (p.situacao === "esperando" || p.situacao === "rodando");

export default function Controle({ rel }) {
  const ontem = diaDeOntem();
  const [dados, setDados] = useState(null), [escolhendo, setEscolhendo] = useState(false);
  const [periodo, setPeriodo] = useState({ de: ontem, ate: ontem });
  const [pedindo, setPedindo] = useState(false), [resposta, setResposta] = useState(null);

  const olhar = useCallback(() => api("/api/mail_analytics/controle").then(setDados).catch(() => {}), []);
  useEffect(() => { olhar(); const t = setInterval(olhar, OLHAR_MS); return () => clearInterval(t); }, [olhar]);

  const gravado = rel.ultimo_dia || {};
  const linhas = Object.keys(gravado).sort((a, b) => a.localeCompare(b, "pt")).map((agente) => {
    const info = (dados?.agentes || {})[agente];
    return { chave: agente, agente, info, ate: gravado[agente], atrasado: !gravado[agente] || gravado[agente] < ontem };
  });
  const atrasados = linhas.filter((l) => l.atrasado && !emAndamento(l.info?.pedido)).map((l) => l.agente);
  const todos = linhas.filter((l) => !emAndamento(l.info?.pedido)).map((l) => l.agente);
  const datas = escolhendo ? periodo : { de: ontem, ate: ontem };

  async function pedir(agentes, quando) {
    setPedindo(true); setResposta(null);
    try {
      const r = await api("/api/mail_analytics/recuperar", { agentes, de: quando.de, ate: quando.ate });
      const partes = [];
      if (r.enviados?.length) partes.push(`Pedido de ${periodoTexto(quando)} enviado a ${r.enviados.join(", ")}.`);
      if (r.falhas?.length) partes.push(`Não enviado: ${r.falhas.map((f) => `${f.agente} (${f.motivo})`).join(", ")}.`);
      setResposta({ ok: r.ok, texto: partes.join(" ") || r.motivo || r.erro || "Não consegui pedir." });
      await olhar();
    } catch {
      setResposta({ ok: false, texto: "O Painel deste PC não respondeu." });
    }
    setPedindo(false);
  }

  const situacao = (l) => {
    if (!dados) return "lendo…";
    if (!l.info) return "sem PC cadastrado";
    const p = l.info.pedido;
    if (!p) return l.atrasado ? "falta puxar" : "em dia";
    return <span className={`ma-ctl-sit ${p.situacao}`} title={`Pedido de ${periodoTexto(p)}, em ${hora(p.quando)}`}>{periodoTexto(p)}: {p.texto}</span>;
  };

  return (
    <section className="bloco vidro entra ma-largo ma-ctl">
      <Pergunta assunto="Controle do Mail Analytics · só você vê">Pedir aos PCs que puxem os números</Pergunta>
      <div className="ma-filtros">
        <Botao tipo="verde" icone="atualizar" desligado={pedindo || !atrasados.length} onClick={() => pedir(atrasados, { de: ontem, ate: ontem })}>Puxar ontem de quem não puxou ({atrasados.length})</Botao>
        <Botao desligado={pedindo || !todos.length} onClick={() => pedir(todos, datas)}>Puxar de todos{escolhendo ? " (dias escolhidos)" : ""}</Botao>
        <Botao tipo="fantasma" onClick={() => setEscolhendo(!escolhendo)}>{escolhendo ? "Voltar para ontem" : "Escolher dias…"}</Botao>
      </div>
      {escolhendo && (
        <div className="ma-periodo">
          <label className="campo-rot">Primeiro dia<input type="date" className="campo" max={ontem} value={periodo.de} onChange={(ev) => setPeriodo({ ...periodo, de: ev.target.value })} /></label>
          <label className="campo-rot">Último dia<input type="date" className="campo" max={ontem} value={periodo.ate} onChange={(ev) => setPeriodo({ ...periodo, ate: ev.target.value })} /></label>
        </div>
      )}
      {resposta && <p className={resposta.ok ? "resposta" : "esc-erro"} role={resposta.ok ? "status" : "alert"}>{resposta.texto}</p>}
      <Tabela rotulo="Situação de cada agente" linhas={linhas} vazio="O Mail Analytics ainda não tem agentes gravados." colunas={[
        { chave: "agente", titulo: "Agente" },
        { chave: "pc", titulo: "PC", render: (l) => (!l.info ? "—" : l.info.online ? "● ligado" : "○ desligado") },
        { chave: "ate", titulo: "Dados até", render: (l) => (l.ate ? dataBR(l.ate) : "sem dados") },
        { chave: "sit", titulo: "Situação do pedido", render: situacao },
        { chave: "acao", titulo: "", direita: true, render: (l) => (
          <Botao pequeno desligado={pedindo || !l.info?.online || emAndamento(l.info?.pedido)} onClick={() => pedir([l.agente], datas)}>Pedir</Botao>) },
      ]} />
      <p className="ger-aviso"><Icone nome="alerta" tamanho={14} />O PC do agente precisa estar ligado, com o Outlook aberto. Os números novos aparecem em até 30 minutos depois de terminar.</p>
      {!!dados?.pedidos?.length && (
        <details>
          <summary>Últimos pedidos ({dados.pedidos.length})</summary>
          <Tabela rotulo="Últimos pedidos" linhas={dados.pedidos.map((p) => ({ ...p, chave: p.quando + p.pc }))} colunas={[
            { chave: "quando", titulo: "Quando", render: (p) => hora(p.quando) },
            { chave: "por", titulo: "Quem pediu" },
            { chave: "agente", titulo: "Para", render: (p) => p.agente || p.pc },
            { chave: "de", titulo: "Dias", render: periodoTexto },
            { chave: "texto", titulo: "Resposta" },
          ]} />
        </details>
      )}
    </section>
  );
}
