@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\pythonw.exe (
  echo Najpierw uruchom 1-Instaluj.
  pause
  exit /b 1
)
start "" .venv\Scripts\pythonw.exe telewizja.py przygotuj
