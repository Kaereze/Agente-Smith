// O seletor de período da Gerência: Dia, Semana ou Mês e as setas para o anterior e o próximo. Uma peça só para as duas abas.
// deslocamento = quantos períodos para trás (0 = o atual, 1 = o anterior), como o servidor conta. Antes de 02/12/2026 a seta
// "anterior" somava para o lado errado e abria o mês que vem, sempre vazio.
import { AbasPilula } from "./Bloco.jsx";
import { BotaoRedondo } from "./Botao.jsx";

export default function SeletorPeriodo({ tipo, aoMudarTipo, deslocamento, aoMudarDeslocamento }) {
  const nome = tipo === "mes" ? "mês" : tipo === "dia" ? "dia" : "semana";
  return (
    <>
      <AbasPilula rotulo="Período" valor={tipo} aoEscolher={aoMudarTipo} opcoes={[["dia", "Dia"], ["semana", "Semana"], ["mes", "Mês"]]} />
      <BotaoRedondo icone="esquerda" titulo={`${nome} anterior`} onClick={() => aoMudarDeslocamento(deslocamento + 1)} />
      <BotaoRedondo icone="direita" titulo={`Próximo ${nome}`} desligado={deslocamento <= (tipo === "dia" ? 1 : 0)} onClick={() => aoMudarDeslocamento(deslocamento - 1)} />
    </>
  );
}
