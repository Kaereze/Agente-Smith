// Demonstração da aba Notas fiscais (PAINEL_DEMO_EM_CASA.bat e EDITAR_TELA_EM_CASA.bat): hotéis e cidades da empresa, hóspedes INVENTADOS,
// nada é lido nem emitido. Ligada só quando o Painel está em modo demonstração (estado.demo). CPF e CNPJ são os números de exemplo de sempre
// (dígitos certos, para a tela dizer "CPF confere"); telefones e CNPJ dos hotéis são zeros. As respostas da tela de emissão: demoNota.js.
let ativo = false;
export const ligarDemo = (v) => { ativo = !!v; };
export const emDemo = () => ativo;

// nome como no Cadastro_Hoteis (para achar o agente), agente se o cadastro não tiver, cidade, código do município e se é do Simples
const HOTEIS = [
  ["cecomtur", "Cecomtur", "João", "Florianópolis / SC", "4205407", false], ["aquarius", "Aquarius", "Cristian", "Porto Velho / RO", "1100205", true],
  ["aracaju", "Aracaju", "Clara", "Aracaju / SE", "2800308", true], ["atlantico", "Atlântico", "Bernardo", "Balneário Piçarras / SC", "4212809", true],
  ["bahia", "Bahia", "João", "Salvador / BA", "2927408", true], ["corais", "Baía dos Corais", "Bernardo", "Tamandaré / PE", "2614857", true],
  ["bellomare", "Bello Mare", "Bernardo", "Natal / RN", "2408102", false], ["boaviagem", "Boa Viagem", "João", "Recife / PE", "2611606", false],
  ["coimbra", "Coimbra", "João", "Fortaleza / CE", "2304400", false], ["jangadeiro", "Jangadeiro", "João", "Aracaju / SE", "2800308", true],
  ["mirante", "Mirante Foz", "Clara", "Foz do Iguaçu / PR", "4108304", true], ["rondonopolis", "Rondonópolis", "João", "Rondonópolis / MT", "5107602", true],
];
const COMUM = { perfil: "teste", serie: "1", cod_trib_nac: "090101", nbs: "103031100", ultima_nota: null, emissao: false, motivo: "é uma demonstração, nada é emitido" };
const fichaDe = ([id, nome, agente, municipio, cod_municipio, simples], i) => ({
  ...COMUM, id, nome, agente, municipio, cod_municipio, prestador_cnpj: String(i).padStart(14, "0"), prestador_fone: "0000000000", email: `nota.${id}@exemplo.com.br`,
  p_tot_trib: simples ? [null, null, null] : ["11.33", "0.00", "5.00"], p_tot_trib_sn: simples ? "2.00" : null, certificado_dias: id === "coimbra" ? 12 : 200,
  descricao_estilo: id === "rondonopolis" ? "despesas_total" : "",
});
export const BASE_DEMO = { ...fichaDe(HOTEIS[0], 0), token: "demo", hoteis: HOTEIS.map(fichaDe) };

const CPF = ["11144477735", "52998224725", "12345678909", "01234567890", "98765432100"], CNPJ = ["11222333000181", "12345678000195"];
const D = "diarias", C = "consumo", E = "estacionamento";
// hotel, dias atrás, hora, quem recebe, documento, noites, itens pedidos, diária (o que o "print" vai mostrar), consumo, estacionamento, o resto
const PEDIDOS = [
  ["cecomtur", 0, "06:52", "Marina Exemplo Costa", CPF[0], 2, [D, C], 289, 46, 0, { valor: "R$ 624,00", acompanhantes: "Tiago Exemplo Costa" }],
  ["cecomtur", 0, "05:37", "Exemplo Viagens Ltda", CNPJ[0], 3, [D], 310, 0, 0, { titular: "Paulo Teste Moreira", doc_titular: CPF[1], valor: "930", descricao: "Colocar o nome do hóspede na nota: Paulo Teste Moreira" }],
  ["cecomtur", 1, "22:18", "Helena Modelo Duarte", CPF[2], 4, [D], 275, 0, 0, { partes: 2, acompanhantes: "Rafael Modelo Duarte", descricao: "Preciso de duas notas, metade para cada um" }],
  ["boaviagem", 0, "06:20", "Caio Fictício Ramos", CPF[3], 1, [D], 255, 0, 0, { valor: "255,00" }],
  ["coimbra", 1, "21:46", "Lívia Exemplo Nunes", CPF[4], 5, [D, E], 230, 0, 125, { separar: true, valor: "R$ 1.275,00", descricao: "O estacionamento em nota separada, por favor" }],
  ["jangadeiro", 0, "04:55", "Otávio Teste Barros", CPF[1], 2, [D, C], 198, 32.5, 0, {}],
  ["rondonopolis", 1, "19:30", "Construtora Modelo Ltda", CNPJ[1], 3, [D], 244, 0, 0, { titular: "Igor Fictício Prado", doc_titular: CPF[0], valor: "732" }],
  ["bahia", 0, "06:05", "Beatriz Demo Farias", CPF[2], 2, [D, C, E], 340, 88, 60, { valor: "R$ 828,00" }],
  ["atlantico", 0, "02:14", "Samuel Exemplo Prates", CPF[3], 3, [D], 265, 0, 0, { valor: "R$ 795,00" }],
  ["corais", 1, "23:41", "Natália Teste Leal", CPF[4], 6, [D, C], 410, 212.4, 0, { acompanhantes: "Davi Teste Leal, Laura Teste Leal" }],
  ["bellomare", 1, "20:12", "Vicente Modelo Aguiar", CPF[0], 2, [D], 220, 0, 0, { valor: "não lembro o valor" }],
  ["aracaju", 0, "03:33", "Elisa Fictícia Braga", CPF[1], 1, [D, C], 185, 21, 0, { em_tratamento: true }],
  ["mirante", 0, "06:44", "Renato Demo Sales", CPF[2], 2, [D, E], 305, 0, 50, { titular: "Sofia Demo Sales", doc_titular: CPF[3], valor: "R$ 660,00" }],
  ["aquarius", 1, "18:27", "Júlia Exemplo Torres", CPF[4], 3, [], 172, 0, 0, { informacoes: "Só a hospedagem, por favor", semContato: true }],
];
const TEXTO = { [D]: "Diárias", [C]: "Consumo", [E]: "Estacionamento" };
const diaBR = (volta) => new Date(Date.now() - volta * 864e5).toLocaleDateString("pt-BR");
const emailDe = (nome) => `${nome.normalize("NFD").replace(/[^A-Za-z ]/g, "").toLowerCase().split(" ").slice(0, 2).join(".")}@exemplo.com.br`;

export function pendentesDemo() {
  return PEDIDOS.map(([hotel, volta, hora, nome, doc, noites, itens, , , , r], i) => {
    const h = BASE_DEMO.hoteis.find((x) => x.id === hotel), data = new Date(Date.now() - volta * 864e5).toLocaleDateString("sv-SE");
    const valor = Number(String(r.valor || "").replace(/[^\d,]/g, "").replace(",", ".")) || 0;
    return {
      chave: `demo-${i}`, origem: "formulario", hotel: h.nome, aba: h.nome, hotel_id: h.id, hotel_nome: h.nome, data, carimbo: `${data} ${hora}:00`,
      nome: nome.toUpperCase(), doc, titular: (r.titular || nome).toUpperCase(), doc_titular: r.doc_titular || doc, cep: r.semContato ? "" : "01001-000",
      telefone: r.semContato ? "" : "00900000000", email: r.semContato ? "" : emailDe(nome), checkin: diaBR(volta + noites), checkout: diaBR(volta),
      informacoes: r.informacoes || itens.map((x) => TEXTO[x]).join(", "), itens: itens.length ? { [D]: itens.includes(D), [C]: itens.includes(C), [E]: itens.includes(E) } : null,
      descricao: r.descricao || "", acompanhantes: r.acompanhantes || "", valor_informado: r.valor || "", valor_num: valor,
      separar_estacionamento: !!r.separar, pede_divisao: !!r.partes, partes: r.partes || 1, em_tratamento: !!r.em_tratamento, na_caixa: { emails: [], lido: i % 2 === 0 },
    };
  });
}

// O que a Receita responderia deste CNPJ de exemplo
export const empresaDemo = (cnpj) => ({
  razao_social: PEDIDOS.find((p) => p[4] === cnpj)?.[3] || "Empresa de Exemplo Ltda", descricao_situacao_cadastral: "ATIVA", logradouro: "Rua do Exemplo", numero: "100",
  bairro: "Centro", cep: "01001000", codigo_municipio_ibge: "0000000", municipio: "Cidade Exemplo", uf: "SC",
});

// O que o sistema do hotel mostraria desta reserva (é o que o "print de exemplo" traz)
export function reservaDemo(chave) {
  const i = PEDIDOS.findIndex((_, n) => chave === `demo-${n}`), p = PEDIDOS[i];
  if (!p) return { nome: "HÓSPEDE DE EXEMPLO", doc: CPF[0], volta: 0, noites: 2, diaria: 250, consumo: 0, estacionamento: 0, estada: "410100" };
  const [, volta, , nome, doc, noites, , diaria, consumo, estacionamento, r] = p;
  return { nome: (r.titular || nome).toUpperCase(), doc: r.doc_titular || doc, volta, noites, diaria, consumo, estacionamento, estada: String(410159 + i * 13) };
}
