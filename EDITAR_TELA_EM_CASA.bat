@echo off
setlocal EnableExtensions
:: EDITAR_TELA_EM_CASA.bat - abre a aba Notas fiscais para mexer no visual, com hospedes inventados.
:: Salvou um arquivo em app_react\src, a pagina muda na hora. Nao emite nota, nao envia e-mail e nao mexe no Painel ja aberto.
title Painel Fiscal - editar a tela
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo [ERRO] Falta o ambiente do Python. Rode o PAINEL_DEMO_EM_CASA.bat uma vez e depois este de novo.
  goto :fim_erro
)
where node >nul 2>nul
if errorlevel 1 (
  echo [ERRO] Falta o Node.js. Instale com:  winget install -e --id OpenJS.NodeJS.LTS
  goto :fim_erro
)
if not exist "app_react\node_modules\vite\bin\vite.js" (
  echo Instalando as pecas da tela, so na 1a vez...
  call npm --prefix app_react ci --no-audit --no-fund
)
".venv\Scripts\python.exe" ferramentas\tela_em_casa.py %*
if errorlevel 1 goto :fim_erro
exit /b 0

:fim_erro
pause
exit /b 1
