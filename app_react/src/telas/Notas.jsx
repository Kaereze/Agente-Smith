// Notas fiscais: emissão de NFS-e. Só o administrador (João), no PC dele. A tela é do Painel (telas/notas/); quem monta, assina e
// envia a nota é o projeto NFS-e Automática, que roda no PC que o hospeda e é alcançado por /nfse/ (direto ou pela rede dos PCs).
// Quem não é o administrador continua vendo a página como antes. As solicitações dos hóspedes continuam na Caixa de entrada.
// Desligada no PC que a hospeda: o João digita a senha do certificado aqui e o Painel a liga sem janela preta (ADR-17).
import { useEffect, useLayoutEffect, useMemo, useRef, useState } from "react";
import "./notas/Notas.css";   // antes das telas: a folha de cada uma ajusta as peças comuns
import { api } from "../api.js";
import Botao from "../componentes/Botao.jsx";
import Etiqueta from "../componentes/Etiqueta.jsx";
import { CabecalhoTela, Bolinha, AbasPilula } from "../componentes/Bloco.jsx";
import Emitir from "./notas/Emitir.jsx";
import Historico from "./notas/Historico.jsx";
import Enviar from "./notas/Enviar.jsx";
import Pendentes from "./notas/Pendentes.jsx";
import EmitirConferidas from "./notas/EmitirConferidas.jsx";
import { usarCodigo } from "./notas/conversa.js";
import { BASE_DEMO, ligarDemo } from "./notas/demo.js";
import { carregarHistorico, carregarPendentes, definirHoteis } from "./notas/acoes.js";
import { desfazerUltima, hotelDaTela, ler, limpar, mudar, useLoja } from "./notas/loja.js";
import { baseDoHotel } from "./notas/hoteis.js";
import { useAvisos } from "../componentes/Avisos.jsx";
import { definirEstilo } from "./notas/regras.js";
import { hoteisNaOrdem, naFila } from "./notas/organizar.js";

let baseGuardada = null;   // voltar para esta aba não pisca "procurando…"

function Ligada({ base, estado, podeLigar, sair, aoDesligar }) {
  const { registrarDesfazer } = useAvisos();
  useEffect(() => registrarDesfazer(desfazerUltima), [registrarDesfazer]);   // Ctrl+Z
  const loja = useLoja();
  const { aba, etapa, emissao, pendentes } = loja;
  // Os hotéis na ordem da Caixa de entrada, com o agente e a região de cada um. Projeto de um hotel só não manda a lista: é o próprio.
  const hoteis = useMemo(() => (base.hoteis?.length ? hoteisNaOrdem(base.hoteis, estado) : [{ ...base, id: "cecomtur" }]), [base, estado?.pcs, estado?.hoteis, estado?.pc]);   // eslint-disable-line react-hooks/exhaustive-deps
  // Só a aba Emitir muda de hotel; pendentes, histórico e envio continuam sendo os do Cecomtur.
  const doHotel = baseDoHotel(base, aba === "emitir" ? hotelDaTela(loja) : aba === "pendentes" && loja.hotelLista ? loja.hotelLista : "cecomtur");
  definirEstilo(doHotel.descricao_estilo);   // a prévia da descrição segue o formato da nota real do hotel (ex.: Rondonópolis)
  useEffect(() => { if (base.emissao) carregarHistorico(); }, [base.emissao, base.token]);
  definirHoteis(base.hoteis);   // antes dos efeitos: os pendentes já saem com os outros hotéis
  useEffect(() => {   // o formulário novo aparece sozinho (a planilha chega ao Painel em segundos)
    // Normal: a cada 20 s. Se falhar (internet caiu, Painel travado ou voltando), tenta em 5, 10, 20, 40 s e fica em 60 s:
    // não insiste a cada segundo num PC que já está em apuros. Voltou a internet ou a janela: tenta na hora.
    let vivo = true, relogio = null;
    const proxima = () => {
      const falhas = ler().falhasLista;
      return falhas ? Math.min(60000, 5000 * 2 ** (falhas - 1)) : 20000;
    };
    const ciclo = async (agora) => {
      clearTimeout(relogio);
      if (agora || !document.hidden) await carregarPendentes();
      if (vivo) relogio = setTimeout(() => ciclo(false), proxima());
    };
    const volta = () => { if (!document.hidden) ciclo(true); };
    ciclo(true);
    window.addEventListener("online", volta);
    document.addEventListener("visibilitychange", volta);
    return () => { vivo = false; clearTimeout(relogio); window.removeEventListener("online", volta); document.removeEventListener("visibilitychange", volta); };
  }, []);
  const esperando = naFila(loja);
  const dias = doHotel.certificado_dias;   // na lista, cada hotel mostra o dele; aqui vai o de quem emite
  const etiquetas = (
    <>
      {doHotel.perfil !== "producao" && <Etiqueta tipo="azul" icone="alerta">Modo de teste: não vale como nota</Etiqueta>}
      {(aba === "emitir" || !(base.hoteis?.length > 1)) && Number.isInteger(dias) && dias <= 30 && (
        <Etiqueta tipo={dias < 0 ? "vermelho" : "ambar"} icone="alerta">{dias < 0 ? "Certificado vencido: a nota será recusada" : `Certificado vence em ${dias} ${dias === 1 ? "dia" : "dias"}`}</Etiqueta>
      )}
      {podeLigar && aba !== "emitir" && <Botao pequeno tipo="fantasma" icone="cadeado" desligado={!!emissao?.enviando} onClick={sair}>Sair do certificado</Botao>}
    </>
  );
  const conferindo = aba === "emitir" && etapa === "conferente";   // na conferência, o lugar das abas é da barra de Conferir e Emitir
  const papel = useRef(null);
  useLayoutEffect(() => { if (papel.current && !(aba === "pendentes" && ler().ultimo)) papel.current.scrollTop = 0; }, [aba]);   // no celular a página rola inteira: cada seção começa do alto (a lista volta ao pedido de onde ele saiu)
  return (
    <main ref={papel} className={`principal nf${conferindo ? " conferindo" : ""}`}>
      <div className="nf-tela">
        {aba === "pendentes" ? <Pendentes base={base} hoteis={hoteis} etiquetas={etiquetas} aoDesligar={aoDesligar} />
          : aba === "emitir" ? <Emitir base={doHotel} geral={base} etiquetas={etiquetas} aoDesligar={aoDesligar} />
            : (
              <>
                <CabecalhoTela icone="nota" titulo="Notas fiscais" explica={aba === "historico" ? "Notas emitidas hoje e ontem" : "Enviar as notas prontas aos hóspedes"}>{etiquetas}<EmitirConferidas base={base} aoDesligar={aoDesligar} /></CabecalhoTela>
                <div className="nf-rola nf-secao">{aba === "historico" ? <Historico hoteis={base.hoteis} /> : <Enviar hoteis={base.hoteis} />}</div>
              </>
            )}
        {!conferindo && (
          <nav className="nf-baixo" aria-label="Seções de Notas fiscais">
            <AbasPilula rotulo="Pendentes, histórico ou enviar" valor={aba} aoEscolher={(v) => mudar({ aba: v })}
              opcoes={[["pendentes", pendentes ? `Pendentes (${esperando.length})` : "Pendentes"], ["historico", "Histórico"], ["enviar", "Enviar"]]} />
          </nav>
        )}
      </div>
    </main>
  );
}

export default function Notas({ irPara, admin, estado, demo = false }) {
  ligarDemo(demo);   // antes de qualquer leitura: na demonstração a aba usa só dados inventados
  const [situacao, setSituacao] = useState(demo ? "ligada" : admin ? (baseGuardada ? "ligada" : "verificando") : "sem_acesso");   // verificando · ligada · desligada · sem_acesso
  const [base, setBase] = useState(demo ? BASE_DEMO : baseGuardada);
  const [motivo, setMotivo] = useState("");
  const [tentativa, setTentativa] = useState(0);
  const [podeLigar, setPodeLigar] = useState(false);   // a tela é deste PC: mostra o campo de senha
  const [senha, setSenha] = useState("");
  const [senha2, setSenha2] = useState("");   // opcional: hotel cujo certificado tem outra senha (Braz)
  const [ligando, setLigando] = useState(false);
  const [recusa, setRecusa] = useState("");
  const { recado } = useAvisos();

  useEffect(() => {
    if (demo) { setBase(BASE_DEMO); setSituacao("ligada"); return undefined; }
    if (!admin) { setSituacao("sem_acesso"); return undefined; }
    let vivo = true;
    (async () => {
      if (!baseGuardada) setSituacao("verificando");
      try {
        const sessao = await api("/api/nfse/sessao", {});            // só o administrador no PC dele ganha o cookie do quadro
        if (!sessao?.ok) { if (vivo) setSituacao("sem_acesso"); return; }
        if (vivo) setPodeLigar(Boolean(sessao.entrar));
        const r = await fetch("/nfse/api/base", { cache: "no-store", credentials: "same-origin" });
        let j = null;
        try { j = await r.json(); } catch { /* resposta sem JSON */ }
        if (!vivo) return;
        if (r.ok && j && !j.erro) {
          usarCodigo(j.token);
          baseGuardada = j;
          setBase(j);
          setSituacao("ligada");
          return;
        }
        baseGuardada = null;
        setMotivo(j?.erro || "");
        setSituacao("desligada");
      } catch {
        if (vivo) { setMotivo(""); setSituacao("desligada"); }
      }
    })();
    return () => { vivo = false; };
  }, [admin, tentativa, demo]);

  async function entrar(ev) {
    ev.preventDefault();
    if (!senha || ligando) return;
    setLigando(true);
    setRecusa("");
    try {
      const r = await api("/api/nfse/entrar", { senha, senha2 });
      if (r?.ok) { if (r.motivo) recado(r.motivo); setTentativa((n) => n + 1); }
      else setRecusa(r?.motivo || "Não consegui ligar a tela.");
    } catch {
      setRecusa("O Painel deste PC não respondeu.");
    } finally {
      setSenha("");                                    // a senha não fica na tela
      setSenha2("");
      setLigando(false);
    }
  }

  async function sair() {
    await api("/api/nfse/sair", {});
    baseGuardada = null;
    usarCodigo("");
    limpar(true);                                      // os dados da reserva e o histórico saem da memória
    setSituacao("verificando");
    setTentativa((n) => n + 1);
  }
  const perdeu = () => { baseGuardada = null; setSituacao("verificando"); setTentativa((n) => n + 1); };

  if (situacao === "ligada" && base) return <Ligada base={base} estado={estado} podeLigar={podeLigar} sair={sair} aoDesligar={perdeu} />;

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
            <label className="campo-rot" htmlFor="nfse-senha2">Segunda senha (só se algum hotel tiver outra senha)</label>
            <input id="nfse-senha2" className="campo" type="password" autoComplete="off" value={senha2}
              onChange={(ev) => setSenha2(ev.target.value)} />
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
