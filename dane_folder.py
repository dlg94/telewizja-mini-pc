# Wszystko, co program zapisuje (logowanie, ulubione, ustawienia, profil Brave), lezy w folderze DANE:
# w wersji exe %LOCALAPPDATA%\\Telewizja\\dane, przy uruchamianiu ze zrodel podfolder "dane".
import os, sys, time
TU = os.path.dirname(os.path.abspath(__file__))
EXE = bool(getattr(sys, "frozen", False))
DANE = os.environ.get("TV_DANE") or (os.path.join(os.environ["LOCALAPPDATA"], "Telewizja", "dane") if EXE else os.path.join(TU, "dane"))
os.makedirs(DANE, exist_ok=True)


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
