@echo off
setlocal
cd /d "%~dp0" || exit /b 1
if not exist ".git" goto falta
git remote get-url origin >nul 2>nul
if errorlevel 1 goto falta
git branch --show-current | findstr /x "main" >nul
if errorlevel 1 goto ramo
git pull --ff-only origin main
if errorlevel 1 goto erro
echo Atualizacao concluida. Abre Iniciar.cmd.
goto fim
:ramo
echo Para atualizar por este atalho, primeiro muda para a branch main.
goto fim
:falta
echo Falta configurar o repositorio remoto. Consulta README.md.
goto fim
:erro
echo A atualizacao falhou. Verifica a mensagem do Git. O programa ficou fechado.
:fim
pause
