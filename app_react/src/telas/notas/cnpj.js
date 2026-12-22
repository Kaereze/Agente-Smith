// Empresa pelo CNPJ: nome e endereço dos dados abertos da Receita Federal (BrasilAPI; se ela falhar, Minha Receita).
// Grátis e sem chave. Só o número do CNPJ sai do computador: CPF e nome de hóspede nunca são enviados (ADR-20).
import { useEffect } from "react";
import { cnpjValido } from "../../dados/formulario.js";
import { so, aposMudarCampo, empresaDaReceita, preencherEmpresa, tirarEmpresa } from "./regras.js";
import { ler, mudar, useLoja } from "./loja.js";
import { emDemo, empresaDemo } from "./demo.js";

const FONTES = ["https://brasilapi.com.br/api/cnpj/v1/", "https://minhareceita.org/"];
const escrever = (muda) => mudar((e) => ({ form: aposMudarCampo(muda(e.form)) }));

async function consultar(cnpj) {
  if (emDemo()) return { estado: "ok", dados: empresaDaReceita(empresaDemo(cnpj)) };   // demonstração: nada sai do Painel
  let semResposta = false;
  for (const fonte of FONTES) {
    try {
      const r = await fetch(fonte + cnpj, { referrerPolicy: "no-referrer", signal: AbortSignal.timeout(8000) });
      if (r.status === 400 || r.status === 404) continue;          // esta fonte não tem o CNPJ
      if (!r.ok) { semResposta = true; continue; }
      const dados = empresaDaReceita(await r.json());
      if (dados.nome) return { estado: "ok", dados };
    } catch { semResposta = true; }
  }
  return { estado: semResposta ? "falhou" : "nao" };
}

export async function buscarEmpresa(cnpj) {
  const pedido = { doc: cnpj, estado: "buscando" };
  mudar({ empresa: pedido });
  const r = await consultar(cnpj);
  if (ler().empresa !== pedido) return;          // no meio do caminho apagou, trocou o documento ou leu outro print
  mudar({ empresa: { doc: cnpj, ...r } });
  if (r.estado === "ok") escrever((f) => preencherEmpresa(f, r.dados));
}

// Busca sozinha quando o documento vira um CNPJ válido (digitado ou lido do print), uma vez só: o que for corrigido à mão fica.
export function useCadastroDaEmpresa() {
  const { form: f, empresa } = useLoja();
  const doc = so(f.tomador_doc);
  useEffect(() => {
    const antes = ler().empresa;
    if (antes && antes.doc !== doc) {             // trocou o documento: o que veio da Receita era de outra empresa
      if (antes.dados) escrever((a) => tirarEmpresa(a, antes.dados));
      mudar({ empresa: null });
    }
    if (doc.length === 14 && cnpjValido(doc) && ler().empresa?.doc !== doc) buscarEmpresa(doc);
  }, [doc, !empresa]);   // eslint-disable-line react-hooks/exhaustive-deps
  return empresa?.doc === doc ? empresa : null;
}
