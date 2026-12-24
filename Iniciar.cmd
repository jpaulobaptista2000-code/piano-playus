@echo off
setlocal
cd /d "%~dp0" || exit /b 1
if not exist "piano.py" goto pasta
if not exist "janela.py" goto pasta
set "PYTHONUTF8=1"
chcp 65001 >nul
if exist ".venv\Scripts\python.exe" goto deps
where py >nul 2>nul
if errorlevel 1 goto python
py -3 -m venv .venv
if errorlevel 1 goto erro
goto deps
:python
python -m venv .venv
if errorlevel 1 goto erro
:deps
".venv\Scripts\python.exe" -c "import mss, cv2, numpy" >nul 2>nul
if not errorlevel 1 goto run
echo A instalar OpenCV, NumPy e MSS na pasta .venv...
".venv\Scripts\python.exe" -m pip install --only-binary=:all: opencv-python numpy "mss>=9,<11"
if errorlevel 1 goto erro
:run
if /i "%~1"=="DADOS" if not exist "dados.py" goto pasta
".venv\Scripts\python.exe" piano.py %*
goto end
:pasta
echo Extrai a pasta completa antes de executar o programa.
goto end
:erro
echo Falha na instalacao. Confirma o Python 3.11 a 3.13 de 64 bits e a ligacao a Internet.
:end
pause
