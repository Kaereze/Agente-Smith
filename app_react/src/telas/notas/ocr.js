// Leitura do print da reserva (OCR) neste PC: a imagem não sai do computador. O leitor (tesseract.js) vai junto com o Painel e
// só carrega quando se cola o primeiro print; o dicionário de português ele busca na internet na primeira vez.
// O print tem barras cinza com o título de cada tabela (DIÁRIAS, CONSUMOS, CRÉDITOS). Reserva sem consumo ou sem pagamento
// não traz a barra respectiva. A imagem é cortada nas barras que houver e cada parte é lida sozinha (a página inteira de
// uma vez perdia blocos).

// Print tirado de dentro de um visualizador vem com uma moldura escura, e ela fazia o leitor perder a 1ª linha do canto
// (o "ESTADA Nº"). Tira só o que é escuro nas beiradas.
async function tirarMoldura(arquivo) {
  const bmp = await createImageBitmap(arquivo);
  const W = bmp.width, H = bmp.height;
  const c = document.createElement("canvas");
  c.width = W; c.height = H;
  const g = c.getContext("2d", { willReadFrequently: true });
  g.drawImage(bmp, 0, 0);
  const d = g.getImageData(0, 0, W, H).data;
  const escuro = (x, y) => { const i = (y * W + x) * 4; return 0.299 * d[i] + 0.587 * d[i + 1] + 0.114 * d[i + 2] < 90; };
  const linhaEscura = (y) => { let n = 0; for (let x = 0; x < W; x++) if (escuro(x, y)) n++; return n > W * 0.6; };
  const colunaEscura = (x) => { let n = 0; for (let y = 0; y < H; y++) if (escuro(x, y)) n++; return n > H * 0.6; };
  let cima = 0, baixo = H - 1, esq = 0, dir = W - 1;
  while (cima < baixo && linhaEscura(cima)) cima++;
  while (baixo > cima && linhaEscura(baixo)) baixo--;
  while (esq < dir && colunaEscura(esq)) esq++;
  while (dir > esq && colunaEscura(dir)) dir--;
  if (!cima && !esq && baixo === H - 1 && dir === W - 1) return arquivo;
  const folha = document.createElement("canvas"), borda = 8;
  folha.width = dir - esq + 1 + 2 * borda; folha.height = baixo - cima + 1 + 2 * borda;
  const f = folha.getContext("2d");
  f.fillStyle = "#fff"; f.fillRect(0, 0, folha.width, folha.height);
  f.drawImage(c, esq, cima, dir - esq + 1, baixo - cima + 1, borda, borda, dir - esq + 1, baixo - cima + 1);
  return new Promise((ok) => folha.toBlob(ok, "image/png"));
}

// Amplia a letra pequena do sistema e passa para tons de cinza.
async function prepararImagem(arquivo) {
  const bmp = await createImageBitmap(arquivo);
  const escala = Math.max(1, Math.min(3, 3000 / bmp.width));
  const c = document.createElement("canvas");
  c.width = Math.round(bmp.width * escala); c.height = Math.round(bmp.height * escala);
  const g = c.getContext("2d");
  g.imageSmoothingQuality = "high"; g.filter = "grayscale(1) contrast(1.4)";
  g.drawImage(bmp, 0, 0, c.width, c.height);
  return new Promise((ok) => c.toBlob(ok, "image/png"));
}

// O quadro "ESTADA Nº …/999" do canto se perde na leitura da página: é lido à parte.
async function recortarCanto(blob, ate) {          // ate = onde começa a 1ª barra (fração da altura)
  const bmp = await createImageBitmap(blob);
  const c = document.createElement("canvas");
  c.width = Math.round(bmp.width * 0.22); c.height = Math.round(bmp.height * Math.min(0.25, ate));
  c.getContext("2d").drawImage(bmp, 0, 0);
  return new Promise((ok) => c.toBlob(ok, "image/png"));
}

async function faixasDoPrint(arquivo) {
  const bmp = await createImageBitmap(arquivo);
  const W = bmp.width, H = bmp.height;
  const c = document.createElement("canvas");
  c.width = W; c.height = H;
  const g = c.getContext("2d", { willReadFrequently: true });
  g.drawImage(bmp, 0, 0);
  const d = g.getImageData(0, 0, W, H).data, barras = [], minimo = Math.max(4, H * 0.012);
  let ini = -1;
  for (let y = 0; y <= H; y++) {
    let cinza = 0;
    if (y < H) {
      for (let x = 0; x < W; x++) {
        const i = (y * W + x) * 4, r = d[i], v = d[i + 1], b = d[i + 2], l = 0.299 * r + 0.587 * v + 0.114 * b;
        if (Math.max(r, v, b) - Math.min(r, v, b) < 18 && l > 150 && l < 225) cinza++;
      }
    }
    const barra = y < H && cinza / W > 0.55;
    if (barra && ini < 0) ini = y;
    else if (!barra && ini >= 0) { if (y - ini >= minimo) barras.push([ini, y - 1]); ini = -1; }
  }
  if (!barras.length || barras.length > 3) return null;
  // o cabeçalho e o que vem depois de cada barra (o rodapé fica junto com a última)
  const faixas = [[0, barras[0][0] - 1], ...barras.map(([, fim], i) => [fim + 1, i + 1 < barras.length ? barras[i + 1][0] - 1 : H - 1])];
  return { bmp, W, barras, faixas, primeira: barras[0][0] / H };
}

// Que tabela é a da barra: pelo título escrito nela; se o leitor não entender, pela posição (a 1ª é sempre a das diárias).
const TITULOS = [[/CONSUM/i, "CONSUMOS"], [/CR.?DIT|ADIANT/i, "CRÉDITOS/ ADIANTAMENTOS"], [/DI.?RIA/i, "DIÁRIAS"]];
const pelaPosicao = (i, quantas) => (i === 0 ? "DIÁRIAS" : i === quantas - 1 ? "CRÉDITOS/ ADIANTAMENTOS" : "CONSUMOS");

async function lerFaixa(leitor, sec, y0, y1) {
  const h = y1 - y0 + 1;
  if (h < 4) return { texto: "", conf: null };
  const esc = Math.max(1, Math.min(3, 3000 / sec.W)), borda = 20;
  const c = document.createElement("canvas");
  c.width = Math.round(sec.W * esc) + 2 * borda; c.height = Math.round(h * esc) + 2 * borda;
  const g = c.getContext("2d");
  g.fillStyle = "#fff"; g.fillRect(0, 0, c.width, c.height); g.imageSmoothingQuality = "high";
  g.drawImage(sec.bmp, 0, y0, sec.W, h, borda, borda, Math.round(sec.W * esc), Math.round(h * esc));
  const r = await leitor.recognize(await new Promise((ok) => c.toBlob(ok, "image/png")));
  return { texto: r.data.text.trim(), conf: r.data.confidence };
}

// -> { texto, confianca }. aoAndar({ etapa, progresso }) conta o que está fazendo.
export async function lerPrint(arquivo, aoAndar) {
  const { createWorker } = (await import("tesseract.js")).default;
  let etapa = "Preparando o leitor…";
  const contar = (novo, progresso = 0) => { etapa = novo; aoAndar({ etapa, progresso }); };
  contar(etapa);
  const leitor = await createWorker("por", 1, { logger: (m) => { if (m.status === "recognizing text") aoAndar({ etapa, progresso: m.progress }); } });
  try {
    await leitor.setParameters({ tessedit_pageseg_mode: "6", preserve_interword_spaces: "1" });   // 6 = bloco único
    const papel = await tirarMoldura(arquivo);
    const imagem = await prepararImagem(papel);
    let texto, confianca;
    const sec = await faixasDoPrint(papel);
    if (sec) {
      const partes = [], linhas = [];
      contar("Lendo o cabeçalho…");
      partes.push(await lerFaixa(leitor, sec, ...sec.faixas[0]));
      linhas.push(partes[0].texto);
      for (const [i, barra] of sec.barras.entries()) {
        contar("Lendo as tabelas…", i / sec.barras.length);
        const escrito = (await lerFaixa(leitor, sec, ...barra)).texto;
        const titulo = TITULOS.find(([re]) => re.test(escrito))?.[1] ?? pelaPosicao(i, sec.barras.length);
        partes.push(await lerFaixa(leitor, sec, ...sec.faixas[i + 1]));
        linhas.push(titulo, partes[i + 1].texto);
      }
      texto = linhas.join("\n");
      const confs = partes.map((p) => p.conf).filter((v) => v != null);
      confianca = Math.round(confs.reduce((a, v) => a + v, 0) / (confs.length || 1));
    } else {
      contar("Não achei as barras do print: lendo a página inteira…");
      const r = await leitor.recognize(imagem);
      texto = r.data.text.trim(); confianca = Math.round(r.data.confidence);
    }
    contar("Lendo o número da estada…");
    const canto = await leitor.recognize(await recortarCanto(imagem, sec ? sec.primeira : 0.25));
    return { texto: texto + "\n--- canto da estada ---\n" + canto.data.text.trim(), confianca };
  } finally {
    await leitor.terminate();
  }
}
