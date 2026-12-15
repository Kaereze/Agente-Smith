// Regras da emissão de NFS-e na tela (13/12/2026). Funções puras, sem tela: o que vai para o projeto de NFS-e (nfse/tela.py),
// o rascunho da descrição e a conferência dos dados. Vieram da tela HTML do projeto e têm de continuar iguais a ela e a
// nfse/dps.py: é o que vira documento fiscal. Testes em testes/test_nfse_regras.py (rodados no Node).
import { cpfValido, cnpjValido } from "../../dados/formulario.js";

export const so = (t) => String(t || "").replace(/\D/g, "");
export const virgula = (n) => Number(n || 0).toLocaleString("pt-BR", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
export const brl = (n) => "R$ " + virgula(n);
export const dataBR = (iso) => (iso ? String(iso).split("-").reverse().join("/") : "");

// "1.234,56", "R$ 13,80", "143.05" -> número; vazio = 0; o que não é número = NaN.
// Ponto seguido de 3 algarismos e sem vírgula ("1.234") é milhar, nunca centavos (a tela antiga lia 1,23).
export function numero(t) {
  const s = String(t || "").trim().replace(/\s|R\$/g, "");
  if (!s) return 0;
  const n = s.includes(",") || /^\d{1,3}(\.\d{3})+$/.test(s) ? s.replace(/\./g, "").replace(",", ".") : s;
  const v = Number(n);
  return Number.isFinite(v) ? v : NaN;
}

// Copiar um CPF/CNPJ da tela leva SÓ os dígitos (CNPJ alfanumérico: mantém as letras, em maiúsculas), sem ponto, traço, barra nem espaço.
export const documentoLimpo = (t) => String(t ?? "").replace(/[.\/\-\s]/g, "").toUpperCase();
export function formatarDoc(v) {
  const d = so(v);
  if (d.length === 11) return d.replace(/(\d{3})(\d{3})(\d{3})(\d{2})/, "$1.$2.$3-$4");
  if (d.length === 14) return d.replace(/(\d{2})(\d{3})(\d{3})(\d{4})(\d{2})/, "$1.$2.$3/$4-$5");
  return v;
}

export function seloDoDoc(v) {
  const d = so(v);
  if (!d) return null;
  if (d.length === 11) return cpfValido(d) ? { ok: true, texto: "CPF confere" } : { ok: false, texto: "CPF com dígito errado" };
  if (d.length === 14) return cnpjValido(d) ? { ok: true, texto: "CNPJ confere" } : { ok: false, texto: "CNPJ com dígito errado" };
  return { ok: false, texto: "Faltam ou sobram números (CPF tem 11, CNPJ tem 14)" };
}

// Datas: a tela mostra "dd/mm/aaaa"; o projeto recebe "aaaa-mm-dd".
export function mascaraData(t) {
  const d = so(t).slice(0, 8);
  return d.length > 4 ? `${d.slice(0, 2)}/${d.slice(2, 4)}/${d.slice(4)}` : d.length > 2 ? `${d.slice(0, 2)}/${d.slice(2)}` : d;
}
export function isoDe(txt) {
  const m = /^(\d{2})\/(\d{2})\/(\d{4})$/.exec(String(txt || ""));
  if (!m) return "";
  const [, d, mes, a] = m;
  const data = new Date(Date.UTC(+a, +mes - 1, +d));
  const existe = data.getUTCFullYear() === +a && data.getUTCMonth() === +mes - 1 && data.getUTCDate() === +d && +a >= 2000;
  return existe ? `${a}-${mes}-${d}` : "";
}
export const dataIncompleta = (txt) => !!String(txt || "") && !isoDe(txt);

export function noites(ci, co) {
  if (!ci || !co) return null;
  return Math.round((new Date(co + "T12:00") - new Date(ci + "T12:00")) / 864e5);
}

export const ITENS = [
  { item: "diarias", campo: "valor_diaria", nome: "Diárias", rotulo: "" },
  { item: "consumo", campo: "valor_consumo", nome: "Consumo", rotulo: "VALOR DO CONSUMO" },
  { item: "estacionamento", campo: "valor_estacionamento", nome: "Estacionamento", rotulo: "VALOR DO ESTACIONAMENTO" },
  { item: "despesas", campo: "valor_despesas", nome: "Despesas de hospedagem", rotulo: "VALOR DAS DESPESAS DE HOSPEDAGEM" },
  { item: "pet", campo: "valor_pet", nome: "Despesas taxa pet", rotulo: "VALOR DAS DESPESAS TAXA PET" },
  { item: "grupo", campo: "valor_grupo", nome: "Despesas do grupo", rotulo: "VALOR DAS DESPESAS DO GRUPO" },
];
const EXTRAS = ITENS.slice(1);

// Estilo de descrição do hotel escolhido ("descricao_estilo" no arquivo dele, em nfse/dps.py: ESTILO_DESPESAS). No Rondonópolis a nota real
// (nº 147) escreve as diárias como "DESPESAS DE HOSPEDAGEM: R$ total", sem "VALOR DA DIARIA". Quem mostra a tela diz qual é o hotel.
export const ESTILO_DESPESAS = "despesas_total";
const ROTULO_DIARIAS = "DESPESAS DE HOSPEDAGEM";
let estilo = "";
export const definirEstilo = (e) => { estilo = String(e || ""); };
const noEstilo = () => estilo === ESTILO_DESPESAS;

export const ENDERECO = ["tomador_cep", "tomador_cmun", "tomador_logradouro", "tomador_numero", "tomador_complemento", "tomador_bairro"];

export const formVazio = () => ({
  referencia: "", tomador_nome: "", tomador_doc: "", estada: "",
  tomador_cep: "", tomador_cmun: "", tomador_logradouro: "", tomador_numero: "", tomador_complemento: "", tomador_bairro: "", municipio: "",
  checkin: "", checkout: "",                 // como digitado: dd/mm/aaaa
  diarias: "", apartamentos: "",
  valor_diaria: "", valor_consumo: "", valor_estacionamento: "", valor_despesas: "", valor_pet: "", valor_grupo: "", valor_total_diarias: "",
  inc: { diarias: true, consumo: true, estacionamento: false, despesas: false, pet: false, grupo: false },
  manual: false, rascunho: "",
  envio_email: "",                           // só quando a nota vai para outro e-mail que não o do pedido (nota dividida); não entra na nota
  parte: "",                                 // "NF2": nota 2 do mesmo pedido (separa a referência de duas notas da mesma pessoa)
});

// Mesma regra de dps.total_das_diarias: diárias divididas com diferença de centavos usam o total da reserva.
export function totalDiarias(diaria, n, aptos, totalReserva) {
  const base = Math.round(diaria * n * aptos * 100) / 100;
  const t = Number(totalReserva);
  if (diaria > 0 && t > 0 && Math.abs(t - base) <= 0.01 * n * aptos + 1e-9) return t;
  return base;
}

// "4 diárias × R$ 250,00" só quando a conta fecha; com centavos ou preços diferentes por noite, o que vale é o total.
export function detalheDasDiarias(c) {
  const quantas = `${c.n} ${c.n === 1 ? "diária" : "diárias"}${c.aptos > 1 ? ` × ${c.aptos} apartamentos` : ""}`;
  const fecha = Math.round(c.diaria * c.n * c.aptos * 100) === Math.round(c.diarias * 100);
  return fecha ? `${quantas} × ${brl(c.diaria)}` : `${quantas}, total da reserva`;
}

// Os números que a tela mostra, calculados como o projeto calcula.
export function contas(f) {
  const ci = isoDe(f.checkin), co = isoDe(f.checkout), pelasDatas = noites(ci, co);
  const n = so(f.diarias) ? Number(so(f.diarias)) : Math.max(pelasDatas || 0, 0);
  const aptos = Math.max(1, Number(so(f.apartamentos)) || 1);
  const val = (campo) => (String(f[campo]).trim() === "" ? 0 : numero(f[campo]));
  const diaria = f.inc.diarias ? val("valor_diaria") : 0;
  const extras = EXTRAS.map(({ item, campo, rotulo }) => [f.inc[item] ? val(campo) : 0, rotulo, f.inc[item]]);
  const valido = !Number.isNaN(diaria) && !extras.some(([v]) => Number.isNaN(v)) && !(diaria > 0 && !n);
  const diarias = valido ? totalDiarias(diaria, n, aptos, f.valor_total_diarias) : 0;
  const total = valido ? Math.round((diarias + extras.reduce((a, [v]) => a + v, 0)) * 100) / 100 : 0;
  return { ci, co, pelasDatas, n, aptos, diaria, extras, valido, diarias, total };
}

// Mesmo formato de dps.linhas_hospedagem: uma linha por informação; a descrição da nota é a mesma coisa numa linha só.
export function linhasDaNota({ ci, co, n, aptos, diaria, diarias, extras }) {
  const linhas = [];
  if (ci) linhas.push(`DATA DE CHECK-IN : ${dataBR(ci)}`);
  if (co) linhas.push(`DATA DE CHECK-OUT : ${dataBR(co)}`);
  if (n > 0) {
    const qtd = `QUANTIDADE DE DIÁRIAS : ${n}` + (aptos > 1 ? ` (${aptos} APT)` : "");
    if (noEstilo()) {                                              // nota real do Rondonópolis: o total das diárias vai como despesas
      linhas.push(qtd);
      if (diarias > 0) linhas.push(`${ROTULO_DIARIAS}: R$ ${virgula(diarias)}`);
    } else {
      linhas.push(qtd + (diaria > 0 ? ` VALOR DA DIARIA: R$ ${virgula(diaria)}` : ""));
    }
  }
  extras.forEach(([v, rotulo, marcado]) => { if (v > 0) linhas.push(`${rotulo}: R$ ${virgula(v)}`); else if (marcado) linhas.push(`${rotulo}:`); });
  return linhas;
}

const limpas = (texto) => String(texto || "").split("\n").map((l) => l.trim()).filter(Boolean);
export const descricaoDoRascunho = (texto) => limpas(texto).join(" ");

// Rascunho escrito à mão: os valores e as caixinhas continuam mandando nas linhas dos itens; o resto do texto fica como está.
// Devolve null quando não sobrou nada (volta a ser montado pelos campos).
export function aplicarNoRascunho(rascunho, linhas, diaria, extras, diarias = 0) {
  const L = limpas(rascunho);
  if (!L.length) return null;
  const achar = (re) => L.findIndex((l) => re.test(l));
  const qtd = achar(/^QUANTIDADE DE DI[ÁA]RIAS/i);
  if (qtd >= 0) {
    L[qtd] = L[qtd].replace(/\s*VALOR DA DIARIA\s*:.*$/i, "") + (!noEstilo() && diaria > 0 ? ` VALOR DA DIARIA: R$ ${virgula(diaria)}` : "");
  } else {
    const nova = linhas.find((l) => l.startsWith("QUANTIDADE DE DIÁRIAS"));
    if (nova) { let p = 0; L.forEach((l, i) => { if (/^DATA DE CHECK/i.test(l)) p = i + 1; }); L.splice(p, 0, nova); }
  }
  if (noEstilo()) {                                                 // a linha das despesas é o valor das diárias
    const i = achar(new RegExp("^" + ROTULO_DIARIAS + "\\s*:", "i")), nova = `${ROTULO_DIARIAS}: R$ ${virgula(diarias)}`;
    if (!(diarias > 0)) { if (i >= 0) L.splice(i, 1); }
    else if (i >= 0) { const m = L[i].match(/(\d[\d.,]*)/); if ((m ? numero(m[1]) : 0) !== diarias) L[i] = nova; }
    else { const q = achar(/^QUANTIDADE DE DI[ÁA]RIAS/i); L.splice(q >= 0 ? q + 1 : L.length, 0, nova); }
  }
  extras.forEach(([v, rotulo, marcado], k) => {
    const i = achar(new RegExp("^" + rotulo + "\\s*:", "i"));
    const nova = `${rotulo}:` + (v > 0 ? ` R$ ${virgula(v)}` : "");
    if (!marcado) { if (i >= 0) L.splice(i, 1); return; }
    if (i >= 0) {                                                   // já existe: só troca se o valor do campo for outro
      const m = L[i].match(/(\d[\d.,]*)/);
      if ((m ? numero(m[1]) : 0) !== v) L[i] = nova;
      return;
    }
    const depois = extras.slice(k + 1).map(([, r]) => achar(new RegExp("^" + r + "\\s*:", "i"))).filter((x) => x >= 0);
    L.splice(depois.length ? Math.min(...depois) : L.length, 0, nova);
  });
  return L.join("\n");
}

// Depois de mudar um campo: com o rascunho à mão, acerta as linhas dos itens.
export function aposMudarCampo(f) {
  if (!f.manual) return f;
  const c = contas(f);
  if (!c.valido) return f;
  const novo = aplicarNoRascunho(f.rascunho, linhasDaNota(c), c.diaria, c.extras, c.diarias);
  return novo === null ? { ...f, manual: false, rascunho: "" } : { ...f, rascunho: novo };
}

// Todo valor do rascunho leva "R$": quem digita só o número depois de "VALOR ...:" ganha o "R$ " na hora, sem o cursor pular.
export function garantirCifrao(texto, cursor) {
  let delta = 0;
  const novo = texto.replace(/(VALOR [A-ZÀ-Ú ]+?\s*:)[ \t]*(?=\d)/gi, (m, rotulo, off) => {
    const subst = rotulo + " R$ ";
    if (off + m.length <= cursor) delta += subst.length - m.length;
    return subst;
  });
  return { texto: novo, cursor: cursor + delta };
}

// O que foi digitado no rascunho vira valor nos campos (o total acompanha). Linha apagada = item desmarcado.
export function doRascunho(f, texto) {
  const g = { ...f, inc: { ...f.inc }, rascunho: texto, manual: true };
  EXTRAS.forEach(({ item, campo, rotulo }) => {
    const m = texto.match(new RegExp(rotulo + "\\s*:\\s*(?:R\\$\\s*)?(\\d[\\d.,]*)?", "i"));
    g.inc[item] = !!m;
    if (m) g[campo] = m[1] || "";
  });
  if (noEstilo()) {                                                 // "DESPESAS DE HOSPEDAGEM: R$ total" = o total das diárias
    const m = texto.match(new RegExp("^[ \\t]*" + ROTULO_DIARIAS + "[ \\t]*:[ \\t]*(?:R\\$[ \\t]*)?(\\d[\\d.,]*)?", "im"));
    g.inc.diarias = !!m;
    if (m) {
      const c = contas(f), total = m[1] ? numero(m[1]) : 0, vezes = c.n * c.aptos;
      if (total > 0 && vezes > 0) { g.valor_diaria = virgula(Math.round((total / vezes) * 100) / 100); g.valor_total_diarias = total.toFixed(2); }
      else { g.valor_diaria = m[1] || ""; g.valor_total_diarias = ""; }
    }
  }
  return g;
}

export const textoDoRascunho = (f) => {
  if (f.manual) return f.rascunho;
  const c = contas(f);
  return c.valido && (c.ci || c.co || c.n > 0 || c.total > 0) ? linhasDaNota(c).join("\n") : "";   // nada preenchido: vazio
};

const dinheiroParaEnvio = (t) => {
  const v = numero(t);
  return String(t).trim() === "" ? "" : Number.isNaN(v) ? t : v.toFixed(2);
};

// Taxa pet e despesas do grupo: o programa de emissão só conhece quatro itens. O valor delas vai somado no campo das despesas e a
// descrição vai escrita por extenso, cada uma na sua linha (a mesma que a tela mostra), então a nota sai igual à prévia.
const NAS_DESPESAS = ["valor_pet", "valor_grupo"];
function juntarNasDespesas(f, corpo) {
  const novos = NAS_DESPESAS.map((c) => corpo[c]);
  NAS_DESPESAS.forEach((c) => { delete corpo[c]; });
  if (!novos.some(Boolean)) return;
  const partes = [corpo.valor_despesas, ...novos].filter(Boolean);
  const errado = partes.find((v) => Number.isNaN(Number(v)));   // valor que não dá para entender segue como está: a conferência recusa
  corpo.valor_despesas = errado ?? (partes.reduce((a, v) => a + Math.round(Number(v) * 100), 0) / 100).toFixed(2);
  if (!f.manual) {
    const c = contas(f);
    corpo.descricao_manual = descricaoDoRascunho(linhasDaNota({ ...c, extras: c.extras.filter(([v]) => v > 0) }).join("\n"));
  }
}

// Exatamente os campos que nfse/tela.py lê (CAMPOS_FORMULARIO) + a referência, que dá nome ao arquivo.
export function corpoDaNota(f) {
  const corpo = {
    tomador_doc: f.tomador_doc, tomador_nome: f.tomador_nome,
    ...Object.fromEntries(ENDERECO.map((c) => [c, f[c]])),
    checkin: isoDe(f.checkin), checkout: isoDe(f.checkout),
    diarias: so(f.diarias) || "auto", apartamentos: so(f.apartamentos),
    valor_total_diarias: f.inc.diarias ? f.valor_total_diarias : "",
    descricao_manual: f.manual ? descricaoDoRascunho(f.rascunho) : "",
  };
  ITENS.forEach(({ item, campo }) => { corpo[campo] = f.inc[item] ? dinheiroParaEnvio(f[campo]) : ""; });
  juntarNasDespesas(f, corpo);
  if (!so(corpo.tomador_cep)) ENDERECO.forEach((c) => { corpo[c] = ""; });
  corpo.referencia = f.referencia;
  return corpo;
}

export const emailValido = (t) => /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(String(t || "").trim());

export const temAlgo = (f) => !!(f.tomador_doc || f.tomador_nome || f.checkin || f.checkout || (f.manual && f.rascunho.trim())
  || ITENS.some(({ item, campo }) => f.inc[item] && String(f[campo]).trim() && numero(f[campo]) !== 0));

// A resposta de /api/ler_reserva nos campos (mesmo preenchimento da tela do projeto).
export function daReserva(anterior, r) {
  const cpf = so(r.cpf);
  const mesmoHospede = cpf && cpf === so(anterior.tomador_doc);
  const f = {
    ...formVazio(),
    ...(mesmoHospede ? Object.fromEntries([...ENDERECO, "municipio"].map((c) => [c, anterior[c]])) : {}),   // endereço é da pessoa
    referencia: r.referencia || "", estada: so(r.estada || ""), tomador_nome: String(r.nome || "").trim().toUpperCase(), tomador_doc: formatarDoc(r.cpf || ""),
    checkin: dataBR(r.checkin || ""), checkout: dataBR(r.checkout || ""), diarias: so(r.diarias || ""), apartamentos: String(r.apartamentos || 1),
    valor_diaria: r.valor_diaria ? virgula(r.valor_diaria) : "", valor_consumo: virgula(r.valor_consumo || 0),
    valor_estacionamento: virgula(r.valor_estacionamento || 0), valor_despesas: virgula(r.valor_despesas || 0),
    valor_total_diarias: r.valor_total_diarias || "",
    inc: { diarias: !!r.valor_diaria, consumo: Number(r.valor_consumo) > 0, estacionamento: Number(r.valor_estacionamento) > 0, despesas: Number(r.valor_despesas) > 0 },
  };
  return f;
}

// "NOME - Nº DA ESTADA" não vai na nota: é o nome do arquivo e o que evita emitir a mesma reserva duas vezes.
// O nº da estada que foi confirmado vem junto da referência ("NOME - 410159 - NF1"): é a parte só de números.
export const estadaDaReferencia = (ref) => String(ref || "").split(" - ").map((p) => p.trim()).find((p) => /^\d{3,12}$/.test(p)) || "";
export const referenciaDe = (nome, estada, parte = "") => [String(nome || "").trim().toUpperCase(), so(estada), parte].filter(Boolean).join(" - ");

// Empresa (CNPJ, 14 letras ou números) sai sempre com endereço (pedido do João); para pessoa (CPF) ele é opcional.
// A frase é a mesma que o projeto de NFS-e devolve (nfse/tela.py), para não aparecer duas vezes.
export const ehCnpj = (doc) => String(doc || "").replace(/[^0-9A-Za-z]/g, "").length === 14;
export const ENDERECO_DE_CNPJ = "tomador com CNPJ: o endereço é obrigatório (CEP, rua, número e bairro)";
export const faltaEndereco = (f) => so(f.tomador_cep).length !== 8 || !so(f.tomador_cmun) || !String(f.tomador_logradouro).trim()
  || !String(f.tomador_numero).trim() || !String(f.tomador_bairro).trim();

// O "Conferir" vale para a nota como ela está: mudou qualquer dado dela, pede conferir de novo.
const CAMPOS_DA_NOTA = ["tomador_nome", "tomador_doc", "estada", ...ENDERECO, "checkin", "checkout", "diarias", "apartamentos",
  "inc", ...ITENS.map((i) => i.campo), "manual", "rascunho"];
export const marcaDaNota = (f) => JSON.stringify(CAMPOS_DA_NOTA.map((c) => f[c]));

// Cadastro da empresa na Receita (a BrasilAPI e a Minha Receita respondem no mesmo formato).
export function empresaDaReceita(j) {
  const limpa = (v, max) => String(v ?? "").replace(/\s+/g, " ").trim().slice(0, max);
  const tipo = limpa(j.descricao_tipo_de_logradouro, 30), rua = limpa(j.logradouro, 255);
  const comTipo = tipo && !new RegExp(`\\b${tipo}\\b`, "i").test(rua) ? `${tipo} ${rua}` : rua;
  const numero = limpa(j.numero, 60), cep = so(j.cep), cmun = so(j.codigo_municipio_ibge);
  return {
    nome: limpa(j.razao_social, 300).toUpperCase(),
    situacao: limpa(j.descricao_situacao_cadastral, 40).toUpperCase(),
    endereco: {
      tomador_cep: cep.length === 8 ? `${cep.slice(0, 5)}-${cep.slice(5)}` : "",
      tomador_logradouro: comTipo.slice(0, 255),
      tomador_numero: /^s\.?\/?n\.?$/i.test(numero) ? "S/N" : numero,
      tomador_complemento: limpa(j.complemento, 156),
      tomador_bairro: limpa(j.bairro, 60),
      tomador_cmun: cmun.length === 7 ? cmun : "",
      municipio: j.municipio && j.uf ? `${limpa(j.municipio, 60)} / ${limpa(j.uf, 2)}` : "",
    },
  };
}
export const preencherEmpresa = (f, e) => ({
  ...f, tomador_nome: e.nome, referencia: referenciaDe(e.nome, f.estada, f.parte), ...(e.endereco.tomador_cep ? e.endereco : {}),
});
// Tira só o que ainda está igual ao que a Receita preencheu.
export function tirarEmpresa(f, e) {
  const g = { ...f };
  if (g.tomador_nome === e.nome) { g.tomador_nome = ""; g.referencia = referenciaDe("", g.estada, g.parte); }
  if (e.endereco.tomador_cep && g.tomador_cep === e.endereco.tomador_cep) Object.keys(e.endereco).forEach((c) => { g[c] = ""; });
  return g;
}

// ---------------------------------------------------------------- conferência dos dados
const centavos = (v) => Math.round(Number(v) * 100);
const quando = (iso) => (iso ? `${dataBR(iso.slice(0, 10))}` : "");
export const valorDaNota = (n) => Number(String(n.valor || "").replace(/\./g, "").replace(",", "."));

// Notas já emitidas que se parecem com a que está na tela. Sem documento não há como comparar.
export function parecidas(f, total, historico) {
  const doc = so(f.tomador_doc);
  if (!doc) return [];
  const checkin = f.checkin && isoDe(f.checkin) ? `DATA DE CHECK-IN : ${f.checkin}` : "";
  const achados = [];
  for (const n of historico || []) {
    if (n.situacao === "cancelada" || so(n.documento) !== doc) continue;
    if (n.situacao === "consultar") achados.push({ nota: n, por: "consultar" });
    else if (total > 0 && centavos(valorDaNota(n)) === centavos(total)) achados.push({ nota: n, por: "valor" });
    else if (checkin && (n.descricao || "").includes(checkin)) achados.push({ nota: n, por: "checkin" });
  }
  return achados;
}

// Lista do que a pessoa olha antes de emitir. tom: erro (o projeto não deixa emitir) · grave · aviso · ok.
// O Painel se atualiza sozinho; o projeto de NFS-e (que lê o print e monta a nota) não vem junto. Um projeto antigo não manda
// "ultima_nota" nos dados do hotel: aí a leitura é a antiga, que pode somar o ISS, e a tela avisa antes de emitir.
export const PROJETO_ANTIGO = "O projeto de NFS-e deste computador está desatualizado: a leitura do print é a antiga e pode somar o ISS. Atualize antes de emitir.";

// O CNPJ de quem emitiu está dentro do Id da DPS e da chave de acesso: vale também para as notas antigas.
export const cnpjDaNota = (n) => (n.id_dps ? n.id_dps.slice(11, 25) : String(n.chave || "").slice(9, 23));
export const hotelDe = (n, hoteis) => hoteis.find((h) => so(h.prestador_cnpj) === cnpjDaNota(n));

export function conferencia({ form: f, leitura, historico, resposta, hoje, empresa, base, grupo }) {
  const c = contas(f), itens = [];
  const por = (tom, texto) => itens.push({ tom, texto });
  if (base && !("ultima_nota" in base)) por("grave", PROJETO_ANTIGO);

  if (resposta) {
    [...(resposta.problemas || []), ...(resposta.erros_xsd || []).map((e) => "Esquema oficial: " + e), ...(resposta.erro ? [resposta.erro] : [])]
      .forEach((t) => por("erro", t));
  }
  if (grupo && grupo.diferenca !== 0) {   // várias notas do mesmo pedido: a soma tem que fechar com o total da reserva
    const brlc = (c) => brl(Math.abs(c) / 100);
    por("grave", `As notas deste pedido somam ${brlc(grupo.soma)} e a reserva tem ${brlc(grupo.total)}: ${grupo.diferenca > 0 ? "faltam" : "sobram"} ${brlc(grupo.diferenca)}. Confira se o hóspede pediu só uma parte.`);
  }
  if (ehCnpj(f.tomador_doc) && faltaEndereco(f)) por("erro", ENDERECO_DE_CNPJ);
  const situacao = empresa?.doc === so(f.tomador_doc) ? empresa.dados?.situacao : "";
  if (situacao && situacao !== "ATIVA") por("grave", `Na Receita, este CNPJ está como ${situacao}: confira antes de emitir.`);
  if (dataIncompleta(f.checkin)) por("erro", "A data de check-in está incompleta ou não existe.");
  if (dataIncompleta(f.checkout)) por("erro", "A data de check-out está incompleta ou não existe.");

  for (const { nota, por: motivo } of parecidas(f, c.total, historico)) {
    const qual = `DPS ${nota.n_dps}, de ${quando(nota.emitida_em)}`;
    if (motivo === "consultar") por("grave", `Há um envio sem resposta do governo para este documento (${qual}). Consulte antes de emitir de novo.`);
    else if (motivo === "valor") por("grave", `Já existe nota para este documento com o mesmo valor (${qual}).`);
    else por("grave", `Já existe nota para este documento com o mesmo check-in (${qual}).`);
  }

  const lida = leitura || null;          // um print novo ou "Próxima reserva" trocam a leitura junto com os campos
  if (lida?.alerta_pagamento) por("grave", "Pagamento: " + lida.alerta_pagamento);

  if (c.ci && c.co && c.co <= c.ci) por("aviso", "O check-out não é depois do check-in.");
  if (c.co && hoje && c.co > hoje) por("aviso", `A estadia ainda não terminou: check-out em ${dataBR(c.co)}.`);
  if (so(f.diarias) && c.pelasDatas > 0 && Number(so(f.diarias)) !== c.pelasDatas) {
    por("aviso", `Você informou ${so(f.diarias)} diária(s), mas as datas dão ${c.pelasDatas} noite(s).`);
  }
  if (f.inc.diarias && !String(f.valor_diaria).trim() && (c.ci || so(f.diarias))) por("aviso", "Diárias marcadas, mas sem o valor da diária.");
  if (temAlgo(f) && !so(f.tomador_doc) && !f.tomador_nome.trim()) por("aviso", "A nota vai sair sem identificar o hóspede (sem CPF/CNPJ).");

  if (lida) {
    const mudou = [];
    if (lida.cpf && so(f.tomador_doc) !== so(lida.cpf)) mudou.push("CPF");
    if (lida.checkin && c.ci !== lida.checkin) mudou.push("check-in");
    if (lida.checkout && c.co !== lida.checkout) mudou.push("check-out");
    if (lida.valor_diaria && centavos(numero(f.valor_diaria)) !== centavos(lida.valor_diaria)) mudou.push("valor da diária");
    if (mudou.length) por("aviso", `Diferente do que foi lido no print: ${mudou.join(", ")}.`);
    const daReservaTotal = Number(lida.valor_total);
    if (c.valido && daReservaTotal > 0 && c.total > 0) {
      const parte = ITENS.some(({ item, campo }) => !f.inc[item] && (campo === "valor_diaria" ? Number(lida.valor_diaria) : Number(lida[campo])) > 0);
      if (centavos(c.total) === centavos(daReservaTotal)) por("ok", `O total bate com a reserva lida: ${brl(c.total)}.`);
      else if (parte) por("aviso", `A nota leva só uma parte da reserva: ${brl(c.total)} de ${brl(daReservaTotal)}.`);
      else por("aviso", `O total da nota (${brl(c.total)}) é diferente do total lido na reserva (${brl(daReservaTotal)}).`);
    }
  }

  if (f.manual) {
    const escrita = /DATA DE CHECK-IN\s*:\s*(\d{2}\/\d{2}\/\d{4})/i.exec(f.rascunho);
    if (escrita && c.ci && isoDe(escrita[1]) !== c.ci) por("aviso", `A descrição diz check-in ${escrita[1]}, e o campo diz ${f.checkin}.`);
    else por("aviso", "A descrição foi escrita à mão: datas e diárias ficam como você escreveu.");
  }

  (resposta?.avisos || []).forEach((t) => por("aviso", t));
  if (lida) {
    (lida.avisos || []).filter((t) => t !== lida.alerta_pagamento).forEach((t) => por("aviso", "Na leitura: " + t + "."));
    (lida.conferido || []).forEach((t) => por("ok", t));
    // cruza a nota com o que foi pago (o alerta de pagamento incompleto ou ausente já vem da leitura)
    const pago = Number(lida.pagamento);
    if (!lida.alerta_pagamento && pago > 0 && c.valido && centavos(c.total) > centavos(pago)) {
      por("grave", `A nota (${brl(c.total)}) passa do pagamento lançado na reserva (${brl(pago)}).`);
    }
  }

  const ordem = { erro: 0, grave: 1, aviso: 2, ok: 3 };
  const frase = (t) => t.charAt(0).toUpperCase() + t.slice(1).replace(/\.\.$/, ".");
  const unicos = new Map(itens.map((x) => [frase(x.texto), x.tom]));
  return [...unicos].map(([texto, tom]) => ({ tom, texto })).sort((a, b) => ordem[a.tom] - ordem[b.tom]);
}
