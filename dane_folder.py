# Wszystko, co program zapisuje (logowanie, ulubione, ustawienia, profil Brave), lezy w podfolderze "dane".
import os, time
TU = os.path.dirname(os.path.abspath(__file__))
DANE = os.environ.get("TV_DANE") or os.path.join(TU, "dane")
os.makedirs(DANE, exist_ok=True)


def zamien(skad, dokad):
    """os.replace, ale na Windows czeka chwile, gdy ktos wlasnie czyta plik"""
    for proba in range(40):
        try:
            return os.replace(skad, dokad)
        except PermissionError:
            if proba == 39:
                raise
            time.sleep(0.05)
