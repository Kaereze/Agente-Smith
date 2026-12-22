// O que está na tela de emissão fica aqui, fora do componente: trocar de aba do Painel não apaga a reserva nem perde a
// resposta de uma emissão em andamento. Só na memória (nada vai para o disco); "Sair do certificado" limpa.
import { useSyncExternalStore } from "react";
import { formVazio } from "./regras.js";
import { agendador, restaurar } from "./persistencia.js";

// O pedido da Caixa de entrada já diz de qual hotel é (sem marca = Cecomtur); a escolha na tela vale para a nota preenchida à mão.
export const hotelDaTela = (e) => (e.ativo ? e.pedido?.hotel_id || "cecomtur" : e.hotel);
// Os dados do hotel escolhido por cima dos do projeto. "hoteis" só vem de um projeto de NFS-e que atende mais de um.
export function baseDoHotel(base, id) {
  const h = (base.hoteis || []).find((x) => x.id === id);
  if (!h) return base;
  return id === "cecomtur" ? { ...base, nome: h.nome } : { ...base, ...h };
}

// Filtros da lista de pendentes. Ficam na memória (não no disco): voltar da conferência encontra a lista como estava; abrir o Painel mostra tudo.
export const SEM_FILTRO = { busca: "", situacao: "todas", agente: "", regiao: "" };

const inicial = () => ({
  aba: "pendentes",  // "pendentes" (os pedidos do formulário), "emitir" ou "historico"
  etapa: "reserva",    // "reserva" (o print) ou "conferente" (dados + prévia da nota)
  conferido: "",       // retrato da nota quando ele tocou em Conferir (mudou um dado, pede de novo)
  empresa: null,       // { doc, estado, dados }: o CNPJ consultado na Receita
  form: formVazio(),
  hotel: "cecomtur",  // de qual hotel é a nota preenchida à mão (ver hotelDaTela)
  hotelLista: "",      // hotel escolhido na lateral dos Pendentes ("" = todos); não vai para o disco
  filtros: { ...SEM_FILTRO, novoPrimeiro: false },   // novoPrimeiro: a ordem da lista (o padrão é o mais antigo primeiro)
  ultimo: "",          // chave do último pedido aberto: ao voltar, a lista para nele
  leitura: null,       // resposta de /api/ler_reserva
  print: null,         // { url, arquivo, lendo, etapa, progresso, confianca, texto, erro }
  resposta: null,      // { chave, r }: conferência do que está em "chave"
  emissao: null,       // { chave, enviando, r }
  emitidas: [],        // referências emitidas desde que o Painel abriu
  historico: null,
  erroHistorico: "",
  pendentes: null,     // pedidos do formulário do Cecomtur ainda sem NF (/api/nfse/pendentes)
  erroPendentes: "",
  falhasLista: 0,      // leituras seguidas que falharam (a tela tenta de novo cada vez mais devagar)
  lidaEm: 0,           // hora (ms) da última leitura boa da lista de pedidos
  lendoLista: false,   // uma leitura está em andamento
  infoPendentes: { sem_pedido: 0, emails: 0, por_hotel: null },   // da Caixa de Entrada: e-mails do formulário vistos e os que não achei na planilha
  novas: [],           // chaves que chegaram agora: a linha brilha um instante
  ativo: "",           // chave do pedido que está na tela de emissão
  secoes: [],          // as notas do pedido (NF 1 → NF 2 …); a aberta está em form/conferido/emissao (ver secoes.js)
  secao: 0,
  pedido: null,        // o pedido inteiro (o que o hóspede escreveu no formulário), para a dica no conferente
  duvidosas: [],       // notas em que o governo não respondeu ("não sei se saiu"): não voltam para a fila de emitir até ele consultar e liberar
  prontas: {},         // chave -> { form, marca }: conferidas por ele (a linha fica verde)
  rascunhos: {},       // chave -> { form, leitura, conferido }: o que ele já tinha feito quando tocou em Voltar (reabrir continua dali)
  leituras: {},        // o que o print de cada pedido disse (por pedido): a lista compara com o formulário sem abrir o pedido
  solicitacoes: null,  // e-mails do Cecomtur que pedem nota (fora o formulário), lidos sob pedido (null = ainda não leu)
  erroSolicitacoes: "",
  lendoSolicitacoes: false,
  escondidas: [],      // pedidos excluídos da Caixa de entrada: somem da lista na hora (com 10 s de Desfazer)
  feitas: [],          // chaves já emitidas desde que o Painel abriu (somem da lista)
  notaFornecedor: null,  // { chave, arquivo, valor, trecho, motivo, lendo }: a nota da Decolar/Hotelbeds anexada
  emitirAoPronto: false,  // "Emitir" da linha: abre a confirmação assim que a nota estiver pronta
});

const armazem = (() => { try { return window.localStorage; } catch { return null; } })();
// Reabrir o Painel (ou F5) devolve o que já estava conferido; o print (imagem) não volta, o resto sim.
let estado = armazem ? { ...inicial(), ...restaurar(armazem) } : inicial();
const ouvintes = new Set();
const gravador = armazem ? agendador(armazem, () => estado) : null;
if (gravador && typeof window !== "undefined") window.addEventListener("pagehide", () => gravador.agora());
export const ler = () => estado;
export function mudar(parte) {
  estado = { ...estado, ...(typeof parte === "function" ? parte(estado) : parte) };
  gravador?.pedir();
  ouvintes.forEach((f) => f());
}
const assinar = (f) => { ouvintes.add(f); return () => ouvintes.delete(f); };
export const useLoja = () => useSyncExternalStore(assinar, ler);
// Ctrl+Z na emissão: guarda um retrato da reserva antes de uma mudança grande (apagar, trocar de pedido, ler outro print,
// marcar Conferido, ligar ou desligar um item). Nota já emitida nunca entra aqui: o que saiu do computador não volta.
const historia = [];
export function guardar(rotulo) {
  const e = estado;
  if (e.emissao?.enviando || e.emissao?.r?.emitida) return;
  historia.push({ rotulo, hotel: e.hotel, aba: e.aba, etapa: e.etapa, form: e.form, conferido: e.conferido, empresa: e.empresa, leitura: e.leitura,
    resposta: e.resposta, ativo: e.ativo, pedido: e.pedido, secoes: e.secoes, secao: e.secao });
  if (historia.length > 15) historia.shift();
}
export function desfazerUltima() {
  if (estado.emissao?.enviando) return "";
  const h = historia.pop();
  if (!h) return "";
  const { rotulo, ...retrato } = h;
  estado = { ...estado, ...retrato, emissao: null, emitirAoPronto: false };
  ouvintes.forEach((f) => f());
  return rotulo;
}
export function esquecerHistoria() { historia.length = 0; }

export function limpar(tudo = false) {
  if (estado.print?.url) URL.revokeObjectURL(estado.print.url);
  if (tudo) esquecerHistoria();
  const { hotel, hotelLista, filtros, ultimo, emitidas, historico, erroHistorico, pendentes, erroPendentes, infoPendentes, novas, prontas, feitas, rascunhos, escondidas, leituras, solicitacoes, duvidosas } = estado;
  estado = tudo ? { ...inicial(), prontas, rascunhos, leituras, feitas, escondidas, duvidosas } : { ...inicial(), hotel, hotelLista, filtros, ultimo, aba: estado.aba, emitidas, historico, erroHistorico, pendentes, erroPendentes, infoPendentes, novas, prontas, feitas, rascunhos, escondidas, leituras, solicitacoes, duvidosas };
  ouvintes.forEach((f) => f());
}
