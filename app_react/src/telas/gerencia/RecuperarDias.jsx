// Janela "Recuperar dias do Mail Analytics": pede ao PC do agente que rode o Mail Analytics dos dias que faltam (um por vez).
// Só o administrador. O Outlook daquele PC precisa estar aberto; repetir um dia atualiza a linha, não duplica.
import { useState } from "react";
import Botao from "../../componentes/Botao.jsx";
import Escolha from "../../componentes/Escolha.jsx";
import Icone from "../../componentes/Icone.jsx";
import Janela from "../../componentes/Janela.jsx";
import { api } from "../../api.js";

const iso = (d) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
const somar = (texto, dias) => { const d = new Date(`${texto}T12:00:00`); d.setDate(d.getDate() + dias); return iso(d); };

// o período sugerido: do dia seguinte ao último gravado até ontem (no máximo 10 dias)
function sugestao(ultimo) {
  const ontem = somar(iso(new Date()), -1);
  let de = ultimo ? somar(ultimo, 1) : somar(ontem, -6);
  if (de > ontem) de = ontem;
  if (de < somar(ontem, -9)) de = somar(ontem, -9);
  return { de, ate: ontem };
}

export default function RecuperarDias({ rel, aoFechar }) {
  const ultimos = rel.ultimo_dia || {};
  const agentes = Object.keys(ultimos).sort((a, b) => String(ultimos[a] || "").localeCompare(String(ultimos[b] || "")));   // o mais atrasado primeiro
  const [agente, setAgente] = useState(agentes[0] || "");
  const [periodo, setPeriodo] = useState(() => sugestao(ultimos[agentes[0]]));
  const [pedindo, setPedindo] = useState(false), [resposta, setResposta] = useState(null);
  const escolher = (a) => { setAgente(a); setPeriodo(sugestao(ultimos[a])); setResposta(null); };

  async function pedir() {
    setPedindo(true); setResposta(null);
    try {
      const r = await api("/api/mail_analytics/recuperar", { agente, de: periodo.de, ate: periodo.ate });
      setResposta(r.ok ? { ok: true, texto: `Pedido enviado ao PC de ${agente}. Ele roda um dia de cada vez; os números aparecem aqui em até 30 minutos depois de cada dia.` }
        : { ok: false, texto: r.motivo || r.erro || "Não consegui pedir." });
    } catch {
      setResposta({ ok: false, texto: "O Painel deste PC não respondeu." });
    }
    setPedindo(false);
  }

  return (
    <Janela titulo="Recuperar dias do Mail Analytics" sub="Pede ao PC do agente que conte de novo os dias que faltam" aoFechar={aoFechar} largura={520}
      rodape={<><Botao onClick={aoFechar}>Fechar</Botao>
        <Botao tipo="verde" icone="atualizar" desligado={!agente || pedindo || resposta?.ok} onClick={pedir}>{pedindo ? "Pedindo…" : "Recuperar"}</Botao></>}>
      <label className="campo-rot">Agente (o mais atrasado primeiro)</label>
      <Escolha valor={agente} opcoes={agentes.map((a) => [a, `${a} · ${ultimos[a] ? `até ${ultimos[a].slice(8, 10)}/${ultimos[a].slice(5, 7)}` : "sem dados"}`])} aoEscolher={escolher} rotulo="Agente a recuperar" />
      <div className="ma-periodo">
        <label className="campo-rot">Primeiro dia<input type="date" className="campo" value={periodo.de} onChange={(ev) => setPeriodo({ ...periodo, de: ev.target.value })} /></label>
        <label className="campo-rot">Último dia<input type="date" className="campo" value={periodo.ate} onChange={(ev) => setPeriodo({ ...periodo, ate: ev.target.value })} /></label>
      </div>
      <p className="ger-aviso"><Icone nome="alerta" tamanho={14} />O PC dele precisa estar ligado, com o Outlook aberto. E-mail apagado ou movido desde então não é contado.</p>
      {resposta && <p className={resposta.ok ? "resposta" : "esc-erro"} role={resposta.ok ? "status" : "alert"}>{resposta.texto}</p>}
    </Janela>
  );
}
