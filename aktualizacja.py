# Numer wersji (plik wersja.txt) i sprawdzanie na GitHubie, czy jest nowsza. Program tylko o niej mowi, sam niczego nie pobiera ani nie instaluje.
import os, re, subprocess, threading, time
import requests
from dane_folder import TU

ADRES = os.environ.get("TV_WERSJA_URL", "https://raw.githubusercontent.com/dlg94/telewizja-mini-pc/main/wersja.txt")      # inny tylko w probach
STRONA = "https://d4g.pl/filmy/smart-tv-z-laptopa/"
CO_ILE = 12 * 3600
ZAMEK = threading.Lock()


def liczby(w):
    return tuple(map(int, w.split("."))) if isinstance(w, str) and re.fullmatch(r"\d{1,6}(\.\d{1,6}){1,3}", w) else None


def wczytaj():
    try:
        with open(os.path.join(TU, "wersja.txt"), encoding="utf-8-sig") as f:
            w = f.read().strip()
        return w if liczby(w) else ""
    except OSError:
        return ""


# nowa: numer nowszej wersji albo None; ok: czy ostatnie sprawdzenie sie udalo (None = jeszcze nie bylo)
STAN = {"wersja": wczytaj(), "nowa": None, "ok": None}


def sprawdz():
    with ZAMEK:
        try:
            r = requests.get(ADRES, headers={"User-Agent": "Telewizja", "Cache-Control": "no-cache"}, timeout=10)
            r.raise_for_status()
            w = r.text[:40].strip()
            if not liczby(w):
                raise ValueError("dziwna odpowiedz")
            nowsza = bool(liczby(STAN["wersja"])) and liczby(w) > liczby(STAN["wersja"])
            STAN.update(nowa=w if nowsza else None, ok=True)
        except (requests.RequestException, ValueError) as e:
            print("Sprawdzanie wersji:", type(e).__name__, flush=True)
            STAN["ok"] = False
        return dict(STAN)


def otworz():
    """strona programu w zwyklej przegladarce"""
    try:
        if os.name == "nt":
            os.startfile(STRONA)
        else:
            subprocess.Popen(["xdg-open", STRONA])
        return True
    except OSError as e:
        print("Strona programu:", repr(e)[:150], flush=True)
        return False


def start():
    def petla():
        time.sleep(5)
        while True:
            time.sleep(CO_ILE if sprawdz()["ok"] else 900)
    threading.Thread(target=petla, daemon=True).start()
