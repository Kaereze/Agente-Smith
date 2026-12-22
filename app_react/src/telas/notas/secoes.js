// Pedidos com mais de uma nota (ADR-23). Cada nota do pedido é uma "seção": NF 1 → NF 2 → ...
//   · Nota dividida entre N hóspedes: N seções, cada uma com *Despesas de hospedagem* (o João digita nome e CPF de cada hóspede e usa
//     "Dividir o total da reserva"). Se o hóspede também marcou estacionamento, vira UMA NOTA EXTRA para o titular, só com o estacionamento.
//   · Diária separada do estacionamento (pedido na descrição, ou botão manual): 2 notas para a mesma pessoa e o mesmo documento:
//     a 1 só com as diárias (e consumo, se pedido) e a 2 só com o estacionamento. Sem despesas de hospedagem.
// A tela continua trabalhando com UM formulário (o da seção aberta, em loja.form/conferido/emissao/resposta/empresa); as outras
// seções ficam guardadas em loja.secoes e trocam de lugar com a aberta (irParaSecao).
import { ENDERECO, contas, daReserva, emailValido, estadaDaReferencia, formVazio, formatarDoc, isoDe, noites, referenciaDe, so, temAlgo, virgula } from "./regras.js";

export const chaveSecao = (chave, i) => `${chave}#${i}`;
const dinheiro = (n) => Number(n).toLocaleString("pt-BR", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const SO = (item) => ({ diarias: item === "diarias", consumo: item === "consumo", estacionamento: item === "estacionamento", despesas: item === "despesas", pet: false, grupo: false });
const VALORES = ["valor_diaria", "valor_consumo", "valor_estacionamento", "valor_despesas", "valor_pet", "valor_grupo", "valor_total_diarias"];

// Os itens que ele marcou no formulário já vêm marcados. O valor que ele escreveu só entra quando não há dúvida de onde vai.
export function incDoPedido(p) {
  return p.itens ? { diarias: p.itens.diarias, consumo: p.itens.consumo, estacionamento: p.itens.estacionamento, despesas: false } : null;
}
export function formDoPedido(p) {
  const base = { ...formVazio(), tomador_nome: String(p.nome || "").trim().toUpperCase(), tomador_doc: formatarDoc(p.doc || ""),
    tomador_cep: p.cep || "", checkin: p.checkin || "", checkout: p.checkout || "" };
  const inc = incDoPedido(p);
  if (!inc) return base;
  const f = { ...base, inc };
  const escolhidos = ["diarias", "consumo", "estacionamento"].filter((i) => inc[i]);
  if (p.valor_num && escolhidos.length === 1) {
    if (escolhidos[0] === "estacionamento") f.valor_estacionamento = dinheiro(p.valor_num);
    else if (escolhidos[0] === "consumo") f.valor_consumo = dinheiro(p.valor_num);
    else if (noites(isoDe(p.checkin), isoDe(p.checkout)) === 1) f.valor_diaria = dinheiro(p.valor_num);
  }
  return f;
}

const semValores = (f) => Object.fromEntries(VALORES.map((c) => [c, ""]));
const dosTomador = (f) => ({ tomador_nome: f.tomador_nome, tomador_doc: f.tomador_doc, tomador_cep: f.tomador_cep });

// Uma solicitação lida de e-mail vira um "pedido" como os do formulário (a mesma tela de conferência).
export function pedidoDaSolicitacao(s) {
  const um = s.pessoas[0] || {};
  const dia = String(s.recebido || "").slice(0, 10);
  return { chave: s.chave, origem: "email", hotel_id: s.hotel_id, hotel_nome: s.hotel_nome, email: s.email || "", nome: s.pessoas.length > 1 ? um.nome : (um.nome || s.titular), doc: um.doc || "", cep: "", checkin: s.checkin, checkout: s.checkout,
    partes: s.pessoas.length > 1 ? s.pessoas.length : 1, itens: null, pessoas: s.pessoas.length > 1 ? s.pessoas : null, estada: s.estada || "", titular: s.titular || "", doc_titular: s.doc_titular || "",
    valor_informado: s.valor_total ? `R$ ${s.valor_total}` : "", valor_num: 0, data: dia, carimbo: s.recebido || "", na_caixa: s.na_caixa };
}

// Nota que não veio de e-mail (o hóspede ligou e a nota sai na hora): o mesmo conferente, com tudo vazio.
export const novoPedidoManual = () => ({ chave: `manual:${Date.now()}`, origem: "manual", nome: "", doc: "", cep: "", checkin: "", checkout: "", partes: 1, itens: null,
  data: new Date().toLocaleDateString("sv-SE"), carimbo: `${new Date().toLocaleDateString("sv-SE")} ${new Date().toTimeString().slice(0, 5)}` });

// Nome que vai no arquivo da nota: o HÓSPEDE DA RESERVA, como está no print (quadro "Hóspede"); senão o que o formulário/e-mail diz;
// senão quem recebe a nota. O tomador pode ser outra pessoa, e o arquivo não leva o nome dele.
export const titularDaNota = (form, leitura, pedido) => String(leitura?.hospede || leitura?.nome || pedido?.titular || form?.tomador_nome || "").trim();

// Para quem a nota vai depois (aba Enviar): o e-mail INFORMADO no pedido (formulário ou escrito na mensagem), nunca o do remetente;
// e o e-mail do pedido que está na caixa, para responder nele.
export function envioDoPedido(p) {
  const m = p?.na_caixa?.emails?.[0];
  return { para: p?.email || "", email_id: m?.id || "", conta: m?.caixa || "" };
}

// Para quem vai o PDF desta nota. O e-mail do pedido, salvo quando esta nota tem OUTRO e-mail escrito (tomador diferente):
// aí vai um e-mail novo para ele, sem responder à conversa do pedido (a resposta ao e-mail original leva as outras notas).
export function envioDaNota(p, form) {
  const base = envioDoPedido(p);
  const outro = String(form?.envio_email || "").trim().toLowerCase();
  if (!emailValido(outro) || outro === String(base.para || "").trim().toLowerCase()) return base;
  return { para: outro, email_id: "", conta: base.conta };
}

export function contarSecoes(p) {
  const n = Math.max(1, Number(p.partes) || 1);
  if (n > 1) return n + (p.itens?.estacionamento ? 1 : 0);
  return p.separar_estacionamento ? 2 : 1;
}

const nova = (rotulo, tipo, form, extra = {}) => ({ rotulo, tipo, titular: true, form, conferido: "", emissao: null, resposta: null, empresa: null, ...extra });

// As seções de um pedido recém-aberto.
export function criarSecoes(p) {
  const base = { ...formDoPedido(p), ...(p.estada ? { estada: so(p.estada) } : {}) };
  if (p.estada && !base.referencia) base.referencia = referenciaDe(base.tomador_nome, base.estada);
  const n = Math.max(1, Number(p.partes) || 1);
  if (n > 1) {
    const lista = [];
    for (let i = 1; i <= n; i += 1) {
      const f = i === 1 ? { ...base } : { ...formVazio(), checkin: base.checkin, checkout: base.checkout, estada: base.estada };
      const q = p.pessoas?.[i - 1];   // e-mail com "NF 1 … NF 2 …": cada nota já vem com o nome, o documento e o valor que a pessoa escreveu
      const quem = q ? { tomador_nome: String(q.nome || "").trim().toUpperCase(), tomador_doc: formatarDoc(q.doc || ""), valor_despesas: q.valor || "" } : {};
      lista.push(nova(`NF ${i}`, "dividida", { ...f, ...semValores(f), ...quem, inc: SO("despesas"), parte: `NF${i}` }, { titular: i === 1 }));
    }
    if (p.itens?.estacionamento) {
      const f = { ...base, ...semValores(base), inc: SO("estacionamento"), parte: `NF${n + 1}` };
      lista.push(nova(`NF ${n + 1} · Estacionamento do titular`, "estacionamento", f));
    }
    return lista;
  }
  if (p.separar_estacionamento) return separar(nova("NF 1", "unica", base));
  return [nova("NF 1", "unica", base)];
}

// 1 nota -> 2 notas (diárias · estacionamento), mesma pessoa e mesmo documento.
export function separar(unica) {
  const f = unica.form;
  const diarias = { ...f, valor_estacionamento: "", inc: { ...f.inc, estacionamento: false }, parte: "NF1" };
  const estac = { ...f, ...semValores(f), valor_estacionamento: f.valor_estacionamento, inc: SO("estacionamento"), parte: "NF2" };
  return [nova("NF 1 · Diárias", "diarias", { ...diarias, referencia: referenciaDe(f.tomador_nome, f.estada, "NF1") }),
    nova("NF 2 · Estacionamento", "estacionamento", { ...estac, referencia: referenciaDe(f.tomador_nome, f.estada, "NF2") })];
}
// Modo C do prompt (3.8b): as diárias ficam com o titular e o estacionamento vai em nome de OUTRA pessoa (CPF ou CNPJ).
// A nota do estacionamento nasce sem tomador (nome, documento e endereço em branco) e NÃO herda o do titular: o João digita o dele.
export function separarOutroTomador(unica) {
  const [diarias, estac] = separar(unica);
  const vazio = formVazio();
  const quem = { tomador_nome: "", tomador_doc: "", tomador_cep: "", envio_email: "", ...Object.fromEntries(ENDERECO.map((c) => [c, vazio[c] ?? ""])) };
  return [diarias, { ...estac, rotulo: "NF 2 · Estacionamento (outro tomador)", titular: false, form: { ...estac.form, ...quem } }];
}

// Botão "+": mais uma nota no pedido. Uma nota só vira "nota dividida" (NF 1 sem valores, para o João dividir); depois disso cada "+" acrescenta
// uma nota nova, com a mesma estada e as mesmas datas da primeira. A "antes" guarda a nota original para o "Tirar esta nota" poder voltar.
export function adicionarNota(e) {
  const todas = secoesAtuais(e);
  let lista = todas;
  if (todas.length === 1 && todas[0].tipo === "unica") {
    const f = todas[0].form;
    lista = [{ ...todas[0], rotulo: "NF 1", tipo: "dividida", antes: todas[0], conferido: "", resposta: null,
      form: { ...f, ...semValores(f), inc: SO("despesas"), parte: "NF1", referencia: referenciaDe(f.tomador_nome, f.estada, "NF1") } }];
  }
  const n = lista.length + 1, f0 = lista[0].form;
  const f = { ...formVazio(), checkin: f0.checkin, checkout: f0.checkout, estada: f0.estada };
  let novas = [...lista, nova(`NF ${n}`, "dividida", { ...f, ...semValores(f), inc: SO("despesas"), parte: `NF${n}` }, { titular: false })];
  if (lista !== todas && Number(e.leitura?.valor_total) > 0) {   // ao dividir pela primeira vez, o total do print já vem repartido (ele muda se quiser)
    const d = dividirTotal({ ...e, secoes: novas, secao: 0, ...trabalhoDe(novas[0]) });
    if (!d.erro) novas = d.secoes;
  }
  return novas;
}

// "Tirar esta nota": só a última e só se ainda não saiu (as chaves guardadas são pela posição). Ficando uma só, volta a nota original.
export function tirarNota(e) {
  const todas = secoesAtuais(e), i = todas.length - 1;
  if (todas.length < 2 || e.secao !== i || emitidaSecao(todas[i]) || (e.feitas || []).includes(chaveSecao(e.ativo, i))) return null;
  const resto = todas.slice(0, i);
  const secoes = resto.length === 1 && resto[0].antes ? [resto[0].antes] : resto;
  const soltas = new Set([chaveSecao(e.ativo, i), ...(secoes.length === 1 ? [chaveSecao(e.ativo, 0)] : [])]);
  const prontas = Object.fromEntries(Object.entries(e.prontas || {}).filter(([k]) => !soltas.has(k)));
  return { secoes, secao: secoes.length - 1, prontas };
}

// Estada digitada na PRIMEIRA nota: as outras que estavam vazias (ou com a mesma estada de antes) acompanham; as que ele já mudou ficam como estão.
// Nota que muda precisa ser conferida de novo (a conferida guardada tinha a estada antiga).
export function herdarEstada(e, valor) {
  const antiga = so(e.form.estada);
  const mudadas = [];
  const secoes = e.secoes.map((s, i) => {
    if (i === 0 || emitidaSecao(s) || (e.feitas || []).includes(chaveSecao(e.ativo, i))) return s;
    const atual = so(s.form.estada);
    if (atual && atual !== antiga) return s;
    mudadas.push(chaveSecao(e.ativo, i));
    const f = { ...s.form, estada: valor };
    return { ...s, conferido: "", form: f.parte ? { ...f, referencia: referenciaDe(f.tomador_nome, f.estada, f.parte) } : f };
  });
  const prontas = mudadas.length ? Object.fromEntries(Object.entries(e.prontas || {}).filter(([k]) => !mudadas.includes(k))) : e.prontas;
  return { secoes, prontas };
}

// O PDF sai com o nome e a estada da PRIMEIRA nota do pedido (o João pode mudar no Histórico, ao baixar).
export function titularEEstada(e, referencia = "") {
  const todas = secoesAtuais(e);
  const f0 = todas.length > 1 ? todas[0].form : e.form;
  const nome = String(f0.tomador_nome || "").trim().toUpperCase();
  return { titular: todas.length > 1 && nome ? nome : titularDaNota(e.form, e.leitura, e.pedido), estada: so(f0.estada) || so(e.form.estada) || estadaDaReferencia(referencia) };
}

// Conservação do valor (regra 1 da nota dividida): a soma das notas do pedido tem que ser igual ao total lido na reserva.
// Em centavos inteiros. null quando não dá para comparar (uma nota só, ou sem o total do print).
export function conservacao(todas, leitura) {
  const total = Math.round(Number(leitura?.valor_total) * 100);
  if (todas.length < 2 || !(total > 0)) return null;
  const soma = todas.reduce((a, s) => a + Math.round(contas(s.form).total * 100), 0);
  return { total, soma, diferenca: total - soma };   // diferença > 0: faltam; < 0: sobram
}

export function juntar(diarias, estac) {
  const f = { ...diarias.form, valor_estacionamento: estac.form.valor_estacionamento, inc: { ...diarias.form.inc, estacionamento: true }, parte: "" };
  return nova("NF 1", "unica", { ...f, referencia: referenciaDe(f.tomador_nome, f.estada, "") });
}

// A seção aberta mora fora da lista (loja.form etc.): junta as duas coisas.
export const secoesAtuais = (e) => e.secoes.map((s, i) => (i === e.secao
  ? { ...s, form: e.form, conferido: e.conferido, emissao: e.emissao, resposta: e.resposta, empresa: e.empresa } : s));
export const emitidaSecao = (s) => !!s?.emissao?.r?.emitida;
export const trabalhoDe = (s) => ({ form: s.form, conferido: s.conferido, emissao: s.emissao, resposta: s.resposta, empresa: s.empresa });

// O print foi lido: vale para a reserva toda. Cada seção recebe as datas e os valores dos itens que ela leva, e FICA com o seu hóspede.
// Seção já emitida não muda.
export function aplicarLeitura(e, r) {
  const todas = secoesAtuais(e);
  const pedido = e.pedido;
  const aplicadas = todas.map((s) => {
    if (emitidaSecao(s)) return s;
    const lido = daReserva(s.form, r);
    const dono = s.form;
    const quem = s.titular
      ? { tomador_nome: dono.tomador_nome || lido.tomador_nome, tomador_doc: dono.tomador_doc || lido.tomador_doc, tomador_cep: dono.tomador_cep || lido.tomador_cep }
      : dosTomador(dono);
    const comum = { ...lido, ...quem, checkin: lido.checkin || dono.checkin, checkout: lido.checkout || dono.checkout, parte: dono.parte || "" };
    let f;
    if (s.tipo === "estacionamento") f = { ...comum, ...semValores(lido), valor_estacionamento: lido.valor_estacionamento, inc: SO("estacionamento") };
    else if (s.tipo === "dividida") f = { ...comum, ...semValores(lido), valor_despesas: dono.valor_despesas, inc: SO("despesas") };
    else if (s.tipo === "diarias") f = { ...comum, valor_estacionamento: "", inc: { ...(incDoPedido(pedido || {}) || lido.inc), estacionamento: false, despesas: false } };
    else f = { ...comum, inc: (pedido && incDoPedido(pedido)) || lido.inc };
    if (dono.envio_email) f.envio_email = dono.envio_email;   // o e-mail que o João escreveu para esta nota continua
    if (f.parte) f.referencia = referenciaDe(f.tomador_nome, f.estada, f.parte);
    // o endereço que a seção já tinha continua (é da pessoa), quando o CPF não mudou
    ENDERECO.forEach((c) => { if (dono[c] && so(dono.tomador_doc) === so(f.tomador_doc)) f[c] = dono[c]; });
    return { ...s, form: f, conferido: "", resposta: null, empresa: null };
  });
  const atual = aplicadas[e.secao];
  return { secoes: aplicadas, ...trabalhoDe(atual), leitura: r };
}

// "Dividir o total da reserva por N": o total vem do print; com nota extra de estacionamento, ele sai antes. A sobra de centavos vai na
// última nota. Só preenche o campo (o João pode mudar). -> { secoes, aviso } ou { erro }
export function dividirTotal(e) {
  const r = e.leitura;
  const total = Number(r?.valor_total);
  if (!(total > 0)) return { erro: "Cole o print da reserva primeiro: o total da reserva vem dele." };
  const todas = secoesAtuais(e);
  const partes = todas.map((s, i) => [s, i]).filter(([s]) => s.tipo === "dividida" && !emitidaSecao(s));
  if (!partes.length) return { erro: "Não há nota dividida para preencher." };
  const temEst = todas.some((s) => s.tipo === "estacionamento");
  const est = temEst ? Number(r.valor_estacionamento) || 0 : 0;
  const cents = Math.round((total - est) * 100);
  if (cents <= 0) return { erro: "O total da reserva, sem o estacionamento, não passa de zero." };
  const n = partes.length, base = Math.floor(cents / n), sobra = cents - base * n;
  const valores = partes.map((_, k) => (base + (k === n - 1 ? sobra : 0)) / 100);
  const novas = todas.map((s) => {
    const k = partes.findIndex(([, i]) => todas[i] === s);
    return k < 0 ? s : { ...s, conferido: "", form: { ...s.form, valor_despesas: virgula(valores[k]), inc: SO("despesas") } };
  });
  const conta = `${dinheiro(total)}${est ? ` − ${dinheiro(est)} (estacionamento)` : ""} ÷ ${n} = ${valores.map(dinheiro).join(" + ")}`;
  return { secoes: novas, aviso: `Total da reserva dividido: ${conta}. Confira e mude se for preciso.` };
}

// Quantas notas tem o pedido e como andam (para a lista).
export function andamento(p, loja) {
  const salvo = loja.rascunhos[p.chave]?.secoes;
  const n = salvo ? salvo.length : contarSecoes(p);
  let conferidas = 0, emitidas = 0, duvidas = 0;
  for (let i = 0; i < n; i += 1) {
    const k = chaveSecao(p.chave, i);
    if (loja.feitas.includes(k)) emitidas += 1;
    else if ((loja.duvidosas || []).includes(k) || (n === 1 && (loja.duvidosas || []).includes(p.chave))) duvidas += 1;   // "não sei se saiu": fora da fila até consultar
    else if (loja.prontas[k]) conferidas += 1;
  }
  return { n, conferidas, emitidas, duvidas, faltam: n - conferidas - emitidas - duvidas, completo: emitidas === n };
}

// O que fica guardado quando ele toca em Voltar (ou abre outro pedido): todas as notas do pedido, como estão. Se todas já saíram, não guarda.
export function rascunhosCom(e) {
  if (!e.ativo || !e.secoes.length) return e.rascunhos;
  const todas = secoesAtuais(e);
  const { [e.ativo]: _tira, ...resto } = e.rascunhos;
  if (todas.every(emitidaSecao) || !todas.some((s) => emitidaSecao(s) || temAlgo(s.form))) return resto;
  return { ...resto, [e.ativo]: { secoes: todas, secao: e.secao, leitura: e.leitura, pedido: e.pedido } };
}

// Sair da conferência sem ser pelo "‹ Pendentes" (ex.: "Ver no Histórico"): o pedido aberto fica guardado como está. A nota sem formulário só
// existe ali: sem guardar, ela sumia da lista.
export const saindoPara = (aba) => (e) => ({ aba, rascunhos: rascunhosCom(e) });

// Ele consultou e a nota em dúvida NÃO saiu: a resposta incerta sai do pedido (do guardado e do aberto) e a nota volta a poder ser mudada,
// conferida e emitida. ks = as chaves em dúvida deste pedido.
export function consultadaNaoSaiu(e, chave, ks) {
  const era = (i) => ks.includes(chaveSecao(chave, i)) || ks.includes(chave);
  const limpas = (secoes) => secoes.map((s, i) => (era(i) ? { ...s, emissao: null } : s));
  const salvo = e.rascunhos[chave];
  return {
    rascunhos: salvo?.secoes ? { ...e.rascunhos, [chave]: { ...salvo, secoes: limpas(salvo.secoes) } } : e.rascunhos,
    ...(e.ativo === chave ? { secoes: limpas(e.secoes), emissao: era(e.secao) ? null : e.emissao } : {}),
  };
}
