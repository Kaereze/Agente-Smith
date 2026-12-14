// Robô: o que ele está fazendo (Agora) e o que aconteceu (Registro). Só dados reais (/api/estado, /api/correio, /api/atividade).
import { useEffect, useState } from "react";
import { useAvisos } from "../componentes/Avisos.jsx";
import { atrasoDoRobo, comoResolver, fraseDoAviso } from "../dados/avisos.js";
import { api } from "../api.js";
import Icone from "../componentes/Icone.jsx";
import Botao from "../componentes/Botao.jsx";
import CarregandoTela from "../componentes/CarregandoTela.jsx";
import Conta from "../componentes/Conta.jsx";
import Etiqueta from "../componentes/Etiqueta.jsx";
import { CabecalhoTela, Pergunta, ComoLer, Bolinha, AbasPilula } from "../componentes/Bloco.jsx";
import useAtividade from "../dados/useAtividade.js";
import { enviarPendentes } from "../dados/acoes.js";
import { pedidosAtrasados, quandoDoCarimbo } from "../dados/resumo.js";
import "./Robo.css";

const horaCurta = (d) => (d ? d.toLocaleTimeString("pt-BR", { hour: "2-digit", minute: "2-digit" }) : "—");

function Etapas({ p }) {   // 4 etapas: recebido · enviado ao hotel · NF emitida · NF enviada ao hóspede
  const feitas = [true, !!p.enviado, (p.nfs || []).length > 0, p.situacao === "concluida" && !p.envio_pendente];
  const proxima = feitas.indexOf(false);
  return (
    <span className="etapas" role="img" aria-label={`${feitas.filter(Boolean).length} de 4 etapas feitas`}>
      {feitas.map((f, i) => <i key={i} className={f ? "feita" : i === proxima ? "agora" : ""} style={{ "--k": i }} />)}
    </span>
  );
}

function Agora({ estado, r, soVer }) {
  const [enviando, setEnviando] = useState("");
  const status = estado.status || {};
  const agora = new Date();
  const fila = (estado.fila || []).filter((p) => !p.enviado).map((p) => ({ ...p, quando: quandoDoCarimbo(p.carimbo) }))
    .sort((a, b) => (a.quando || 0) - (b.quando || 0));
  const nAtraso = atrasoDoRobo(estado.saude);
  const atrasados = nAtraso ? pedidosAtrasados(fila, agora) : [];
  const pausado = status.ligado === false;
  const hoteisAtraso = Object.entries(atrasados.reduce((m, p) => ({ ...m, [p.hotel]: (m[p.hotel] || 0) + 1 }), {})).sort((a, b) => b[1] - a[1]);
  const porHotel = hoteisAtraso.slice(0, 4).map(([h, n]) => `${h} (${n})`).join(", ") + (hoteisAtraso.length > 4 ? " e outros" : "");
  const enviarAgora = async () => {
    setEnviando("Pedindo ao robô…");
    setEnviando((await enviarPendentes()).texto);
  };
  return (
    <>
      {nAtraso > 0 && (
        <section className="faixa-alerta vidro entra">
          <Bolinha icone="alerta" tipo="vermelha" anim="pulsa" />
          <div><b>{nAtraso === 1 ? "1 pedido está" : `${nAtraso} pedidos estão`} sem envio ao hotel há mais de 2 h</b><small>{porHotel}. {pausado ? "O robô está pausado: ligue para ele voltar a enviar."
            : "O robô está ligado, mas estes não saíram. Clique em Enviar agora; se continuarem, veja a aba Registro."}</small></div>
          <Botao tipo="principal" icone="enviar" desligado={soVer} titulo={soVer ? "Este PC só visualiza" : "Pede ao robô para enviar agora"} onClick={enviarAgora}>Enviar agora</Botao>
        </section>
      )}
      {enviando && <p className="robo-recado" role="status">{enviando}</p>}
      <div className="robo-grade">
        <section className="bloco vidro entra" style={{ "--i": 1 }}>
          <Pergunta assunto="Fila">O que está esperando para ir ao hotel?</Pergunta>
          <p className="resposta"><b>{fila.length} pedidos</b> ainda não foram para a caixa do hotel.</p>
          <ComoLer>Cada pedido tem 4 etapas: recebido, enviado ao hotel, NF emitida e NF enviada ao hóspede. Verde = feita · azul = a próxima · cinza = falta.</ComoLer>
          <div className="fila">
            {fila.slice(0, 9).map((p, i) => (
              <div className="fila-linha entra" style={{ "--i": i }} key={p.chave + p.linha}>
                <Bolinha icone="caixa" tamanho={34} anim={i === 0 ? "pula" : undefined} />
                <span className="fila-texto"><b>{p.hotel}</b><small>{p.nome || p.email} · chegou às {horaCurta(p.quando)}</small></span>
                <Etapas p={p} />
              </div>
            ))}
            {fila.length === 0 && <p className="vazio-fila">Nada esperando: todos os pedidos já foram para os hotéis.</p>}
          </div>
          {fila.length > 9 && <span className="mais">E mais {fila.length - 9} pedidos.</span>}
        </section>
        <div className="robo-lado">
          <section className="bloco vidro entra" style={{ "--i": 2 }}>
            <Pergunta assunto="Hoje">Quanto saiu hoje?</Pergunta>
            <div className="dois-numeros">
              <div><small>Pedidos de hoje já no hotel</small><b><Conta valor={(estado.fila || []).filter((p) => p.enviado && p.data === r.hoje).length} /></b></div>
              <div><small>NF enviadas aos hóspedes</small><b className="verde"><Conta valor={r.nfHoje} /></b></div>
            </div>
          </section>
          <section className="bloco vidro entra" style={{ "--i": 3 }}>
            <Pergunta assunto="Rodadas">Quando o robô rodou?</Pergunta>
            <div className="fato-linha"><Bolinha icone="relogio" tipo="azul" tamanho={34} anim="gira" /><span><b>Última rodada</b><small>{status.ultima_execucao || "ainda não registrada"}</small></span></div>
            {status.resumo && <div className="fato-linha"><Bolinha icone="check" tamanho={34} anim="pulsa" /><span><b>O que fez</b><small>{status.resumo}</small></span></div>}
            {status.resposta && <div className="fato-linha"><Bolinha icone="robo" tipo="cinza" tamanho={34} anim="pisca" /><span><b>Último recado do robô</b><small>{status.resposta}</small></span></div>}
          </section>
        </div>
      </div>
    </>
  );
}

const TIPOS_EVENTO = [["tudo", "Tudo"], ["entrada", "Entradas"], ["saida", "Saídas"], ["aviso", "Avisos e erros"]];
function tipoDoEvento(ev) {
  const t = `${ev.tipo || ""} ${ev.detalhe || ""}`.toLowerCase();
  if (/erro|falh|aviso|não /.test(t)) return "aviso";
  if (/enviad|envio|saiu|respond/.test(t)) return "saida";
  return "entrada";
}

function Registro() {
  const { atividade } = useAtividade();
  const [filtro, setFiltro] = useState("tudo");
  const [busca, setBusca] = useState("");
  const eventos = (atividade?.eventos || []).map((ev) => ({ ...ev, k: tipoDoEvento(ev) }));
  const vistos = eventos.filter((ev) => (filtro === "tudo" || ev.k === filtro) &&
    (!busca || JSON.stringify(ev).toLowerCase().includes(busca.toLowerCase())));
  const contar = (k) => (k === "tudo" ? eventos.length : eventos.filter((e) => e.k === k).length);
  const cor = { entrada: ["envelope", "azul"], saida: ["check", "verde"], aviso: ["alerta", "ambar"] };
  return (
    <section className="bloco vidro entra registro">
      <div className="registro-filtros">
        <AbasPilula rotulo="Mostrar" valor={filtro} aoEscolher={setFiltro} opcoes={TIPOS_EVENTO.map(([v, t]) => [v, `${t} ${contar(v)}`])} />
        <span style={{ flex: 1 }} />
        <label className="busca-pilula"><Icone nome="busca" tamanho={16} />
          <input type="search" value={busca} onChange={(e) => setBusca(e.target.value)} placeholder="Procurar hóspede ou hotel" aria-label="Procurar no registro" /></label>
      </div>
      <ComoLer>Tudo o que o robô e os PCs fizeram, do mais novo para o mais antigo. Azul = chegou · verde = saiu · âmbar = aviso ou erro.</ComoLer>
      <div className="registro-lista" key={filtro}>
        {vistos.length === 0 && <p className="vazio-fila">{eventos.length ? "Nada com esse filtro." : "Ainda não há nada registrado hoje."}</p>}
        {vistos.slice(0, 60).map((ev, i) => (
          <div className="fila-linha entra" style={{ "--i": Math.min(i, 10) }} key={i}>
            <span className="registro-hora">{String(ev.quando || "").slice(11, 16)}</span>
            <Bolinha icone={cor[ev.k][0]} tipo={cor[ev.k][1]} tamanho={32} />
            <span className="fila-texto"><b>{[ev.tipo, ev.pedido].filter(Boolean).join(" · ")}</b><small>{[ev.hotel, ev.agente ? `PC de ${ev.agente}` : ev.pc, ev.detalhe].filter(Boolean).join(" · ")}</small></span>
          </div>
        ))}
      </div>
    </section>
  );
}

// Os avisos do sistema que o robô conhece, com o "Como resolver" (passos copiáveis para mandar a quem está no PC)
function Avisos({ saude: todos, admin, irPara }) {
  const { recado } = useAvisos();
  const [aberto, setAberto] = useState({});
  const saude = (todos || []).filter((a) => comoResolver(a.texto).ver !== "robo");   // "sem envio ao hotel" já está na faixa de baixo, com o "Enviar agora"
  if (!saude.length) return null;
  return (
    <section className="bloco vidro entra robo-avisos" style={{ "--i": 0 }}>
      <Pergunta assunto="Avisos">O que está atrapalhando o robô?</Pergunta>
      {saude.slice(0, 6).map((a, i) => {
        const [titulo, sub] = fraseDoAviso(a.texto), aj = comoResolver(a.texto);
        return (
          <div key={i} className={`robo-aviso${a.nivel === "aviso" ? "" : " grave"}`}>
            <Bolinha icone="alerta" tipo={a.nivel === "aviso" ? "ambar" : "vermelha"} tamanho={34} anim="treme" />
            <div className="ra-txt"><b>{titulo}</b>{sub && <small>{sub}</small>}
              {aj.passos && aberto[i] && (
                <div className="ra-passos"><ol>{aj.passos.map((p) => <li key={p}>{p}</li>)}</ol>
                  <Botao pequeno icone="copiar" onClick={async () => { try { await navigator.clipboard.writeText(aj.passos.map((p, k) => `${k + 1}. ${p}`).join("\n")); recado("Instruções copiadas"); } catch { recado("Não deu para copiar agora", true); } }}>Copiar instruções</Botao></div>
              )}
            </div>
            {aj.passos ? <Botao pequeno onClick={() => setAberto({ ...aberto, [i]: !aberto[i] })}>{aberto[i] ? "Fechar" : "Como resolver"}</Botao>
              : admin ? <Botao pequeno onClick={() => irPara("maquinas")}>Ver no Monitoramento</Botao> : null}
          </div>
        );
      })}
    </section>
  );
}

// Ligar / pausar o envio automático. Pausar pede um 2º clique em 5 s (os pedidos ficam esperando enquanto estiver pausado).
function BotaoLigar({ ligado, soVer, admin, reler }) {
  const { recado } = useAvisos();
  const [confirma, setConfirma] = useState(false);
  useEffect(() => { if (!confirma) return undefined; const t = setTimeout(() => setConfirma(false), 5000); return () => clearTimeout(t); }, [confirma]);
  const mudar = async () => {
    if (ligado && !confirma) { setConfirma(true); return; }
    setConfirma(false);
    const r = await api("/api/robo/ligado", { ligado: !ligado });
    if (r.ok === false) return recado(r.motivo || r.erro || "Não deu certo", true);
    recado(ligado ? "Envio automático pausado: os pedidos ficam esperando" : "Robô ligado: volta a copiar e enviar");
    reler?.();
  };
  return (
    <Botao tipo={ligado ? (confirma ? "perigo" : "vidro") : "verde"} icone={ligado ? "desligar" : "robo"} desligado={soVer || !admin}
      titulo={soVer ? "Este PC só visualiza" : !admin ? "Só o João liga ou pausa o robô" : undefined} onClick={mudar}>
      {ligado ? (confirma ? "Clique de novo para pausar" : "Pausar o robô") : "Ligar o robô"}</Botao>
  );
}

export default function Robo({ estado, r, reler, admin, irPara, carga }) {
  const [aba, setAba] = useState("agora");
  if (!estado || !r) return <CarregandoTela titulo="Lendo o robô" carga={carga} />;
  const ligado = estado.status?.ligado !== false;
  return (
    <main className="principal vidro">
      <CabecalhoTela icone="robo" titulo="Robô" explica="Copia os pedidos dos formulários e envia para a caixa de cada hotel.">
        <span className={`robo-vivo ${ligado ? "ligado" : "pausado"}`}><i /><Etiqueta tipo={ligado ? "verde" : "ambar"} icone={ligado ? "check" : "alerta"}>{ligado ? "Ligado" : "Pausado"}</Etiqueta></span>
        <BotaoLigar ligado={ligado} soVer={!!estado.so_ver} admin={admin} reler={reler} />
        <AbasPilula rotulo="Parte do robô" valor={aba} aoEscolher={setAba} opcoes={[["agora", "Agora"], ["registro", "Registro"]]} />
      </CabecalhoTela>
      {aba === "agora" ? <><Avisos saude={estado.saude} admin={admin} irPara={irPara} /><Agora estado={estado} r={r} soVer={!!estado.so_ver} /></> : <Registro />}
    </main>
  );
}
