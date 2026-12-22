// O alto do quadro "Dados da nota": as notas deste pedido (NF 1, NF 2…), a aberta em destaque e cada uma com a situação escrita. Trocar de
// nota guarda esta e abre a outra. Aqui também se acrescenta, separa, junta e divide nota, e se vê se a soma fecha com o total da reserva.
import Botao from "../../componentes/Botao.jsx";
import { useAvisos } from "../../componentes/Avisos.jsx";
import { brl } from "./regras.js";
import { rotulo } from "./status.js";
import { guardar, mudar, useLoja } from "./loja.js";
import { adicionarNota, chaveSecao, conservacao, dividirTotal, emitidaSecao, juntar, secoesAtuais, separar, separarOutroTomador, tirarNota, trabalhoDe } from "./secoes.js";

export default function FaixaDeNotas() {
  const e = useLoja();
  const { recado } = useAvisos();
  const todas = secoesAtuais(e);
  if (!e.ativo || !todas.length) return <h3 className="nf-titulo">Dados da nota</h3>;
  const feita = (s, i) => emitidaSecao(s) || e.feitas.includes(chaveSecao(e.ativo, i));
  const algumaFeita = todas.some(feita);
  const estado = (s, i) => (feita(s, i) ? "emitida" : e.prontas[chaveSecao(e.ativo, i)] || (i === e.secao && e.conferido) ? "conferida" : "a_conferir");
  const ir = (i) => {
    if (i === e.secao || e.emissao?.enviando) return;
    guardar("Outra nota do pedido");
    mudar((x) => { const t = secoesAtuais(x); return { secoes: t, secao: i, ...trabalhoDe(t[i]), print: x.print, emitirAoPronto: false }; });
  };
  const separarAgora = () => {
    const u = todas[0];
    guardar("Estacionamento separado");
    const nova = separar({ ...u, form: e.form });
    mudar({ secoes: nova, secao: 0, ...trabalhoDe(nova[0]), conferido: "", resposta: null });
    recado("Separei em duas notas: diárias e estacionamento, para a mesma pessoa.");
  };
  const separarOutro = () => {
    const u = todas[0];
    guardar("Estacionamento para outro tomador");
    const nova = separarOutroTomador({ ...u, form: e.form });
    mudar({ secoes: nova, secao: 0, ...trabalhoDe(nova[0]), conferido: "", resposta: null });
    recado("Separei em duas notas. A do estacionamento está sem tomador: abra a NF 2 e digite o nome e o CPF/CNPJ de quem pagou.");
  };
  const juntarAgora = () => {
    guardar("Notas juntadas");
    const nova = juntar(todas[0], todas[1]);
    mudar({ secoes: [nova], secao: 0, ...trabalhoDe(nova), conferido: "", resposta: null });
  };
  const dividir = () => {
    const r = dividirTotal(e);
    if (r.erro) { recado(r.erro); return; }
    guardar("Total dividido");
    mudar((x) => { const at = r.secoes[x.secao]; return { secoes: r.secoes, ...trabalhoDe(at), resposta: null }; });
    recado(r.aviso);
  };
  const adicionar = () => {
    if (e.emissao?.enviando) return;
    guardar("Nota adicionada");
    const novas = adicionarNota(e), ultima = novas.length - 1;
    mudar({ secoes: novas, secao: ultima, ...trabalhoDe(novas[ultima]), conferido: "", resposta: null, emitirAoPronto: false });
    recado(`NF ${novas.length} adicionada, com a mesma estada da primeira. Digite o nome, o documento e o valor dela.`);
  };
  const tirar = () => {
    const r = tirarNota(e);
    if (!r) return;
    guardar("Nota tirada");
    mudar({ secoes: r.secoes, secao: r.secao, prontas: r.prontas, ...trabalhoDe(r.secoes[r.secao]), conferido: "", resposta: null });
  };
  const podeTirar = todas.length > 1 && e.secao === todas.length - 1 && !feita(todas[e.secao], e.secao);
  const unica = todas.length === 1 && todas[0].tipo === "unica" && !algumaFeita;
  const separada = todas.length === 2 && todas[0].tipo === "diarias" && todas[1].tipo === "estacionamento";
  const divididas = todas.filter((s) => s.tipo === "dividida").length;
  const comEstacionamento = unica && e.form.inc?.estacionamento;   // só há o que separar com o estacionamento marcado
  const cons = conservacao(todas, e.leitura);
  return (
    <div className="nf-notas">
      <div className="nf-notas-topo">
        <h3 className="nf-titulo">{todas.length > 1 ? `${todas.length} notas neste pedido` : "Dados da nota"}</h3>
        <div className="nf-notas-acoes">
          {comEstacionamento && e.form.inc?.diarias && <Botao pequeno onClick={separarAgora}>Separar estacionamento</Botao>}
          {comEstacionamento && <Botao pequeno tipo="fantasma" onClick={separarOutro}>Estacionamento em outro nome</Botao>}
          {divididas > 0 && <Botao pequeno onClick={dividir}>Dividir o total por {divididas}</Botao>}
          {separada && !algumaFeita && <Botao pequeno tipo="fantasma" onClick={juntarAgora}>Juntar numa nota só</Botao>}
          {podeTirar && <Botao pequeno tipo="fantasma" icone="fechar" onClick={tirar}>Tirar esta nota</Botao>}
          <Botao pequeno tipo="fantasma" icone="somar" titulo="Adicionar outra nota a este pedido (nota dividida)" desligado={!!e.emissao?.enviando} onClick={adicionar}>Outra nota</Botao>
        </div>
      </div>
      {todas.length > 1 && (
        <ol className="nf-notas-abas" aria-label="Notas deste pedido">
          {todas.map((s, i) => (
            <li key={i}>
              <button type="button" className={`nf-nota-aba ${estado(s, i)}`} aria-current={i === e.secao ? "step" : undefined} onClick={() => ir(i)}>
                <b>{s.rotulo}</b><small>{rotulo(estado(s, i))}</small>
              </button>
            </li>
          ))}
        </ol>
      )}
      {cons && (
        <p className={`nf-situacao${cons.diferenca === 0 ? " ok" : " ruim"}`} role="status">
          Total da reserva {brl(cons.total / 100)}. Soma das notas {brl(cons.soma / 100)}: {cons.diferenca === 0 ? "fecha" : `${cons.diferenca > 0 ? "faltam" : "sobram"} ${brl(Math.abs(cons.diferenca) / 100)}`}.
        </p>
      )}
    </div>
  );
}
