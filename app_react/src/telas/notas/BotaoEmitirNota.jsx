// No e-mail aberto do Cecomtur e dos outros hotéis do projeto de NFS-e: "Emitir nota" abre a MESMA tela de emissão, preenchida com o que está escrito (o formulário, o
// texto do e-mail e, se veio anexada, a nota da Decolar/Hotelbeds). Só abre a tela: conferir e emitir continua com o João.
import { useEffect, useState } from "react";
import { api } from "../../api.js";
import Botao from "../../componentes/Botao.jsx";
import Etiqueta from "../../componentes/Etiqueta.jsx";
import { pegarAnexo } from "../correio/textos.js";
import { carregarHoteis, carregarPendentes } from "./acoes.js";
import { abrirPedido } from "./Pendentes.jsx";
import { novoPedidoManual, pedidoDaSolicitacao } from "./secoes.js";
import { ehImagem, ehPdf, lerNotaFornecedor, usarNotaFornecedor } from "./fornecedor.js";
import { ler, useLoja } from "./loja.js";
import "./Notas.css";

async function pedidoDoEmailAberto(e, t, hotel) {
  const achar = () => (ler().pendentes || []).find((p) => p.na_caixa?.emails?.some((m) => m.id === e.id));
  if (!ler().pendentes || (hotel.id && !achar())) await carregarPendentes();
  const doFormulario = achar();
  if (doFormulario) return doFormulario;
  const r = await api("/api/nfse/do_email", { assunto: e.assunto, texto: t?.texto || "", ano: String(e.quando || "").slice(0, 4), remetente: e.de });
  if (!r?.ok) throw new Error(r?.motivo || "");
  const na_caixa = { pc: e.pc || "", recebido: e.quando || "", lido: e.lido !== false,
    emails: [{ id: e.id, caixa: e.caixa || "", de: e.de || "", nome: e.nome || "", hotel: e.hotel || "", assunto: e.assunto || "" }] };
  const p = pedidoDaSolicitacao({ ...r.dados, chave: `email:${e.id}`, recebido: e.quando, na_caixa });
  return { ...p, nome: p.nome || "", origem: "email", ...(hotel.id ? { hotel_id: hotel.id, hotel_nome: hotel.nome } : {}) };
}

// PDFs primeiro; imagem só as grandes (assinatura e logotipo do e-mail não são nota)
async function notaNosAnexos(e) {
  const nomes = [...(e.anexos || []).filter(ehPdf), ...(e.anexos || []).filter(ehImagem)].slice(0, 4);
  for (const nome of nomes) {
    const a = await pegarAnexo(e, nome);
    if (!a?.b64 || (ehImagem(nome) && a.tamanho < 40000)) continue;
    const arquivo = ehImagem(nome) ? await (await fetch(a.url)).blob() : null;
    const r = await lerNotaFornecedor({ nome, arquivo, b64: a.b64 });
    if (r.valor) return { nome, r };
  }
  return null;
}

export default function BotaoEmitirNota({ e, t }) {
  const [envios, setEnvios] = useState(null);   // null: ainda não sei se este PC pode emitir
  const [abrindo, setAbrindo] = useState(false);
  const [erro, setErro] = useState("");
  const { rascunhos } = useLoja();
  const [hotel, setHotel] = useState(null);   // de qual hotel é o e-mail ({} = Cecomtur); null = não emite nota daqui
  useEffect(() => {
    let vivo = true;
    setHotel(null);
    if (/cecomtur/i.test(e.hotel || "")) { setHotel({}); return undefined; }
    const caixa = String(e.caixa || "").trim().toLowerCase();
    carregarHoteis().then((lista) => { const h = lista.find((x) => x.caixa === caixa); if (vivo && h) setHotel(h); });
    return () => { vivo = false; };
  }, [e.id]);   // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => {
    let vivo = true;
    setEnvios(null); setErro("");
    if (!hotel) return undefined;
    api("/api/nfse/envios", {}).then((r) => { if (vivo && r?.ok) setEnvios(r.envios || {}); }).catch(() => {});
    return () => { vivo = false; };
  }, [e.id, hotel]);

  if (!hotel || !envios) return null;   // quem não emite não vê o botão
  const emitida = Object.values(envios).some((n) => n.email_id === e.id);
  const emAndamento = Object.values(rascunhos).some((r) => r.pedido?.na_caixa?.emails?.some((m) => m.id === e.id));

  async function abrir() {
    setAbrindo(true); setErro("");
    try {
      const p = await pedidoDoEmailAberto(e, t, hotel);
      const jaComecado = !!ler().rascunhos[p.chave] || ler().ativo === p.chave;
      abrirPedido(p);
      window.location.hash = "fila";
      if (!jaComecado) {
        const achada = await notaNosAnexos(e);
        if (achada && ler().ativo === p.chave) usarNotaFornecedor(achada.nome, achada.r);
      }
    } catch (x) {
      setErro(x?.message || "Não consegui abrir a emissão agora.");
    }
    setAbrindo(false);
  }

  return (
    <div className="nf-forn nf-forn-email">
      {emitida && !emAndamento && <Etiqueta tipo="verde">Nota emitida</Etiqueta>}
      <Botao tipo={emitida ? "fantasma" : "principal"} pequeno icone="nota" desligado={abrindo || !t || t.carregando} onClick={abrir}>
        {abrindo ? "Abrindo…" : emAndamento ? "Continuar a nota" : emitida ? "Emitir outra" : "Emitir nota"}
      </Botao>
      {erro && <p className="aviso" role="alert">{erro}</p>}
    </div>
  );
}
