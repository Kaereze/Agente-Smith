// Notas fiscais: emissão automática de NFS-e. TESTE (branch teste-nfse-automatica, 11/12/2026): a tela de conferência do projeto
// NFS-e automática aparece aqui dentro (quadro). Ela é ligada por nfse_automatica/ABRIR_TELA_NFSE.bat (http://127.0.0.1:8770),
// só confere e só emite com certificado. As solicitações dos hóspedes continuam na Caixa de entrada.
import { useEffect, useState } from "react";
import Botao from "../componentes/Botao.jsx";
import { CabecalhoTela, Bolinha } from "../componentes/Bloco.jsx";

const ENDERECO = "http://127.0.0.1:8770/";

export default function Notas({ irPara }) {
  const [ligada, setLigada] = useState(null);      // null = verificando · true · false
  const [tentativa, setTentativa] = useState(0);

  useEffect(() => {
    let vivo = true;
    fetch(ENDERECO, { mode: "no-cors", cache: "no-store" }).then(() => vivo && setLigada(true)).catch(() => vivo && setLigada(false));
    return () => { vivo = false; };
  }, [tentativa]);

  return (
    <main className="principal vidro">
      <CabecalhoTela icone="nota" titulo="Notas fiscais" explica="Emissão automática de NFS-e: cole o print da reserva, confira e emita">
        <Botao pequeno onClick={() => window.open(ENDERECO, "_blank", "noopener")}>Abrir em outra janela</Botao>
      </CabecalhoTela>
      {ligada ? (
        <section className="bloco vidro entra" style={{ padding: 0, overflow: "hidden" }}>
          <iframe title="Emissão automática de NFS-e" src={ENDERECO} style={{ width: "100%", height: "calc(100vh - 190px)", minHeight: 560, border: 0, display: "block", background: "transparent" }} />
        </section>
      ) : (
        <section className="bloco vidro entra" style={{ justifyItems: "center", textAlign: "center", padding: "48px 24px" }}>
          <Bolinha icone="nota" tamanho={64} />
          <h3 style={{ margin: 0, fontSize: 20 }}>{ligada === null ? "Procurando a tela de emissão…" : "A tela de emissão ainda não está ligada"}</h3>
          {ligada === false && <p className="resposta" style={{ maxWidth: "56ch" }}>Abra o arquivo <b>nfse_automatica\ABRIR_TELA_NFSE.bat</b> (na pasta do Painel) e depois toque em “Tentar de novo”.</p>}
          <div style={{ display: "flex", gap: 8, flexWrap: "wrap", justifyContent: "center" }}>
            {ligada === false && <Botao tipo="principal" icone="nota" onClick={() => { setLigada(null); setTentativa((n) => n + 1); }}>Tentar de novo</Botao>}
            <Botao icone="caixa" onClick={() => irPara("correio")}>Ir para a Caixa de entrada</Botao>
          </div>
        </section>
      )}
    </main>
  );
}
