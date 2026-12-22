// O endereço de um CEP (ViaCEP, grátis e sem chave). Só o CEP sai do computador. Na demonstração, um endereço inventado, sem internet.
import { emDemo } from "./demo.js";

export async function buscarCep(cep) {
  if (emDemo()) return { logradouro: "Rua do Exemplo", bairro: "Centro", localidade: "Cidade Exemplo", uf: "SC", ibge: "0000000" };
  return (await fetch(`https://viacep.com.br/ws/${cep}/json/`)).json();
}
