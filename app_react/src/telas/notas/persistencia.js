// O que o operador já conferiu sobrevive a F5, a reinício do Painel e a queda de energia (Fase 1 do plano).
// Guarda no armazenamento da própria janela (localStorage) só o trabalho: notas conferidas, rascunhos, leituras do print,
// pedidos já emitidos e pedidos escondidos. NÃO guarda o print (imagem) nem senha/certificado. Vale por 3 dias.
// Funções puras (recebem o armazenamento): testadas no Node sem navegador.
export const CHAVE = "painel.notas.trabalho.v1";
export const VALIDADE_MS = 3 * 24 * 3600 * 1000;
export const CAMPOS = ["prontas", "rascunhos", "leituras", "feitas", "escondidas", "duvidosas"];

const vazio = () => ({ prontas: {}, rascunhos: {}, leituras: {}, feitas: [], escondidas: [], duvidosas: [] });

export function instantaneo(estado) {
  const saida = {};
  CAMPOS.forEach((c) => { saida[c] = estado[c]; });
  return saida;
}

export function gravar(armazem, estado, agora = Date.now()) {
  try {
    const dados = instantaneo(estado);
    const antigo = armazem.getItem(CHAVE);
    if (antigo) {   // o relógio não conta: igual é igual nos dados (senão a hora que muda a cada milissegundo regravaria sempre)
      try { if (JSON.stringify(JSON.parse(antigo).dados) === JSON.stringify(dados)) return false; } catch { /* estragado: regrava */ }
    }
    armazem.setItem(CHAVE, JSON.stringify({ v: 1, t: agora, dados }));   // escrita única: o navegador troca o valor inteiro (não deixa meio gravado)
    return true;
  } catch { return false; }   // sem armazenamento ou cheio: só não lembra
}

export function restaurar(armazem, agora = Date.now()) {
  try {
    const bruto = armazem.getItem(CHAVE);
    if (!bruto) return vazio();
    const { v, t, dados } = JSON.parse(bruto);
    if (v !== 1 || !dados || agora - t > VALIDADE_MS) return vazio();
    const base = vazio();
    CAMPOS.forEach((c) => {
      const val = dados[c];
      if (Array.isArray(base[c]) ? Array.isArray(val) : val && typeof val === "object" && !Array.isArray(val)) base[c] = val;
    });
    return base;
  } catch { return vazio(); }   // arquivo estragado: começa vazio, sem travar a tela
}

export function esquecer(armazem) {
  try { armazem.removeItem(CHAVE); } catch { /* nada a fazer */ }
}

// Grava depois de uma pausa (a cada letra digitada seria demais).
export function agendador(armazem, ler, atraso = 500) {
  let relogio = null;
  return {
    pedir() { clearTimeout(relogio); relogio = setTimeout(() => gravar(armazem, ler()), atraso); },
    agora() { clearTimeout(relogio); return gravar(armazem, ler()); },
  };
}
