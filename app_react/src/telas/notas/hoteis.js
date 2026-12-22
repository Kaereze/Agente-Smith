// Lista de hotéis da tela de Notas: procurar por nome, cidade, CNPJ ou id, sem acento e sem ligar para maiúsculas.
// A lista vem de um lugar só (o projeto de NFS-e: um arquivo por hotel). Aqui só se filtra e se escolhe o jeito de mostrar.
import { semAcento } from "../../dados/formulario.js";

export const MUITOS_HOTEIS = 6;   // até aqui os hotéis cabem em botões; acima disso a tela passa a ter busca

const so = (t) => String(t ?? "").replace(/\D/g, "");

export function filtrarHoteis(hoteis, texto) {
  const lista = hoteis || [];
  const q = semAcento(String(texto || "").trim());
  const nums = so(texto);
  if (!q) return lista;
  return lista.filter((h) => semAcento(`${h.nome || ""} ${h.municipio || ""} ${h.id || ""}`).includes(q) || (nums.length >= 3 && so(h.prestador_cnpj).includes(nums)));
}

// O pedido sem marca de hotel é do Cecomtur.
export const hotelDoPedido = (p) => p?.hotel_id || "cecomtur";

// Os dados do hotel escolhido por cima dos do projeto. "hoteis" só vem de um projeto de NFS-e que atende mais de um. O Cecomtur vem na raiz e na
// lista: fica o da raiz, com o nome e o prazo do certificado, que só a lista traz.
export function baseDoHotel(base, id) {
  const h = (base.hoteis || []).find((x) => x.id === id);
  if (!h) return base;
  return id === "cecomtur" ? { ...base, nome: h.nome, certificado_dias: h.certificado_dias } : { ...base, ...h };
}

export const nomeDoHotel = (hoteis, id) => (hoteis || []).find((h) => h.id === id)?.nome || id;
