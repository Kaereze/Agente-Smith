// A tabela do Painel (Gerência: por agente, por hotel). Uma peça só: cabeçalho pequeno, números alinhados à direita e tabulares.
// colunas = [{ chave, titulo, direita?, render?(linha) }]; linhas = [{ chave?, ...valores }]
import "./Tabela.css";

export default function Tabela({ colunas, linhas, rotulo, vazio = "Sem dados neste período." }) {
  if (!linhas.length) return <p className="resposta">{vazio}</p>;
  return (
    <div className="tabela-rolagem">
      <table className="tabela" aria-label={rotulo}>
        <thead>
          <tr>{colunas.map((c) => <th key={c.chave} scope="col" className={c.direita ? "dir" : ""}>{c.titulo}</th>)}</tr>
        </thead>
        <tbody>
          {linhas.map((l, i) => (
            <tr key={l.chave ?? i}>{colunas.map((c) => <td key={c.chave} data-titulo={c.titulo} className={c.direita ? "dir" : ""}>{c.render ? c.render(l) : l[c.chave]}</td>)}</tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
