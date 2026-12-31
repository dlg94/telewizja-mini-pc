# Uruchamia serwer i Brave na pelnym ekranie. Zamkniecie Brave konczy tez program.
#   start.py            telewizja tak, jak ostatnio: na pelnym ekranie albo w oknie (F11 przelacza)
#   start.py okno       w oknie
#   start.py widevine   ustawienia Brave, w ktorych wlacza sie Widevine (potrzebne raz, do kanalow kodowanych)
import glob, hashlib, json, os, shutil, subprocess, sys, time
from dane_folder import DANE, DO_USUNIECIA, TU, polecenie
from przewodnik import brave

if sys.stdout is None or os.name == "nt":        # bez okna konsoli komunikaty ida do pliku
    sys.stdout = sys.stderr = open(os.path.join(DANE, "log.txt"), "w", encoding="utf-8", buffering=1)
import serwer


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


def w_oknie():
    try:
        with open(serwer.PLIK_OKNA) as f:
            return json.load(f) == "okno"
    except (OSError, ValueError):
        return False


def main():
    co = sys.argv[1] if len(sys.argv) > 1 else ""
    b = brave()
    if not b:
        return komunikat("Nie znalazłem Brave. Zainstaluj go z brave.com i uruchom ponownie.")
    if co != "widevine":
        try:
            serwer.start()
        except OSError:
            return komunikat("Telewizja jest już uruchomiona. Jeśli jej nie widzisz, może działać na innym koncie Windows tego komputera.")
    adres = "http://localhost:%d/?start" % serwer.PORT
    arg = [b, "--user-data-dir=" + os.path.join(DANE, "brave"), "--load-extension=" + (os.path.join(TU, "dodatek-widevine") if co == "widevine" else dodatek()),
           "--no-first-run", "--no-default-browser-check", "--hide-crash-restore-bubble", "--autoplay-policy=no-user-gesture-required"]
    arg += ["about:blank"] if co == "widevine" else ["--app=" + adres] + ([] if co == "okno" or w_oknie() else ["--start-fullscreen"])
    if co != "widevine" and not os.path.exists(serwer.PLIK_OKNA):      # za pierwszym razem; potem Brave sam pamieta rozmiar okna
        arg += ["--window-size=1280,760", "--window-position=120,80"]
    stan = os.path.join(DANE, "brave", "Local State")
    if not os.path.exists(stan):                  # nowy profil: bez statystyk dla Brave i bez paska z pytaniem o nie na telewizorze
        os.makedirs(os.path.dirname(stan), exist_ok=True)
        with open(stan, "w") as f:
            json.dump({"brave": {"p3a": {"enabled": False, "notice_acknowledged": True}, "stats": {"reporting_enabled": False}}}, f)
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
        if os.path.exists(DO_USUNIECIA):          # "Usun dane": nowy start wyczysci folder i pokaze przewodnik
            subprocess.Popen(polecenie(), close_fds=True)


if __name__ == "__main__":
    main()
