@echo off
setlocal EnableExtensions
:: ABRIR_TELA_NFSE.bat - liga a tela de conferencia da NFS-e automatica (so confere; nao emite sem certificado).
:: A pagina "Notas fiscais" do Painel mostra esta tela dentro dela. 1a vez: cria o ambiente e instala o que falta.
title NFS-e automatica - tela de conferencia
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo [1/2] Criando o ambiente da NFS-e automatica ^(so na primeira vez^)...
  py -3 -m venv .venv || python -m venv .venv
  ".venv\Scripts\python.exe" -m pip install --no-cache-dir -q -r requirements.txt
)
echo [2/2] Tela de conferencia em http://127.0.0.1:8770 ^(feche esta janela para desligar^)
".venv\Scripts\python.exe" -m nfse.tela --porta 8770 --sem-abrir
pause
