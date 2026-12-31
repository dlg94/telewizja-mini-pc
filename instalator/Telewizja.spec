# pyinstaller instalator/Telewizja.spec  ->  dist/Telewizja/Telewizja.exe (folder, nie jeden plik: szybszy start i mniej falszywych alarmow antywirusow)
import os
R = os.path.dirname(SPECPATH)
strony = [(os.path.join(R, f), ".") for f in ("strona.html", "yt.html", "cda.html", "pliki.html", "pilot.html", "yt.json", "ulubione-start.json", "darmowe.json", "na-zywo.json", "wersja.txt", "LICENSE")]
dodatki = [(os.path.join(R, d, f), d) for d in ("dodatek", "dodatek-widevine") for f in os.listdir(os.path.join(R, d)) if f.endswith((".js", ".json"))]
ikona = [(os.path.join(SPECPATH, "ikona.ico"), "instalator")]
a = Analysis([os.path.join(R, "telewizja.py")], pathex=[R], datas=strony + dodatki + ikona, excludes=["numpy", "PIL", "pytest"])
exe = EXE(PYZ(a.pure), a.scripts, exclude_binaries=True, name="Telewizja", console=False, upx=False, icon=os.path.join(SPECPATH, "ikona.ico"))
COLLECT(exe, a.binaries, a.datas, name="Telewizja", upx=False)
