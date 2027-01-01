# -*- coding: utf-8 -*-
# Telewizja WP Pilot i YouTube na mini PC z jednym ekranem - lokalny serwer dla Brave.
# Loguje do WP, podaje liste kanalow i program, posredniczy w pobieraniu obrazu i licencji. Uruchamia go start.py.

import collections
import os
import json
import time
import threading
import queue
import re
import sys
import requests
import aktualizacja
import cda
import epg
import filmy_yt
import na_zywo
import obraz
import okno
import pilot
import pliki
import powtorki
import skroty
import subprocess
import wylacznik
import yt
from dane_folder import DANE, DO_USUNIECIA, TU, widevine_wlaczone, zamien
from urllib.parse import urljoin, urlparse, parse_qs
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

API = "https://pilot.wp.pl/api/"
BASE = "https://pilot.wp.pl/"
COOKIES_FILE = os.path.join(DANE, "cookies.json")
HOST = "127.0.0.1"      # tylko ten komputer
PORT = int(os.environ.get("TV_SERWER_PORT", 8910))      # inny tylko w probach: dodatek zna 8910

HEA_LOGIN = {
    "User-Agent": "Mozilla/5.0 (Linux; Android 11; Smart TV Build/AR2101; wv)",
    "Content-Type": "application/json",
}
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/110.0.0.0 Safari/537.36")
HEA = {"referer": BASE, "User-Agent": UA, "content-type": "application/json"}
PARAMS_TV = {"device_type": "android_tv"}

s = requests.Session()           # sesja do API
UP = requests.Session()          # sesja do pobierania strumienia
_ad = requests.adapters.HTTPAdapter(pool_connections=20, pool_maxsize=50)
UP.mount("https://", _ad)
UP.mount("http://", _ad)

# token aktualnie granego kanalu (zeby zamknac przy zmianie)
biezacy_token = {"t": None}


# =================== logowanie i ciasteczka ===================

def hea_tv():
    h = dict(HEA)
    h["referer"] = BASE + "tv/"
    return h


def zapisz_cookies():
    pary = {}
    for c in s.cookies:
        pary[c.name] = c.value
    with open(COOKIES_FILE, "w", encoding="utf-8") as f:
        json.dump(pary, f, ensure_ascii=False, indent=2)


def wczytaj_cookies():
    if not os.path.exists(COOKIES_FILE):
        return False
    try:
        with open(COOKIES_FILE, "r", encoding="utf-8") as f:
            s.cookies.update(json.load(f))
        return True
    except Exception:
        return False


def zalogowany():
    """True / False, a None gdy nie wiadomo (brak internetu, zly zegar, blad serwera)"""
    try:
        r = s.get(API + "v1/user", headers=hea_tv(), params=PARAMS_TV, timeout=10)
        d = r.json()
    except Exception:
        return None
    if r.status_code == 200 and "data" in d:
        return d["data"] is not None
    return False if r.status_code in (401, 403) else None


# None - wszystko gra; {"info": ...} - czekamy na internet; {"kod":, "url":} - trzeba sie zalogowac
LOGOWANIE = {"v": None}
PLIK_KONTA = os.path.join(DANE, "bez-wp.json")      # true: uzytkownik pominal logowanie, sa tylko kanaly z internetu
KOD = {"v": None}                # kod, ktory wlasnie czeka na zatwierdzenie
try:
    with open(PLIK_KONTA) as _f:
        POMIN = {"v": json.load(_f) is True}
except (OSError, ValueError):
    POMIN = {"v": False}
EPG_ID = []                      # numery kanalow WP dla programu TV
SPRAWDZ = threading.Event()      # kanal nie ruszyl: sprawdz sesje od razu


def konto(pomin):
    """pominiecie logowania albo powrot do niego (Ustawienia)"""
    global CHANS
    if pomin and KOD["v"]:            # sesja wygasla: kanaly WP i tak by nie ruszyly
        CHANS = []
        EPG_ID.clear()
    POMIN["v"] = pomin
    zapisz_json(PLIK_KONTA, pomin)
    pokaz_logowanie(None if pomin else KOD["v"] or {"info": "Łączę z WP Pilotem..."})
    SPRAWDZ.set()


def pokaz_logowanie(v):
    if POMIN["v"]:
        v = None
    if v != LOGOWANIE["v"]:
        LOGOWANIE["v"] = v
        rozeslij({"c": "logowanie", "v": v})


def login():
    s.cookies.clear()                     # stare ciasteczka zostaja w pliku, az sie uda
    r = s.post(API + "v1/user_auth/activate_code", headers=HEA_LOGIN, timeout=10).json()
    code, url = r["data"]["code"], r["data"]["url"]
    url = re.sub(r"^https?://", "", url)
    print("Trzeba sie zalogowac: https://%s (kod na ekranie TV i tabletu)" % url, flush=True)
    KOD["v"] = {"kod": str(code), "url": url}
    pokaz_logowanie(KOD["v"])
    for _ in range(120):
        time.sleep(5)
        if POMIN["v"]:
            break
        try:
            d = s.post(API + "v1/user_auth/verify_code", headers=HEA_LOGIN, json={"code": code}, timeout=10).json()
        except Exception:
            continue                      # chwilowy brak internetu: ten sam kod nadal wazny
        if d.get("data"):
            zapisz_cookies()
            print("Zalogowano.", flush=True)
            KOD["v"] = None
            return True
    KOD["v"] = None
    return False                          # kod wygasl, petla poprosi o nowy


def pilnuj_sesji():
    global CHANS
    wczytaj_cookies()
    nie = 0
    if POMIN["v"]:
        epg.start(EPG_ID, darmowe())
    epg_dziala = POMIN["v"]
    while True:
        SPRAWDZ.clear()
        if POMIN["v"] and not s.cookies:
            if not epg_dziala:
                epg.start(EPG_ID, darmowe()); epg_dziala = True
            SPRAWDZ.wait(600)
            continue
        try:
            stan = zalogowany()
            if stan is False:
                nie += 1
                if nie < 2 and s.cookies:  # upewnij sie, ze to nie chwilowy blad
                    time.sleep(4); continue
                nie = 0
                login(); continue
            nie = 0
            if stan and not CHANS:
                CHANS = channels()
                print("Kanalow:", len(CHANS), flush=True)
            if stan and CHANS:
                pokaz_logowanie(None)
                if not EPG_ID:
                    EPG_ID[:] = [c["id"] for c in CHANS]
                    if epg_dziala:
                        epg.od_nowa()
                if not epg_dziala:
                    epg.start(EPG_ID, darmowe()); epg_dziala = True
            elif not CHANS:
                pokaz_logowanie({"info": "Łączę z WP Pilotem... Sprawdź internet, jeśli to długo trwa."})
                time.sleep(5); continue
        except Exception as e:
            print("Sesja - blad:", repr(e)[:200], flush=True)
            time.sleep(10); continue
        SPRAWDZ.wait(600)
        time.sleep(3)


def cookie_str():
    # Iterujemy po jarze (nie dict(s.cookies)!), bo przy dwoch ciasteczkach
    # o tej samej nazwie dict() rzuca CookieConflictError. Duplikaty
    # scalamy po nazwie - zostaje ostatnia wartosc.
    pary = {}
    for c in s.cookies:
        pary[c.name] = c.value
    return "; ".join("%s=%s" % (k, v) for k, v in pary.items())


# =================== kanaly i strumienie ===================

def channels():
    r = s.get(API + "v3/channels/list", headers=HEA, params=PARAMS_TV).json()
    return [c for c in (r.get("data") or [])
            if c.get("access_status") in ("free", "subscribed")]


def darmowe():
    """Kanaly nadawane za darmo w internecie przez same stacje (darmowe.json); stoja na koncu listy, za kanalami WP"""
    try:
        with open(os.path.join(TU, "darmowe.json"), encoding="utf-8") as f:
            return [k for k in json.load(f) if k["id"].startswith("net-") and k["name"] and ("tvp" in k or k["url"].startswith("https://"))]
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as e:
        print("darmowe.json:", repr(e)[:150], flush=True)
        return []


def strumien_tvp(nr):
    """Adres obrazu z TVP VOD (bez logowania); bywa wazny krotko, wiec pobierany przy kazdym wlaczeniu"""
    try:
        r = requests.get("https://vod.tvp.pl/api/products/%d/videos/playlist" % int(nr), headers={"User-Agent": UA},
                         params={"platform": "BROWSER", "videoType": "LIVE"}, timeout=10)
        r.raise_for_status()
        d = r.json()
        if d.get("drm"):
            print("TVP: kanal chwilowo kodowany", nr, flush=True)
            return None
        url = d["sources"]["HLS"][0]["src"]
        url = "https:" + url if url.startswith("//") else url
        for _ in range(3):                # pierwszy adres tylko przekierowuje na serwer z obrazem, a przegladarka tego kroku nie przejdzie
            with requests.get(url, headers={"User-Agent": UA}, timeout=10, allow_redirects=False, stream=True) as r:
                if not r.is_redirect:
                    r.raise_for_status()
                    break
                url = urljoin(url, r.headers["Location"])
        return url
    except (requests.RequestException, ValueError, KeyError, IndexError, TypeError) as e:
        print("TVP:", repr(e)[:150], flush=True)
        return None


def info_darmowego(cid):
    powtorki.stop()
    close_stream(biezacy_token["t"])      # WP liczy, ile gra naraz
    biezacy_token["t"] = None
    k = next((k for k in darmowe() if k["id"] == cid), {})
    url = strumien_tvp(k["tvp"]) if "tvp" in k else k.get("url")
    return {"ok": bool(url), "drm": False, "typ": "hls", "manifest": url, "licencja": None, "wprost": True}


def ciastka():
    return {c.name: c.value for c in list(s.cookies)}


def close_stream(token):
    if not token:
        return
    try:
        s.post(API + "v2/channels/close", headers=hea_tv(),
               params=PARAMS_TV, json={"token": token})
    except Exception:
        pass


def pierwszy_url(st):
    url = st.get("url")
    while isinstance(url, list):
        url = url[0]
    return url


def wybierz(streams, rodzaj):
    for st in (streams or []):
        if rodzaj in str(st.get("type", "")):
            return pierwszy_url(st)
    return None


def info_kanalu(cid):
    # Zamykamy poprzedni strumien, potem pobieramy dane biezacego kanalu.
    powtorki.stop()
    close_stream(biezacy_token["t"])
    biezacy_token["t"] = None

    r = s.get(API + "v3/channel/" + str(cid),
              headers=hea_tv(), params={"device_type": "web"}).json()
    data = r.get("data")
    if not data:
        meta = r.get("_meta") or {}
        err = meta.get("error") or {}
        if err.get("code") == 300:
            close_stream((err.get("info") or {}).get("stream_token"))
            time.sleep(1)
            r = s.get(API + "v3/channel/" + str(cid),
                      headers=hea_tv(), params={"device_type": "web"}).json()
            data = r.get("data")
    if not data:
        SPRAWDZ.set()
        return {"ok": False, "blad": str(r.get("_meta"))}

    biezacy_token["t"] = data.get("token")
    sc = data["stream_channel"]
    drms = sc.get("drms")

    if drms:
        url = wybierz(sc.get("custom_streams"), "dash") or \
              wybierz(sc.get("streams"), "dash")
        if url and url.startswith("//"):
            url = "https:" + url
        if url and "tvnplayer" in url:
            url = url.split("?")[0]
        lic = BASE[:-1] + drms.get("widevine", "")
        return {"ok": True, "drm": True, "typ": "dash",
                "manifest": url, "licencja": lic}
    else:
        url = wybierz(sc.get("streams"), "hls")
        if url and url.startswith("//"):
            url = "https:" + url
        return {"ok": True, "drm": False, "typ": "hls",
                "manifest": url, "licencja": None}


# =================== posrednik (proxy) ===================

def real_z_path(path):
    # /p/host/sciezka?zapytanie  ->  https://host/sciezka?zapytanie
    rest = path[len("/p/"):]
    return "https://" + rest


def naglowki_get():
    return {"User-Agent": UA, "Referer": BASE}


def naglowki_licencja():
    return {
        "User-Agent": UA,
        "Referer": BASE + "vod/",
        "Origin": BASE[:-1],      # samo https://pilot.wp.pl, BEZ sciezki
        "Cookie": cookie_str(),
    }


# =================== strona HTML ===================

PLIK_STRONY = os.path.join(os.path.dirname(os.path.abspath(__file__)), "strona.html")
STAN = {"s": "{}"}
# gra - na TV, tablet - na ekranie tabletu, stop - zatrzymane, brak - telewizor wylaczony,
# yt - YouTube (karte przelacza dodatek tv-yt)
TRYBY = ("gra", "tablet", "stop", "brak", "yt", "cda", "pliki")
TRYB = {"v": "gra", "kanal": None, "cicho": False}       # kanal: wybrany na panelu podczas YouTube
POZA_TV = ("yt", "cda", "pliki")
# cicho: telewizja byla zatrzymana albo na pauzie, zanim otwarto YouTube, CDA lub Pliki; powrot nie wlacza wtedy kanalu
CZAS = wylacznik.Wylacznik()
SLUCHACZE = set()              # otwarte strony (TV) czekajace na polecenia
BLOKADA_GLOSU = threading.Lock()


HISTORIA = collections.deque(maxlen=30)    # dla dodatku w "Calym YouTube" i CDA: pyta /czekaj
NOWE = threading.Condition()
NUMER = [int(time.time() * 1000)]         # rosnie tez po ponownym uruchomieniu programu


def czekaj(od):
    with NOWE:
        if od:
            NOWE.wait_for(lambda: NUMER[0] > od, 10)
        return {"od": NUMER[0], "m": [m for n, m in HISTORIA if od and n > od]}


def rozeslij(obj):
    with NOWE:
        NUMER[0] += 1
        HISTORIA.append((NUMER[0], obj))
        NOWE.notify_all()
    for q in list(SLUCHACZE):
        q.put(obj)


def tv_stoi():
    try:
        s = json.loads(STAN["s"])
    except ValueError:
        return False
    return TRYB["v"] == "stop" or TRYB["v"] in ("gra", "tablet") and bool(s.get("wstrz"))


def zmien_tryb(v, powod=None, jawnie=False):
    """jawnie: ktos wybral kanal, a nie tylko wrocil do telewizji"""
    if v in POZA_TV and TRYB["v"] not in POZA_TV:
        TRYB["cicho"] = tv_stoi()
    elif v == "gra" and TRYB["v"] in POZA_TV and TRYB["cicho"] and not jawnie:
        v = "stop"
    if v in TRYBY and v != TRYB["v"]:
        TRYB["v"] = v
        if v not in POZA_TV:
            TRYB["cicho"] = False
        rozeslij({"c": "tryb", "v": v, "powod": powod})
        if v != "pliki":
            pliki.stop()
        if v not in ("gra", "tablet"):
            threading.Thread(target=powtorki.stop, daemon=True).start()


# strona /yt co 3 s mowi, co gra; polecenia z tabletu czekaja, az sie wczyta
YTS = {"stan": {}, "kiedy": 0.0, "czeka": None, "kiedy_wroc": 0.0, "wlacz": None}


def yt_zyje():
    return time.monotonic() - YTS["kiedy"] < 8


def yt_polecenie(c, v):
    if yt_zyje() or c in ("ytprzewin", "ytskok", "ytlista"):  # w "Calym YouTube" robi to dodatek
        rozeslij({"c": c, "v": v})
        return
    YTS["czeka"] = {"c": c, "v": v}
    if time.monotonic() - YTS["kiedy_wroc"] > 6:   # karta jest na youtube.com/tv: dodatek wroci z niej na "/",
        YTS["kiedy_wroc"] = time.monotonic()       # a stamtad, bo tryb to dalej yt, od razu na /yt
        rozeslij({"c": "tryb", "v": "gra"})


def aktywnosc():
    if CZAS.akt():
        rozeslij({"c": "ostrzezenie", "t": ""})


def pilnuj_czasu():
    while True:
        time.sleep(3)
        co = CZAS.krok(TRYB["v"] in ("gra", "tablet", "yt", "cda", "pliki"))
        if co == "uprzedz":
            rozeslij({"c": "ostrzezenie", "t": "Za 2 minuty wyłączę. Naciśnij dowolny klawisz, żeby oglądać dalej"})
        elif co == "stop":
            zmien_tryb("stop", "Wyłączone po %d godz. bez używania pilota. Wybierz kanał, żeby oglądać dalej" % CZAS.h)


PLIK_GLOSU = os.path.join(DANE, "glos.json")
GLOS = {"v": 70, "cisza": False}
try:
    with open(PLIK_GLOSU) as _f:
        _g = json.load(_f)
    GLOS = {"v": max(0, min(100, int(_g["v"]))), "cisza": bool(_g["cisza"])}
except (OSError, ValueError, KeyError, TypeError):
    pass


pliki.GLOS = GLOS                         # VLC zaczyna z ta sama glosnoscia


ZAPIS = threading.Lock()


def zapisz_json(plik, obj):
    with ZAPIS:
        with open(plik + ".tmp", "w") as f:
            json.dump(obj, f)
        zamien(plik + ".tmp", plik)


def glos(d):
    """glosnosc odtwarzacza (nie systemu), wiec dziala tak samo na Windows i Linuksie"""
    with BLOKADA_GLOSU:
        vlc = pliki.vlc_glos(d) if d in ("up", "down", "mute") else None
        if d == "mute":
            GLOS["cisza"] = not GLOS["cisza"]
        elif d in ("up", "down"):
            GLOS["v"] = max(0, min(100, GLOS["v"] + (5 if d == "up" else -5)))
            GLOS["cisza"] = False
            if vlc is not None:           # w VLC glosnosc zmieniaja tez jego klawisze, liczy sie to, co jest w nim
                GLOS["v"] = vlc
        wynik = {"c": "glos", "v": GLOS["v"], "cisza": GLOS["cisza"]}
        if d:
            zapisz_json(PLIK_GLOSU, GLOS)
            rozeslij(wynik)
    return wynik


PLIK_STARTU = os.path.join(DANE, "start.json")      # co wlaczyc na start: Ustawienia, "Co włączać na start"
STARTY = {"tv": "/", "yt": "/yt", "ytcaly": None, "cda": "/cda", "pliki": "/pliki"}
# caly YouTube dziala tylko z dodatkiem, a ten bywa gotowy chwile po oknie; bez niego po kilku probach zakladki
START_YT = """<!doctype html><html lang="pl"><meta charset="utf-8"><title>WP Pilot - TV</title><body style="margin:0;height:100vh;display:flex;align-items:center;justify-content:center;background:#0b0d12;color:#fff;font:4vh Arial,sans-serif">YouTube...
<script>setTimeout(()=>{ const n=+(sessionStorage.startYt||0); if (document.documentElement.dataset.tvDodatek){ sessionStorage.removeItem('startYt'); location.replace('https://www.youtube.com/tv'); }
else if (n<8){ sessionStorage.startYt=n+1; location.reload(); } else { sessionStorage.removeItem('startYt'); location.replace('/yt'); } },500)</script></body></html>"""


def co_na_start():
    try:
        with open(PLIK_STARTU, encoding="utf-8") as f:
            v = json.load(f)
        return v if isinstance(v, str) and v in STARTY else "tv"
    except (OSError, ValueError):
        return "tv"


PLIK_OKNA = os.path.join(DANE, "okno.json")      # "okno" albo "caly": tak otworzy sie nastepnym razem
PLIK_ULUB = os.path.join(DANE, "ulubione.json")
BRAVE = {"pid": None}                     # wpisuje start.py
ZAMKNIJ = threading.Event()               # przycisk "Zamknij program"


def ulubione():
    for p in (PLIK_ULUB, os.path.join(TU, "ulubione-start.json")):
        try:
            with open(p) as f:
                return json.load(f)
        except (OSError, ValueError):
            pass
    return []


# =================== serwer HTTP ===================

class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *a):
        pass

    def _json(self, obj):
        dane = json.dumps(obj).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(dane)))
        self.end_headers()
        self.wfile.write(dane)

    def do_GET(self):
        p = urlparse(self.path)
        sciezka = p.path

        if sciezka == "/yt/stan":
            try:
                YTS["stan"] = json.loads(parse_qs(p.query)["s"][0][:1000])
            except (KeyError, ValueError):
                pass
            YTS["kiedy"] = time.monotonic()
            if isinstance(YTS["stan"], dict) and YTS["stan"].get("id"):
                yt.widziane([YTS["stan"]["id"]])
            if isinstance(YTS["stan"], dict):
                try:
                    yt.zapamietaj(YTS["stan"])
                except (OSError, TypeError) as e:
                    print("YouTube, miejsce w filmie:", repr(e)[:120], flush=True)
            czeka, YTS["czeka"] = YTS["czeka"], None
            self._json({"tryb": TRYB["v"], "czeka": czeka})
            return

        if sciezka == "/widevine":         # czy przelacznik w Brave jest wlaczony (samo pobranie strona sprawdza sama)
            self._json({"wl": widevine_wlaczone()})
            return
        if sciezka == "/telefon":
            self._json(pilot.stan())
            return

        if sciezka == "/yt/miejsce":         # gdzie ostatnio przerwano ten film
            self._json(yt.miejsce(parse_qs(p.query).get("id", [""])[0]))
            return

        if sciezka == "/yt/nowe":            # nowe filmy z zakladek; ok=id,id - juz widziane; cicho=1 - dymek zamkniety
            q = parse_qs(p.query)
            if "ok" in q:
                yt.widziane(q["ok"][0].split(","))
            self._json(yt.dymek("cicho" in q))
            return

        if sciezka == "/yt/historia":        # filmy z dawnych dymkow
            self._json(yt.historia())
            return

        if sciezka == "/yt/wlacz":           # film z dymka: v=zakladka|id zostawia go dla strony /yt, bez v strona go odbiera
            v = parse_qs(p.query).get("v", [""])[0]
            if re.fullmatch(r"\d{1,2}\|[\w-]{11}", v):
                YTS["wlacz"] = (v, time.monotonic())
                aktywnosc(); zmien_tryb("yt")
                self._json({"ok": True})
                return
            w, YTS["wlacz"] = YTS["wlacz"], None
            self._json({"v": w[0] if w and time.monotonic() - w[1] < 30 else None})
            return

        if sciezka == "/nowosci.js":         # dymek z nowymi filmami, wspolny z dodatkiem do Brave
            with open(os.path.join(TU, "dodatek", "nowosci.js"), "rb") as f:
                dane = f.read()
            self.send_response(200)
            self.send_header("Content-Type", "text/javascript; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(dane)))
            self.end_headers()
            self.wfile.write(dane)
            return

        if sciezka == "/yt/ustawienia":
            self._json(yt.wszystkie())
            return

        if sciezka == "/yt/zakladki":
            self._json(yt.zakladki() + [na_zywo.zakladka()])      # na koncu: dymek liczy zakladki po numerach
            return

        if sciezka == "/filmy/lista":
            self._json(filmy_yt.lista())
            return

        if sciezka == "/cda/lista":
            self._json(cda.lista())
            return

        if sciezka == "/" and p.query == "start":      # tak otwiera sie program
            v = co_na_start()
            zmien_tryb({"tv": "gra", "ytcaly": "yt"}.get(v, v), jawnie=True)
            dane = b"" if STARTY[v] else START_YT.encode("utf-8")
            self.send_response(302 if STARTY[v] else 200)
            if STARTY[v]:
                self.send_header("Location", STARTY[v])
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(dane)))
            self.end_headers()
            self.wfile.write(dane)
            return

        if sciezka == "/start":
            self._json(co_na_start())
            return

        if sciezka == "/favicon.ico":        # ikona okna na pasku zadan
            try:
                with open(os.path.join(TU, "instalator", "ikona.ico"), "rb") as f:
                    dane = f.read()
            except OSError:
                self.send_error(404)
                return
            self.send_response(200)
            self.send_header("Content-Type", "image/x-icon")
            self.send_header("Content-Length", str(len(dane)))
            self.end_headers()
            self.wfile.write(dane)
            return

        if sciezka in ("/", "/index.html", "/yt", "/cda", "/filmy", "/pliki"):
            with open(PLIK_STRONY.replace("strona.html", {"/yt": "yt.html", "/pliki": "pliki.html"}.get(sciezka, "cda.html")) if sciezka in ("/yt", "/cda", "/filmy", "/pliki") else PLIK_STRONY, "rb") as f:
                dane = f.read()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(dane)))
            self.end_headers()
            self.wfile.write(dane)
            return

        if sciezka == "/channels":
            ch = [{"id": c["id"], "name": c["name"],
                   "ulub": any("fav" in k and bool(v) for k, v in c.items())} for c in CHANS]
            if ch or POMIN["v"]:          # pusta lista = czekamy na WP (logowanie)
                ch += [{"id": k["id"], "name": k["name"], "ulub": False} for k in darmowe()]
            self._json(ch)
            return

        if sciezka == "/klawisz":
            print("Nieznany klawisz pilota:", (parse_qs(p.query).get("k") or ["?"])[0][:60], flush=True)
            self._json({"ok": True})
            return

        if sciezka == "/wersja":
            self._json(aktualizacja.STAN)
            return

        if sciezka == "/program":
            cid = (parse_qs(p.query).get("id") or [None])[0]
            self._json(epg.plan(cid) if cid else epg.teraz())
            return

        if sciezka == "/siatka":
            try:
                od = int(parse_qs(p.query)["od"][0])
            except (KeyError, ValueError):
                od = int(time.time())
            self._json(epg.okno(od, od + 3 * 3600))
            return

        if sciezka == "/ulubione":        # kafelki z panelu na tablecie
            self._json(ulubione())
            return

        if sciezka == "/obraz":           # bez parametrow: odczyt; z parametrami: zmiana z panelu
            q = parse_qs(p.query)
            if "co" in q:
                w = obraz.zmien(q["co"][0], 0.5 if (q.get("d") or [""])[0] == "+" else -0.5)
                rozeslij({"c": "obraz", "w": w})
            else:
                w = obraz.wczytaj()
            self._json(w)
            return

        if sciezka == "/glos":
            if p.query:
                aktywnosc()
            self._json(glos((parse_qs(p.query).get("d") or [""])[0]))
            return

        if sciezka == "/polecenie":
            q = parse_qs(p.query)
            c, v = (q.get("c") or [""])[0], (q.get("v") or [""])[0]
            aktywnosc()
            if TRYB["v"] == "yt" and c.startswith("yt"):
                yt_polecenie(c, v)
            elif TRYB["v"] in ("yt", "cda", "pliki") and c not in ("pauza", "klawisz"):     # z YouTube i CDA wracamy do telewizji
                if c == "graj":
                    TRYB["kanal"] = v
                zmien_tryb("gra", jawnie=c in ("graj", "skocz"))
            else:
                rozeslij({"c": c, "v": v})
            self._json({"ok": bool(SLUCHACZE)})
            return

        if sciezka == "/czekaj":
            od = (parse_qs(p.query).get("od") or ["0"])[0]
            self._json(czekaj(int(od) if od.isdigit() else 0))
            return

        if sciezka == "/tryb":
            q = parse_qs(p.query)
            if "v" in q:
                aktywnosc()
                if "powrot" not in q or TRYB["v"] != "stop":      # dodatek ustawil juz tryb, strona tylko go potwierdza
                    zmien_tryb(q["v"][0])
            w = {"tryb": TRYB["v"]}
            if "start" in q:              # strona TV wlasnie sie wczytala
                w["kanal"], TRYB["kanal"] = TRYB["kanal"], None
                powtorki.stop()
            self._json(w)
            return

        if sciezka == "/akt":
            aktywnosc(); self._json({"ok": True})
            return

        if sciezka == "/wylacznik":
            h = (parse_qs(p.query).get("h") or [""])[0]
            if h.isdigit() and CZAS.ustaw(int(h)):
                rozeslij({"c": "ostrzezenie", "t": ""})
            self._json({"h": CZAS.h, "zostalo": CZAS.zostalo()})
            return

        if sciezka == "/zdarzenia":
            self._zdarzenia()
            return

        if sciezka == "/stan":
            q = parse_qs(p.query).get("s")
            if q:
                STAN["s"] = q[0][:1000]
                powtorki.slychac()
            self._json(dict(json.loads(STAN["s"]), tryb=TRYB["v"], logowanie=LOGOWANIE["v"], wylacznik=CZAS.h,
                            yt=YTS["stan"] if TRYB["v"] == "yt" and yt_zyje() else None, vlc=pliki.stan()))
            return

        if sciezka.startswith("/pliki/"):
            pliki.get(self, sciezka[7:], {k: v[0] for k, v in parse_qs(p.query).items()})
            return

        if sciezka == "/powtorki":
            self._json(powtorki.lista())
            return

        if sciezka == "/powtorki/graj":   # najpierw zwolnij strumien kanalu: WP liczy, ile gra naraz
            aktywnosc()
            close_stream(biezacy_token["t"])
            biezacy_token["t"] = None
            try:
                self._json(powtorki.graj((parse_qs(p.query).get("id") or [""])[0]))
            except (requests.RequestException, OSError) as e:
                print("Powtorki - nagranie:", repr(e)[:150], flush=True)
                self._json({"ok": False, "blad": "Brak połączenia z WP. Sprawdź internet."})
            return

        if sciezka == "/powtorki/stop":
            powtorki.stop()
            self._json({"ok": True})
            return

        if sciezka == "/info":
            q = parse_qs(p.query)
            cid = (q.get("cid") or [None])[0]
            if not cid:
                self._json({"ok": False, "blad": "brak cid"})
                return
            self._json(info_darmowego(cid) if cid.startswith("net-") else info_kanalu(cid))
            return

        if sciezka.startswith("/p/"):
            self._proxy_get()
            return

        self.send_error(404)

    def do_POST(self):
        if self.path.startswith("/p/"):
            self._proxy_post()
            return
        if self.path == "/powtorki/licencja":
            tresc = self.rfile.read(min(int(self.headers.get("Content-Length") or 0), 200000))
            try:
                kod, dane = powtorki.licencja(tresc)
            except requests.RequestException:
                kod, dane = 502, b""
            self.send_response(kod)
            self.send_header("Content-Type", "application/octet-stream")
            self.send_header("Content-Length", str(len(dane)))
            self.end_headers()
            self.wfile.write(dane)
            return
        if self.headers.get("X-TV") == "1" and self.path.startswith("/pliki/"):
            tresc = self.rfile.read(min(int(self.headers.get("Content-Length") or 0), 20000))
            pliki.post(self, self.path[7:], tresc)
            return
        # naglowek X-TV: obca strona w przegladarce nie moze go wyslac, wiec nie zmieni ulubionych ani nie zamknie programu
        if self.headers.get("X-TV") == "1" and self.path in ("/ulubione", "/konto", "/zamknij", "/usun-dane", "/skroty", "/minimalizuj", "/wersja", "/okno", "/start", "/telefon", "/yt/ustawienia", "/yt/sprawdz"):
            tresc = self.rfile.read(min(int(self.headers.get("Content-Length") or 0), 200000))
            if self.path == "/telefon":        # wlacznik sterowania z telefonu
                try:
                    self._json(pilot.ustaw(tresc == b"true"))
                except OSError as e:
                    print("Sterowanie z telefonu:", repr(e)[:150], flush=True)
                    self._json(dict(pilot.stan(), blad=True))
                return
            if self.path.startswith("/yt/"):
                try:
                    d = json.loads(tresc)
                    self._json({"ok": True, "w": yt.zapisz(d) if self.path == "/yt/ustawienia" else yt.sprawdz(d)})
                    if self.path == "/yt/ustawienia" and self.headers.get("X-Telefon"):
                        rozeslij({"c": "ytodswiez"})
                except (ValueError, TypeError, KeyError, AttributeError, OSError, yt.ET.ParseError) as e:
                    print("Zakladki YouTube:", repr(e)[:150], flush=True)
                    self._json({"ok": False, "siec": isinstance(e, OSError) and getattr(e, "code", 0) != 404})
                return
            if self.path == "/konto":
                konto(tresc == b"true")
                self._json({"ok": True})
                return
            if self.path == "/wersja":         # "strona" otwiera strone programu, "sprawdz" pyta GitHuba od razu
                if tresc == b'"strona"':
                    ok = aktualizacja.otworz()
                    if ok:
                        okno.minimalizuj(BRAVE["pid"])
                    self._json({"ok": ok})
                else:
                    self._json(aktualizacja.sprawdz())
                return
            if self.path == "/minimalizuj":
                self._json({"ok": okno.minimalizuj(BRAVE["pid"])})
                return
            if self.path == "/start":          # co wlaczac na start
                try:
                    v = json.loads(tresc)
                    if not isinstance(v, str) or v not in STARTY:
                        raise ValueError
                    zapisz_json(PLIK_STARTU, v)
                except (ValueError, OSError):
                    self.send_error(400)
                    return
                self._json(v)
                return
            if self.path == "/okno":           # zglasza dodatek, gdy zmieni sie widok
                if tresc in (b'"okno"', b'"caly"'):
                    zapisz_json(PLIK_OKNA, json.loads(tresc))
                self._json({"ok": True})
                return
            if self.path == "/skroty":         # {} = sam stan; {"co": "pulpit", "menu" albo "autostart", "wl": true/false}
                try:
                    d = json.loads(tresc)
                    if self.headers.get("X-Telefon") or d.get("co") not in (None, "pulpit", "menu", "autostart"):
                        raise ValueError
                    self._json(skroty.skroty(d.get("co"), d.get("wl") is True))
                except (ValueError, AttributeError, OSError, subprocess.SubprocessError) as e:
                    print("Skroty:", repr(e)[:300], flush=True)
                    self.send_error(500)
                return
            if self.path == "/usun-dane":      # tylko z ekranu telewizora, nie z telefonu
                if self.headers.get("X-Telefon") or tresc != b'"usun"':
                    self.send_error(403)
                    return
                with open(DO_USUNIECIA, "w"):
                    pass
                pliki.rozlacz()
                self._json({"ok": True}); ZAMKNIJ.set()
                return
            if self.path == "/zamknij":
                self._json({"ok": True}); ZAMKNIJ.set()
                return
            try:
                u = [x if isinstance(x, str) else None for x in json.loads(tresc)][:12]
                zapisz_json(PLIK_ULUB, u)
            except (ValueError, TypeError):
                self.send_error(400)
                return
            if self.headers.get("X-Telefon"):
                rozeslij({"c": "ulubione", "w": u})
            self._json(u)
            return
        self.send_error(404)

    def _zdarzenia(self):
        self.close_connection = True
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Connection", "close")
        self.end_headers()
        q = queue.Queue()
        SLUCHACZE.add(q)
        try:
            while True:
                try:
                    linia = "data: " + json.dumps(q.get(timeout=5)) + "\n\n"
                except queue.Empty:
                    linia = 'data: {"c": "zyje"}\n\n'
                self.wfile.write(linia.encode("utf-8"))
                self.wfile.flush()
        except OSError:
            pass
        finally:
            SLUCHACZE.discard(q)

    def _proxy_get(self):
        real = real_z_path(self.path)
        fwd = naglowki_get()
        rng = self.headers.get("Range")
        if rng:
            fwd["Range"] = rng
        try:
            r = UP.get(real, headers=fwd, stream=True, timeout=20)
        except Exception as e:
            self.send_error(502, str(e)[:40])
            return
        try:
            self.send_response(r.status_code)
            for h in ("Content-Type", "Content-Length",
                      "Content-Range", "Accept-Ranges"):
                if h in r.headers:
                    self.send_header(h, r.headers[h])
            if "Content-Length" not in r.headers:
                self.send_header("Connection", "close")
                self.close_connection = True
            self.end_headers()
            for chunk in r.iter_content(chunk_size=65536):
                if chunk:
                    self.wfile.write(chunk)
        except Exception:
            self.close_connection = True
        finally:
            try:
                r.close()
            except Exception:
                pass

    def _proxy_post(self):
        real = real_z_path(self.path)
        dlugosc = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(dlugosc) if dlugosc else b""
        try:
            r = UP.post(real, headers=naglowki_licencja(), data=body, timeout=20)
        except Exception as e:
            self.send_error(502, str(e)[:40])
            return
        tresc = r.content
        self.send_response(r.status_code)
        ct = r.headers.get("Content-Type", "application/octet-stream")
        self.send_header("Content-Type", ct)
        self.send_header("Content-Length", str(len(tresc)))
        self.end_headers()
        try:
            self.wfile.write(tresc)
        except Exception:
            pass


CHANS = []

class Serwer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = os.name != "nt"     # na Windows pozwalaloby uruchomic program dwa razy

    def handle_error(self, request, client_address):      # przegladarka zerwala polaczenie: to normalne
        if not isinstance(sys.exc_info()[1], OSError):
            super().handle_error(request, client_address)


def start():
    serwer = Serwer((HOST, PORT), Handler)
    powtorki.CIASTKA["f"] = ciastka
    for f in (pilnuj_sesji, pilnuj_czasu, serwer.serve_forever):
        threading.Thread(target=f, daemon=True).start()
    yt.start()
    aktualizacja.start()
    pilot.start(DANE, "http://127.0.0.1:%d" % PORT, yt.MAKS)


def koniec():
    pliki.stop()
    powtorki.stop()
    close_stream(biezacy_token["t"])
