# Zakladki YouTube: najnowsze filmy z kanalow wpisanych w yt.json (publiczne listy RSS, bez klucza i logowania).
# RSS podaje tylko 15 najnowszych pozycji kanalu, wiec title_filter szuka wsrod nich.
import calendar, json, os, re, threading, time, urllib.parse, urllib.request
import xml.etree.ElementTree as ET

from dane_folder import DANE as DANE_F, TU, zamien
# yt.json obok programu to lista na start; po zmianie w ustawieniach obowiazuje dane/yt.json
PLIK, STARTOWY, PAMIEC = os.path.join(DANE_F, "yt.json"), os.path.join(TU, "yt.json"), os.path.join(DANE_F, "yt-pamiec.json")
CO_ILE = 1800
A, Y = "{http://www.w3.org/2005/Atom}", "{http://www.youtube.com/xml/schemas/2015}"
MIEJSCA = os.path.join(DANE_F, "yt-miejsca.json")      # film -> [sekunda, dlugosc, kiedy ogladany]
MAKS = 12                                # tyle zakladek miesci sie na ekranie
HISTORIA = 100                           # tyle filmow pamieta historia powiadomien
SWIEZY = 3 * 86400                       # starszy film nie jest nowoscia, nawet gdy dopiero wszedl na liste
DANE = {"id": {}, "listy": {}, "znane": {}, "nowe": [], "hist": []}      # adres kanalu -> id; "id|shorts" -> filmy; zrodlo -> znane filmy; nieobejrzane nowosci; wszystko, co bylo na dymku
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


def pasuje(s, l):
    fil = (s.get("title_filter") or "").lower()
    return [f for f in l if fil in f["t"].lower()]


def wiek(d):
    try:
        return time.time() - calendar.timegm(time.strptime(d[:19], "%Y-%m-%dT%H:%M:%S"))
    except (ValueError, TypeError):
        return 0


def policz_nowe():
    """Nowy = nie bylo go przy poprzednim pobraniu. Swiezo dodany kanal niczego nie zglasza."""
    znane = {}
    with BLOKADA:
        for p in konfig():
            for s in p["sources"]:
                k = klucz(p, s) + "|" + (s.get("title_filter") or "").lower()
                byly = DANE["znane"].get(k)
                if klucz(p, s) not in DANE["listy"]:
                    if byly is not None:
                        znane[k] = byly
                    continue
                l = pasuje(s, DANE["listy"][klucz(p, s)])
                if byly is not None:
                    DANE["nowe"] += [f["id"] for f in l[:s.get("count", 10)]
                                     if f["id"] not in byly and f["id"] not in DANE["nowe"] and wiek(f["d"]) < SWIEZY]
                znane[k] = list(dict.fromkeys([f["id"] for f in l] + (byly or [])))[:60]
        DANE["znane"], DANE["nowe"] = znane, DANE["nowe"][-100:]
        sa = {f["id"] for f in DANE["hist"]}
        for p in konfig():                # do historii idzie caly opis, bo film kiedys zniknie z listy kanalu
            for s in p["sources"]:
                for f in pasuje(s, DANE["listy"].get(klucz(p, s), [])):
                    if f["id"] in DANE["nowe"] and f["id"] not in sa:
                        sa.add(f["id"]); DANE["hist"].append(dict(f, z=p["name"]))
        DANE["hist"] = sorted(DANE["hist"], key=lambda f: f["d"])[-HISTORIA:]


def nowe():
    with BLOKADA:
        n = set(DANE["nowe"])
    w = {}
    for nr, z in enumerate(zakladki() if n else []):
        for f in z["filmy"]:
            if f["id"] in n and wiek(f["d"]) < SWIEZY:
                w.setdefault(f["id"], dict(f, z=z["nazwa"], nr=nr))
    return sorted(w.values(), key=lambda f: f["d"], reverse=True)


DYMEK = {"pokazane": set(), "do": 0.0}


def dymek(cicho=False):
    """Ile sekund ma jeszcze byc widac dymek. Pamieta to program, bo ekrany (strony) ciagle sie zmieniaja."""
    n = nowe()
    idy, t = {f["id"] for f in n}, time.monotonic()
    if idy - DYMEK["pokazane"]:
        DYMEK["pokazane"] |= idy
        DYMEK["do"] = t + 60
    if cicho or not n:
        DYMEK["do"] = 0.0
    return {"filmy": n, "ile": max(0, round(DYMEK["do"] - t))}


def historia():
    """Filmy z dawnych dymkow, od najnowszych; nr = zakladka, w ktorej film sie wlaczy, nowy = jeszcze nie potwierdzony"""
    zak = zakladki()
    with BLOKADA:
        h, n = list(DANE["hist"]), set(DANE["nowe"])
    w = []
    for f in reversed(h):
        nr = next((i for i, z in enumerate(zak) if z["nazwa"] == f["z"]), None)      # zakladke mozna bylo zmienic albo usunac
        if nr is None:
            nr = next((i for i, z in enumerate(zak) if any(x["id"] == f["id"] for x in z["filmy"])), 0)
        w.append(dict(f, nr=nr, nowy=f["id"] in n and wiek(f["d"]) < SWIEZY))
    return w


M = {"v": {}, "id": None, "zapis": 0.0, "zm": False}


def zapamietaj(s):                       # co 3 s ze strony /yt: gdzie jest film, zeby mozna bylo go dokonczyc
    i, t, d = s.get("id"), s.get("t") or 0, s.get("d") or 0
    if i and d >= 300 and t >= 30:       # krotkich filmow (np. piosenek) i samych poczatkow nie pamietamy
        if t > d - max(20, d * .03):     # obejrzany do konca
            M["zm"] = bool(M["v"].pop(i, None)) or M["zm"]
        elif (M["v"].get(i) or [None])[0] != t:
            M["v"].pop(i, None); M["v"][i], M["zm"] = [t, d, int(time.time())], True
    if M["zm"] and (i != M["id"] or time.monotonic() - M["zapis"] > 30):
        M["zm"], M["zapis"] = False, time.monotonic()
        with ZAPIS:
            for x in list(M["v"])[:-200]:
                M["v"].pop(x, None)
            with open(MIEJSCA + ".tmp", "w") as f:
                json.dump(M["v"], f)
            zamien(MIEJSCA + ".tmp", MIEJSCA)
    M["id"] = i


def miejsce(i):
    t, d = (M["v"].get(i) or [0, 0])[:2]
    return {"t": t, "d": d}


def widziane(idy):                       # OK na dymku albo film wlasnie leci
    with BLOKADA:
        zostaje = [i for i in DANE["nowe"] if i not in idy]
        zm, DANE["nowe"] = len(zostaje) != len(DANE["nowe"]), zostaje
    if zm:
        zapisz_pamiec()


def zapisz_pamiec():
    with ZAPIS:
        with BLOKADA:
            t = json.dumps(DANE)
        with open(PAMIEC + ".tmp", "w") as f:
            f.write(t)
        zamien(PAMIEC + ".tmp", PAMIEC)


def odswiez(tylko_nowe=False):
    """False, gdy nic sie nie pobralo (brak internetu)"""
    proby = udane = 0
    for p in konfig():
        for s in p["sources"]:
            if tylko_nowe and klucz(p, s) in DANE["listy"]:
                continue
            proby += 1
            try:
                w = filmy(s["channel_url"], p.get("exclude_shorts"))
                udane += 1
                with BLOKADA:
                    DANE["listy"][klucz(p, s)] = w
            except Exception as e:       # zostaje poprzednia lista
                print("YouTube:", s["channel_url"], repr(e)[:120], flush=True)
    policz_nowe()
    zapisz_pamiec()
    return udane > 0 or not proby


def przespane():                         # rosnie tylko wtedy, gdy tablet spi
    return time.clock_gettime(time.CLOCK_BOOTTIME) - time.monotonic() if hasattr(time, "CLOCK_BOOTTIME") else 0


def zakladki():
    wynik = []
    for p in konfig():
        w, byly = [], set()
        for s in p["sources"]:
            with BLOKADA:
                l = DANE["listy"].get(klucz(p, s), [])
            for f in pasuje(s, l)[:s.get("count", 10)]:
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
    try:
        with open(MIEJSCA) as f:
            M["v"] = json.load(f)
    except (OSError, ValueError):
        pass

    def petla():
        nowe = False
        while True:
            udane, spal = False, przespane()
            try:
                udane = odswiez(nowe)
            except Exception as e:
                print("YouTube:", repr(e)[:120], flush=True)
            koniec, nowe, zm = time.monotonic() + (CO_ILE if udane else 60), False, zmiana()
            while not nowe and time.monotonic() < koniec and przespane() - spal < 60:      # po obudzeniu tabletu od razu; zmiana moze tez przyjsc z okienka zakladki.py
                nowe = ODSWIEZ.wait(3) or zmiana() != zm
            ODSWIEZ.clear()
    threading.Thread(target=petla, daemon=True).start()
