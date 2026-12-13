// Conferência automática da lista de pendentes (ADR-24): compara o que o hóspede escreveu no formulário com o que o print da reserva diz.
// Só AVISA. Nada aqui impede de abrir, editar ou emitir, e nenhum valor é calculado: só se comparam os que já estão escritos.
import { semAcento } from "../../dados/formulario.js";
import { isoDe, so } from "./regras.js";

const brl = (n) => Number(n).toLocaleString("pt-BR", { style: "currency", currency: "BRL" });
const palavras = (t) => semAcento(t).split(/\s+/).filter((x) => x.length > 1).sort().join(" ");

// -> { estado: "sem_print" | "bate" | "confira", motivos: [frases] }
export function compararComPrint(p, r) {
  if (!r) return { estado: "sem_print", motivos: [] };
  const m = [];
  const docForm = so(p.doc), docPrint = so(r.cpf);
  if (docForm && docPrint && docForm !== docPrint) m.push("O documento do print é outro (pode ser o titular da reserva).");
  if (p.nome && r.nome && palavras(p.nome) !== palavras(r.nome) && !(docForm && docForm === docPrint)) m.push("O nome do print é diferente do formulário.");
  const ci = isoDe(p.checkin), co = isoDe(p.checkout);
  if (ci && r.checkin && ci !== String(r.checkin).slice(0, 10)) m.push("A entrada do print não é a do formulário.");
  if (co && r.checkout && co !== String(r.checkout).slice(0, 10)) m.push("A saída do print não é a do formulário.");
  const total = Number(r.valor_total), escrito = Number(p.valor_num);
  if (escrito > 0 && total > 0 && !(p.partes > 1) && !p.itens?.estacionamento && Math.abs(escrito - total) >= 0.01) {
    m.push(`O hóspede escreveu ${brl(escrito)} e o print mostra ${brl(total)}.`);
  }
  const estPrint = Number(r.valor_estacionamento) > 0;
  if (p.itens?.estacionamento && !estPrint) m.push("Pediu estacionamento, mas o print não mostra estacionamento.");
  if (p.itens && !p.itens.estacionamento && estPrint) m.push("O print tem estacionamento que o formulário não pediu.");
  return { estado: m.length ? "confira" : "bate", motivos: m };
}
