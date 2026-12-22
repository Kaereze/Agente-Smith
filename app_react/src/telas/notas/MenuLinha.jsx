// Menu "mais ações" (três pontos) de uma linha. Abre em portal (fora de qualquer contêiner que corte), por cima de tudo, para o lado que couber,
// e fecha com clique fora, Esc, rolagem ou ao escolher. O foco volta ao botão. (Fitts: alvo de 44 px; Nielsen 3: sair fácil.)
import { useEffect, useRef, useState } from "react";
import { createPortal } from "react-dom";
import Icone from "../../componentes/Icone.jsx";

export default function MenuLinha({ itens, rotulo = "Mais ações" }) {
  const botao = useRef(null), lista = useRef(null);
  const [pos, setPos] = useState(null);   // { x, y, acima } enquanto aberto
  const fechar = (voltar = true) => { setPos(null); if (voltar) botao.current?.focus(); };
  const abrir = () => {
    const r = botao.current.getBoundingClientRect();
    const altura = itens.length * 44 + 12, largura = 200;
    const acima = r.bottom + altura > window.innerHeight - 8 && r.top > altura;
    setPos({ x: Math.max(8, Math.min(r.right - largura, window.innerWidth - largura - 8)), y: acima ? r.top - 4 : r.bottom + 4, acima });
  };
  useEffect(() => {
    if (!pos) return undefined;
    const fora = (e) => { if (!lista.current?.contains(e.target) && !botao.current?.contains(e.target)) fechar(false); };
    const tecla = (e) => { if (e.key === "Escape") { e.stopPropagation(); fechar(); } };
    const sair = () => fechar(false);
    document.addEventListener("pointerdown", fora, true); document.addEventListener("keydown", tecla, true);
    window.addEventListener("scroll", sair, true); window.addEventListener("resize", sair);
    lista.current?.querySelector("button")?.focus();
    return () => { document.removeEventListener("pointerdown", fora, true); document.removeEventListener("keydown", tecla, true); window.removeEventListener("scroll", sair, true); window.removeEventListener("resize", sair); };
  }, [pos]);   // eslint-disable-line react-hooks/exhaustive-deps
  const setas = (e) => {
    if (e.key !== "ArrowDown" && e.key !== "ArrowUp") return;
    e.preventDefault();
    const bs = [...lista.current.querySelectorAll("button")], i = bs.indexOf(document.activeElement);
    bs[(i + (e.key === "ArrowDown" ? 1 : -1) + bs.length) % bs.length].focus();
  };
  return (
    <>
      <button ref={botao} type="button" className="nf-menu-botao" aria-label={rotulo} title={rotulo} aria-haspopup="menu" aria-expanded={!!pos} onClick={() => (pos ? fechar() : abrir())}><Icone nome="mais" tamanho={18} /></button>
      {pos && createPortal(
        <div ref={lista} role="menu" className="nf-menu-lista" onKeyDown={setas} style={{ left: pos.x, top: pos.y, transform: pos.acima ? "translateY(-100%)" : undefined }}>
          {itens.map((it) => (
            <button key={it.texto} type="button" role="menuitem" className={it.perigo ? "perigo" : ""} onClick={() => { fechar(false); it.aoEscolher(); }}>{it.texto}</button>
          ))}
        </div>, document.body)}
    </>
  );
}
