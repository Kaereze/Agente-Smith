// Abrir e voltar de um pedido: o nome do hóspede anda da linha para o título da conferência (e volta). É a única animação grande da aba, e
// serve para mostrar de onde a tela veio. Sem suporte no navegador, com "reduzir movimento" ou com a janela escondida, a troca é na hora.
import { flushSync } from "react-dom";

export function comTransicao(mudar) {
  if (!document.startViewTransition || document.hidden || window.matchMedia("(prefers-reduced-motion: reduce)").matches) { mudar(); return; }
  const t = document.startViewTransition(() => flushSync(mudar));
  t.ready.catch(() => {});      // outra troca no meio do caminho cancela a animação, nunca a mudança
  t.finished.catch(() => {});
}
