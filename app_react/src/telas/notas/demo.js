// Demonstração da aba Notas fiscais (PAINEL_DEMO_EM_CASA.bat): nomes de hotéis da empresa, hóspedes INVENTADOS, nada é lido nem emitido.
// Ligada só quando o Painel está em modo demonstração (estado.demo). Os CPFs são gerados com dígitos certos para a tela dizer "CPF confere".
let ativo = false;
export const ligarDemo = (v) => { ativo = !!v; };
export const emDemo = () => ativo;

const HOTEIS = ["Cecomtur", "Aquarius", "Aracaju", "Atlântico", "Baía dos Corais", "Bello Mare", "Boa Viagem", "Campo Grande", "Coimbra", "Jangadeiro", "Mirante", "Rondonópolis"];
const NOMES = ["Ana Exemplo Souza", "Bruno Teste Lima", "Carla Modelo Ramos", "Diego Ficticio Alves", "Elisa Demo Pereira", "Fabio Exemplo Costa", "Gisele Teste Nunes",
  "Hugo Modelo Barros", "Irene Ficticia Melo", "Jorge Demo Rocha", "Karen Exemplo Dias", "Luis Teste Moraes", "Marta Modelo Freitas", "Nelson Ficticio Cunha"];

function cpf(seed) {   // CPF válido inventado: 9 dígitos a partir da semente e os 2 de conferência
  const d = Array.from({ length: 9 }, (_, i) => (seed * 7 + i * 3 + (seed % 5)) % 10);
  for (let n = 9; n < 11; n += 1) {
    const soma = d.reduce((s, x, i) => s + x * (n + 1 - i), 0);
    d.push(((soma * 10) % 11) % 10);
  }
  return d.join("");
}

export const BASE_DEMO = {
  nome: "Cecomtur", perfil: "teste", serie: "1", municipio: "Florianópolis", prestador_cnpj: "00000000000000", p_tot_trib_sn: 4.5,
  emissao: false, token: "demo",   // emissão desligada: o botão Emitir fica travado
  hoteis: HOTEIS.map((nome, i) => ({
    id: i === 0 ? "cecomtur" : `demo${i}`, nome, email: `demo${i}@exemplo.invalido`, municipio: "Cidade Exemplo", prestador_cnpj: `0000000000${String(i).padStart(4, "0")}`,
    perfil: "teste", serie: "1", p_tot_trib_sn: 4.5, certificado_dias: 200,
  })),
};

export function pendentesDemo() {
  const hoje = new Date();
  const dia = (volta) => new Date(hoje.getTime() - volta * 864e5).toLocaleDateString("sv-SE");
  return NOMES.map((nome, i) => {
    const h = BASE_DEMO.hoteis[i % BASE_DEMO.hoteis.length];
    const dataIso = dia(i < 9 ? 0 : 1);
    return {
      chave: `demo-${i}`, nome: nome.toUpperCase(), doc: cpf(i + 11), hotel: h.nome, aba: h.nome, hotel_id: h.id, hotel_nome: h.nome,
      data: dataIso, carimbo: `${dataIso} ${String(7 + (i % 11)).padStart(2, "0")}:${String((i * 7) % 60).padStart(2, "0")}:00`,
      checkin: `1${i % 9}/12/2026`, checkout: `2${i % 9}/12/2026`, partes: i === 3 ? 2 : 1, pede_divisao: i === 3, origem: "formulario",
      estada: i % 3 === 0 ? "" : String(410000 + i * 13), na_caixa: { emails: [], lido: i % 2 === 0 },
    };
  });
}
