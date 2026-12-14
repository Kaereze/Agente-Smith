// Os avisos do sistema (estado.saude: [{ texto, nivel, tipo, pc }]) ditos do jeito que a equipe fala, e o que fazer.
// Um lugar só: o sino do topo, o rodapé, o Robô e o Monitoramento leem daqui (vieram de robo.js e telas.js da tela de antes).

// -> [título, linha de apoio]
export function fraseDoAviso(t) {
  const texto = String(t || "");
  let q;
  if ((q = texto.match(/^Caixa de Sa[ií]da do Outlook de (.+?) travada: (\d+) e-mail\(s\) parado\(s\) há mais de (\d+) min/)))
    return [`O Outlook de ${q[1]} não está enviando`, `${q[2]} ${+q[2] === 1 ? "e-mail preso" : "e-mails presos"} na Caixa de Saída há mais de ${q[3]} min`];
  if ((q = texto.match(/^PC de (.+?) rodando outra vers[ãa]o \(/)))
    return [`O PC de ${q[1]} está com uma versão diferente do Painel`, "Em Monitoramento, use “Atualizar todos os PCs”"];
  const m = texto.match(/^(.*?)(?:: |\. )(.*)$/);
  return m ? [m[1], m[2]] : [texto, ""];
}

// O que fazer, por tipo de aviso: { passos: [texto] } | { ver: "robo" } | {}
export function comoResolver(t) {
  const texto = String(t || "");
  if (/Caixa de Sa[ií]da/i.test(texto)) return { passos: ["No PC dessa pessoa, abra o Outlook e vá em Caixa de Saída.", "Apague ou reenvie o e-mail que está parado.", "O Painel confere sozinho em até 1 minuto e este aviso some."] };
  if (/Outlook (fechado|aberto sem janela)/i.test(texto)) return { passos: ["No PC dessa pessoa, abra o Outlook (com a janela).", "O robô volta a ler os e-mails sozinho em instantes."] };
  if (/sem envio ao hotel/i.test(texto)) return { ver: "robo" };
  return {};
}

// Quantos pedidos o SERVIDOR diz estarem sem envio ao hotel (ele só avisa no horário do robô). 0 = nenhum aviso.
export function atrasoDoRobo(saude) {
  const a = (saude || []).find((x) => comoResolver(x.texto).ver === "robo");
  return a ? parseInt(a.texto, 10) || 0 : 0;
}

// Título curto de aviso (uma linha): corta no que vem entre parênteses ou depois dos dois pontos
export function encurtar(texto, max = 42) {
  const base = String(texto || "").split(" (")[0].split(": ")[0].trim();
  return base.length > max ? base.slice(0, max - 1) + "…" : base;
}

// O que faz o rodapé dizer "precisa de atenção", cada item com o lugar onde se resolve: [{ texto, detalhe, ir }]
export function motivosDeAtencao(estado, erro, admin) {
  if (!estado) return [];
  const lista = [], monitor = admin ? "maquinas" : "";
  if (erro || estado.erro) lista.push({ texto: "Sem conexão com a planilha", detalhe: "O Painel tenta de novo sozinho.", nivel: "ruim" });
  if (estado.status?.ligado === false) lista.push({ texto: "Robô pausado", detalhe: "Os pedidos ficam esperando.", ir: "robo", nivel: "ruim" });
  const atrasados = atrasoDoRobo(estado.saude);
  if (atrasados) lista.push({ texto: atrasados === 1 ? "1 pedido sem envio ao hotel" : `${atrasados} pedidos sem envio ao hotel`, detalhe: "Esperando há mais de 2 h. Veja quais são e envie.", ir: "robo", nivel: "ruim" });
  const saude = (estado.saude || []).filter((a) => a.nivel !== "aviso" && comoResolver(a.texto).ver !== "robo");
  saude.forEach((a) => {
    const [t, d] = fraseDoAviso(a.texto);
    const versao = /rodando outra vers/i.test(a.texto) && a.texto.match(/PC de (.+?) rodando/);
    lista.push({ texto: versao ? `${versao[1]} com versão diferente` : encurtar(t), detalhe: [a.texto.includes(" (") ? a.texto.split(" (").slice(1).join(" (").replace(/\)$/, "") : "", d].filter(Boolean).join(". "), ir: monitor, nivel: "ruim" });
  });
  const outlookNaSaude = saude.some((a) => /Outlook (fechado|aberto sem janela)/i.test(a.texto));
  (estado.pcs || []).forEach((p) => {
    const nome = p.agente || p.pc;
    if (!p.online) lista.push({ texto: `${nome} desligado`, detalhe: `O PC de ${nome} está desligado: os e-mails dele podem estar desatualizados.`, ir: monitor, nivel: "atencao" });
    else if (p.outlook === "fechado" && !outlookNaSaude) lista.push({ texto: `Outlook de ${nome} fechado`, detalhe: "Abra o Outlook nesse PC.", ir: monitor, nivel: "ruim" });
    else if (p.conferencia_atrasada) lista.push({ texto: `Conferência de ${nome} parada`, detalhe: `A conferência do PC de ${nome} não roda há alguns minutos.`, ir: monitor, nivel: "atencao" });
  });
  return lista;
}

// Os avisos do sino: saúde do sistema primeiro (o grave antes), depois PCs desligados e hóspedes esperando
export function avisosDoPainel(estado, r, erro) {
  const lista = [];
  if (erro) lista.push({ icone: "alerta", grave: true, texto: erro, detalhe: "o Painel tenta de novo sozinho" });
  [...(estado?.saude || [])].sort((a, b) => (a.nivel === "aviso") - (b.nivel === "aviso")).forEach((a) => {
    const [t, d] = fraseDoAviso(a.texto);
    lista.push({ icone: a.tipo === "caixa" ? "caixa" : "alerta", grave: a.nivel !== "aviso", texto: t, detalhe: d, ajuda: comoResolver(a.texto), monitor: true });
  });
  if (r) {
    const visto = (pc) => { const v = String((estado?.pcs || []).find((x) => x.pc === pc)?.visto || "").replace("T", " "); return v ? `visto pela última vez em ${v.slice(8, 10)}/${v.slice(5, 7)} às ${v.slice(11, 16)}` : "sem notícia dele ainda"; };
    r.pcs.filter((p) => !p.online).forEach((p) => lista.push({ icone: "pc", texto: `O PC de ${p.agente} está desligado`, detalhe: visto(p.pc), monitor: true }));
    if (r.semResposta) lista.push({ icone: "envelope", texto: `${r.semResposta} hóspedes sem resposta há mais de 2 dias`, detalhe: "veja na Caixa de entrada", ir: "correio" });
  }
  return lista;
}
