// A tela do Painel (React) é montada aqui e sai pronta em app_ui/v2, que o servidor do Painel abre em "/".
// Os 4 PCs não instalam nada: recebem os arquivos já montados pelo git, como sempre.
import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// EDITAR_TELA_EM_CASA.bat (ferramentas/tela_em_casa.py): a tela em modo de edição conversa com uma demonstração separada, de dados
// inventados, na porta desta variável. Sem a variável (npm run build, npm run dev) vale só o que já valia.
const demo = process.env.PAINEL_DEMO_PORTA && `http://127.0.0.1:${process.env.PAINEL_DEMO_PORTA}`;

// No Painel, o servidor troca __TOKEN__ pela senha da sessão. Na edição a página sai do Vite: ele usa a senha da demonstração.
const senhaDaDemo = {
  name: "senha-da-demonstracao",
  async transformIndexHtml(html) {
    const pagina = await (await fetch(demo)).text();
    return html.replaceAll("__TOKEN__", /name="painel-token" content="([^"]+)"/.exec(pagina)?.[1] ?? "");
  },
};
const servidorDaDemo = {
  host: "127.0.0.1",
  cors: false,   // outro site aberto no navegador não lê o código nem a senha da sessão
  // tudo que no Painel vem do servidor; no modo de edição o Vite põe /v2 na frente dos endereços do index.html
  proxy: { "^/(v2/)?(api/|nfse/|assinaturas/|ajustes\\.js|icone\\.png)": { target: demo, changeOrigin: true, rewrite: (c) => c.replace(/^\/v2/, "") } },
};

export default defineConfig({
  plugins: [react(), demo && senhaDaDemo],
  base: "/v2/",
  build: {
    outDir: "../app_ui/v2",
    emptyOutDir: true,
    assetsDir: "assets",
    sourcemap: false,
  },
  server: demo ? servidorDaDemo : {
    // npm run dev: a tela em modo de edição conversa com o Painel que estiver aberto neste PC (demonstração ou real)
    proxy: { "/api": "http://127.0.0.1:8765" },
  },
});
