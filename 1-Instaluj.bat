@echo off
cd /d "%~dp0"
echo Instalacja programu Telewizja
echo.
where py >nul 2>nul
if errorlevel 1 (
  echo Brakuje Pythona. Zainstaluj go poleceniem ponizej, a potem uruchom ten plik jeszcze raz:
  echo   winget install Python.Python.3.12
  pause
  exit /b 1
)
if not exist .venv\Scripts\pythonw.exe py -3 -m venv .venv
.venv\Scripts\python.exe -m pip install --disable-pip-version-check -q requests
if errorlevel 1 (
  echo Nie udalo sie pobrac biblioteki requests. Sprawdz internet.
  pause
  exit /b 1
)
powershell -NoProfile -Command "$s=(New-Object -ComObject WScript.Shell).CreateShortcut([Environment]::GetFolderPath('Desktop')+'\Telewizja.lnk'); $s.TargetPath='%~dp0.venv\Scripts\pythonw.exe'; $s.Arguments='telewizja.py'; $s.WorkingDirectory='%~dp0'; $s.Save()"
powershell -NoProfile -Command "$s=(New-Object -ComObject WScript.Shell).CreateShortcut([Environment]::GetFolderPath('Desktop')+'\Zakladki YouTube.lnk'); $s.TargetPath='%~dp0.venv\Scripts\pythonw.exe'; $s.Arguments='telewizja.py zakladki'; $s.WorkingDirectory='%~dp0'; $s.Save()"
echo Gotowe. Na pulpicie sa skroty Telewizja i Zakladki YouTube.
echo Teraz uruchom 2-Przygotowanie.
pause
