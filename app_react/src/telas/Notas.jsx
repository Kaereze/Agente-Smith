// Notas fiscais: emissão de NFS-e (12/12/2026). Só o administrador (João), no PC dele, vê a tela de emissão do projeto NFS-e Automática
// dentro desta página. Ela roda no Servidor RA; o Painel a entrega em /nfse/ (neste PC direto, no PC do João pela rede dos PCs).
// Quem não é o administrador continua vendo a página como antes. As solicitações dos hóspedes continuam na Caixa de entrada.
// Desligada no PC que a hospeda: o João digita a senha do certificado aqui e o Painel a liga sem janela preta (ADR-17).
import { useEffect, useState } from "react";
import { api } from "../api.js";
import Botao from "../componentes/Botao.jsx";
import { CabecalhoTela, Bolinha } from "../componentes/Bloco.jsx";

const ENDERECO = "/nfse/";

export default function Notas({ irPara, admin }) {
  const [situacao, setSituacao] = useState(admin ? "verificando" : "sem_acesso");   // verificando · ligada · desligada · sem_acesso
  const [motivo, setMotivo] = useState("");
  const [tentativa, setTentativa] = useState(0);
  const [podeLigar, setPodeLigar] = useState(false);   // a tela é deste PC: mostra o campo de senha
  const [senha, setSenha] = useState("");
  const [ligando, setLigando] = useState(false);
  const [recusa, setRecusa] = useState("");

  useEffect(() => {
    if (!admin) { setSituacao("sem_acesso"); return undefined; }
    let vivo = true;
    (async () => {
      setSituacao("verificando");
      try {
        const sessao = await api("/api/nfse/sessao", {});            // só o administrador no PC dele ganha o cookie do quadro
        if (!sessao?.ok) { if (vivo) setSituacao("sem_acesso"); return; }
        if (vivo) setPodeLigar(Boolean(sessao.entrar));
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

  async function entrar(ev) {
    ev.preventDefault();
    if (!senha || ligando) return;
    setLigando(true);
    setRecusa("");
    try {
      const r = await api("/api/nfse/entrar", { senha });
      if (r?.ok) setTentativa((n) => n + 1);
      else setRecusa(r?.motivo || "Não consegui ligar a tela.");
    } catch {
      setRecusa("O Painel deste PC não respondeu.");
    } finally {
      setSenha("");                                    // a senha não fica na tela
      setLigando(false);
    }
  }

  async function sair() {
    await api("/api/nfse/sair", {});
    setTentativa((n) => n + 1);
  }

  if (situacao === "ligada") {
    return (
      <main className="principal vidro">
        <CabecalhoTela icone="nota" titulo="Notas fiscais" explica="Emissão de NFS-e: cole o print da reserva, confira e emita">
          <Botao pequeno onClick={() => window.open(ENDERECO, "_blank", "noopener")}>Abrir em outra janela</Botao>
          {podeLigar && <Botao pequeno icone="cadeado" onClick={sair}>Sair do certificado</Botao>}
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

  if (situacao === "desligada" && podeLigar) {
    return (
      <main className="principal vidro">
        <CabecalhoTela icone="nota" titulo="Notas fiscais" explica="Emissão de NFS-e" />
        <section className="bloco vidro entra" style={{ justifyItems: "center", textAlign: "center", padding: "48px 24px" }}>
          <Bolinha icone="cadeado" tamanho={64} />
          <h3 style={{ margin: 0, fontSize: 20 }}>Entrar com o certificado</h3>
          <form onSubmit={entrar} style={{ display: "grid", gap: 10, width: "min(360px, 100%)", textAlign: "left" }}>
            <label className="campo-rot" htmlFor="nfse-senha">Senha do certificado</label>
            <input id="nfse-senha" className="campo" type="password" autoComplete="off" autoFocus value={senha}
              onChange={(ev) => setSenha(ev.target.value)} aria-describedby="nfse-senha-ajuda" />
            {recusa && <p role="alert" style={{ margin: 0, color: "var(--vermelho-texto)" }}>{recusa}</p>}
            <Botao tipo="principal" icone="cadeado" onClick={entrar} desligado={!senha || ligando}>{ligando ? "Entrando…" : "Entrar"}</Botao>
          </form>
          <p id="nfse-senha-ajuda" className="resposta" style={{ maxWidth: "52ch" }}>
            A senha não é gravada. A tela fica ligada até você sair ou o Painel reiniciar.
          </p>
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
