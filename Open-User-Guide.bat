@echo off
cd /d "%~dp0"
if not exist "Docs\User-Guide.html" (
 echo Documentation missing.
 pause
 exit /b 1
)
start "" "%~dp0Docs\User-Guide.html"
