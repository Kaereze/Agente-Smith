// Ações usadas na emissão e no histórico.
import { api } from "../../api.js";
import { pedir } from "./conversa.js";
import { ler, mudar } from "./loja.js";
import { emDemo, pendentesDemo } from "./demo.js";

export async function carregarHistorico() {
  try {
    const r = await pedir("api/historico");
    mudar({ historico: r.notas || [], erroHistorico: "" });
  } catch (e) {
    mudar({ erroHistorico: e.status === 404
      ? "O projeto de NFS-e deste PC ainda não entrega o histórico: atualize-o e entre de novo."
      : "Não consegui ler o histórico." });
  }
}

// Pedidos do formulário do Cecomtur sem NF (vêm da planilha, que o Painel já copia). Quem chegou desde a última vez brilha.
// Os outros hotéis do projeto de NFS-e (com caixa de e-mail), para os pendentes deles virem junto. A tela de Notas avisa quais são.
let outrosHoteis = [];
export function definirHoteis(hoteis) {
  outrosHoteis = (hoteis || []).filter((h) => h.id !== "cecomtur" && h.email).map((h) => ({ id: h.id, caixa: h.email, nome: h.nome }));
}

// Para telas fora de Notas fiscais (o e-mail aberto): pergunta os hotéis à tela de emissão, se ela estiver ligada.
let pedindoHoteis = null;
export function carregarHoteis() {
  if (outrosHoteis.length) return Promise.resolve(outrosHoteis);
  pedindoHoteis ||= (async () => {
    try {
      const sessao = await api("/api/nfse/sessao", {});
      if (sessao?.ok) {
        const r = await fetch("/nfse/api/base", { cache: "no-store", credentials: "same-origin" });
        if (r.ok) definirHoteis((await r.json()).hoteis);
      }
    } catch { /* tela desligada: fica só o Cecomtur */ }
    pedindoHoteis = null;
    return outrosHoteis;
  })();
  return pedindoHoteis;
}

// Uma leitura por vez e no máximo 45 s de espera: se o Painel travar ou a rede cair, a lista que já está na tela continua lá
// (com o aviso "sem resposta") e a tela tenta de novo sozinha, em vez de ficar esperando para sempre.
const ESPERA_MAXIMA_MS = 45000;
let lendoPendentes = null;
export function carregarPendentes() {
  lendoPendentes ||= (async () => {
    mudar({ lendoLista: true });
    try {
      if (emDemo()) {   // demonstração: hóspedes inventados, nada vem da planilha nem do Outlook
        const p = pendentesDemo();
        mudar({ pendentes: p, erroPendentes: "", falhasLista: 0, lidaEm: Date.now(), infoPendentes: { sem_pedido: 0, emails: p.length, por_hotel: null } });
        return;
      }
      const espera = new Promise((_, falha) => setTimeout(() => falha(new Error("demorou")), ESPERA_MAXIMA_MS));
      const r = await Promise.race([api("/api/nfse/pendentes", { hoteis: outrosHoteis }), espera]);
      if (!r?.ok) { mudar((e) => ({ erroPendentes: r?.motivo || "Não consegui ler os pendentes.", falhasLista: e.falhasLista + 1 })); return; }
      const antes = ler().pendentes;
      const vistas = new Set((antes || []).map((p) => p.chave));
      const novas = antes ? r.pendentes.filter((p) => !vistas.has(p.chave)).map((p) => p.chave) : [];
      mudar((e) => ({ pendentes: r.pendentes, erroPendentes: "", falhasLista: 0, lidaEm: Date.now(), infoPendentes: { sem_pedido: r.sem_pedido || 0, emails: r.emails ?? r.pendentes.length, por_hotel: r.por_hotel || null }, novas: novas.length ? [...new Set([...e.novas, ...novas])] : e.novas }));
    } catch (erro) {
      const demorou = erro?.message === "demorou";
      mudar((e) => ({ erroPendentes: demorou ? "O Painel está demorando para responder." : "O Painel deste PC não respondeu.", falhasLista: e.falhasLista + 1 }));
    } finally {
      mudar({ lendoLista: false });
      lendoPendentes = null;
    }
  })();
  return lendoPendentes;
}

// Solicitações por e-mail (fora o formulário): o Painel lê o texto no PC dono do e-mail, então só sob pedido do João.
export async function carregarSolicitacoes() {
  if (ler().lendoSolicitacoes) return;
  mudar({ lendoSolicitacoes: true, erroSolicitacoes: "" });
  try {
    const r = await api("/api/nfse/solicitacoes", { hoteis: outrosHoteis });
    if (!r?.ok) { mudar({ lendoSolicitacoes: false, erroSolicitacoes: r?.motivo || "Não consegui ler as solicitações." }); return; }
    mudar({ lendoSolicitacoes: false, solicitacoes: { lista: r.solicitacoes, falhas: r.falhas || 0, candidatos: r.candidatos || 0 } });
  } catch {
    mudar({ lendoSolicitacoes: false, erroSolicitacoes: "O Painel deste PC não respondeu." });
  }
}

// A janela do Painel não abre outra janela: o Painel manda o Windows abrir o PDF; se o arquivo está em outro PC, baixa.
// O PDF sai com o nome "NF 3110 - TITULAR DA RESERVA - ESTADA" (pedido do João): o nome é guardado quando a nota sai.
export async function guardarNome(chave, titular, estada, envio) {
  try { await api("/api/nfse/guardar_nome", { chave, titular, estada, envio }); } catch { /* o PDF continua com o nome do governo */ }
}

// "Baixar": o próprio Painel pega o PDF e salva na pasta do agente no Dropbox, com o nome "NF 3110 - TITULAR DA RESERVA - ESTADA".
export async function baixarPdf(chave, recado, nomePadrao = "") {
  try {
    const r = await api("/api/nfse/baixar", { chave, nome: nomePadrao });
    if (r?.ok) recado(`Salvo na sua pasta: ${String(r.caminho).split(/[\\/]/).pop()}${r.copiado ? ". Já está copiado: é só dar Ctrl+V para anexar." : ""}`);
    else recado(r?.motivo || "Não consegui salvar o PDF agora.", true);
  } catch {
    recado("Não consegui salvar o PDF agora. O Painel está ligado?", true);
  }
}

export async function copiar(texto, aviso, recado) {
  try { await navigator.clipboard.writeText(texto); recado(aviso); return true; } catch { recado("Não consegui copiar", true); return false; }
}
