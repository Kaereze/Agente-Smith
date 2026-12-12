// Notas fiscais: emissão de NFS-e (12/12/2026). Só o administrador (João), no PC dele, vê a tela de emissão do projeto NFS-e Automática
// dentro desta página. Ela roda no Servidor RA; o Painel a entrega em /nfse/ (neste PC direto, no PC do João pela rede dos PCs).
// Quem não é o administrador continua vendo a página como antes. As solicitações dos hóspedes continuam na Caixa de entrada.
import { useEffect, useState } from "react";
import { api } from "../api.js";
import Botao from "../componentes/Botao.jsx";
import { CabecalhoTela, Bolinha } from "../componentes/Bloco.jsx";

const ENDERECO = "/nfse/";

export default function Notas({ irPara, admin }) {
  const [situacao, setSituacao] = useState(admin ? "verificando" : "sem_acesso");   // verificando · ligada · desligada · sem_acesso
  const [motivo, setMotivo] = useState("");
  const [tentativa, setTentativa] = useState(0);

  useEffect(() => {
    if (!admin) { setSituacao("sem_acesso"); return undefined; }
    let vivo = true;
    (async () => {
      setSituacao("verificando");
      try {
        const sessao = await api("/api/nfse/sessao", {});            // só o administrador no PC dele ganha o cookie do quadro
        if (!sessao?.ok) { if (vivo) setSituacao("sem_acesso"); return; }
        const r = await fetch(ENDERECO + "api/base", { cache: "no-store", credentials: "same-origin" });
        if (!vivo) return;
        if (r.ok) { setSituacao("ligada"); return; }
        let texto = "";
        try { texto = (await r.json()).erro || ""; } catch { /* resposta sem JSON */ }
        setMotivo(texto);
        setSituacao("desligada");
      } catch {
        if (vivo) { setMotivo(""); setSituacao("desligada"); }
      }
    })();
    return () => { vivo = false; };
  }, [admin, tentativa]);

  if (situacao === "ligada") {
    return (
      <main className="principal vidro">
        <CabecalhoTela icone="nota" titulo="Notas fiscais" explica="Emissão de NFS-e: cole o print da reserva, confira e emita">
          <Botao pequeno onClick={() => window.open(ENDERECO, "_blank", "noopener")}>Abrir em outra janela</Botao>
        </CabecalhoTela>
        <section className="bloco vidro entra" style={{ padding: 0, overflow: "hidden" }}>
          <iframe title="Emissão de NFS-e" src={ENDERECO}
            style={{ width: "100%", height: "calc(100vh - 190px)", minHeight: 560, border: 0, display: "block", background: "transparent" }} />
        </section>
      </main>
    );
  }

  if (situacao === "sem_acesso") {
    return (
      <main className="principal vidro">
        <CabecalhoTela icone="nota" titulo="Notas fiscais" explica="Emissão automática de NF" />
        <section className="bloco vidro entra" style={{ justifyItems: "center", textAlign: "center", padding: "48px 24px" }}>
          <Bolinha icone="nota" tamanho={64} />
          <h3 style={{ margin: 0, fontSize: 20 }}>Esta página vai emitir as notas fiscais sozinha</h3>
          <p className="resposta" style={{ maxWidth: "56ch" }}>A emissão automática de NF está em construção. Enquanto isso, as solicitações dos hóspedes continuam na Caixa de entrada.</p>
          <Botao tipo="principal" icone="caixa" onClick={() => irPara("correio")}>Ir para a Caixa de entrada</Botao>
        </section>
      </main>
    );
  }

  return (
    <main className="principal vidro">
      <CabecalhoTela icone="nota" titulo="Notas fiscais" explica="Emissão de NFS-e" />
      <section className="bloco vidro entra" style={{ justifyItems: "center", textAlign: "center", padding: "48px 24px" }}>
        <Bolinha icone="nota" tamanho={64} />
        <h3 style={{ margin: 0, fontSize: 20 }}>{situacao === "verificando" ? "Procurando a tela de emissão…" : "A tela de emissão não está ligada"}</h3>
        {situacao === "desligada" && (
          <p className="resposta" style={{ maxWidth: "60ch" }}>
            {motivo || "A tela de emissão roda no Servidor RA."} No Servidor RA, abra o atalho <b>abrir_tela_real.cmd</b> (pasta do projeto de NFS-e),
            digite a senha do certificado e depois toque em “Tentar de novo”.
          </p>
        )}
        <div style={{ display: "flex", gap: 8, flexWrap: "wrap", justifyContent: "center" }}>
          {situacao === "desligada" && <Botao tipo="principal" icone="nota" onClick={() => setTentativa((n) => n + 1)}>Tentar de novo</Botao>}
          <Botao icone="caixa" onClick={() => irPara("correio")}>Ir para a Caixa de entrada</Botao>
        </div>
      </section>
    </main>
  );
}
