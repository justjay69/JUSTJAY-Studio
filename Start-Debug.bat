@echo off
setlocal
cd /d "%~dp0"
if /I "%~1"=="ffmpeg" (
    set "QT_MEDIA_BACKEND=ffmpeg"
) else (
    set "QT_MEDIA_BACKEND=windows"
)
if not exist .venv\Scripts\python.exe (call Install.bat & exit /b)
.venv\Scripts\python.exe studio.py
if errorlevel 1 pause
