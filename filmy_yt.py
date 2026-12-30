# -*- coding: utf-8 -*-
# Cale filmy z YouTube: kanaly, ktore udostepniaja je legalnie (dystrybutorzy, kanaly zweryfikowane albo z podana licencja).
# Pelne listy kanalow, nie tylko 15 najnowszych z RSS. Podzial na polskie / lektor / napisy wedlug tytulow.
import itertools
import json
import os
import re
import threading
import time
import unicodedata
from concurrent.futures import ThreadPoolExecutor

import requests

from dane_folder import DANE, zamien

KANALY = ["@KinoSwiatVOD", "@TylkoPolskieFilmyYT", "@KanalFilmowyTV", "@alefilmy", "@Stream4Uchannel", "@DimeoFilmsVOD",
          "@StudioNchannel", "@superfilmPL", "@BigtimeDarmoweFilmy", "@ArtflixFilmyKlasyczne", "@GrjngoWesterny", "@SalaKinowa"]
HEA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0 Safari/537.36",
       "Accept-Language": "pl", "Cookie": "SOCS=CAI"}
PLIK = os.path.join(DANE, "filmy-yt.json")
SWIEZE, MIN_DL, STRON = 24 * 3600, 3300, 40
BLOK = threading.Lock()
LISTA = {"kiedy": 0, "kanaly": {}}        # kanal -> filmy; kanal, ktory nie odpowiedzial, zostaje z poprzedniego razu
STAN = {"blad": False, "proba": 0.0}
try:
    with open(PLIK, encoding="utf-8") as _f:
        _d = json.load(_f)
    if isinstance(_d.get("kanaly"), dict) and isinstance(_d.get("kiedy"), (int, float)):
        LISTA = _d
except (OSError, ValueError, AttributeError):
    pass


def _znajdz(x, nazwy):
    if isinstance(x, dict):
        for k, v in x.items():
            if k in nazwy:
                yield k, v
            else:
                yield from _znajdz(v, nazwy)
    elif isinstance(x, list):
        for v in x:
            yield from _znajdz(v, nazwy)


def _sekundy(v):
    m = re.search(r'"(?:simpleText|text)": "(\d+(?::\d\d){1,2})"', json.dumps(v))
    s = 0
    for p in (m.group(1) if m else "0").split(":"):
        s = s * 60 + int(p)
    return s


def _film(k, v):
    if k == "lockupViewModel":
        return v.get("contentId"), v.get("metadata", {}).get("lockupMetadataViewModel", {}).get("title", {}).get("content"), _sekundy(v)
    t = v.get("title", {})
    return v.get("videoId"), t.get("simpleText") or "".join(r.get("text", "") for r in t.get("runs", [])), _sekundy(v)


def ladny(t):
    t = re.sub(r"\s*\*{2,}\s*", " | ", unicodedata.normalize("NFKC", t))
    t = "".join(z for z in t if unicodedata.category(z) not in ("So", "Cs", "Cf", "Mn"))
    return re.sub(r"\s+", " ", t).strip(" |")


def rodzaj(kanal, t):
    n = t.lower()
    if re.search(r"napis", n):
        return "napisy"
    if re.search(r"lektor|lekotr|lekor|dubbing", n):      # takze z literowkami z tytulow
        return "lektor"
    if kanal == "@TylkoPolskieFilmyYT" or re.search(r"polski film|film polski|polska komedia|cały polski|polski (dramat|thriller|kryminał)", n):
        return "polskie"
    if "po polsku" in n:
        return "lektor"
    return ""                             # nie wiadomo: film jest tylko w zakladce Wszystkie


def kanal(nazwa):
    s = requests.Session()
    s.headers.update(HEA)
    r = s.get("https://www.youtube.com/%s/videos?hl=pl&gl=PL" % nazwa, timeout=15)
    r.raise_for_status()
    d = json.loads(re.search(r"var ytInitialData = (\{.*?\});</script>", r.text, re.S).group(1))
    wersja = re.search(r'"INNERTUBE_CLIENT_VERSION":"([^"]+)"', r.text).group(1)
    tytul, filmy, byly = d["metadata"]["channelMetadataRenderer"]["title"], [], set()
    for _ in range(STRON):
        for k, v in _znajdz(d, ("lockupViewModel", "videoRenderer", "gridVideoRenderer")):
            i, t, dl = _film(k, v)
            if i and t and dl >= MIN_DL and i not in byly and re.fullmatch(r"[\w-]{11}", i):
                byly.add(i)
                t = ladny(t)
                filmy.append({"id": i, "t": t, "k": tytul, "s": dl, "r": rodzaj(nazwa, t)})
        dalej = [m.group(1) for _k, v in _znajdz(d, ("continuationItemRenderer",)) for m in [re.search(r'"token": "([^"]+)"', json.dumps(v))] if m]
        if not dalej:
            break
        r = s.post("https://www.youtube.com/youtubei/v1/browse", timeout=15, json={
            "context": {"client": {"clientName": "WEB", "clientVersion": wersja, "hl": "pl", "gl": "PL"}}, "continuation": dalej[0]})
        r.raise_for_status()
        d = r.json()
    return filmy


def odswiez():
    if not BLOK.acquire(blocking=False):
        return
    try:
        STAN["proba"] = time.time()

        def jeden(n):
            try:
                return n, kanal(n)
            except (requests.RequestException, ValueError, AttributeError, KeyError, TypeError) as e:
                print("Filmy YouTube:", n, repr(e)[:120], flush=True)
                return n, None
        with ThreadPoolExecutor(3) as e:
            wynik = dict(e.map(jeden, KANALY))
        nowe = {n: wynik[n] or LISTA["kanaly"].get(n, []) for n in KANALY}
        STAN["blad"] = not any(wynik.values())
        if STAN["blad"]:
            return
        LISTA.update(kiedy=time.time(), kanaly=nowe)
        with open(PLIK + ".tmp", "w", encoding="utf-8") as f:
            json.dump(LISTA, f, ensure_ascii=False)
        zamien(PLIK + ".tmp", PLIK)
    except OSError as e:
        STAN["blad"] = True
        print("Filmy YouTube:", repr(e)[:150], flush=True)
    finally:
        BLOK.release()


def lista():
    if time.time() - LISTA["kiedy"] > SWIEZE and time.time() - STAN["proba"] > 60 and not BLOK.locked():
        threading.Thread(target=odswiez, daemon=True).start()
        time.sleep(0.05)
    # na przemian z kazdego kanalu, zeby poczatek listy nie byl z jednego
    filmy = [f for rzad in itertools.zip_longest(*(LISTA["kanaly"].get(n, []) for n in KANALY)) for f in rzad if f]
    return {"filmy": filmy, "trwa": BLOK.locked(), "blad": STAN["blad"]}
