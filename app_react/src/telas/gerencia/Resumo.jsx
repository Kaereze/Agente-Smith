// Gerência, aba Resumo: o relatório que o gerente lê em 1 minuto (o mesmo de antes, agora numa peça própria).
import Conta from "../../componentes/Conta.jsx";
import { Barra } from "../../componentes/Graficos.jsx";
import { Pergunta, ComoLer } from "../../componentes/Bloco.jsx";
import { dataBR, variacao } from "../../dados/gerencia.js";

const METRICAS = [["pedidos", "Pedidos pelo formulário"], ["recebidos", "E-mails recebidos"], ["enviados", "E-mails enviados"],
                  ["nfs", "NF emitidas"], ["subst_canc", "Substituídas ou canceladas"], ["ligacoes", "Ligações"]];

export default function Resumo({ rel, tipo, ligado }) {
  const total = rel.total || {}, antes = rel.total_anterior || {};
  const agentes = Object.entries(rel.por_agente || {}).map(([nome, v]) => ({ nome, ...v })).sort((a, b) => (b.pedidos || 0) - (a.pedidos || 0));
  const hoteis = (rel.hoteis || []).slice(0, 8);
  const maxHotel = Math.max(1, ...hoteis.map((h) => h.recebidos || 0));
  const nomePeriodo = tipo === "mes" ? "mês" : tipo === "dia" ? "dia" : "semana";
  return (
    <div className="ger-grade">
      <section className="bloco vidro entra ger-numeros-bloco">
        <Pergunta assunto={`${dataBR(rel.ini)} a ${dataBR(rel.ate || rel.fim)}`}>Como foi o {nomePeriodo}, comparado com o anterior?</Pergunta>
        <div className="ger-numeros">
          {METRICAS.map(([k, nome]) => {
            const v = variacao(total[k] || 0, antes[k] || 0);
            return (
              <div key={k} className="ger-numero">
                <small>{nome}</small><b><Conta valor={total[k] || 0} /></b>
                <span className="ger-var">{v ? `${v.texto} contra ${dataBR(rel.ini_anterior)} a ${dataBR(rel.fim_anterior)}` : "sem período anterior para comparar"}</span>
              </div>
            );
          })}
        </div>
        <ComoLer>{tipo === "dia" ? "O dia é comparado com o mesmo dia da semana passada (segunda contra segunda), para não comparar dia útil com fim de semana." : "O período anterior é cortado no mesmo dia (ex.: 1 a 27 deste mês contra 1 a 27 do mês passado), para a comparação ser justa."}</ComoLer>
      </section>

      <section className="bloco vidro entra" style={{ "--i": 1 }}>
        <Pergunta assunto="Equipe">Quanto cada agente fez?</Pergunta>
        {agentes.length === 0 && <p className="resposta">Ainda não há números por agente neste período.</p>}
        <div className="ger-agentes">
          {agentes.map((a) => (
            <div key={a.nome} className="ger-agente">
              <span className="capsula-avatar">{a.nome.slice(0, 1)}</span>
              <b>{a.nome}</b>
              <span>{a.pedidos || 0} pedidos · {a.nfs || 0} NF · {a.enviados || 0} e-mails enviados</span>
            </div>
          ))}
        </div>
      </section>

      <section className="bloco vidro entra" style={{ "--i": 2 }}>
        <Pergunta assunto="Hotéis">Quais hotéis mais receberam e-mails de NF?</Pergunta>
        {hoteis.length === 0 && <p className="resposta">Ainda não há números por hotel neste período.</p>}
        {hoteis.length > 0 && <ComoLer>Cada barra são os e-mails que chegaram ao hotel no período (Mail Analytics). Passe o mouse no número para ver as NF emitidas.</ComoLer>}
        {hoteis.map((h, i) => (
          <div key={h.hotel + i} className="ger-hotel"><span>{h.hotel}</span><Barra parte={h.recebidos || 0} todo={maxHotel} ligado={ligado} /><b title={`${h.nfs || 0} NF emitidas`}>{h.recebidos || 0}</b></div>
        ))}
      </section>
    </div>
  );
}
