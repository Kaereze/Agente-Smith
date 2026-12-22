// A nota como ela vai: lida do próprio XML (a DPS) que o projeto de NFS-e monta na conferência, que é o que será assinado e
// enviado. Enquanto a conferência não passa, a mesma folha é montada pelos campos e marcada como rascunho.
import { detalheDasDiarias, ITENS, brl, contas, descricaoDoRascunho, numero, so, textoDoRascunho } from "./regras.js";

const desfaz = (t) => t.replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&quot;/g, '"').replace(/&apos;|&#x27;/g, "'").replace(/&amp;/g, "&");
export const dentro = (xml, nome) => (new RegExp(`<${nome}(?:\\s[^>]*)?>([\\s\\S]*?)</${nome}>`).exec(xml || "") || ["", ""])[1];
export const campo = (xml, nome) => desfaz(dentro(xml, nome));

export function modeloDaNota(xml) {
  const prest = dentro(xml, "prest"), toma = dentro(xml, "toma"), end = dentro(toma, "end");
  return {
    numero: campo(xml, "nDPS"), serie: campo(xml, "serie"), competencia: campo(xml, "dCompet"),
    prestador: { doc: campo(prest, "CNPJ"), fone: campo(prest, "fone"), im: campo(prest, "IM") },
    tomador: toma ? {
      doc: campo(toma, "CPF") || campo(toma, "CNPJ"), nome: campo(toma, "xNome"),
      endereco: end ? { cep: campo(end, "CEP"), cmun: campo(end, "cMun"), rua: campo(end, "xLgr"), numero: campo(end, "nro"),
        complemento: campo(end, "xCpl"), bairro: campo(end, "xBairro") } : null,
    } : null,
    codigo: campo(xml, "cTribNac"), nbs: campo(xml, "cNBS"), descricao: campo(xml, "xDescServ"),
    valor: Number(campo(xml, "vServ")),
    tributos: [campo(xml, "pTotTribFed"), campo(xml, "pTotTribEst"), campo(xml, "pTotTribMun")],
    simples: campo(xml, "pTotTribSN"),
  };
}

export function modeloDoForm(f, base) {
  const c = contas(f);
  return {
    numero: "", serie: base.serie, competencia: "",
    prestador: { doc: base.prestador_cnpj, fone: base.prestador_fone, im: "" },
    tomador: f.tomador_doc.trim() || f.tomador_nome.trim() ? {
      doc: f.tomador_doc, nome: f.tomador_nome.trim(),
      endereco: so(f.tomador_cep) ? { cep: so(f.tomador_cep), cmun: f.tomador_cmun, rua: f.tomador_logradouro, numero: f.tomador_numero,
        complemento: f.tomador_complemento, bairro: f.tomador_bairro } : null,
    } : null,
    codigo: base.cod_trib_nac, nbs: base.nbs, descricao: descricaoDoRascunho(textoDoRascunho(f)),
    valor: c.valido && c.total > 0 ? c.total : NaN,
    tributos: (base.p_tot_trib || []).map((v) => (v === null || v === undefined ? "" : String(v))),
    simples: base.p_tot_trib_sn || "",
  };
}

// De onde vem o valor: o que entra e o que fica de fora. Na nota oficial vão só o total e a descrição.
export function composicao(f) {
  const c = contas(f);
  return ITENS.map(({ item, campo: nomeDoCampo, nome }, i) => {
    const valor = !c.valido ? 0 : item === "diarias" ? c.diarias : c.extras[i - 1][0];
    const entra = !!f.inc[item] && valor > 0;
    const detalhe = entra && item === "diarias" ? detalheDasDiarias(c) : "";
    return { item, nome, entra, valor, detalhe, escrito: numero(f[nomeDoCampo]) };
  });
}

export const codigoDoServico = (c) => (/^\d{6}$/.test(c) ? `${c.slice(0, 2)}.${c.slice(2, 4)}.${c.slice(4)}` : c);
export const nbsPontuado = (n) => (/^\d{9}$/.test(n) ? `${n[0]}.${n.slice(1, 5)}.${n.slice(5, 7)}.${n.slice(7)}` : n);
export const telefone = (t) => { const d = so(t); return d.length === 10 || d.length === 11 ? `(${d.slice(0, 2)}) ${d.slice(2, -4)}-${d.slice(-4)}` : t; };
export const cepPontuado = (c) => (so(c).length === 8 ? `${so(c).slice(0, 5)}-${so(c).slice(5)}` : c);
