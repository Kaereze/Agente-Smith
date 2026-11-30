// Endereços do Para e do Cc: aceita espaço, vírgula, ponto e vírgula e "Nome <a@x.com>", e aponta o que não é e-mail
// antes de enviar (o Outlook recusava "a@x.com b@y.com" só no PC dono). Mesmas regras de src/emails/enderecos.py.
const EMAIL = /^[^@\s<>,;:"()[\]]+@[^@\s<>,;:"()[\]]+\.[^@\s<>,;:"()[\]]+$/;
const aparar = (t) => t.replace(/^[<>"']+|[<>"']+$/g, "");

export function lerEnderecos(texto) {
  const validos = [], invalidos = [], vistos = new Set();
  let nome = [];
  for (const pedaco of String(texto || "").replace(/<\s*([^<>]*?)\s*>/g, " <$1> ").split(/[;,\s]+/)) {
    if (!pedaco) continue;
    const entreSinais = pedaco.startsWith("<");
    const limpo = aparar(aparar(pedaco).replace(/^[^@:]*:/, "")).replace(/\.+$/, "");
    if (!entreSinais && !pedaco.includes("@")) { if (limpo) nome.push(pedaco); continue; }   // pode ser o nome antes de <a@x.com>
    if (!entreSinais) invalidos.push(...nome);
    nome = [];
    if (EMAIL.test(limpo)) {
      if (!vistos.has(limpo.toLowerCase())) { vistos.add(limpo.toLowerCase()); validos.push(limpo); }
    } else invalidos.push(pedaco.replace(/^[<>]+|[<>]+$/g, ""));
  }
  return { validos, invalidos: [...invalidos, ...nome] };
}

export const juntarEnderecos = (validos) => validos.join(";");
