@echo off
setlocal
cd /d "%~dp0"
set "ENVROOT=%LOCALAPPDATA%\ClipVideo\venv"
if /i "%~1"=="update" goto setup
if exist "%ENVROOT%\ready.txt" if exist "%ENVROOT%\Scripts\pythonw.exe" goto launch
:setup
echo ClipVideo - preparando os componentes locais...
if exist "%ENVROOT%\Scripts\python.exe" goto install
py -3 -c "import sys,tkinter;assert sys.version_info >= (3,10) and sys.maxsize>2**32" >nul 2>&1
if not errorlevel 1 (
 py -3 -m venv "%ENVROOT%"
 goto install
)
python -c "import sys,tkinter;assert sys.version_info >= (3,10) and sys.maxsize>2**32" >nul 2>&1
if not errorlevel 1 (
 python -m venv "%ENVROOT%"
 goto install
)
echo Python 64 bits com Tk nao encontrado.
choice /C SN /M "Instalar Python 3.12 via WinGet para seu usuario"
if errorlevel 2 exit /b 1
winget install --id Python.Python.3.12 --exact --source winget --scope user --architecture x64
if errorlevel 1 goto fail
"%LOCALAPPDATA%\Programs\Python\Python312\python.exe" -m venv "%ENVROOT%"
:install
if not exist "%ENVROOT%\Scripts\python.exe" goto fail
"%ENVROOT%\Scripts\python.exe" -m pip install --upgrade "yt-dlp[default]" deno imageio-ffmpeg
if errorlevel 1 goto fail
"%ENVROOT%\Scripts\python.exe" -c "import tkinter,yt_dlp,imageio_ffmpeg,yt_dlp_ejs;print(imageio_ffmpeg.get_ffmpeg_exe())"
if errorlevel 1 goto fail
if not exist "%ENVROOT%\Scripts\deno.exe" goto fail
echo ok>"%ENVROOT%\ready.txt"
:launch
start "" "%ENVROOT%\Scripts\pythonw.exe" "%~dp0ClipVideo.py"
exit /b 0
:fail
echo Confira a internet e o Python 64 bits com Tk em https://www.python.org/downloads/windows/
echo Depois execute Iniciar.cmd novamente.
pause
exit /b 1
