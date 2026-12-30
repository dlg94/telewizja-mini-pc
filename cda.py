# -*- coding: utf-8 -*-
# Darmowe filmy z CDA: katalog cda.pl z ich wlasnym filtrem "Tylko darmowe". Film otwiera sie w CDA na telewizory.
import html
import json
import os
import re
import threading
import time

import requests

from dane_folder import DANE, zamien

ADRES = "https://www.cda.pl/premium?d=2&sort=views"
HEA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0 Safari/537.36"}
PLIK = os.path.join(DANE, "cda.json")
SWIEZE = 24 * 3600                        # lista starsza niz doba odswieza sie przy otwarciu ekranu
STRON = 150                               # bezpiecznik, gdyby CDA nigdy nie zglosilo konca
BLOK = threading.Lock()
LISTA = {"kiedy": 0, "filmy": []}
STAN = {"blad": False, "proba": 0.0}
try:
    with open(PLIK, encoding="utf-8") as _f:
        _d = json.load(_f)
    if isinstance(_d.get("filmy"), list) and isinstance(_d.get("kiedy"), (int, float)):
        LISTA = _d
except (OSError, ValueError, AttributeError):
    pass


def _tekst(x):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", x))).strip()


def rozbierz(strona):
    filmy = []
    for k in strona.split('class="cover-area"')[1:]:
        nr = re.search(r'/video/([0-9a-z]+)/vfilm"\s+class="kino-title"[^>]*>([^<]+)', k)
        if not nr or not re.search(r"Za(?:&nbsp;|\s)darmo", k):
            continue
        obr = re.search(r'class="cover-img"[^>]*?src="(?:https:)?//([a-z0-9.-]+\.2cda\.pl/[^"]+)"', k)
        op = re.search(r'description-cover-container">(.*?)</span>', k, re.S)
        gat, _, opis = (op.group(1) if op else "").partition("<br")
        filmy.append({"id": nr.group(1), "t": _tekst(nr.group(2)), "o": "https://" + obr.group(1) if obr else "",
                      "g": [g for g in (_tekst(x) for x in gat.split(",")) if g][:8], "s": _tekst("<br" + opis.split("<span")[0])})
    return filmy


def _pobierz():
    s = requests.Session()
    s.headers.update(HEA)
    s.get(ADRES, timeout=15).raise_for_status()     # filtr zapamietuje sie w ciasteczku
    byly, filmy = set(), []
    for nr in range(1, STRON + 1):
        r = s.post(ADRES, json={"jsonrpc": "2.0", "method": "katalogLoadMore", "params": [nr, "all", "views", {}], "id": nr},
                   headers={"X-Requested-With": "XMLHttpRequest", "Referer": ADRES}, timeout=15)
        r.raise_for_status()
        w = r.json().get("result") or {}
        nowe = [f for f in rozbierz(w.get("html") or "") if f["id"] not in byly]
        byly.update(f["id"] for f in nowe)
        filmy += nowe
        if w.get("status") != "continue" or not nowe:
            break
        time.sleep(0.25)
    return filmy


def odswiez():
    if not BLOK.acquire(blocking=False):
        return
    try:
        STAN["proba"] = time.time()
        filmy = _pobierz()
        if not filmy:
            raise ValueError("pusta lista")
        LISTA.update(kiedy=time.time(), filmy=filmy)
        with open(PLIK + ".tmp", "w", encoding="utf-8") as f:
            json.dump(LISTA, f, ensure_ascii=False)
        zamien(PLIK + ".tmp", PLIK)
        STAN["blad"] = False
    except (requests.RequestException, ValueError, AttributeError, OSError) as e:
        STAN["blad"] = True
        print("Darmowe z CDA:", repr(e)[:150], flush=True)
    finally:
        BLOK.release()


def lista():
    if time.time() - LISTA["kiedy"] > SWIEZE and time.time() - STAN["proba"] > 60 and not BLOK.locked():
        threading.Thread(target=odswiez, daemon=True).start()
        time.sleep(0.05)
    return {"filmy": LISTA["filmy"], "trwa": BLOK.locked(), "blad": STAN["blad"]}
