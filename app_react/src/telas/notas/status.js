// Os nomes de situação de uma nota, UM só vocabulário para Pendentes, Emitir e Histórico (ideia tirada da API da Spedy: fila, autorizada,
// recusada, cancelada). Texto e cor vêm daqui; as telas não escrevem esses nomes à mão.
export const STATUS = {
  a_conferir: { texto: "A conferir", tom: "cinza" },
  em_andamento: { texto: "Em andamento", tom: "azul" },
  conferida: { texto: "Conferida", tom: "verde" },
  enviando: { texto: "Enviando", tom: "azul" },
  emitida: { texto: "Emitida", tom: "verde" },
  em_duvida: { texto: "Em dúvida", tom: "ambar" },   // enviada e o governo não respondeu: consultar antes de emitir outra vez
  cancelada: { texto: "Cancelada", tom: "vermelho" },
};

export const rotulo = (chave) => STATUS[chave]?.texto || chave;
export const tom = (chave) => STATUS[chave]?.tom || "cinza";
// O que o NFS-e grava no histórico ("consultar" = sem resposta) -> nome único.
export const doHistorico = (situacao) => (situacao === "consultar" ? "em_duvida" : situacao);
