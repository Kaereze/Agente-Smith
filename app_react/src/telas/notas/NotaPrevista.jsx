// "Como fica a nota": uma folha com os mesmos blocos do DANFSe, montada do XML que vai ser enviado, ANTES de emitir.
// É só uma pré-visualização: marca d'água, sem logomarca oficial, sem número, chave ou QR Code, e sem baixar nem imprimir.
import Botao from "../../componentes/Botao.jsx";
import Janela from "../../componentes/Janela.jsx";
import { notaPrevista } from "./previaNota.js";
import "./NotaPrevista.css";

const AVISO = "Pré-visualização: não vale como documento fiscal. A nota só é válida depois de emitida.";

const Linha = ({ celulas, colunas }) => (
  <dl className={`dp-linha col-${colunas}`}>
    {celulas.map((x, i) => (
      <div key={x.rotulo + i} className={`dp-cel n${x.colunas}${x.tipo ? ` ${x.tipo}` : ""}`}>
        {x.rotulo && <dt>{x.rotulo}</dt>}
        {x.tipo !== "titulo" && <dd>{x.valor}{x.tipo === "previsto" && <small> (previsto)</small>}</dd>}
      </div>
    ))}
  </dl>
);

export default function NotaPrevista({ xml, base, cidade, aoFechar }) {
  const n = notaPrevista(xml, base, cidade);
  return (
    <Janela titulo="Como a nota vai ficar" sub={AVISO} largura={920} classe="dp-janela" aoFechar={aoFechar}
      rodape={<Botao foco onClick={aoFechar}>Voltar a conferir</Botao>}>
      <article className="dp" aria-label="Pré-visualização da NFS-e, sem valor fiscal">
        <div className="dp-marca" aria-hidden="true">{[0, 1, 2, 3, 4].map((i) => <span key={i}>PRÉ-VISUALIZAÇÃO · SEM VALOR FISCAL</span>)}</div>

        <div className="dp-topo">
          <b className="dp-selo">PRÉ-VISUALIZAÇÃO</b>
          <div>
            <h4>Como a NFS-e deve ficar</h4>
            <p className="dp-sem-valor">SEM VALOR FISCAL · NOTA AINDA NÃO EMITIDA</p>
          </div>
          <p className="dp-ambiente">Município: {n.municipio}<br />Ambiente: {n.ambiente}</p>
        </div>

        <div className="dp-ident">
          <div>{n.identificacao.map((linha, i) => <Linha key={i} celulas={linha} colunas={3} />)}</div>
          <div className="dp-qr">QR Code só depois de emitida</div>
        </div>

        {n.blocos.map((bloco, i) => (bloco.aviso
          ? <p key={i} className="dp-aviso">{bloco.aviso}</p>
          : <div key={i} className="dp-bloco">{bloco.linhas.map((linha, j) => <Linha key={j} celulas={linha} colunas={4} />)}</div>))}

        <div className="dp-bloco dp-info">
          <b>INFORMAÇÕES COMPLEMENTARES</b>
          <p>{n.informacoes}</p>
        </div>

        <p className="dp-rodape">{AVISO}</p>
      </article>
      <p className="dp-nota">
        Número, chave, QR Code e data são criados pelo governo na emissão.
        {n.comUltimaNota ? " Nome, endereço e alíquota do hotel vieram da última nota emitida." : ""}
      </p>
    </Janela>
  );
}
