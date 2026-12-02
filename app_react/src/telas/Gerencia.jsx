// Gerência: o relatório para o gerente. Duas abas: Resumo (o relatório em 1 minuto) e Mail Analytics (tudo o que a planilha dele tem, para ver,
// e o envio aos chefes). Os números do Mail Analytics são só lidos. Mesmo endpoint da tela de hoje: /api/relatorio_semana.
import { useEffect, useState } from "react";
import Botao from "../componentes/Botao.jsx";
import { useLigado } from "../componentes/Conta.jsx";
import SeletorPeriodo from "../componentes/SeletorPeriodo.jsx";
import { CabecalhoTela, AbasPilula } from "../componentes/Bloco.jsx";
import Resumo from "./gerencia/Resumo.jsx";
import MailAnalytics from "./gerencia/MailAnalytics.jsx";
import EnviarRelatorio from "./gerencia/EnviarRelatorio.jsx";
import { api } from "../api.js";
import "./Gerencia.css";

export default function Gerencia({ admin }) {
  const [aba, setAba] = useState("resumo");
  const [tipo, setTipo] = useState("mes");
  const [desl, setDesl] = useState(0);
  const [rel, setRel] = useState(null);
  const [copiado, setCopiado] = useState(false);
  const [enviar, setEnviar] = useState(false);
  const ligado = useLigado();
  useEffect(() => {
    let vivo = true;
    setRel(null);
    api(`/api/relatorio_semana?tipo=${tipo}&deslocamento=${desl}`).then((j) => { if (vivo) setRel(j); });
    return () => { vivo = false; };
  }, [tipo, desl]);

  const copiar = async () => {
    try { await navigator.clipboard.writeText(rel?.texto || ""); setCopiado(true); setTimeout(() => setCopiado(false), 2000); } catch { setCopiado(false); }
  };

  return (
    <main className="principal vidro">
      <CabecalhoTela icone="cadeado" titulo="Gerência" explica="O relatório para o gerente: números do Mail Analytics (só leitura) e do Painel">
        <SeletorPeriodo tipo={tipo} aoMudarTipo={(v) => { setTipo(v); setDesl(0); }} deslocamento={desl} aoMudarDeslocamento={setDesl} />
        <Botao icone="livro" onClick={copiar} desligado={!rel?.texto}>{copiado ? "Copiado" : "Copiar o texto"}</Botao>
      </CabecalhoTela>
      <div className="ger-abas">
        <AbasPilula rotulo="Parte da Gerência" valor={aba} aoEscolher={setAba} opcoes={[["resumo", "Resumo"], ["analytics", "Mail Analytics"]]} />
      </div>

      {!rel && <section className="bloco vidro">Lendo o relatório…</section>}
      {rel?.erro && <section className="bloco vidro"><p className="resposta">{rel.erro}</p></section>}
      {rel && !rel.erro && (aba === "resumo"
        ? <Resumo rel={rel} tipo={tipo} ligado={ligado} />
        : <MailAnalytics rel={rel} ligado={ligado} admin={admin} aoEnviar={() => setEnviar(true)} />)}
      {enviar && rel && <EnviarRelatorio rel={rel} tipo={tipo} deslocamento={desl} aoFechar={() => setEnviar(false)} />}
    </main>
  );
}
