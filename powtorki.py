# -*- coding: utf-8 -*-
# Filmy i powtorki: nagrania z kanalow, ktore konto WP Pilot ma w pakiecie (zwykle 7 dni od emisji).
# Lista powstaje z programu TV; pozycje platne osobno i spoza pakietu nie sa pokazywane.
import json
import os
import threading
import time
from datetime import datetime, timedelta, timezone

import requests

try:
    from dane_folder import DANE, zamien
except ImportError:                       # na tablecie dane leza obok programu
    DANE, zamien = os.path.dirname(os.path.abspath(__file__)), os.replace

API = "https://pilot.wp.pl/vod/api/"
HEA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
       "Referer": "https://pilot.wp.pl/vod/biblioteka", "Origin": "https://pilot.wp.pl"}
PLIK = os.path.join(DANE, "powtorki.json")
SWIEZE = 1800                             # lista starsza niz pol godziny odswieza sie przy otwarciu ekranu
CISZA = 180                               # strona TV milczy tyle sekund: zwolnij strumien

V = requests.Session()
CIASTKA = {"f": dict, "byly": None}       # f: aktualne ciasteczka logowania z serwer.py
BLOK_LISTY, BLOK_GRY = threading.Lock(), threading.Lock()
LISTA = {"kiedy": 0, "kanaly": [], "kanaly_kiedy": 0, "poz": []}
GRA = {"sesja": None, "lic": None, "slychac": 0.0}
BLAD = {"v": None}
try:
    with open(PLIK, encoding="utf-8") as _f:
        _d = json.load(_f)
    if isinstance(_d.get("poz"), list) and set(LISTA) <= set(_d):
        LISTA = _d
except (OSError, ValueError, AttributeError):
    pass


def _ciastka():
    c = CIASTKA["f"]()
    if c != CIASTKA["byly"]:
        V.cookies.clear()
        V.cookies.update(c)
        CIASTKA["byly"] = c


def _get(sciezka, **p):
    _ciastka()
    r = V.get(API + sciezka, params=dict({"platform": "BROWSER", "lang": "POL"}, **p), headers=HEA, timeout=30)
    try:
        return r.status_code, r.json()
    except ValueError:
        return r.status_code, None


def _lista(x):
    return x if isinstance(x, list) else (x or {}).get("items") or []


def _czas(t):
    return int(datetime.strptime(t, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc).timestamp())


def _program(kanaly, od, do):
    f = "%Y-%m-%dT%H:%M+0000"             # serwer WP oddaje najwyzej okolo doby naraz
    k, x = _get("products/lives/programmes", **{"liveId[]": kanaly, "since": od.strftime(f), "till": do.strftime(f)})
    if k != 200:
        raise OSError("program: %s" % k)
    return [p for p in _lista(x) if p.get("catchupTill") and p.get("programRecordingId")]


GRUPY = (("dok", ("dokument", "histor", "przyrod", "technika", "katastrof", "popularnonauk", "reporta", "podr", "edukac")),
         ("ser", ("serial",)),
         ("film", ("film", "komedi", "dramat", "thriller", "western", "horror", "etiuda", "baj", "musical")),
         ("roz", ("rozrywk", "kabaret", "koncert", "reality", "lifestyle", "kulinar", "ogrodnicz", "teleturniej", "muzy")))


def grupa(gatunki):
    t = " ".join(gatunki).lower()
    if "film historyczny" in t:
        return "film"
    for g, slowa in GRUPY:
        if any(s in t for s in slowa):
            return g
    return "inf"


def _obraz(p):
    for o in ((p.get("images") or {}).get("16x9") or [])[:1]:
        u = (o.get("templateUrl") or o.get("url") or "").replace("{height:177}", "270").replace("{width:315}", "480")
        if u.startswith("//"):
            u = "https:" + u
        return u if u.startswith("https://") else ""
    return ""


def odswiez():
    global LISTA
    teraz = datetime.now(timezone.utc)
    nazwy = {k["id"]: k["name"] for k in LISTA["kanaly"]}
    kiedy = LISTA["kanaly_kiedy"]
    if not nazwy or time.time() - kiedy > 86400:      # raz na dobe: ktore kanaly z pakietu maja powtorki
        k, moje = _get("subscribers/products/available")
        if k != 200:
            raise OSError("konto: %s" % k)
        k, x = _get("products/lives", firstResult=0, maxResults=500)
        wszystkie = {l["id"]: l["title"] for l in _lista(x) if l["id"] in set(moje)}
        maja = {p["live"]["id"] for p in _program(list(wszystkie), teraz - timedelta(hours=24), teraz)} if wszystkie else set()
        nazwy, kiedy = {i: n for i, n in wszystkie.items() if i in maja}, time.time()
    poz = {}
    for d in range(8 if nazwy else 0):
        do = teraz - timedelta(hours=24 * d)
        for p in _program(list(nazwy), do - timedelta(hours=24), do):
            gat = [g["name"] for g in p.get("genres") or []]
            od, konc, wazne = _czas(p["since"]), _czas(p["till"]), _czas(p["catchupTill"])
            if konc > time.time() or wazne < time.time():
                continue
            poz[p["programRecordingId"]] = {
                "id": p["programRecordingId"], "t": p["title"], "k": nazwy.get(p["live"]["id"], ""), "od": od, "do": konc, "wazne": wazne,
                "rok": p.get("year"), "g": gat, "gr": grupa(gat), "wiek": p.get("rating"), "o": _obraz(p),
                "opis": (p.get("description") or p.get("lead") or "")[:420]}
    LISTA = {"kiedy": time.time(), "kanaly": [{"id": i, "name": n} for i, n in nazwy.items()], "kanaly_kiedy": kiedy,
             "poz": sorted(poz.values(), key=lambda p: -p["od"])}
    with open(PLIK + ".tmp", "w", encoding="utf-8") as f:
        json.dump(LISTA, f, ensure_ascii=False)
    zamien(PLIK + ".tmp", PLIK)


def _w_tle():
    try:
        odswiez()
        BLAD["v"] = None
    except Exception as e:
        print("Powtorki - lista:", repr(e)[:200], flush=True)
        BLAD["v"] = "Nie udało się pobrać listy. Sprawdź internet i spróbuj jeszcze raz."
    finally:
        BLOK_LISTY.release()


def lista():
    """zwraca od razu to, co jest; w razie potrzeby odswieza w tle"""
    if time.time() - LISTA["kiedy"] > SWIEZE and BLOK_LISTY.acquire(blocking=False):
        BLAD["v"] = None
        threading.Thread(target=_w_tle, daemon=True).start()
    t = time.time()
    return {"laduje": BLOK_LISTY.locked(), "blad": BLAD["v"], "kiedy": LISTA["kiedy"], "kanaly": [k["name"] for k in LISTA["kanaly"]],
            "poz": [p for p in LISTA["poz"] if p["wazne"] > t]}


# ---- odtwarzanie: WP liczy strumienie na koncie, wiec kazdy trzeba podtrzymywac i na koniec zwolnic ----
def _zwolnij():
    v, GRA["sesja"], GRA["lic"] = GRA["sesja"], None, None
    if v:
        try:
            V.delete(v["deleteUrl"], params={"platform": "BROWSER", "videoSessionId": v["videoSessionId"]}, headers=HEA, timeout=8)
        except (requests.RequestException, KeyError) as e:
            print("Powtorki - zwolnienie:", repr(e)[:120], flush=True)


def stop():
    if GRA["sesja"]:
        with BLOK_GRY:
            _zwolnij()


def slychac():
    GRA["slychac"] = time.monotonic()


def _podtrzymuj(v):
    while True:
        time.sleep(max(5, min(60, v.get("prolongInterval") or 20)))
        if GRA["sesja"] is not v:
            return
        if time.monotonic() - GRA["slychac"] > CISZA:
            stop()
            return
        try:
            V.post(v["prolongUrl"], headers=HEA, timeout=10)
        except (requests.RequestException, KeyError):
            pass


def graj(ident):
    if not any(str(p["id"]) == str(ident) for p in LISTA["poz"]):
        return {"ok": False, "blad": "Tego nagrania już nie ma na liście."}
    with BLOK_GRY:
        _zwolnij()
        for proba in range(3):
            k, x = _get("products/%s/videos/playlist" % ident, videoType="CATCHUP")
            kod = (x or {}).get("code") if isinstance(x, dict) else None
            if kod != "MULTIROOM_LIMIT_EXCEEDED":
                break
            time.sleep(1.5)               # poprzedni kanal zwalnia sie z opoznieniem
        if k != 200:
            print("Powtorki - nagranie:", k, kod, flush=True)
            if kod == "MULTIROOM_LIMIT_EXCEEDED":
                inne = ", ".join(sorted({str(q.get("channel_name")) for q in x.get("streams") or []}))
                return {"ok": False, "blad": "Na Twoim koncie gra już za dużo urządzeń naraz" + (" (%s)" % inne if inne else "") + ". Zatrzymaj jedno z nich."}
            return {"ok": False, "blad": "WP nie udostępnia tego nagrania." if k in (400, 403, 404) else "WP nie odpowiada. Spróbuj za chwilę."}
        try:
            m = x["sources"]["DASH"][0]["src"]
        except (KeyError, IndexError, TypeError):
            return {"ok": False, "blad": "To nagranie nie ma obsługiwanego obrazu."}
        GRA["lic"] = ((x.get("drm") or {}).get("WIDEVINE") or {}).get("src")
        GRA["sesja"] = v = x.get("videoSession")
        slychac()
        if v:
            threading.Thread(target=_podtrzymuj, args=(v,), daemon=True).start()
        return {"ok": True, "manifest": "https:" + m if m.startswith("//") else m, "drm": bool(GRA["lic"])}


def licencja(tresc):
    if not GRA["lic"]:
        return 404, b""
    _ciastka()
    r = V.post(GRA["lic"], data=tresc, headers=HEA, timeout=20)
    return r.status_code, r.content
