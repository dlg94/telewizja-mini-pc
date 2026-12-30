# Wszystko, co program zapisuje (logowanie, ulubione, ustawienia, profil Brave), lezy w folderze DANE:
# w wersji exe %LOCALAPPDATA%\\Telewizja\\dane, przy uruchamianiu ze zrodel podfolder "dane".
import json, os, shutil, sys, time
TU = os.path.dirname(os.path.abspath(__file__))
EXE = bool(getattr(sys, "frozen", False))
DANE = os.environ.get("TV_DANE") or (os.path.join(os.environ["LOCALAPPDATA"], "Telewizja", "dane") if EXE else os.path.join(TU, "dane"))
os.makedirs(DANE, exist_ok=True)

DO_USUNIECIA = os.path.join(DANE, "usun-dane")      # znacznik z Ustawien: przy najblizszym starcie wyczysc folder DANE


def wyczysc():
    """Usuwa wszystko z DANE, znacznik na koncu. Zwraca to, czego nie dalo sie usunac (Brave jeszcze dziala)."""
    for proba in range(60):               # poprzedni program i Brave moga sie jeszcze zamykac
        zostalo = []
        for n in os.listdir(DANE):
            p = os.path.join(DANE, n)
            if p == DO_USUNIECIA:
                continue
            try:
                if os.path.isdir(p) and not os.path.islink(p) and not os.path.isjunction(p):
                    shutil.rmtree(p)
                else:
                    os.remove(p)
            except OSError:
                if os.path.lexists(p):
                    zostalo.append(n)
        if not zostalo:
            os.remove(DO_USUNIECIA)
            return []
        time.sleep(0.5)
    return zostalo


def widevine_wlaczone():
    """przelacznik Widevine w ustawieniach Brave; pliki Brave pobiera dopiero potem, w tle"""
    try:
        with open(os.path.join(DANE, "brave", "Local State"), encoding="utf-8") as f:
            return json.load(f).get("brave", {}).get("widevine_opted_in") is True
    except (OSError, ValueError, AttributeError):
        return False


def polecenie(*co):
    """jak uruchomic ten program jeszcze raz, np. polecenie("zakladki")"""
    return [sys.executable] + ([] if EXE else [os.path.join(TU, "telewizja.py")]) + list(co)


def zamien(skad, dokad):
    """os.replace, ale na Windows czeka chwile, gdy ktos wlasnie czyta plik"""
    for proba in range(40):
        try:
            return os.replace(skad, dokad)
        except PermissionError:
            if proba == 39:
                raise
            time.sleep(0.05)
