// A janela de enviar o relatório da Gerência aos chefes: confere os endereços, mostra o texto que vai e só envia com o clique.
// Sai pelo Outlook do PC principal, da conta do CECOMTUR (o mesmo caminho do notebook administrador); o PC principal ainda confere a
// lista de destinatários permitidos dele.
import { useRef, useState } from "react";
import Botao from "../../componentes/Botao.jsx";
import Icone from "../../componentes/Icone.jsx";
import Janela from "../../componentes/Janela.jsx";
import { AbasPilula } from "../../componentes/Bloco.jsx";
import { useAvisos } from "../../componentes/Avisos.jsx";
import { lerEnderecos } from "../../dados/enderecos.js";
import { api } from "../../api.js";

export default function EnviarRelatorio({ rel, tipo, deslocamento, contra = "anterior", admin = true, aoFechar }) {
  const { recado } = useAvisos();
  const [para, setPara] = useState((rel.destinatarios_sugeridos || []).join(", "));
  const [enviando, setEnviando] = useState(false), [motivo, setMotivo] = useState("");
  const { validos, invalidos } = lerEnderecos(para);
  const faltam = rel.faltam || [];
  const pode = admin && !faltam.length && validos.length > 0 && !invalidos.length && !enviando;
  const moldura = useRef(null);
  const [tema, setTemaEmail] = useState(() => { try { return localStorage.getItem("painel.temaEmail") === "escuro" ? "escuro" : "claro"; } catch { return "claro"; } });
  const setTema = (t) => { setTemaEmail(t); try { localStorage.setItem("painel.temaEmail", t); } catch { /* só nesta janela */ } };
  const ajustar = () => {   // o quadro do e-mail cresce até o tamanho do texto (no máximo 420px, depois rola)
    try { moldura.current.style.height = `${Math.min(420, moldura.current.contentDocument.body.scrollHeight + 24)}px`; } catch { /* sem leitura: fica na altura padrão */ }
  };
  const titulo = String(rel.texto || "").split("\n")[0];

  async function enviar() {
    setEnviando(true); setMotivo("");
    try {
      const r = await api("/api/relatorio/enviar", { para: validos.join(";"), tipo, deslocamento, contra, tema });
      if (r.ok) { recado(r.ja_estava ? "Esse relatório já tinha sido enviado" : `Relatório enviado a ${r.para} ${r.para === 1 ? "pessoa" : "pessoas"}`); aoFechar(); return; }
      setMotivo(r.motivo || r.erro || "Não consegui enviar.");
    } catch {
      setMotivo("O Painel deste PC não respondeu. Confira os Itens Enviados antes de tentar de novo.");
    }
    setEnviando(false);
  }

  return (
    <Janela titulo="Enviar o relatório aos chefes" sub={titulo} aoFechar={aoFechar} fecharFora={false} largura={860}
      rodape={<><Botao onClick={aoFechar}>Cancelar</Botao>
        <Botao tipo="verde" icone="enviar" desligado={!pode} titulo={admin ? undefined : "Só o administrador envia o relatório"} onClick={enviar}>{enviando ? "Enviando…" : "Enviar"}</Botao></>}>
      <label className="campo-rot" htmlFor="rel-para">Para (separe com espaço, vírgula ou ponto e vírgula)</label>
      <input id="rel-para" className="campo" value={para} onChange={(ev) => setPara(ev.target.value)} data-foco autoComplete="off" spellCheck={false} placeholder="chefe@empresa.com.br" />
      {validos.length > 0 && <div className="ger-chips">{validos.map((e) => <span key={e} className="ger-chip"><Icone nome="envelope" tamanho={13} />{e}</span>)}</div>}
      {invalidos.length > 0 && <p className="esc-erro" role="alert">Confira o endereço: “{invalidos[0]}” não é um e-mail.</p>}
      <div className="ger-email-topo"><label className="campo-rot">Como o e-mail vai chegar</label>
        <AbasPilula rotulo="Versão do e-mail" valor={tema} aoEscolher={setTema} opcoes={[["claro", "Claro"], ["escuro", "Escuro"]]} /></div>
      {faltam.length > 0 && <p className="ger-aviso"><Icone nome="alerta" tamanho={14} />Relatório preso: falta o Mail Analytics de {faltam.join(", ")}. Só dá para enviar depois que gravarem.</p>}
      <div className="ger-email">
        <dl className="ger-email-cab">
          <div><dt>De</dt><dd>{rel.remetente || "conta do CECOMTUR"}</dd></div>
          <div><dt>Para</dt><dd>{validos.length ? validos.join(", ") : <i>escreva os endereços acima</i>}</dd></div>
          <div><dt>Assunto</dt><dd><b>{titulo}</b></dd></div>
        </dl>
        <iframe ref={moldura} title="Pré-visualização do e-mail" className="ger-email-corpo" sandbox="allow-same-origin" srcDoc={`<style>body{margin:0}</style>${rel.html?.[tema] || `<pre>${rel.texto}</pre>`}`} onLoad={ajustar} />
      </div>
      {!admin && <p className="ger-aviso"><Icone nome="alerta" tamanho={14} />Você pode ver como fica, mas só o administrador envia.</p>}
      <p className="ger-aviso"><Icone nome="alerta" tamanho={14} />Sai pelo Outlook do PC principal, da conta do CECOMTUR. Depois de enviado, não volta: confira os endereços.</p>
      {motivo && <p className="esc-erro" role="alert">{motivo}</p>}
    </Janela>
  );
}
