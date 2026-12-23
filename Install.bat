@echo off
setlocal EnableExtensions DisableDelayedExpansion
cd /d "%~dp0"
title JUSTJAY Studio - Setup
set "CHECK=import sys,struct,venv,sysconfig; print('SUPPORTED' if sys.version_info[:2] in [(3,11),(3,12),(3,13),(3,14)] and struct.calcsize('P')==8 and not sysconfig.get_config_var('Py_GIL_DISABLED') else 'UNSUPPORTED')"
set "ENV_PY=.venv\Scripts\python.exe"
if exist "%ENV_PY%" goto verify
call :findpython
if defined PYEXE goto create
where winget >nul 2>&1
if errorlevel 1 goto manual
echo No standard 64-bit Python 3.11 through 3.14 found.
choice /C YN /N /M "Install Python 3.12 using Windows Package Manager? [Y/N] "
if errorlevel 2 goto manual
winget install --id Python.Python.3.12 -e --accept-package-agreements --accept-source-agreements
if errorlevel 1 goto manual
call :findpython
if not defined PYEXE goto manual
:create
echo Creating isolated Python environment...
"%PYEXE%" %PYARGS% -m venv .venv
if not "%errorlevel%"=="0" goto fail
:verify
if not exist "%ENV_PY%" goto broken
if not exist ".venv\Scripts\pythonw.exe" goto broken
"%ENV_PY%" -c "%CHECK%" 2>nul | findstr /x SUPPORTED >nul
if errorlevel 1 goto broken
"%ENV_PY%" -m pip --version
if not "%errorlevel%"=="0" goto broken
echo Checking existing application dependencies...
call :checkdeps >nul 2>&1
if "%errorlevel%"=="0" goto launch
echo Installing application dependencies...
"%ENV_PY%" -m pip install -r requirements.txt
if not "%errorlevel%"=="0" goto fail
call :checkdeps
if not "%errorlevel%"=="0" goto fail
:launch
echo Creating Desktop and Start menu shortcuts...
"%ENV_PY%" "tools\install_shortcuts.py"
if errorlevel 1 echo Shortcut setup incomplete. You can still use Start.bat.
echo Offline documentation is included in Docs. Open User guide in Studio.
echo Setup complete. Launching JUSTJAY Studio...
call Start.bat
exit /b %errorlevel%
:checkdeps
"%ENV_PY%" -c "import PySide6, requests, keyring, jsonschema, PIL, imageio_ffmpeg; from PySide6.QtMultimediaWidgets import QVideoWidget"
if not "%errorlevel%"=="0" exit /b 1
"%ENV_PY%" -m pip check
exit /b %errorlevel%
:findpython
set "PYEXE="
set "PYARGS="
rem Require actual Python output. Some launcher failures return negative status codes.
for %%V in (3 3.14 3.13 3.12 3.11) do (
    py -%%V -c "%CHECK%" 2>nul | findstr /x SUPPORTED >nul
    if not errorlevel 1 (
        set "PYEXE=py"
        set "PYARGS=-%%V"
        exit /b 0
    )
)
for %%V in (14 13 12 11) do (
    for %%P in ("%LOCALAPPDATA%\Programs\Python\Python3%%V\python.exe" "%ProgramFiles%\Python3%%V\python.exe" "%LOCALAPPDATA%\Python\pythoncore-3.%%V\python.exe") do (
        if exist "%%~P" (
            "%%~P" -c "%CHECK%" 2>nul | findstr /x SUPPORTED >nul
            if not errorlevel 1 (
                set "PYEXE=%%~P"
                exit /b 0
            )
        )
    )
)
python -c "%CHECK%" 2>nul | findstr /x SUPPORTED >nul
if not errorlevel 1 set "PYEXE=python"
exit /b 0
:manual
echo Install standard 64-bit Python 3.11 through 3.14 from https://www.python.org/downloads/windows/
echo Then close this window and run Install.bat again.
pause
exit /b 1
:broken
echo Studio's .venv is incomplete or its Python is unavailable.
echo Close Studio, rename .venv to an unused backup name, then rerun Install.bat.
pause
exit /b 1
:fail
echo Setup failed. See the error above for details.
pause
exit /b 1
