@echo off
chcp 65001 >nul
title ApexFit Global V7 - Python + SQLite Sunucusu
cd /d "%~dp0"

set "PY=%LOCALAPPDATA%\Python\pythoncore-3.14-64\python.exe"
if not exist "%PY%" (
  where py >nul 2>nul && set "PY=py"
)
if not exist "%PY%" (
  if not "%PY%"=="py" set "PY=python"
)

echo ==================================================
echo   ApexFit Global V7 SQLite Sunucusu Baslatiliyor
echo   Adres: http://127.0.0.1:8848
echo ==================================================
start "" /b cmd /c "timeout /t 2 >nul & start http://127.0.0.1:8848"
"%PY%" server.py
pause
