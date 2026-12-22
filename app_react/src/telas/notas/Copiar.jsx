// Um dado que se copia com um clique (CPF, CNPJ, CEP, município…): aparece como se lê e vai para o Ctrl+V como se cola (documento só com os números).
import { useEffect, useRef, useState } from "react";
import Icone from "../../componentes/Icone.jsx";
import { useAvisos } from "../../componentes/Avisos.jsx";
import { copiar } from "./acoes.js";

export default function Copiar({ texto, copia = texto, oque }) {
  const { recado } = useAvisos();
  const [feito, setFeito] = useState(false);
  const relogio = useRef(null);
  useEffect(() => () => clearTimeout(relogio.current), []);
  async function clicar() {
    if (!await copiar(copia, `${oque}: ${copia} copiado`, recado)) return;
    setFeito(true);
    clearTimeout(relogio.current);
    relogio.current = setTimeout(() => setFeito(false), 1600);
  }
  return (
    <button type="button" className={`nf-copiar${feito ? " feito" : ""}`} title={`Copiar ${oque}`} onClick={clicar}>
      <span>{texto}</span><Icone nome={feito ? "check" : "copiar"} tamanho={13} />
    </button>
  );
}
