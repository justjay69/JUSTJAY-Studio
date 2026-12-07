@echo off
setlocal
cd /d "%~dp0"
if /I "%~1"=="ffmpeg" (
    set "QT_MEDIA_BACKEND=ffmpeg"
) else (
    set "QT_MEDIA_BACKEND=windows"
)
if not exist .venv\Scripts\pythonw.exe (call Install.bat & exit /b)
.venv\Scripts\python.exe -c "import PIL, imageio_ffmpeg" >nul 2>&1
if errorlevel 1 (call Install.bat & exit /b)
start "" .venv\Scripts\pythonw.exe studio.py
