@echo off
setlocal
cd /d "%~dp0"
title JUSTJAY Studio - Setup
if exist ".venv\Scripts\python.exe" goto dependencies
call :findpython
if defined PYEXE goto create
where winget >nul 2>&1
if errorlevel 1 goto manual
echo Python 3.12 is required and was not found.
choice /C YN /N /M "Install Python 3.12 using Windows Package Manager? [Y/N] "
if errorlevel 2 goto manual
winget install --id Python.Python.3.12 -e --accept-package-agreements --accept-source-agreements
if errorlevel 1 goto manual
call :findpython
if not defined PYEXE goto manual
:create
echo Creating isolated Python environment...
"%PYEXE%" %PYARGS% -m venv .venv
if errorlevel 1 goto fail
:dependencies
echo Checking existing application dependencies...
.venv\Scripts\python.exe -c "import PySide6, requests, keyring, jsonschema, PIL, imageio_ffmpeg; from PySide6.QtMultimediaWidgets import QVideoWidget" >nul 2>&1
if not errorlevel 1 (
    .venv\Scripts\python.exe -m pip check >nul 2>&1
    if not errorlevel 1 goto launch
)
echo Installing application dependencies...
.venv\Scripts\python.exe -m pip install -r requirements.txt
if errorlevel 1 goto fail
:launch
echo Offline documentation is included in Docs. Open User guide in Studio.
echo Setup complete. Launching JUSTJAY Studio...
call Start.bat
exit /b %errorlevel%
:findpython
set "PYEXE="
set "PYARGS="
for %%V in (3.12 3.11) do (
    py -%%V -c "import sys" >nul 2>&1
    if not errorlevel 1 (
        set "PYEXE=py"
        set "PYARGS=-%%V"
        exit /b 0
    )
)
for %%P in ("%LOCALAPPDATA%\Programs\Python\Python312\python.exe" "%ProgramFiles%\Python312\python.exe" "%LOCALAPPDATA%\Programs\Python\Python311\python.exe" "%ProgramFiles%\Python311\python.exe") do (
    if exist "%%~P" (
        "%%~P" -c "import sys; assert sys.version_info[:2] in [(3,11),(3,12)]" >nul 2>&1
        if not errorlevel 1 (
            set "PYEXE=%%~P"
            exit /b 0
        )
    )
)
python -c "import sys; assert sys.version_info[:2] in [(3,11),(3,12)]" >nul 2>&1
if not errorlevel 1 set "PYEXE=python"
exit /b 0
:manual
echo Python could not be located or installed automatically.
echo Install Python 3.12 from https://www.python.org/downloads/windows/
echo Then close this window and run Install.bat again.
pause
exit /b 1
:fail
echo Setup failed. See the error above for details.
pause
exit /b 1
