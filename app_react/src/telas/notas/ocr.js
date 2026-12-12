// Leitura do print da reserva (OCR) neste PC: a imagem não sai do computador. O leitor (tesseract.js) vai junto com o Painel e
// só carrega quando se cola o primeiro print; o dicionário de português ele busca na internet na primeira vez.
// A leitura é a mesma da tela do projeto de NFS-e: o print sempre tem três barras cinza (DIÁRIAS, CONSUMOS, CRÉDITOS), a
// imagem é cortada nelas e cada seção é lida sozinha (a página inteira de uma vez perdia blocos).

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
async function recortarCanto(blob) {
  const bmp = await createImageBitmap(blob);
  const c = document.createElement("canvas");
  c.width = Math.round(bmp.width * 0.22); c.height = Math.round(bmp.height * 0.25);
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
  if (barras.length !== 3) return null;
  const [b1, b2, b3] = barras;   // cabeçalho, diárias, consumos, créditos + rodapé
  return { bmp, W, faixas: [[0, b1[0] - 1], [b1[1] + 1, b2[0] - 1], [b2[1] + 1, b3[0] - 1], [b3[1] + 1, H - 1]] };
}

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
    const imagem = await prepararImagem(arquivo);
    let texto, confianca;
    const sec = await faixasDoPrint(arquivo);
    if (sec) {
      const partes = [], nomes = ["o cabeçalho", "as diárias", "os consumos", "os créditos"];
      for (const [i, [a, z]] of sec.faixas.entries()) { contar(`Lendo ${nomes[i]}…`); partes.push(await lerFaixa(leitor, sec, a, z)); }
      texto = [partes[0].texto, "DIÁRIAS", partes[1].texto, "CONSUMOS", partes[2].texto, "CRÉDITOS/ ADIANTAMENTOS", partes[3].texto].join("\n");
      const confs = partes.map((p) => p.conf).filter((v) => v != null);
      confianca = Math.round(confs.reduce((a, v) => a + v, 0) / (confs.length || 1));
    } else {
      contar("Não achei as barras do print: lendo a página inteira…");
      const r = await leitor.recognize(imagem);
      texto = r.data.text.trim(); confianca = Math.round(r.data.confidence);
    }
    contar("Lendo o número da estada…");
    const canto = await leitor.recognize(await recortarCanto(imagem));
    return { texto: texto + "\n--- canto da estada ---\n" + canto.data.text.trim(), confianca };
  } finally {
    await leitor.terminate();
  }
}
