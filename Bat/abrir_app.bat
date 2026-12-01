@echo off
:: Abre o Painel Notas Fiscais (janela propria). O servidor fica rodando em segundo plano.
:: 01/12/2026: com o Electron instalado (app_react\node_modules\electron), abre a janela Electron; sem ele, a pywebview.
cd /d "%~dp0.."
if exist "app_react\node_modules\electron\dist\electron.exe" (
  start "" "app_react\node_modules\electron\dist\electron.exe" "%CD%\app_react"
) else (
  start "" ".venv\Scripts\pythonw.exe" src\app_janela.py
)
