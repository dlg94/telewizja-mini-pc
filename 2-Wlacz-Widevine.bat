@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
  echo Najpierw uruchom 1-Instaluj.
  pause
  exit /b 1
)
echo Otworze ustawienia Brave. Wlacz przelacznik Widevine, poczekaj minute i zamknij okno Brave.
echo Zamknij wczesniej program Telewizja, jesli dziala.
pause
.venv\Scripts\python.exe start.py widevine
