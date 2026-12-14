@echo off
rem Abre a Yara sem internet. Antes da primeira vez, siga o offline\README.md
title Yara offline
cd /d "%~dp0.."
set YARA_MODO=offline
set PORTA=8600
set PY=%USERPROFILE%\.venvs\yara\Scripts\python.exe
if not exist "%PY%" set PY=python

netstat -ano | findstr /r /c:":%PORTA% .*LISTENING" >nul
if not errorlevel 1 (
  echo A Yara ja esta aberta. Abrindo no navegador...
  start "" http://localhost:%PORTA%
  exit /b
)

echo Abrindo a Yara offline em http://localhost:%PORTA%
echo Deixe esta janela aberta enquanto usar. Para desligar, feche a janela.
"%PY%" -m streamlit run app.py --server.port %PORTA% --server.address localhost --server.headless false --server.showEmailPrompt false
echo.
echo A Yara foi desligada. Se apareceu algum erro acima, tire uma foto desta janela.
pause
