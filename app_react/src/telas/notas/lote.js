// Retomar um lote que parou (prompt, 3.8b regra 6: "tudo ou retoma"). Funções puras, testadas no Node.
// Estados de cada nota no lote: pronta · enviando · emitida · fora · falhou · duvida · nao_enviada.
//   · emitida: nunca é reemitida nem desfeita.
//   · duvida ("não sei se a nota saiu"): NÃO entra na retomada; o João consulta antes (repetir poderia criar nota em duplicidade).
//   · falhou (o governo recusou, com motivo) e nao_enviada (o lote parou antes dela): entram na retomada.

export const retomaveis = (notas) => (notas || []).filter((n) => n.estado === "falhou" || n.estado === "nao_enviada");

// O que fica na janela, como está, quando se retoma: as já emitidas e a que ficou em dúvida.
export const mantidas = (notas) => (notas || []).filter((n) => n.estado === "emitida" || n.estado === "duvida");

// Uma nota que já saiu (ou ficou em dúvida) neste pedido não volta para a fila.
export const jaSaiu = (chave, feitas, duvidosas = []) => (feitas || []).includes(chave) || (duvidosas || []).includes(chave);
