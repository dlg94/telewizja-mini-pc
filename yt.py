# Zakladki YouTube: najnowsze filmy z kanalow wpisanych w yt.json (publiczne listy RSS, bez klucza i logowania).
# RSS podaje tylko 15 najnowszych pozycji kanalu, wiec title_filter szuka wsrod nich.
import json, os, re, threading, time, urllib.parse, urllib.request
import xml.etree.ElementTree as ET

from dane_folder import DANE as DANE_F, TU, zamien
# yt.json obok programu to lista na start; po zmianie w ustawieniach obowiazuje dane/yt.json
PLIK, STARTOWY, PAMIEC = os.path.join(DANE_F, "yt.json"), os.path.join(TU, "yt.json"), os.path.join(DANE_F, "yt-pamiec.json")
CO_ILE = 1800
A, Y = "{http://www.w3.org/2005/Atom}", "{http://www.youtube.com/xml/schemas/2015}"
MAKS = 12                                # tyle zakladek miesci sie na ekranie
DANE = {"id": {}, "listy": {}}           # adres kanalu -> id; "id|shorts" -> filmy
BLOKADA = threading.Lock()
ZAPIS = threading.Lock()                 # szybkie klikanie: zapisy po kolei
ODSWIEZ = threading.Event()              # zmieniono zakladki: pobierz filmy od razu


def pobierz(u):
    for p in range(3):                   # RSS YouTube czasem chwilowo odpowiada 404
        try:
            r = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0 (X11; Linux x86_64; rv:140.0) Gecko/20100101 Firefox/140.0",
                                                   "Accept-Language": "pl", "Cookie": "SOCS=CAI"})
            with urllib.request.urlopen(r, timeout=15) as o:
                return o.read().decode("utf-8", "replace")
        except OSError:
            if p == 2:
                raise
            time.sleep(2)


def id_kanalu(url):
    if url not in DANE["id"]:
        h = pobierz(urllib.parse.quote(url, safe=":/@%"))
        m = re.search(r'<link rel="canonical" href="[^"]*/channel/(UC[\w-]{22})', h) or re.search(r'"externalId":"(UC[\w-]{22})"', h)
        if not m:
            raise ValueError("nie znalazlem kanalu " + url)
        DANE["id"][url] = m.group(1)
    return DANE["id"][url]


def filmy(url, bez_shorts):
    i = id_kanalu(url)
    x = ET.fromstring(pobierz("https://www.youtube.com/feeds/videos.xml?" + ("playlist_id=UULF" + i[2:] if bez_shorts else "channel_id=" + i)))
    kanal = x.findtext(A + "author/" + A + "name") or x.findtext(A + "title") or ""
    return [{"id": e.findtext(Y + "videoId"), "t": e.findtext(A + "title"), "d": e.findtext(A + "published"),
             "k": e.findtext(A + "author/" + A + "name") or kanal} for e in x.findall(A + "entry")]


def wszystkie():
    for plik in (PLIK, STARTOWY):
        try:
            with open(plik, encoding="utf-8") as f:
                return json.load(f)["playlists"]
        except (OSError, ValueError, KeyError):
            pass
    return []


def zmiana():
    try:
        return os.stat(PLIK).st_mtime_ns
    except OSError:
        return 0


def konfig():
    return [p for p in wszystkie() if p.get("enabled", True)]


def adres(t):
    """@nazwa, sama nazwa albo link do kanalu -> adres kanalu; ValueError, gdy to nie kanal YouTube"""
    t = urllib.parse.unquote(str(t).strip())
    t = re.sub(r"^(https?://)?((www|m)\.)?youtube\.com/", "", t)
    if re.fullmatch(r"[^/?#\s@:]+", t):
        t = "@" + t
    m = re.match(r"(@[^/?#\s:]+|(?:c|user)/[^/?#\s:]+|channel/UC[\w-]{22})(?=$|[/?#])", t)
    if not m:
        raise ValueError("to nie jest adres kanalu")
    return "https://www.youtube.com/" + m.group(1)


def kanal_filmu(t):
    """link do filmu -> adres jego kanalu; None, gdy to nie jest link do filmu"""
    m = re.search(r"(?:youtu\.be/|youtube\.com/(?:watch\?(?:[^#\s]*&)?v=|shorts/|live/|embed/))([\w-]{11})(?![\w-])", str(t))
    if not m:
        return None
    film = urllib.parse.quote("https://www.youtube.com/watch?v=" + m.group(1), safe="")
    return json.loads(pobierz("https://www.youtube.com/oembed?format=json&url=" + film))["author_url"]


def sprawdz(t):
    u = adres(kanal_filmu(t) or t)
    f = filmy(u, False)
    return {"url": u, "nazwa": f[0]["k"] if f else u.rsplit("/", 1)[1]}


def zapisz(lista):
    czyste = []
    for p in lista[:MAKS]:
        nazwa = str(p["name"]).strip()[:30]
        if not nazwa:
            raise ValueError("zakladka bez nazwy")
        zr = []
        for s in p["sources"][:25]:
            n = {"channel_url": adres(s["channel_url"]), "count": max(1, min(15, int(s.get("count", 10))))}
            for k in ("title_filter", "nazwa"):
                if str(s.get(k) or "").strip():
                    n[k] = str(s[k]).strip()[:80]
            zr.append(n)
        czyste.append({"name": nazwa, "enabled": bool(p.get("enabled", True)), "exclude_shorts": bool(p.get("exclude_shorts")), "sources": zr})
    with ZAPIS:
        with open(PLIK + ".tmp", "w", encoding="utf-8") as f:
            json.dump({"playlists": czyste}, f, ensure_ascii=False, indent=1)
        zamien(PLIK + ".tmp", PLIK)
    ODSWIEZ.set()
    return czyste


def klucz(p, s):
    return s["channel_url"] + ("|bez" if p.get("exclude_shorts") else "|")


def odswiez(tylko_nowe=False):
    for p in konfig():
        for s in p["sources"]:
            if tylko_nowe and klucz(p, s) in DANE["listy"]:
                continue
            try:
                w = filmy(s["channel_url"], p.get("exclude_shorts"))
                with BLOKADA:
                    DANE["listy"][klucz(p, s)] = w
            except Exception as e:       # zostaje poprzednia lista
                print("YouTube:", s["channel_url"], repr(e)[:120], flush=True)
    with BLOKADA:
        t = json.dumps(DANE)
    with open(PAMIEC + ".tmp", "w") as f:
        f.write(t)
    zamien(PAMIEC + ".tmp", PAMIEC)


def zakladki():
    wynik = []
    for p in konfig():
        w, byly = [], set()
        for s in p["sources"]:
            fil = (s.get("title_filter") or "").lower()
            with BLOKADA:
                l = DANE["listy"].get(klucz(p, s), [])
            for f in [f for f in l if fil in f["t"].lower()][:s.get("count", 10)]:
                if f["id"] not in byly:
                    byly.add(f["id"]); w.append(f)
        wynik.append({"nazwa": p["name"], "filmy": sorted(w, key=lambda f: f["d"], reverse=True)})
    return wynik


def start():
    try:
        with open(PAMIEC) as f:
            DANE.update(json.load(f))
    except (OSError, ValueError):
        pass

    def petla():
        nowe = False
        while True:
            try:
                odswiez(nowe)
            except Exception as e:
                print("YouTube:", repr(e)[:120], flush=True)
            koniec, nowe, zm = time.monotonic() + (CO_ILE if any(DANE["listy"].values()) else 60), False, zmiana()
            while not nowe and time.monotonic() < koniec:      # zmiana moze tez przyjsc z okienka zakladki.py
                nowe = ODSWIEZ.wait(3) or zmiana() != zm
            ODSWIEZ.clear()
    threading.Thread(target=petla, daemon=True).start()
