# Uruchamia serwer i Brave na pelnym ekranie. Zamkniecie Brave konczy tez program.
#   start.py            telewizja na pelnym ekranie
#   start.py okno       w zwyklym oknie
#   start.py widevine   ustawienia Brave, w ktorych wlacza sie Widevine (potrzebne raz, do kanalow kodowanych)
import glob, hashlib, os, shutil, subprocess, sys, time
from dane_folder import DANE, TU

if sys.stdout is None or os.name == "nt":        # bez okna konsoli komunikaty ida do pliku
    sys.stdout = sys.stderr = open(os.path.join(DANE, "log.txt"), "w", encoding="utf-8", buffering=1)
import serwer


def brave():
    if os.environ.get("BRAVE"):
        return os.environ["BRAVE"]
    for z in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA"):
        p = os.path.join(os.environ.get(z, ""), "BraveSoftware", "Brave-Browser", "Application", "brave.exe")
        if os.environ.get(z) and os.path.exists(p):
            return p
    return shutil.which("brave-browser") or shutil.which("brave")


def dodatek():
    """Brave trzyma w pamieci stary skrypt dodatku, dopoki folder ma te sama nazwe; po zmianie dostaje wiec nowy folder"""
    zrodlo = os.path.join(TU, "dodatek")
    h = hashlib.sha256()
    for p in sorted(glob.glob(os.path.join(zrodlo, "*.js*"))):
        with open(p, "rb") as f:
            h.update(f.read())
    cel = os.path.join(DANE, "dodatek-" + h.hexdigest()[:10])
    for p in glob.glob(os.path.join(DANE, "dodatek-*")):
        if p != cel:
            shutil.rmtree(p, ignore_errors=True)
    os.makedirs(cel, exist_ok=True)
    for p in glob.glob(os.path.join(zrodlo, "*.js*")):
        shutil.copy(p, cel)
    return cel


def komunikat(t):
    print(t, flush=True)
    if os.name == "nt":
        import ctypes
        ctypes.windll.user32.MessageBoxW(0, t, "Telewizja", 0x40)


def main():
    co = sys.argv[1] if len(sys.argv) > 1 else ""
    b = brave()
    if not b:
        return komunikat("Nie znalazłem Brave. Zainstaluj go z brave.com i uruchom ponownie.")
    if co != "widevine":
        try:
            serwer.start()
        except OSError:
            return komunikat("Telewizja jest już uruchomiona.")
    adres = "http://localhost:%d/" % serwer.PORT
    arg = [b, "--user-data-dir=" + os.path.join(DANE, "brave"), "--load-extension=" + (os.path.join(TU, "dodatek-widevine") if co == "widevine" else dodatek()),
           "--no-first-run", "--no-default-browser-check", "--hide-crash-restore-bubble", "--autoplay-policy=no-user-gesture-required"]
    arg += ["about:blank"] if co == "widevine" else [adres] if co == "okno" else ["--kiosk", adres]
    p = subprocess.Popen(arg + os.environ.get("BRAVE_DODATKOWE", "").split())
    serwer.BRAVE["pid"] = p.pid
    while p.poll() is None and not serwer.ZAMKNIJ.wait(1):
        pass
    if p.poll() is None:                          # grzecznie, zeby Brave zapisal swoje dane
        if os.name == "nt":
            subprocess.run(["taskkill", "/PID", str(p.pid)], capture_output=True, creationflags=0x08000000)
        else:
            p.terminate()
        try:
            p.wait(10)
        except subprocess.TimeoutExpired:
            p.terminate()
    if co != "widevine":
        serwer.koniec()


main()
