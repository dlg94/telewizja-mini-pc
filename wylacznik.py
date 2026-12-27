# Wylacznik czasowy: zatrzymuje kanal, gdy przez wybrana liczbe godzin nikt nie dotknal pilota ani panelu.
from dane_folder import DANE, zamien
import json, os, threading, time

PLIK = os.path.join(DANE, "wylacznik.json")
ZAPIS = threading.Lock()
GODZINY = [0, 1, 2, 3, 4, 6, 8]          # 0 = wylaczony
UPRZEDZ = 120                            # tyle sekund wczesniej pojawia sie ostrzezenie


class Wylacznik:
    def __init__(self):
        self.h, self.ost, self.uprzedzono = 4, time.monotonic(), False
        try:
            with open(PLIK) as f:
                h = json.load(f)["h"]
            self.h = h if h in GODZINY else 4
        except (OSError, ValueError, KeyError, TypeError):
            pass

    def ustaw(self, h):
        if h in GODZINY:
            self.h = h
            with ZAPIS:
                with open(PLIK + ".tmp", "w") as f:
                    json.dump({"h": h}, f)
                zamien(PLIK + ".tmp", PLIK)
        return self.akt()

    def akt(self):
        """ktos cos nacisnal; zwraca True, gdy trzeba schowac ostrzezenie"""
        self.ost, bylo, self.uprzedzono = time.monotonic(), self.uprzedzono, False
        return bylo

    def zostalo(self):
        return None if not self.h else max(0, self.h * 3600 - (time.monotonic() - self.ost))

    def krok(self, gra):
        """co kilka sekund; zwraca None, "uprzedz" albo "stop" """
        if not gra:
            self.ost, self.uprzedzono = time.monotonic(), False
            return None
        z = self.zostalo()
        if z is None:
            return None
        if z <= 0:
            self.akt()
            return "stop"
        if z <= UPRZEDZ and not self.uprzedzono:
            self.uprzedzono = True
            return "uprzedz"
        return None
