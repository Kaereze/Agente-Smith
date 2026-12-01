// Janela do Painel Notas Fiscais em Electron (01/12/2026, pedido do João: "com ele dá pra baixar .exe").
// Faz o mesmo que src/app_janela.py (a janela pywebview), que continua existindo:
//   - garante o servidor do Painel (src/app_servidor.py --sem-janela) e abre a tela em http://127.0.0.1:8765/;
//   - o X só esconde a janela (abre na hora depois); "Fechar o Painel" (menu do operador) e o ícone perto do relógio fecham de vez;
//   - um Painel só: abrir de novo traz a janela que já existe para a frente;
//   - tela que não trava: a cada 30 s pergunta se a tela está viva; parada duas vezes seguidas, recarrega;
//   - tamanho da tela (zoom) escolhido pelo Painel, como no pywebview.
// O motor (Outlook, planilhas, robô) continua em Python. Nada daqui grava dado de hóspede.
const { app, BrowserWindow, Tray, Menu, ipcMain, shell, nativeImage } = require("electron");
const { spawn } = require("child_process");
const fs = require("fs");
const net = require("net");
const os = require("os");
const path = require("path");

const PORTA = Number(process.env.PAINEL_PORTA) || 8765;   // outra porta só para testar com a demonstração
const AUTOTESTE = process.env.PAINEL_AUTOTESTE || "";       // caminho de um .json: abre, confere a tela, grava o resultado e fecha
const ENDERECO = `http://127.0.0.1:${PORTA}/`;
const TITULO = "Painel Notas Fiscais";
const VIGIAR_MS = 30000, RESPOSTA_MS = 3000;
const ESCALA_MIN = 0.75, ESCALA_MAX = 1.5;
const ESCONDIDA = process.argv.includes("--escondida");

let janela = null, bandeja = null, saindo = false, escalaFixa = null;

// ---------- onde está o projeto (a pasta com src/app_servidor.py) ----------
function pastaDoProjeto() {
  const temServidor = (p) => p && fs.existsSync(path.join(p, "src", "app_servidor.py"));
  const candidatas = [process.env.PAINEL_PASTA];
  try { candidatas.push(fs.readFileSync(path.join(app.getPath("userData"), "pasta.txt"), "utf8").trim()); } catch { /* sem o arquivo: segue */ }
  candidatas.push(path.resolve(__dirname, "..", ".."));   // rodando de dentro do projeto (app_react/electron, npm run app)
  const desktop = path.join(os.homedir(), "Desktop");
  candidatas.push(path.join(desktop, "NOTAS", "Solicitacoes NF"), path.join(desktop, "Solicitacoes NF"), path.join(desktop, "Agente-Smith"));
  return candidatas.find(temServidor) || "";
}

const PASTA = pastaDoProjeto();
function anotar(msg) {
  if (!PASTA) return;
  const agora = new Date();
  const d = (n) => String(n).padStart(2, "0");
  const quando = `${d(agora.getDate())}/${d(agora.getMonth() + 1)}/${agora.getFullYear()} ${d(agora.getHours())}:${d(agora.getMinutes())}:${d(agora.getSeconds())}`;
  try { fs.appendFileSync(path.join(PASTA, "logs", "janela.log"), `${quando} [electron] ${msg}\n`, "utf8"); } catch { /* sem log, a janela segue igual */ }
}

// ---------- o servidor do Painel ----------
function servidorNoAr() {
  return new Promise((ok) => {
    const s = net.connect({ host: "127.0.0.1", port: PORTA });
    const fim = (v) => { s.destroy(); ok(v); };
    s.setTimeout(500, () => fim(false));
    s.once("connect", () => fim(true));
    s.once("error", () => fim(false));
  });
}

async function garantirServidor(limiteMs = 30000) {
  if (await servidorNoAr()) return true;
  if (!PASTA || PORTA !== 8765) return false;   // em outra porta (teste) nunca liga o servidor de verdade
  const pythonw = path.join(PASTA, ".venv", "Scripts", "pythonw.exe");
  if (!fs.existsSync(pythonw)) return false;
  const p = spawn(pythonw, [path.join(PASTA, "src", "app_servidor.py"), "--sem-janela"], { cwd: PASTA, detached: true, stdio: "ignore", windowsHide: true });
  p.unref();
  anotar("liguei o servidor do Painel");
  const ate = Date.now() + limiteMs;
  while (Date.now() < ate) {
    if (await servidorNoAr()) return true;
    await new Promise((r) => setTimeout(r, 300));
  }
  return false;
}

// ---------- a tela está viva? (mesma pergunta da janela pywebview) ----------
async function telaViva() {
  if (!janela || janela.isDestroyed()) return true;
  const pergunta = janela.webContents.executeJavaScript("window.__telaInteira === true && typeof window.__painelVivo === 'function'", true);
  const tempo = new Promise((ok) => setTimeout(() => ok(false), RESPOSTA_MS));
  try { return (await Promise.race([pergunta, tempo])) === true; } catch { return false; }
}

async function recarregar(motivo) {
  if (!janela || janela.isDestroyed() || !(await servidorNoAr())) return false;   // servidor reiniciando: espera ele voltar
  try { await janela.loadURL(ENDERECO); } catch (e) { anotar(`não consegui recarregar a tela (${motivo}): ${e.message}`); return false; }
  anotar(`tela recarregada: ${motivo}`);
  return true;
}

function vigiarTela() {
  let falhas = 0;
  setInterval(async () => {
    falhas = (await telaViva()) ? 0 : falhas + 1;
    if (falhas >= 2 && (await recarregar("não respondeu duas vezes seguidas"))) falhas = 0;
  }, VIGIAR_MS);
}

async function mostrar() {
  if (!janela || janela.isDestroyed()) return;
  if (janela.isMinimized()) janela.restore();
  janela.show();
  janela.focus();
  for (let i = 0; i < 3; i++) {   // abriu pelo atalho: tela parada recarrega na hora
    if (await telaViva()) return;
    await new Promise((r) => setTimeout(r, 2000));
  }
  recarregar("estava parada ao abrir");
}

function fecharDeVez() {
  saindo = true;
  app.quit();
}

// ---------- tamanho da tela (o mesmo que o pywebview fazia no WebView2) ----------
ipcMain.handle("painel:escala-atual", () => (janela ? Math.round(janela.webContents.getZoomFactor() * 100) / 100 : 1));
ipcMain.handle("painel:definir-escala", (_ev, fator) => {
  const f = Math.max(ESCALA_MIN, Math.min(ESCALA_MAX, Number(fator) || 1));
  escalaFixa = f;   // a partir daqui o Ctrl + roda do mouse e o Ctrl + e - não mudam o tamanho (só o Painel muda)
  janela?.webContents.setZoomFactor(f);
  return f;
});
ipcMain.handle("painel:sair", () => { fecharDeVez(); return true; });

// ---------- a janela ----------
function criarJanela() {
  const icone = path.join(__dirname, "icone.ico");
  janela = new BrowserWindow({
    title: TITULO, width: 1440, height: 900, minWidth: 1000, minHeight: 640, backgroundColor: "#1f1f1f",
    icon: fs.existsSync(icone) ? icone : undefined, show: false, autoHideMenuBar: true,
    webPreferences: { preload: path.join(__dirname, "preload.cjs"), contextIsolation: true, nodeIntegration: false, sandbox: true, spellcheck: false },
  });
  janela.setMenu(null);
  janela.once("ready-to-show", () => { if (!ESCONDIDA) janela.show(); });

  // só o Painel abre aqui dentro; link de fora vai para o navegador
  const deCasa = (url) => url.startsWith(ENDERECO);
  janela.webContents.setWindowOpenHandler(({ url }) => {
    if (/^https?:\/\//.test(url) && !deCasa(url)) shell.openExternal(url);
    return { action: "deny" };
  });
  janela.webContents.on("will-navigate", (ev, url) => { if (!deCasa(url)) { ev.preventDefault(); if (/^https?:\/\//.test(url)) shell.openExternal(url); } });
  janela.webContents.on("zoom-changed", () => { if (escalaFixa) setTimeout(() => janela.webContents.setZoomFactor(escalaFixa), 0); });
  janela.webContents.on("before-input-event", (ev, inp) => {
    if (escalaFixa && inp.control && ["+", "-", "=", "0"].includes(inp.key)) ev.preventDefault();
    if (inp.type === "keyDown" && inp.key === "F12" && inp.control && inp.shift) janela.webContents.toggleDevTools();   // diagnóstico (Ctrl+Shift+F12)
  });

  // o X só esconde; desligar o Windows ou "Fechar o Painel" fecham de vez
  janela.on("close", (ev) => { if (!saindo) { ev.preventDefault(); janela.hide(); } });
  janela.on("session-end", () => { saindo = true; });

  janela.loadURL(ENDERECO).catch((e) => anotar(`não consegui abrir a tela: ${e.message}`));
}

function criarBandeja() {
  const icone = path.join(__dirname, "icone.ico");
  if (!fs.existsSync(icone)) return;
  bandeja = new Tray(nativeImage.createFromPath(icone));
  bandeja.setToolTip(TITULO);
  bandeja.setContextMenu(Menu.buildFromTemplate([
    { label: "Abrir o Painel", click: () => mostrar() },
    { label: "Recarregar a tela", click: () => recarregar("pedido pelo ícone perto do relógio") },
    { type: "separator" },
    { label: "Fechar o Painel", click: () => fecharDeVez() },
  ]));
  bandeja.on("click", () => mostrar());
}

// ---------- autoteste (só com PAINEL_AUTOTESTE; usar com a demonstração, nunca com dados reais) ----------
async function autoteste() {
  const r = { inicio: Date.now() };
  const js = (c) => janela.webContents.executeJavaScript(c, true);
  const esperar = async (c, ms = 15000) => { const t0 = Date.now(); while (Date.now() - t0 < ms) { if (await js(c).catch(() => false)) return Date.now() - t0; await new Promise((ok) => setTimeout(ok, 50)); } return -1; };
  try {
    r.tela_ms = await esperar("!!document.querySelector('.capsula-botao')");
    r.tela_viva = await telaViva();
    r.ponte = await js("!!(window.pywebview && window.pywebview.api && typeof window.pywebview.api.definir_escala === 'function')");
    r.escala_antes = await js("window.pywebview.api.escala_atual()");
    r.escala_pedida_1_2 = await js("window.pywebview.api.definir_escala(1.2)");
    r.escala_depois = janela.webContents.getZoomFactor();
    await js("window.pywebview.api.definir_escala(1)");
    janela.close();   // o X: deve só esconder
    await new Promise((ok) => setTimeout(ok, 300));
    r.x_so_esconde = !janela.isDestroyed() && !janela.isVisible();
    await mostrar();
    r.reabre = janela.isVisible();
    r.trocar_tela_ms = {};
    for (const t of ["correio", "visao", "fila", "agentes"]) {
      const t0 = Date.now(); await js(`location.hash = '${t}'`); await js("new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))"); r.trocar_tela_ms[t] = Date.now() - t0;
    }
    await js("location.hash = 'correio'");
    r.linhas = await esperar("document.querySelectorAll('.em').length > 0") >= 0 ? await js("document.querySelectorAll('.em').length") : 0;
    r.memoria_mb = Math.round(app.getAppMetrics().reduce((s, m) => s + (m.memory?.workingSetSize || 0), 0) / 1024);
    const foto = await janela.webContents.capturePage();
    fs.writeFileSync(AUTOTESTE.replace(/\.json$/, ".png"), foto.toPNG());
  } catch (e) { r.erro = String(e && e.stack || e); }
  fs.writeFileSync(AUTOTESTE, JSON.stringify(r, null, 1));
  fecharDeVez();
}

// ---------- um Painel só ----------
if (!app.requestSingleInstanceLock()) {
  app.quit();
} else {
  app.on("second-instance", () => mostrar());
  app.setAppUserModelId("RedeAndrade.PainelNotasFiscais");
  app.whenReady().then(async () => {
    if (!(await garantirServidor())) {
      const { dialog } = require("electron");
      dialog.showErrorBox(TITULO, PASTA
        ? "O Painel não conseguiu ligar o servidor local. Veja logs\\painel.log."
        : "Não achei a pasta do Painel (com src\\app_servidor.py). Defina PAINEL_PASTA ou crie o arquivo pasta.txt com o caminho.");
      app.exit(1);
      return;
    }
    criarJanela();
    criarBandeja();
    vigiarTela();
    anotar(`janela Electron aberta (pasta: ${PASTA})`);
    if (AUTOTESTE) autoteste();
  });
  app.on("before-quit", () => { saindo = true; });
  app.on("window-all-closed", () => { /* fica vivo escondido; só sai por "Fechar o Painel" */ });
}
