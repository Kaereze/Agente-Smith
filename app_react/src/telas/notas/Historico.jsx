// Histórico: as notas reais emitidas por este projeto neste PC (saida_nfse_real/notas_emitidas.csv). Só leitura.
import { useEffect, useState } from "react";
import Botao from "../../componentes/Botao.jsx";
import Etiqueta from "../../componentes/Etiqueta.jsx";
import Icone from "../../componentes/Icone.jsx";
import Janela from "../../componentes/Janela.jsx";
import Tabela from "../../componentes/Tabela.jsx";
import { Bolinha, ComoLer } from "../../componentes/Bloco.jsx";
import { useAvisos } from "../../componentes/Avisos.jsx";
import { semAcento } from "../../dados/formulario.js";
import { api } from "../../api.js";
import { baixarPdf, carregarHistorico, copiar, guardarNome } from "./acoes.js";
import { useLoja } from "./loja.js";
import { agruparPorEstada } from "./agrupar.js";
import { brl, cnpjDaNota, dataBR, formatarDoc, hotelDe, so, valorDaNota } from "./regras.js";

const SITUACAO = { emitida: ["verde", "Emitida"], cancelada: ["vermelho", "Cancelada"], consultar: ["ambar", "Sem resposta: consultar"] };
const quando = (iso) => (iso ? `${dataBR(iso.slice(0, 10))} ${iso.slice(11, 16)}` : "—");
const Situacao = ({ n }) => <Etiqueta tipo={SITUACAO[n.situacao]?.[0] || "cinza"}>{SITUACAO[n.situacao]?.[1] || n.situacao}</Etiqueta>;

export function hotelDaNota(n, hoteis) {
  const cnpj = cnpjDaNota(n);
  return hotelDe(n, hoteis)?.nome || (cnpj.length === 14 ? formatarDoc(cnpj) : "—");
}

export default function Historico({ hoteis }) {
  const { historico, erroHistorico } = useLoja();
  const { recado } = useAvisos();
  const [busca, setBusca] = useState("");
  const [detalhe, setDetalhe] = useState(null);
  const [envios, setEnvios] = useState({});   // o que já foi enviado por e-mail (aba Enviar)
  useEffect(() => { api("/api/nfse/envios", {}).then((r) => r?.ok && setEnvios(r.envios || {})).catch(() => {}); }, []);
  const enviada = (n) => envios[n.chave]?.enviada;
  const [baixando, setBaixando] = useState(null);   // { nota, titular, estada }: titular da reserva e nº da estada antes de salvar com o nome certo
  const [ultima, setUltima] = useState(null);       // a reserva da última nota baixada: nota dividida = mesmo titular e estada nas outras
  async function pedirEstada(n) {
    let guardado = "";
    try { guardado = String((await api("/api/nfse/nome_da_nota", { chave: n.chave }))?.nome || ""); } catch { /* digita */ }
    const partes = guardado.split(" - ");
    setDetalhe(null);
    setBaixando({ nota: n, titular: partes.length >= 3 ? partes[1] : partes.length === 2 ? partes[1] : String(n.tomador || "").toUpperCase(), estada: partes.length >= 3 ? so(partes.slice(2).join(" ")) : "" });
  }
  async function salvarNota() {
    const { nota, titular, estada } = baixando;
    setBaixando(null);
    setUltima({ n: nota.n_nfse, titular, estada });
    await guardarNome(nota.chave, titular, estada);   // o nome fica guardado: da próxima vez já vem preenchido
    baixarPdf(nota.chave, recado, `NF ${nota.n_nfse} - ${nota.tomador || ""}`.trim());
  }
  useEffect(() => { carregarHistorico(); }, []);

  // Só hoje e ontem: o que ficou para trás continua guardado (a numeração das notas depende dele), só não aparece aqui.
  const ontem = new Date(Date.now() - 864e5).toLocaleDateString("sv-SE");
  const notas = (historico || []).filter((n) => !(n.emitida_em || "").slice(0, 10) || (n.emitida_em || "").slice(0, 10) >= ontem);
  const doMes = notas.filter((n) => n.situacao === "emitida");
  const procurado = semAcento(busca), numeros = so(busca);
  const bate = (n) => !procurado || semAcento(`${hoteis ? hotelDaNota(n, hoteis) : ""} ${n.tomador} ${n.valor} ${n.n_nfse || ""} ${n.n_dps} ${n.descricao || ""}`).includes(procurado)
    || (numeros.length >= 3 && `${so(n.documento)} ${n.chave}`.includes(numeros));
  const [agrupar, setAgrupar] = useState(true);
  const [abertos, setAbertos] = useState([]);   // grupos abertos (chaves)
  const entradas = agruparPorEstada(notas, agrupar ? envios : {}, bate);
  // uma lista só: o cabeçalho do grupo e, se aberto, as notas dele logo abaixo
  const linhas = entradas.flatMap((it, i) => (it.tipo === "nota" ? [{ ...it.nota, nota: it.nota, chave: it.nota.chave || it.nota.id_dps || `n${i}` }]
    : [{ grupo: it, chave: it.chave },
      ...(abertos.includes(it.chave) ? it.notas.map((n) => ({ ...n, nota: n, filho: true, chave: n.chave || n.id_dps })) : [])]));
  const alternar = (k) => setAbertos((a) => (a.includes(k) ? a.filter((x) => x !== k) : [...a, k]));
  const cabecalho = (g) => {
    const aberto = abertos.includes(g.chave);
    return {
      quando: <span className="nf-nunca-quebra">{quando(g.notas[0].emitida_em)}</span>,
      numero: <b className="nf-nunca-quebra">Estada {g.estada}</b>,
      hotel: hoteis ? <span className="nf-nunca-quebra">{hotelDaNota(g.notas[0], hoteis)}</span> : null,
      tomador: <>{g.notas.length} notas{g.canceladas ? ` (${g.canceladas} cancelada${g.canceladas > 1 ? "s" : ""}: o grupo não fecha mais o total)` : ""}</>,
      valor: <b className="nf-nunca-quebra">{brl(g.total / 100)}</b>,
      situacao: null,
      acoes: <span className="nf-botoes fim"><Botao pequeno tipo="fantasma" aria-expanded={aberto} onClick={() => alternar(g.chave)}>{aberto ? "Fechar" : "Ver as notas"}</Botao></span>,
    };
  };

  const colunasBase = [
    { chave: "quando", titulo: "Emitida em", render: (n) => <span className="nf-nunca-quebra">{n.filho ? "↳ " : ""}{quando(n.emitida_em)}</span> },
    { chave: "numero", titulo: "Número", render: (n) => <span className="nf-nunca-quebra">{n.n_nfse ? `NFS-e ${n.n_nfse}` : `DPS ${n.n_dps}`}</span> },
    ...(hoteis ? [{ chave: "hotel", titulo: "Hotel", render: (n) => <span className="nf-nunca-quebra">{hotelDaNota(n.nota, hoteis)}</span> }] : []),
    { chave: "tomador", titulo: "Hóspede", render: (n) => <>{n.tomador || "Não identificado"}{n.documento && <small className="nf-sub">{formatarDoc(n.documento)}</small>}</> },
    { chave: "valor", titulo: "Valor", direita: true, render: (n) => <span className="nf-nunca-quebra">{brl(valorDaNota(n))}</span> },
    { chave: "situacao", titulo: "Situação", render: (n) => (
      <span className="nf-botoes nf-nunca-quebra"><Situacao n={n} />
        {enviada(n.nota) && <span title={`Enviada por e-mail em ${quando(enviada(n.nota))}`}><Etiqueta tipo="azul">Enviada</Etiqueta></span>}</span>
    ) },
    { chave: "acoes", titulo: "", direita: true, render: (n) => (
      <span className="nf-botoes fim">
        {n.pdf && <Botao pequeno icone="baixar" onClick={() => pedirEstada(n.nota)}>Baixar</Botao>}
        <Botao pequeno tipo="fantasma" onClick={() => setDetalhe(n.nota)}>Detalhes</Botao>
      </span>
    ) },
  ];

  const colunas = colunasBase.map((c) => ({ ...c, render: (l) => (l.grupo ? cabecalho(l.grupo)[c.chave] : c.render(l)) }));

  if (historico === null) {
    return (
      <section className="bloco vidro nf-vazio">
        <p className="resposta" role="status">{erroHistorico || "Lendo o histórico…"}</p>
        {erroHistorico && <Botao icone="atualizar" onClick={carregarHistorico}>Tentar de novo</Botao>}
      </section>
    );
  }

  return (
    <section className="bloco vidro entra nf-historico">
      <div className="nf-historico-topo">
        <p className="resposta">
          {doMes.length === 0 ? "Nenhuma nota emitida hoje nem ontem." : <>Hoje e ontem: <b>{doMes.length} {doMes.length === 1 ? "nota" : "notas"}</b>, <b>{brl(doMes.reduce((a, n) => a + valorDaNota(n), 0))}</b>.</>}
        </p>
        <label className="nf-busca">
          <Icone nome="busca" tamanho={15} />
          <span className="so-leitor">Procurar nota</span>
          <input type="search" value={busca} placeholder={hoteis ? "Nome, hotel, CPF, valor ou número" : "Nome, CPF, valor ou número"} onChange={(e) => setBusca(e.target.value)} />
        </label>
        <label className="nf-agrupar"><input type="checkbox" checked={agrupar} onChange={(e) => setAgrupar(e.target.checked)} /> Agrupar por estada</label>
      </div>
      {erroHistorico && <p className="nf-situacao ruim" role="alert">{erroHistorico}</p>}
      {notas.length === 0 ? (
        <div className="nf-vazio">
          <Bolinha icone="nota" tamanho={56} />
          <p className="resposta">Nenhuma nota de hoje nem de ontem. As mais antigas ficam guardadas, só não aparecem aqui.</p>
        </div>
      ) : <Tabela rotulo="Notas emitidas" colunas={colunas} linhas={linhas} vazio="Nenhuma nota com essa busca." />}
      <ComoLer>Notas reais emitidas por este projeto neste PC. O que foi feito direto no portal do governo (emitir ou cancelar) não aparece aqui.</ComoLer>

      {baixando && (
        <Janela titulo={`Baixar a NFS-e nº ${baixando.nota.n_nfse}`} sub="O arquivo vai para a sua pasta do Dropbox" largura={520} aoFechar={() => setBaixando(null)}
          rodape={<>
            <Botao tipo="fantasma" onClick={() => setBaixando(null)}>Cancelar</Botao>
            <Botao tipo="principal" icone="baixar" onClick={salvarNota}>Salvar na minha pasta</Botao>
          </>}>
          {ultima && <p><Botao pequeno tipo="fantasma" onClick={() => setBaixando({ ...baixando, titular: ultima.titular, estada: ultima.estada })}>Mesma reserva da NF {ultima.n}</Botao></p>}
          <label className="nf-campo">
            <span>Titular da reserva (quem pediu as notas)</span>
            <input value={baixando.titular} onChange={(e) => setBaixando({ ...baixando, titular: e.target.value.toUpperCase() })} />
          </label>
          <label className="nf-campo">
            <span>Nº da estada</span>
            <input autoFocus inputMode="numeric" value={baixando.estada} placeholder="Ex.: 410159" onChange={(e) => setBaixando({ ...baixando, estada: so(e.target.value).slice(0, 12) })}
              onKeyDown={(e) => { if (e.key === "Enter") salvarNota(); }} />
          </label>
          <p className="resposta">Vai salvar como: <b>{["NF " + baixando.nota.n_nfse, baixando.titular.trim(), baixando.estada].filter(Boolean).join(" - ")}.pdf</b></p>
        </Janela>
      )}

      {detalhe && (
        <Janela titulo={detalhe.n_nfse ? `NFS-e nº ${detalhe.n_nfse}` : `DPS nº ${detalhe.n_dps}`} sub={`Emitida em ${quando(detalhe.emitida_em)}`} largura={620} aoFechar={() => setDetalhe(null)}
          rodape={<>
            <Botao icone="copiar" onClick={() => copiar(detalhe.chave || detalhe.id_dps, detalhe.chave ? "Chave copiada" : "Id da DPS copiado", recado)}>{detalhe.chave ? "Copiar chave" : "Copiar Id da DPS"}</Botao>
            {detalhe.pdf && <Botao tipo="principal" icone="baixar" onClick={() => pedirEstada(detalhe)}>Baixar o PDF</Botao>}
          </>}>
          <Situacao n={detalhe} />
          {enviada(detalhe) && <> <Etiqueta tipo="azul">Enviada em {quando(enviada(detalhe))}</Etiqueta></>}
          {detalhe.situacao === "consultar" && <p className="nf-aviso real">O governo não respondeu quando esta nota foi enviada. Consulte antes de emitir outra para o mesmo hóspede.</p>}
          <dl className="nf-resumo">
            {hoteis && <div><dt>Hotel</dt><dd>{hotelDaNota(detalhe, hoteis)}</dd></div>}
            <div><dt>Valor</dt><dd className="valor">{brl(valorDaNota(detalhe))}</dd></div>
            <div><dt>Hóspede</dt><dd>{detalhe.tomador || "Não identificado"}{detalhe.documento ? ` (${formatarDoc(detalhe.documento)})` : ""}</dd></div>
            <div><dt>Descrição</dt><dd>{detalhe.descricao || "—"}</dd></div>
            <div><dt>{detalhe.chave ? "Chave de acesso" : "Id da DPS"}</dt><dd><code>{detalhe.chave || detalhe.id_dps}</code></dd></div>
          </dl>
        </Janela>
      )}
    </section>
  );
}
