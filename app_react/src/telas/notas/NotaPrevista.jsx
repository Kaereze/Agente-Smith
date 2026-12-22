// "Como fica a nota": uma folha com os mesmos blocos do DANFSe, montada do XML que vai ser enviado, ANTES de emitir.
// É só uma pré-visualização: marca d'água, sem logomarca oficial, sem número, chave ou QR Code, e sem baixar nem imprimir.
import Botao from "../../componentes/Botao.jsx";
import Janela from "../../componentes/Janela.jsx";
import { notaPrevista } from "./previaNota.js";
import logo from "./danfse-logo.png";
import "./NotaPrevista.css";

const AVISO = "Pré-visualização: não vale como documento fiscal. A nota só é válida depois de emitida.";

// "NFS-e", CPF, CNPJ e CEP não quebram no hífen (o e-mail e o endereço compridos continuam podendo quebrar)
const inteiro = (t) => String(t).split(/(\S*[0-9A-Za-z]-[0-9A-Za-z]\S*)/).map((x, i) => (i % 2 && x.length <= 20 ? <span key={i} className="nf-nunca-quebra">{x}</span> : x));

const Linha = ({ celulas, colunas }) => (
  <dl className={`dp-linha col-${colunas}`}>
    {celulas.map((x, i) => (
      <div key={x.rotulo + i} className={`dp-cel n${x.colunas}${x.tipo ? ` ${x.tipo}` : ""}`}>
        {x.rotulo && <dt>{inteiro(x.rotulo)}</dt>}
        {x.tipo !== "titulo" && <dd>{inteiro(x.valor)}{x.tipo === "previsto" && <small> (previsto)</small>}</dd>}
      </div>
    ))}
  </dl>
);

// A folha igual ao DANFSe v2.0 que o governo gera (cabeçalho, blocos e rodapé), só que marcada em vermelho como prévia, sem validade.
export function Danfse({ xml, base, cidade }) {
  const n = notaPrevista(xml, base, cidade);
  return (
      <article className="dp" aria-label="Pré-visualização da NFS-e, sem valor fiscal">
        <div className="dp-marca" aria-hidden="true">{[0, 1, 2, 3, 4].map((i) => <span key={i}>PRÉ-VISUALIZAÇÃO · SEM VALIDADE FISCAL</span>)}</div>

        <div className="dp-topo">
          <img className="dp-logo" src={logo} alt="Nota Fiscal de Serviço Eletrônica" />
          <div>
            <h4>DANFSe v2.0</h4>
            <p className="dp-titulo2">Documento Auxiliar da NFS-e</p>
            <p className="dp-sem-valor">PRÉ-VISUALIZAÇÃO · SEM VALIDADE FISCAL</p>
          </div>
          <p className="dp-ambiente">Município: {n.municipio}<br /><small>Ambiente Gerador: {n.tpAmb}<br />Tipo de Ambiente: {n.tpAmb}</small></p>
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

        <dl className="dp-linha col-3 dp-assina">
          <div className="dp-cel"><dt>DATA CIENTIFICAÇÃO:</dt><dd>&nbsp;</dd></div>
          <div className="dp-cel"><dt>IDENTIFICAÇÃO E ASSINATURA:</dt><dd>&nbsp;</dd></div>
          <div className="dp-cel"><dt>{inteiro("N° NFS-e / CHAVE NFS-e")}</dt><dd>gerados na emissão</dd></div>
        </dl>
        <p className="dp-rodape">{AVISO}</p>
      </article>
  );
}

export default function NotaPrevista({ xml, base, cidade, aoFechar }) {
  const n = notaPrevista(xml, base, cidade);
  return (
    <Janela titulo="Como a nota vai ficar" sub={AVISO} largura={920} classe="dp-janela" aoFechar={aoFechar}
      rodape={<Botao foco onClick={aoFechar}>Voltar a conferir</Botao>}>
      <Danfse xml={xml} base={base} cidade={cidade} />
      <p className="dp-nota">
        Número, chave, QR Code e data são criados pelo governo na emissão.
        {n.comUltimaNota ? " Nome, endereço e alíquota do hotel vieram da última nota emitida." : ""}
      </p>
    </Janela>
  );
}
