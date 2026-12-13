// Ações usadas na emissão e no histórico.
import { api } from "../../api.js";
import { pedir } from "./conversa.js";
import { ler, mudar } from "./loja.js";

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
export async function carregarPendentes() {
  try {
    const r = await api("/api/nfse/pendentes", {});
    if (!r?.ok) { mudar({ erroPendentes: r?.motivo || "Não consegui ler os pendentes." }); return; }
    const antes = ler().pendentes;
    const vistas = new Set((antes || []).map((p) => p.chave));
    const novas = antes ? r.pendentes.filter((p) => !vistas.has(p.chave)).map((p) => p.chave) : [];
    mudar((e) => ({ pendentes: r.pendentes, erroPendentes: "", infoPendentes: { sem_pedido: r.sem_pedido || 0, emails: r.emails ?? r.pendentes.length }, novas: novas.length ? [...new Set([...e.novas, ...novas])] : e.novas }));
  } catch {
    mudar({ erroPendentes: "O Painel deste PC não respondeu." });
  }
}

// Solicitações por e-mail (fora o formulário): o Painel lê o texto no PC dono do e-mail, então só sob pedido do João.
export async function carregarSolicitacoes() {
  if (ler().lendoSolicitacoes) return;
  mudar({ lendoSolicitacoes: true, erroSolicitacoes: "" });
  try {
    const r = await api("/api/nfse/solicitacoes", {});
    if (!r?.ok) { mudar({ lendoSolicitacoes: false, erroSolicitacoes: r?.motivo || "Não consegui ler as solicitações." }); return; }
    mudar({ lendoSolicitacoes: false, solicitacoes: { lista: r.solicitacoes, falhas: r.falhas || 0, candidatos: r.candidatos || 0 } });
  } catch {
    mudar({ lendoSolicitacoes: false, erroSolicitacoes: "O Painel deste PC não respondeu." });
  }
}

// A janela do Painel não abre outra janela: o Painel manda o Windows abrir o PDF; se o arquivo está em outro PC, baixa.
// O PDF sai com o nome "NF 3110 - TITULAR DA RESERVA - ESTADA" (pedido do João): o nome é guardado quando a nota sai.
export async function guardarNome(chave, titular, estada) {
  try { await api("/api/nfse/guardar_nome", { chave, titular, estada }); } catch { /* o PDF continua com o nome do governo */ }
}

// "Baixar": o Painel pede o PDF da nota e salva com o nome "NF 3110 - TITULAR DA RESERVA - ESTADA" (nome guardado quando a nota sai).
export async function baixarPdf(chave, recado, nomePadrao = "") {
  let nome = nomePadrao;
  try { nome = (await api("/api/nfse/nome_da_nota", { chave }))?.nome || nomePadrao; } catch { /* usa o nome padrão */ }
  const arquivo = `${(nome || `NFSe_${chave}`).replace(/[\\/:*?"<>|]/g, " ")}.pdf`;
  try {
    const r = await fetch(`/nfse/nota/${chave}.pdf`, { credentials: "same-origin" });
    if (!r.ok) throw new Error(String(r.status));
    const url = URL.createObjectURL(await r.blob());
    const a = document.createElement("a");
    a.href = url;
    a.download = arquivo;
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 10000);
    recado(`Baixando: ${arquivo}`);
  } catch {
    recado("Não consegui baixar o PDF agora. A tela de emissão está ligada?", true);
  }
}

export async function copiar(texto, aviso, recado) {
  try { await navigator.clipboard.writeText(texto); recado(aviso); } catch { recado("Não consegui copiar", true); }
}
