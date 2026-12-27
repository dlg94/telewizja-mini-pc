# Ustawienia obrazu na TV, w procentach ekranu na kazda krawedz:
#   szer, wys - czarna ramka (zmniejsza caly obraz), nak - odsuniecie listy, EPG i napisow od krawedzi
from dane_folder import DANE, zamien
import json, os, threading

PLIK = os.path.join(DANE, "obraz.json")
DOMYSLNE = {"szer": 0.0, "wys": 0.0, "nak": 3.0}
MAKS = 10.0
BLOKADA = threading.Lock()       # szybkie klikanie: zmiany po kolei


def wczytaj():
    w = dict(DOMYSLNE)
    try:
        with open(PLIK) as f:
            for k, v in json.load(f).items():
                if k in w:
                    w[k] = min(MAKS, max(0.0, float(v)))
    except (OSError, ValueError, TypeError, AttributeError):
        pass
    return w


def zmien(co, o):
    """co: szer / wys / nak, o: +0.5 albo -0.5; co == zero przywraca domyslne"""
    with BLOKADA:
        return _zmien(co, o)


def _zmien(co, o):
    w = wczytaj()
    if co == "zero":
        w = dict(DOMYSLNE)
    elif co in w:
        w[co] = min(MAKS, max(0.0, w[co] + o))
    with open(PLIK + ".tmp", "w") as f:
        json.dump(w, f)
    zamien(PLIK + ".tmp", PLIK)
    return w
