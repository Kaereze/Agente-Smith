// Hotel sem emissão porque a senha do certificado não abriu: pede a senha DESTE hotel na hora de emitir (17/12/2026, Braz).
// A senha vai só à tela de emissão (cifrada pelo Painel), não é guardada e some do campo assim que é enviada.
import { useState } from "react";
import Botao from "../../componentes/Botao.jsx";
import { pedir } from "./conversa.js";

export default function SenhaDoHotel({ hotel, nome, aoLigar }) {
  const [senha, setSenha] = useState("");
  const [enviando, setEnviando] = useState(false);
  const [recusa, setRecusa] = useState("");

  async function liberar(ev) {
    ev?.preventDefault();
    if (!senha || enviando) return;
    setEnviando(true);
    setRecusa("");
    try {
      const r = await pedir("api/ligar_hotel", { hotel, senha });
      if (r.ok) aoLigar(); else setRecusa(r.motivo || "Não consegui abrir o certificado.");
    } catch (e) {
      setRecusa(e?.message || "Não consegui falar com a tela de emissão.");
    } finally {
      setSenha("");                                          // a senha não fica na tela
      setEnviando(false);
    }
  }

  return (
    <form className="nf-senha" onSubmit={liberar}>
      <label className="campo-rot" htmlFor={`senha-hotel-${hotel}`}>Senha do certificado de {nome || "este hotel"}</label>
      <div>
        <input id={`senha-hotel-${hotel}`} className="campo" type="password" autoComplete="off" value={senha}
          onChange={(ev) => setSenha(ev.target.value)} />
        <Botao tipo="principal" icone="cadeado" onClick={liberar} desligado={!senha || enviando}>{enviando ? "Abrindo…" : "Liberar"}</Botao>
      </div>
      {recusa && <small role="alert" className="ruim">{recusa}</small>}
    </form>
  );
}
