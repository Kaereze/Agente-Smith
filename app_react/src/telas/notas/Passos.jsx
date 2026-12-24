// O caminho da nota, com quantas há em cada passo: 1 Conferir, 2 Emitir (o mesmo botão verde de toda a aba), 3 Enviar.
import { useEffect, useState } from "react";
import { api } from "../../api.js";
import { emDemo } from "./demo.js";
import { mudar, useLoja } from "./loja.js";

const Passo = ({ n, nome, quantos, aoIr, atual }) => (
  <button type="button" className={`nf-passo${atual ? " agora" : ""}`} disabled={!quantos} onClick={aoIr}>
    <span className="nf-num" aria-hidden="true">{n}</span>{nome}{quantos != null && <b>{quantos}</b>}
  </button>
);

export default function Passos({ conferir, emitir, aoConferir }) {
  const { historico } = useLoja();
  const [envios, setEnvios] = useState(null);
  useEffect(() => {
    if (emDemo()) { setEnvios({}); return; }   // demonstração: nada sai do Painel
    api("/api/nfse/envios", {}).then((r) => setEnvios(r?.ok ? r.envios || {} : {})).catch(() => setEnvios({}));
  }, [historico]);
  const enviar = envios === null ? null : (historico || []).filter((n) => n.situacao === "emitida" && n.pdf && n.chave && !envios[n.chave]?.enviada).length;
  return (
    <ol className="nf-passos" aria-label="O caminho da nota">
      <li><Passo n={1} nome="Conferir" quantos={conferir} aoIr={aoConferir} atual={conferir > 0} /></li>
      <li>{emitir}</li>
      <li><Passo n={3} nome="Enviar" quantos={enviar} aoIr={() => mudar({ aba: "enviar" })} /></li>
    </ol>
  );
}
