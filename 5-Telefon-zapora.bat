@echo off
rem Pozwala telefonom z domowego Wi-Fi laczyc sie ze sterowaniem telewizji: tylko port 8920, tylko siec prywatna.
rem Cofniecie: Zapora Windows, Reguly przychodzace, usun "Telewizja - sterowanie z telefonu".
net session >nul 2>&1
if errorlevel 1 (
  powershell -NoProfile -Command "Start-Process -FilePath '%~f0' -Verb RunAs"
  exit /b
)
netsh advfirewall firewall delete rule name="Telewizja - sterowanie z telefonu" >nul 2>&1
netsh advfirewall firewall add rule name="Telewizja - sterowanie z telefonu" dir=in action=allow protocol=TCP localport=8920 profile=private remoteip=localsubnet
if errorlevel 1 (echo Nie udalo sie.) else (echo Gotowe. Otworz na telefonie adres z ustawien telewizji.)
pause
