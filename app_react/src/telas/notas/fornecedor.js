// A nota que o intermediador manda (Decolar, Hotelbeds): o valor escrito na descrição dela vira o valor da nota do hotel, em
// "Despesas de hospedagem". O PDF é lido pelo Painel; o print, pelo mesmo leitor do print da reserva (nada sai da rede local).
// Nada é calculado: sem a frase, o campo não é mexido e o João digita.
import { api } from "../../api.js";
import { lerPrint } from "./ocr.js";
import { guardar, ler, mudar } from "./loja.js";
import { emDemo } from "./demo.js";

export const ehPdf = (nome) => /\.pdf$/i.test(nome || "");
export const ehImagem = (nome) => /\.(png|jpe?g|bmp|webp)$/i.test(nome || "");

const paraBase64 = (arquivo) => new Promise((ok, erro) => {
  const r = new FileReader();
  r.onload = () => ok(String(r.result).split(",")[1] || "");
  r.onerror = erro;
  r.readAsDataURL(arquivo);
});

// { nome, arquivo (Blob) } ou { nome, b64 } -> { ok, valor, trecho, motivo }
export async function lerNotaFornecedor({ nome, arquivo, b64 }) {
  if (emDemo()) return { ok: true, valor: "640,00", trecho: "VALOR A FATURAR: R$ 640,00 (exemplo inventado)", motivo: "" };   // nada é lido na demonstração
  try {
    if (ehPdf(nome)) return await api("/api/nfse/nota_fornecedor", { b64: b64 || await paraBase64(arquivo) });
    const { texto } = await lerPrint(arquivo, () => {});
    return await api("/api/nfse/nota_fornecedor", { texto });
  } catch {
    return { ok: false, valor: "", motivo: "Não consegui ler este arquivo: digite o valor." };
  }
}

// Põe o valor no formulário aberto. Pedido com várias notas não é mexido: cada uma tem o seu valor.
export function reaplicarFornecedor() {
  const e = ler();
  const n = e.notaFornecedor;
  if (!n?.valor || n.chave !== e.ativo || e.secoes.length > 1 || e.emissao?.r?.emitida) return;
  mudar({ form: { ...e.form, valor_despesas: n.valor, inc: { diarias: false, consumo: false, estacionamento: false, despesas: true } },
    conferido: "", resposta: null });
}

export function usarNotaFornecedor(nome, r) {
  if (r.valor) guardar("Valor da nota do intermediador");
  mudar({ notaFornecedor: { chave: ler().ativo, arquivo: nome, valor: r.valor || "", trecho: r.trecho || "", motivo: r.motivo || "" } });
  if (r.valor) { mudar({ etapa: "conferente" }); reaplicarFornecedor(); }
}
