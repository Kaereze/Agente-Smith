// A espera de uma tela, uma peça só para todas (Visão geral, Caixa de entrada, Robô): uma barra em pedaços, um por tarefa,
// cada um com a sua cor, e a lista do que já chegou. Só mostra o que aconteceu de verdade (o pedido respondeu ou não):
// nada de porcentagem inventada. Passou de 15 s, diz há quanto tempo espera.
import { useEffect, useState } from "react";
import Icone from "./Icone.jsx";
import "./CarregandoTela.css";

// carga = { desde, conectado, estado, central, correio } (dados/usePainel.js)
export const TAREFAS = [
  ["conectado", "Painel deste PC", "verde"],
  ["estado", "Pedidos, PCs e robô", "azul"],
  ["central", "Planilha central", "ambar"],
  ["correio", "E-mails das caixas", "creme"],
];
const DEMOROU_SEGUNDOS = 15;

export default function CarregandoTela({ titulo = "Carregando o Painel", carga, classe = "principal vidro" }) {
  const [agora, setAgora] = useState(Date.now());
  useEffect(() => { const t = setInterval(() => setAgora(Date.now()), 1000); return () => clearInterval(t); }, []);
  const segundos = Math.max(0, Math.round((agora - (carga?.desde || agora)) / 1000));
  const prontas = TAREFAS.filter(([k]) => carga?.[k]).length;
  return (
    <main className={`${classe} carga`}>
      <div className="carga-quadro vidro entra" role="status" aria-label={`${titulo}: ${prontas} de ${TAREFAS.length} tarefas prontas`}>
        <h3>{titulo}</h3>
        <div className="carga-barra" role="progressbar" aria-valuemin={0} aria-valuemax={TAREFAS.length} aria-valuenow={prontas}>
          {TAREFAS.map(([k, , cor]) => <i key={k} className={`${cor}${carga?.[k] ? " pronta" : " indo"}`} />)}
        </div>
        <ul>
          {TAREFAS.map(([k, nome, cor]) => (
            <li key={k} className={`${cor}${carga?.[k] ? " pronta" : ""}`}>
              <span className="carga-marca">{carga?.[k] && <Icone nome="check" tamanho={12} />}</span>
              <span>{nome}</span><small>{carga?.[k] ? "pronto" : "lendo…"}</small>
            </li>
          ))}
        </ul>
        {segundos >= DEMOROU_SEGUNDOS && <p className="carga-demora">Está demorando mais que o normal: {segundos} s. O Painel continua lendo.</p>}
      </div>
    </main>
  );
}
