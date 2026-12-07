@echo off
setlocal
cd /d "%~dp0"
set "QT_FFMPEG_DECODING_HW_DEVICE_TYPES=,"
call Start.bat ffmpeg
