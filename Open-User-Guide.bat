@echo off
cd /d "%~dp0"
if not exist "DOCS\User-Guide.html" (
 echo Documentation missing.
 pause
 exit /b 1
)
start "" "%~dp0DOCS\User-Guide.html"
