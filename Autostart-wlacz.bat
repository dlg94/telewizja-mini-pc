@echo off
powershell -NoProfile -Command "$s=(New-Object -ComObject WScript.Shell).CreateShortcut([Environment]::GetFolderPath('Startup')+'\Telewizja.lnk'); $s.TargetPath='%~dp0.venv\Scripts\pythonw.exe'; $s.Arguments='telewizja.py'; $s.WorkingDirectory='%~dp0'; $s.Save()"
echo Telewizja bedzie sie wlaczac razem z komputerem.
pause
