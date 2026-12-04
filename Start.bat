@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\pythonw.exe (call Install.bat & exit /b)
.venv\Scripts\python.exe -c "import PIL, imageio_ffmpeg" >nul 2>&1
if errorlevel 1 (call Install.bat & exit /b)
start "" .venv\Scripts\pythonw.exe studio.py
