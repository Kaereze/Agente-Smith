// Ponte entre a tela (React) e a janela Electron. A tela já fala com a janela antiga por window.pywebview.api
// (tamanho da tela e "Fechar o Painel", em app_react/src/moldura/MenuOperador.jsx): aqui damos o mesmo nome e as mesmas
// funções, então a tela funciona nas duas janelas sem mudar nada. A tela não ganha acesso a mais nada do PC.
const { contextBridge, ipcRenderer } = require("electron");

contextBridge.exposeInMainWorld("pywebview", {
  api: {
    escala_atual: () => ipcRenderer.invoke("painel:escala-atual"),
    definir_escala: (fator) => ipcRenderer.invoke("painel:definir-escala", fator),
    sair: () => ipcRenderer.invoke("painel:sair"),
  },
  electron: true,
});

// A janela antiga avisava "pywebviewready" quando a ponte ficava pronta: a tela usa para aplicar o tamanho da tela.
window.addEventListener("DOMContentLoaded", () => window.dispatchEvent(new Event("pywebviewready")));
