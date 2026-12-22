// Na tela de emissão: anexar a nota da Decolar/Hotelbeds (PDF ou print) e ver de onde o valor foi copiado.
import { useRef, useState } from "react";
import Botao from "../../componentes/Botao.jsx";
import { useLoja } from "./loja.js";
import { ehImagem, ehPdf, lerNotaFornecedor, usarNotaFornecedor } from "./fornecedor.js";

export default function NotaFornecedor() {
  const { notaFornecedor: n, ativo, secoes, emissao } = useLoja();
  const [lendo, setLendo] = useState(false);
  const escolha = useRef(null);
  const nota = n && n.chave === ativo ? n : null;

  async function receber(arquivo) {
    if (!arquivo || lendo || emissao?.enviando) return;
    const nome = ehPdf(arquivo.name) || ehImagem(arquivo.name) ? arquivo.name : "";
    if (!nome) { usarNotaFornecedor(arquivo.name, { motivo: "Só leio PDF ou print (imagem)." }); return; }
    setLendo(true);
    usarNotaFornecedor(nome, await lerNotaFornecedor({ nome, arquivo }));
    setLendo(false);
  }

  return (
    <div className="nf-forn">
      <input ref={escolha} type="file" accept=".pdf,image/*" hidden onChange={(ev) => { receber(ev.target.files[0]); ev.target.value = ""; }} />
      <Botao pequeno tipo="fantasma" icone="clipe" titulo="PDF ou print. O valor escrito nela vira o valor da nota do hotel" desligado={lendo} onClick={() => escolha.current?.click()}>
        {lendo ? "Lendo a nota do intermediador…" : "Anexar nota da Decolar ou Hotelbeds"}
      </Botao>
      {nota && (nota.valor
        ? <p role="status">{secoes.length > 1 ? "Este pedido tem várias notas, não mexi nos valores. " : ""}<b>R$ {nota.valor}</b> copiado de {nota.arquivo}: “{nota.trecho}”</p>
        : <p role="status" className="nf-atencao">{nota.arquivo}: {nota.motivo}</p>)}
    </div>
  );
}
