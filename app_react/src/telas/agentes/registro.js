// Liga o registro (log) aos blocos do mapa. Cada linha do log diz quem escreveu ("[outlook_vivo]", "[central.sheets]", "[app]"):
// é o nome do módulo em src/, que é o id do bloco no mapa. Alguns programas escrevem com outro nome: ficam no APELIDO.
const APELIDO = { app: "app_servidor", electron: "app_janela", janela: "app_janela", "solicitacoes_nf": "main", robo: "main" };

export function blocoDoModulo(nome, ids) {
  const n = String(nome || "");
  if (APELIDO[n] && ids.has(APELIDO[n])) return APELIDO[n];
  if (ids.has(n)) return n;
  const ultimo = n.split(".").pop();
  if (ids.has(ultimo)) return ultimo;
  return null;
}

// { id do bloco: { erros, avisos, ultimo, ultimo_erro, modulos: [nomes no log] } }
export function saudePorBloco(porModulo, ids) {
  const out = {};
  for (const [nome, s] of Object.entries(porModulo || {})) {
    const id = blocoDoModulo(nome, ids);
    if (!id) continue;
    const b = out[id] || (out[id] = { erros: 0, avisos: 0, infos: 0, ultimo: "", ultimo_erro: null, modulos: [] });
    b.erros += s.erros; b.avisos += s.avisos; b.infos += s.infos; b.modulos.push(nome);
    if (s.ultimo > b.ultimo) b.ultimo = s.ultimo;
    if (s.ultimo_erro && (!b.ultimo_erro || s.ultimo_erro.quando > b.ultimo_erro.quando)) b.ultimo_erro = s.ultimo_erro;
  }
  return out;
}

export const NIVEL_NOME = { erro: "Erro", aviso: "Aviso", info: "Informação" };
export const NIVEL_TIPO = { erro: "vermelho", aviso: "ambar", info: "cinza" };

// "2026-12-07 20:31:18" -> "07/12 20:31" (e "há 3 min" quando é de hoje)
export function quandoCurto(q, agora = new Date()) {
  if (!q) return "—";
  const d = new Date(q.replace(" ", "T"));
  if (Number.isNaN(+d)) return q;
  const min = Math.round((agora - d) / 60000);
  const hora = q.slice(11, 16);
  if (min < 1) return `agora (${hora})`;
  if (min < 60) return `há ${min} min (${hora})`;
  if (d.toDateString() === agora.toDateString()) return `hoje, ${hora}`;
  return `${q.slice(8, 10)}/${q.slice(5, 7)} ${hora}`;
}

// Pista para a faxina (Nielsen 9: ajudar a reconhecer, entender e consertar o erro): o que a mensagem quer dizer em palavras
// simples, onde no código ela nasceu (a última linha "File ..." do detalhe técnico que é do projeto) e, quando o Painel já
// conhece o problema, o que fazer.
const SIGNIFICA = [
  [/timeout|tempo limite|n[aã]o respondeu|sem resposta|timed out/i, "Algo demorou demais para responder (Outlook, rede ou Google). Se repete muito, o PC ou o Outlook pode estar travando."],
  [/cota|quota|429|rate.?limit/i, "O Google limitou as leituras (cota por minuto). Costuma passar sozinho; se não passa, tem programa lendo demais."],
  [/winerror 32|winerror 5\b|permission|acesso negado|being used|em uso/i, "Um arquivo estava travado por outro programa ou sem permissão no momento."],
  [/connection|conex|refused|unreachable|10061|10060|getaddrinfo|name or service/i, "Sem conexão com o outro lado (internet, rede do escritório ou servidor central)."],
  [/outlook (fechado|aberto sem janela)|sem janela principal/i, "O Outlook desse PC está fechado ou sem a janela principal: o robô não consegue ler nem enviar por ele."],
  [/jsondecode|json/i, "Um arquivo ou uma resposta chegou quebrado (formato JSON inválido)."],
  [/keyerror|typeerror|attributeerror|indexerror|valueerror|nameerror|zerodivision/i, "Erro do próprio programa: um dado veio num formato que o código não esperava. É caso de corrigir no lugar indicado."],
  [/falhou|failed|erro|error/i, "Uma tarefa não terminou. Abra o detalhe técnico para ver o motivo."],
];
const PASSOS = [
  [/outlook (fechado|aberto sem janela)|sem janela principal/i, ["No PC indicado, abra o Outlook (com a janela).", "O robô volta a ler sozinho em instantes; o erro para de se repetir."]],
  [/cota|quota|429/i, ["Espere alguns minutos: a cota do Google volta sozinha.", "Se continuar, filtre aqui por “central.sheets” para ver qual leitura se repete."]],
];

export function pista(texto, detalhe = []) {
  const tudo = [texto, ...detalhe].join("\n");
  const significa = (SIGNIFICA.find(([r]) => r.test(tudo)) || [])[1] || "";
  const passos = (PASSOS.find(([r]) => r.test(tudo)) || [])[1] || null;
  let codigo = "";
  for (const l of detalhe) {
    const m = /File "([^"]+)", line (\d+)/.exec(l);
    if (m && !/site-packages|Python3\d*[\\/]Lib/i.test(m[1])) {
      const i = m[1].replace(/\\/g, "/").search(/(src|app_react|ferramentas|Automacoes)\//);
      codigo = `${i >= 0 ? m[1].replace(/\\/g, "/").slice(i) : m[1]}, linha ${m[2]}`;
    }
  }
  return { significa, passos, codigo };
}
