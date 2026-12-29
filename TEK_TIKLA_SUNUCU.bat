@echo off
chcp 65001 >nul
title ApexFit Global V8 - Python + SQLite Sunucusu
cd /d "%~dp0"

if exist "%LOCALAPPDATA%\Python\pythoncore-3.14-64\python.exe" (
    set "PY=%LOCALAPPDATA%\Python\pythoncore-3.14-64\python.exe"
) else (
    set "PY=python"
)

echo ============================================================
echo  ApexFit Global V8 (10 Yetkili Magaza Resmi XML Katalogu)
echo  Adres: http://127.0.0.1:8848
echo ============================================================
start "" "http://127.0.0.1:8848"
"%PY%" server.py
pause
