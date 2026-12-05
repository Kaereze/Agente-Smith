// Envio automático do relatório aos chefes: o botão de ligar e desligar, a última execução em letra pequena e "Ajustar"
// (para quem e a que horas). Só o administrador. Quem envia é o Painel deste PC (precisa ficar ligado).
import { useCallback, useEffect, useState } from "react";
import Botao from "../../componentes/Botao.jsx";
import Escolha from "../../componentes/Escolha.jsx";
import Janela from "../../componentes/Janela.jsx";
import { useAvisos } from "../../componentes/Avisos.jsx";
import { api } from "../../api.js";

const curto = (iso) => (iso ? `${iso.slice(8, 10)}/${iso.slice(5, 7)}` : "");
export function textoDaUltima(u) {
  if (!u) return "Ainda não enviou nenhum automático.";
  return `${curto(u.quando)} ${String(u.quando).slice(11, 16)} · relatório de ${curto(u.dia)} · ${u.texto}`;
}

export default function EnvioAutomatico() {
  const { recado } = useAvisos();
  const [auto, setAuto] = useState(null);
  const [ajustando, setAjustando] = useState(null);   // { para, hora, tema, motivo }
  const ler = useCallback(() => api("/api/relatorio/auto").then((r) => { if (r && !r.erro) setAuto(r); }).catch(() => {}), []);
  useEffect(() => { ler(); const t = setInterval(ler, 60000); return () => clearInterval(t); }, [ler]);
  if (!auto) return null;

  const mudar = async (corpo) => {
    const r = await api("/api/relatorio/auto", corpo).catch(() => ({ ok: false, motivo: "O Painel deste PC não respondeu." }));
    if (r.ok) { setAuto(r); return ""; }
    return r.motivo || r.erro || "Não consegui guardar.";
  };
  const alternar = async () => { const m = await mudar({ ligado: !auto.ligado }); if (m) recado(m, true); };
  const guardar = async () => {
    const m = await mudar({ para: ajustando.para, hora: ajustando.hora, tema: ajustando.tema });
    if (m) setAjustando({ ...ajustando, motivo: m }); else setAjustando(null);
  };

  return (
    <div className="ma-auto">
      <div className="ma-auto-linha">
        <button type="button" role="switch" aria-checked={auto.ligado} className="ma-chave" onClick={alternar}
          title={auto.ligado ? "Desligar o envio automático" : "Ligar o envio automático"}><i /></button>
        <b>Envio automático {auto.ligado ? "ligado" : "desligado"}</b>
        <button type="button" className="ma-auto-ajustar" onClick={() => setAjustando({ para: (auto.para || []).join(", "), hora: auto.hora, tema: auto.tema, motivo: "" })}>Ajustar</button>
      </div>
      <small>{auto.ligado ? `Todo dia a partir das ${auto.hora}, para ${(auto.para || []).length} pessoa(s).` : "Nada sai sozinho."}</small>
      <small className={auto.ultimo && !auto.ultimo.ok ? "ruim" : ""} role="status">{textoDaUltima(auto.ultimo)}</small>
      {ajustando && (
        <Janela titulo="Envio automático do relatório" sub="Relatório do dia anterior, pelo Outlook do PC principal" aoFechar={() => setAjustando(null)} largura={520}
          rodape={<><Botao onClick={() => setAjustando(null)}>Cancelar</Botao><Botao tipo="verde" onClick={guardar}>Guardar</Botao></>}>
          <label className="campo-rot" htmlFor="auto-para">Para (separe com espaço, vírgula ou ponto e vírgula)</label>
          <input id="auto-para" className="campo" value={ajustando.para} onChange={(ev) => setAjustando({ ...ajustando, para: ev.target.value })} data-foco autoComplete="off" spellCheck={false} />
          <div className="ma-periodo">
            <label className="campo-rot">A partir das<input type="time" className="campo" value={ajustando.hora} onChange={(ev) => setAjustando({ ...ajustando, hora: ev.target.value })} /></label>
            <div className="campo-rot">Versão<Escolha valor={ajustando.tema} opcoes={[["claro", "Clara"], ["escuro", "Escura"]]} aoEscolher={(tema) => setAjustando({ ...ajustando, tema })} rotulo="Versão do e-mail" /></div>
          </div>
          <p className="resposta">Só envia com o Mail Analytics dos 5 agentes (no fim de semana, de quem trabalhou). Faltando algum, o relatório fica preso e o Painel avisa na Visão geral.</p>
          {ajustando.motivo && <p className="esc-erro" role="alert">{ajustando.motivo}</p>}
        </Janela>
      )}
    </div>
  );
}
