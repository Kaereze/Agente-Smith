// Conversa com o projeto de NFS-e pela ponte do Painel (/nfse/...). O código da tela (X-Tela-Token) só existe com o
// certificado ligado e vai em todo pedido; emitir e ler o histórico exigem ele.
import { emDemo } from "./demo.js";
import { respostaDemo } from "./demoNota.js";

let codigo = "";
export const usarCodigo = (c) => { codigo = c || ""; };

export class TelaDesligada extends Error {}

async function falar(caminho, corpo) {
  const r = await fetch("/nfse/" + caminho, {
    method: corpo ? "POST" : "GET", cache: "no-store", credentials: "same-origin",
    headers: { ...(corpo ? { "Content-Type": "application/json" } : {}), ...(codigo ? { "X-Tela-Token": codigo } : {}) },
    body: corpo ? JSON.stringify(corpo) : undefined,
  });
  let j = null;
  try { j = await r.json(); } catch { /* resposta sem JSON */ }
  return { status: r.status, corpo: j };
}

// Leitura, conferência e histórico: nada é enviado ao governo, então dá para tentar de novo sem risco.
export async function pedir(caminho, corpo) {
  if (emDemo()) return respostaDemo(caminho, corpo);   // demonstração: nada sai do Painel
  const { status, corpo: j } = await falar(caminho, corpo);
  if (status === 403 || status === 503) throw new TelaDesligada(j?.erro || "A tela de emissão não está ligada.");
  if (status !== 200 || !j) {
    const erro = new Error(j?.erro || "A tela de emissão respondeu de um jeito que não entendi.");
    erro.status = status;
    throw erro;
  }
  return j;
}

// Emitir: só se acredita numa resposta que diz se a nota saiu. Qualquer outra coisa é "não sei", nunca "não saiu".
export async function emitir(corpo) {
  if (emDemo()) return { emitida: false, erro: "Demonstração: nada é emitido." };
  const naoSei = "Não consegui falar com a tela (o programa foi fechado?). NÃO sei se a nota saiu: consulte antes de tentar de novo.";
  try {
    const { status, corpo: j } = await falar("api/emitir", corpo);
    if (j && typeof j.emitida === "boolean") return j;
    if (status === 403) return { emitida: false, erro: "Não enviei: a tela reiniciou. Entre com o certificado de novo." };
    return { emitida: false, erro: naoSei, relatorio: j?.erro || "" };
  } catch {
    return { emitida: false, erro: naoSei };
  }
}
