// Puxar o Mail Analytics de quem está atrasado (João, 05/12/2026): um botão só e a etiqueta de cada agente.
// Só o administrador. Cada agente recebe os dias que faltam até ontem (no máximo 10). O PC precisa estar ligado, com o Outlook aberto.
import { useCallback, useEffect, useState } from "react";
import { dataBR } from "../../dados/gerencia.js";
import { api } from "../../api.js";

const OLHAR_MS = 10000, MAX_DIAS = 10;
const iso = (d) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
const somar = (texto, dias) => { const d = new Date(`${texto}T12:00:00`); d.setDate(d.getDate() + dias); return iso(d); };

// do dia seguinte ao último gravado até ontem; sem nada gravado, só ontem
function diasQueFaltam(ultimo, ontem) {
  const primeiro = somar(ontem, 1 - MAX_DIAS);
  const de = !ultimo ? ontem : somar(ultimo, 1);
  return { de: de < primeiro ? primeiro : de, ate: ontem };
}

export function usePuxar(rel, admin) {
  const ontem = somar(iso(new Date()), -1);
  const gravado = rel.ultimo_dia || {};
  const [pcs, setPcs] = useState({}), [pedindo, setPedindo] = useState(false), [aviso, setAviso] = useState("");

  const olhar = useCallback(() => api("/api/mail_analytics/controle").then((j) => setPcs(j.agentes || {})).catch(() => {}), []);
  useEffect(() => {
    if (!admin) return undefined;
    olhar();
    const t = setInterval(olhar, OLHAR_MS);
    return () => clearInterval(t);
  }, [admin, olhar]);

  const andando = (a) => ["esperando", "rodando"].includes(pcs[a]?.pedido?.situacao);
  const falta = (a) => !gravado[a] || gravado[a] < ontem;
  const atrasados = Object.keys(gravado).filter((a) => falta(a) && !andando(a));

  async function puxar(agentes) {
    setPedindo(true); setAviso("");
    const foram = [], naoForam = [];
    for (const a of agentes) {
      try {
        const r = await api("/api/mail_analytics/recuperar", { agentes: [a], ...diasQueFaltam(gravado[a], ontem) });
        if (r.ok) foram.push(a);
        else naoForam.push(`${a} (${r.falhas?.[0]?.motivo || r.motivo || r.erro || "não consegui pedir"})`);
      } catch {
        naoForam.push(`${a} (o Painel não respondeu)`);
      }
    }
    setAviso([foram.length && `Pedido enviado a ${foram.join(", ")}.`, naoForam.length && `Não enviado: ${naoForam.join(", ")}.`].filter(Boolean).join(" "));
    await olhar();
    setPedindo(false);
  }

  // o que a etiqueta do agente ganha: o texto do pedido em andamento ou que deu errado
  const nota = (a) => {
    const p = pcs[a]?.pedido;
    if (andando(a)) return { texto: "puxando…", dica: p.texto };
    if (p && falta(a) && p.situacao !== "feito") return { texto: "não puxou", dica: `Pedido de ${dataBR(p.de)}: ${p.texto}` };
    return null;
  };

  return { atrasados, pedindo, aviso, puxar, nota };
}
