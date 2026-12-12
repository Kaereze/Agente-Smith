// Ações usadas na emissão e no histórico.
import { api } from "../../api.js";
import { pedir } from "./conversa.js";
import { mudar } from "./loja.js";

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

// A janela do Painel não abre outra janela: o Painel manda o Windows abrir o PDF; se o arquivo está em outro PC, baixa.
export async function abrirPdf(chave, recado) {
  let r = null;
  try { r = await api("/api/nfse/abrir_pdf", { chave }); } catch { /* cai no baixar */ }
  if (r?.ok) { recado("Abrindo o PDF…"); return; }
  const a = document.createElement("a");
  a.href = `/nfse/nota/${chave}.pdf`;
  a.download = `NFSe_${chave}.pdf`;
  a.click();
}

export async function copiar(texto, aviso, recado) {
  try { await navigator.clipboard.writeText(texto); recado(aviso); } catch { recado("Não consegui copiar", true); }
}
