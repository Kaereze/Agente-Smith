// O que está na tela de emissão fica aqui, fora do componente: trocar de aba do Painel não apaga a reserva nem perde a
// resposta de uma emissão em andamento. Só na memória (nada vai para o disco); "Sair do certificado" limpa.
import { useSyncExternalStore } from "react";
import { formVazio } from "./regras.js";

const inicial = () => ({
  aba: "pendentes",  // "pendentes" (os pedidos do formulário), "emitir" ou "historico"
  etapa: "reserva",    // "reserva" (o print) ou "conferente" (dados + prévia da nota)
  conferido: "",       // retrato da nota quando ele tocou em Conferir (mudou um dado, pede de novo)
  empresa: null,       // { doc, estado, dados }: o CNPJ consultado na Receita
  form: formVazio(),
  leitura: null,       // resposta de /api/ler_reserva
  print: null,         // { url, arquivo, lendo, etapa, progresso, confianca, texto, erro }
  resposta: null,      // { chave, r }: conferência do que está em "chave"
  emissao: null,       // { chave, enviando, r }
  emitidas: [],        // referências emitidas desde que o Painel abriu
  historico: null,
  erroHistorico: "",
  pendentes: null,     // pedidos do formulário do Cecomtur ainda sem NF (/api/nfse/pendentes)
  erroPendentes: "",
  infoPendentes: { sem_pedido: 0, emails: 0 },   // da Caixa de Entrada: e-mails do formulário vistos e os que não achei na planilha
  novas: [],           // chaves que chegaram agora: a linha brilha um instante
  ativo: "",           // chave do pedido que está na tela de emissão
  pedido: null,        // o pedido inteiro (o que o hóspede escreveu no formulário), para a dica no conferente
  prontas: {},         // chave -> { form, marca }: conferidas por ele (a linha fica verde)
  feitas: [],          // chaves já emitidas desde que o Painel abriu (somem da lista)
  emitirAoPronto: false,  // "Emitir" da linha: abre a confirmação assim que a nota estiver pronta
});

let estado = inicial();
const ouvintes = new Set();
export const ler = () => estado;
export function mudar(parte) {
  estado = { ...estado, ...(typeof parte === "function" ? parte(estado) : parte) };
  ouvintes.forEach((f) => f());
}
const assinar = (f) => { ouvintes.add(f); return () => ouvintes.delete(f); };
export const useLoja = () => useSyncExternalStore(assinar, ler);
export function limpar(tudo = false) {
  if (estado.print?.url) URL.revokeObjectURL(estado.print.url);
  const { emitidas, historico, erroHistorico, pendentes, erroPendentes, infoPendentes, novas, prontas, feitas } = estado;
  estado = tudo ? inicial() : { ...inicial(), aba: estado.aba, emitidas, historico, erroHistorico, pendentes, erroPendentes, infoPendentes, novas, prontas, feitas };
  ouvintes.forEach((f) => f());
}
