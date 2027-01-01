# Pliki (F8): filmy, muzyka i zdjecia z tego komputera, pendrive'ow i folderow w sieci. Tylko odczyt.
# Gra je przegladarka (pliki.html), a czego nie umie (AVI, dzwiek AC3 i DTS...), otwiera VLC, jesli jest zainstalowany.
import base64, ctypes, hashlib, http.client, json, os, re, secrets, socket, string, struct, subprocess, threading, time, urllib.parse
import okno
from dane_folder import DANE, zamien

PAMIEC, SIEC = os.path.join(DANE, "pliki-miejsca.json"), os.path.join(DANE, "pliki-siec.json")
WIN = os.name == "nt"
FILM = set("mp4 m4v mov webm mkv ogv avi divx mpg mpeg vob mts m2ts ts wmv asf flv f4v 3gp 3g2 ogm rm rmvb mxf dv".split())
MUZYKA = set("mp3 flac ogg oga opus m4a m4b aac wav wma aif aiff ape ac3 dts mka mp2 wv amr mpc tta".split())
FOTO = {"jpg": "jpeg", "jpeg": "jpeg", "jpe": "jpeg", "jfif": "jpeg", "png": "png", "gif": "gif", "webp": "webp", "bmp": "bmp", "avif": "avif"}
W_BRAVE = {"mp4": "video/mp4", "m4v": "video/mp4", "mov": "video/mp4", "webm": "video/webm", "mkv": "video/x-matroska", "ogv": "video/ogg", "3gp": "video/mp4",
           "mp3": "audio/mpeg", "flac": "audio/flac", "ogg": "audio/ogg", "oga": "audio/ogg", "opus": "audio/ogg", "m4a": "audio/mp4", "m4b": "audio/mp4", "aac": "audio/aac", "wav": "audio/wav"}
SMIECI = {"$recycle.bin", "system volume information", "recycler", "found.000", "lost+found"}
MAKS = 3000
BLOK, BLOK_SIEC, MINI = threading.RLock(), threading.Lock(), threading.Semaphore(2)
VLC = {"g": None}                                           # film grany w VLC, patrz graj_vlc
GLOS = {"v": 100, "cisza": False}                           # serwer.py podstawia tu swoja glosnosc


def kon(n):
    return n.rsplit(".", 1)[-1].lower() if "." in n else ""


def rodzaj(n):
    k = kon(n)
    return "v" if k in FILM else "a" if k in MUZYKA else "z" if k in FOTO else None


def wczytaj(p, puste):
    try:
        with open(p, encoding="utf-8") as f:
            w = json.load(f)
        return w if type(w) is type(puste) else puste
    except (OSError, ValueError):
        return puste


def zapisz(p, co):
    with open(p + ".tmp", "w", encoding="utf-8") as f:
        json.dump(co, f, ensure_ascii=False)
    zamien(p + ".tmp", p)


# ---- skad brac pliki ----
class GUID(ctypes.Structure):
    _fields_ = [("a", ctypes.c_uint32), ("b", ctypes.c_uint16), ("c", ctypes.c_uint16), ("d", ctypes.c_ubyte * 8)]

    def __init__(self, t):
        h = bytes.fromhex(t.replace("-", ""))
        super().__init__(*struct.unpack(">IHH", h[:8]), (ctypes.c_ubyte * 8)(*h[8:]))


FOLDERY = [("Wideo", "18989B1D-99B5-455B-841C-AB7C74E4DDFC"), ("Muzyka", "4BD8D571-6D19-48D3-BE97-422220080E43"),
           ("Obrazy", "33E28130-4E1E-4676-835A-98395C3BC3BB"), ("Pobrane", "374DE290-123F-4565-9164-39C4925E467B")]


def moje_foldery():
    if not WIN:
        return [("Pliki", os.path.expanduser("~"))]
    w = []
    for nazwa, g in FOLDERY:
        p = ctypes.c_wchar_p()
        if ctypes.windll.shell32.SHGetKnownFolderPath(ctypes.byref(GUID(g)), 0, None, ctypes.byref(p)) == 0:
            if os.path.isdir(p.value):
                w.append((nazwa, p.value))
            ctypes.windll.ole32.CoTaskMemFree(p)
    return w


def dyski():
    """[(nazwa, opis, folder, usb)]; litery dyskow, takze pendrive'y, karty i plyty"""
    if not WIN:
        return []
    k, w = ctypes.windll.kernel32, []
    stary = ctypes.c_uint32()
    k.SetThreadErrorMode(1, ctypes.byref(stary))            # bez okienka "wloz dysk"
    maska = k.GetLogicalDrives()
    for i, l in enumerate(string.ascii_uppercase):
        if not maska >> i & 1:
            continue
        p, typ, etyk = l + ":\\", k.GetDriveTypeW(l + ":\\"), ctypes.create_unicode_buffer(261)
        if typ == 4:
            w.append(("Dysk sieciowy " + l + ":", "z tego komputera", p, False))
        elif typ in (2, 3, 5) and k.GetVolumeInformationW(p, etyk, 261, None, None, None, None, 0):
            ile = ctypes.c_uint64()
            k.GetDiskFreeSpaceExW(p, None, ctypes.byref(ile), None)
            w.append(((etyk.value or {2: "Pendrive", 3: "Dysk", 5: "Płyta"}[typ]) + " (" + l + ":)", "%.0f GB" % (ile.value / 1e9) if ile.value >= 1e10 else "%.1f GB" % (ile.value / 1e9), p, typ == 2))
    return w


def ident(*a):
    return hashlib.sha1("|".join(a).lower().encode()).hexdigest()[:10]


def miejsca():
    """id -> co pokazac i ktory folder; foldery z sieci laczone sa dopiero przy otwarciu"""
    w = {}
    for d in sorted(dyski(), key=lambda d: not d[3]):
        w[ident("dysk", d[2], d[0])] = {"nazwa": d[0], "opis": d[1], "folder": d[2], "k": "u" if d[3] else "d"}
    for n, p in moje_foldery():
        w[ident("folder", p)] = {"nazwa": n, "opis": "ten komputer", "folder": p, "k": "f"}
    for x in wczytaj(SIEC, []):
        w[x["id"]] = {"nazwa": x["nazwa"], "opis": x["host"], "folder": "\\\\%s\\%s" % (x["host"], x["folder"]), "k": "s", "siec": x}
    return w


# ---- foldery w sieci ----
class Blob(ctypes.Structure):
    _fields_ = [("n", ctypes.c_uint32), ("p", ctypes.c_void_p)]


def dpapi(dane, szyfruj):
    """haslo zaszyfrowane kluczem konta Windows: na innym koncie albo komputerze pliku nie da sie odczytac"""
    we, wy = Blob(len(dane), ctypes.cast(ctypes.create_string_buffer(dane, len(dane) or 1), ctypes.c_void_p)), Blob()
    c = ctypes.windll.crypt32
    if not (c.CryptProtectData if szyfruj else c.CryptUnprotectData)(ctypes.byref(we), None, None, None, None, 1, ctypes.byref(wy)):
        raise OSError("DPAPI")
    try:
        return ctypes.string_at(wy.p, wy.n)
    finally:
        ctypes.windll.kernel32.LocalFree(ctypes.c_void_p(wy.p))


class Zasob(ctypes.Structure):
    _fields_ = [("a", ctypes.c_uint32), ("typ", ctypes.c_uint32), ("b", ctypes.c_uint32), ("c", ctypes.c_uint32),
                ("lok", ctypes.c_wchar_p), ("zdalny", ctypes.c_wchar_p), ("kom", ctypes.c_wchar_p), ("dost", ctypes.c_wchar_p)]


BLEDY = {5: "Brak dostępu do tego folderu", 53: "Nie znalazłem tego komputera albo folderu", 67: "Nie ma takiego folderu na tym komputerze", 86: "Zły login lub hasło",
         1326: "Zły login lub hasło", 1219: "Windows jest już połączony z tym komputerem na inny login. Rozłącz go albo użyj tego samego loginu",
         1272: "Windows nie pozwala łączyć się bez hasła. Podaj login i hasło", 1331: "To konto jest wyłączone", 1327: "Konto bez hasła nie może się łączyć"}


def polacz(x, haslo):
    """pusty napis = dziala, inaczej powod"""
    try:
        socket.create_connection((x["host"], 445), 4).close()
    except OSError:
        return "Komputer „%s” nie odpowiada. Czy jest włączony i udostępnia foldery?" % x["host"]
    udzial = "\\\\%s\\%s" % (x["host"], x["folder"].split("\\")[0])
    with BLOK_SIEC:
        if x["user"]:
            z = Zasob(typ=1, zdalny=udzial)
            e = ctypes.windll.mpr.WNetAddConnection2W(ctypes.byref(z), haslo, x["user"], 4)       # 4: tylko do wylogowania
            if e:
                return BLEDY.get(e, "Nie udało się połączyć (błąd %d)" % e)
        try:
            os.scandir("\\\\%s\\%s" % (x["host"], x["folder"])).close()
            return ""
        except OSError as e:
            return BLEDY.get(e.winerror, "Nie udało się otworzyć folderu (błąd %s)" % e.winerror)


def rozlacz():
    """przed usunieciem danych: konczy polaczenia, ktore program otworzyl na zapisany login"""
    for x in wczytaj(SIEC, []):
        if x.get("user"):
            ctypes.windll.mpr.WNetCancelConnection2W("\\\\%s\\%s" % (x["host"], x["folder"].split("\\")[0]), 0, False)


def siec_dodaj(d):
    cz = [c for c in re.sub(r"^smb:", "", str(d.get("adres", "")).strip(), flags=re.I).replace("/", "\\").split("\\") if c]
    if len(cz) < 2 or not re.fullmatch(r"[\w.-]+", cz[0]) or any(c in (".", "..") or re.search(r'[\x00-\x1f<>:"|?*]', c) for c in cz):
        return "Wpisz adres tak: \\\\192.168.1.10\\Filmy"
    user, haslo = str(d.get("user", "")).strip()[:120], str(d.get("haslo", ""))[:200]
    x = {"host": cz[0], "folder": "\\".join(cz[1:]), "user": user, "nazwa": str(d.get("nazwa", "")).strip()[:40] or cz[-1]}
    x["id"] = ident("siec", x["host"], x["folder"])
    b = polacz(x, haslo)                                    # zapisujemy tylko to, co dziala
    if not b:
        x["haslo"] = base64.b64encode(dpapi(haslo.encode(), True)).decode() if user else ""
        with BLOK:
            zapisz(SIEC, [y for y in wczytaj(SIEC, []) if y["id"] != x["id"]][:19] + [x])
    return b


# ---- co jest w folderze ----
def sciezka(zr, p):
    m = miejsca().get(zr)
    if not m:
        raise ValueError("Ten dysk nie jest już podłączony")
    cz = [c for c in str(p).split("/") if c]
    if any(c in (".", "..") or "\\" in c or ":" in c for c in cz):
        raise ValueError("Nie ma takiego pliku")
    return os.path.join(m["folder"], *cz), m


def kolej(n):                                               # 2 przed 10
    return [(0, int(c), "") if c.isdecimal() else (1, 0, c.lower()) for c in re.split(r"(\d+)", n) if c]


def ukryty(e):
    return e.name.startswith((".", "~$")) or e.name.lower() in SMIECI or bool(getattr(e.stat(follow_symlinks=False), "st_file_attributes", 0) & 2)


def lista(zr, p, sort=""):                                  # sort: "" nazwa A-Z, za, duze, male
    try:
        f, m = sciezka(zr, p)
        if m.get("siec"):
            x = m["siec"]
            b = polacz(x, dpapi(base64.b64decode(x["haslo"]), False).decode() if x.get("haslo") else "")
            if b:
                return {"blad": b}
        fol, pl, inne = [], [], 0
        with os.scandir(f) as sk:
            for e in sk:
                try:
                    if ukryty(e):
                        continue
                    if e.is_dir():
                        fol.append({"n": e.name, "k": "f"})
                    elif rodzaj(e.name):
                        pl.append({"n": e.name, "k": rodzaj(e.name), "r": e.stat().st_size, "b": rodzaj(e.name) == "z" or kon(e.name) in W_BRAVE})
                    else:
                        inne += 1
                except OSError:
                    inne += 1
    except ValueError as e:
        return {"blad": str(e)}
    except OSError as e:
        return {"blad": "Brak dostępu do tego folderu" if isinstance(e, PermissionError) else "Nie mogę odczytać tego folderu"}
    for l in (fol, pl):
        l.sort(key=lambda x: kolej(x["n"]), reverse=sort == "za")
    if sort in ("duze", "male"):                            # foldery nie maja wielkosci: zostaja na poczatku, wedlug nazwy
        pl.sort(key=lambda x: x["r"], reverse=sort == "duze")
    w = fol + pl
    pam = wczytaj(PAMIEC, {})
    for x in w:
        h = pam.get("%s|%d" % (x["n"], x["r"])) if x["k"] == "v" else None
        if h:
            x["m"], x["d"] = h
    return {"p": w[:MAKS], "ucieto": max(0, len(w) - MAKS), "inne": inne}


def plik(zr, p):
    f, _ = sciezka(zr, p)
    if not rodzaj(f) or not os.path.isfile(f):
        raise ValueError("Nie ma już tego pliku")
    return f


def zapamietaj(d):
    t, ile, f = int(d["t"]), int(d["d"]), plik(d["z"], d["p"])
    if rodzaj(f) != "v" or ile < 60:
        return
    klucz = "%s|%d" % (os.path.basename(f), os.path.getsize(f))
    with BLOK:
        pam = wczytaj(PAMIEC, {})
        stare = pam.pop(klucz, None)
        if 20 <= t <= ile - max(5, ile * .03):
            pam[klucz] = [t, ile]
        elif stare is None:
            return
        zapisz(PAMIEC, dict(list(pam.items())[-300:]))


# ---- miniatury: te same, ktore pokazuje Eksplorator ----
class Rozm(ctypes.Structure):
    _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]


class Bitmapa(ctypes.Structure):
    _fields_ = [("typ", ctypes.c_long), ("w", ctypes.c_long), ("h", ctypes.c_long), ("wb", ctypes.c_long), ("pl", ctypes.c_ushort), ("bity", ctypes.c_ushort), ("p", ctypes.c_void_p)]


def miniatura(f):
    """BMP albo None"""
    if not WIN:
        return None
    ole, sh, gdi, usr = ctypes.windll.ole32, ctypes.windll.shell32, ctypes.windll.gdi32, ctypes.windll.user32
    gdi.GetObjectW.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p]
    gdi.DeleteObject.argtypes = [ctypes.c_void_p]
    usr.GetDC.restype = ctypes.c_void_p
    usr.ReleaseDC.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
    gdi.GetDIBits.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_uint, ctypes.c_uint, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_uint]
    with MINI:
        com = ole.CoInitializeEx(None, 2)
        obj, bmp = ctypes.c_void_p(), ctypes.c_void_p()
        try:
            if sh.SHCreateItemFromParsingName(ctypes.c_wchar_p(f), None, ctypes.byref(GUID("BCC18B79-BA16-442F-80C4-8A59C30C463B")), ctypes.byref(obj)):
                return None
            tab = ctypes.cast(ctypes.cast(obj, ctypes.POINTER(ctypes.c_void_p))[0], ctypes.POINTER(ctypes.c_void_p))
            pobierz = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, Rozm, ctypes.c_int, ctypes.POINTER(ctypes.c_void_p))(tab[3])
            if pobierz(obj, Rozm(400, 300), 8, ctypes.byref(bmp)) or not bmp:          # 8: tylko prawdziwa miniatura, bez ikony programu
                return None
            b = Bitmapa()
            gdi.GetObjectW(bmp, ctypes.sizeof(b), ctypes.byref(b))
            nag = struct.pack("<IiiHHIIiiII", 40, b.w, b.h, 1, 24, 0, 0, 0, 0, 0, 0)
            ile = (b.w * 3 + 3) // 4 * 4 * b.h
            hb, pix, dc = ctypes.create_string_buffer(nag, 40), ctypes.create_string_buffer(ile), usr.GetDC(None)
            ok = gdi.GetDIBits(dc, bmp, 0, b.h, pix, hb, 0)
            usr.ReleaseDC(None, dc)
            return b"BM" + struct.pack("<IHHI", 54 + ile, 0, 0, 54) + nag + pix.raw if ok else None
        finally:
            if bmp:
                gdi.DeleteObject(bmp)
            if obj:
                tab = ctypes.cast(ctypes.cast(obj, ctypes.POINTER(ctypes.c_void_p))[0], ctypes.POINTER(ctypes.c_void_p))
                ctypes.WINFUNCTYPE(ctypes.c_ulong, ctypes.c_void_p)(tab[2])(obj)
            if com >= 0:
                ole.CoUninitialize()


# ---- VLC dla plikow, ktorych nie zagra przegladarka ----
def vlc():
    for z in ("PROGRAMFILES", "PROGRAMFILES(X86)", "PROGRAMW6432"):
        p = os.path.join(os.environ.get(z, ""), "VideoLAN", "VLC", "vlc.exe")
        if os.environ.get(z) and os.path.exists(p):
            return p
    import shutil
    return shutil.which("vlc")


def wolny_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def vlc_pytaj(g, **q):
    """sterowanie VLC: jego wlasny serwer, tylko na tym komputerze i z haslem losowanym na kazdy film; None: nie odpowiada"""
    c = http.client.HTTPConnection("127.0.0.1", g["port"], timeout=2)
    try:
        c.request("GET", "/requests/status.json" + ("?" + urllib.parse.urlencode(q) if q else ""),
                  headers={"Authorization": "Basic " + base64.b64encode((":" + g["haslo"]).encode()).decode()})
        o = c.getresponse()
        s = json.loads(o.read()) if o.status == 200 else None
        if s and s.get("state") in ("playing", "paused") and s.get("length", 0) > 0 and s.get("time", 0) > 0:
            g.update(t=int(s["time"]), d=int(s["length"]), pauza=s["state"] == "paused")
        return s
    except (OSError, ValueError, http.client.HTTPException):
        return None
    finally:
        c.close()


def vlc_gra():
    g = VLC["g"]
    return g if g and g["p"].poll() is None else None


def vlc_klawisz(k):
    """to samo co klawisz w oknie VLC, wiec na ekranie widac czas albo glosnosc"""
    g = vlc_gra()
    return bool(g and vlc_pytaj(g, command="key", val=k))


def vlc_glos(d):
    """glosnosc z telefonu; zwraca nowa (0-100, przy wyciszeniu te sprzed niego) albo None, gdy VLC nie gra"""
    g = vlc_gra()
    s = vlc_pytaj(g) if g else None
    if not s or s.get("volume", -1) < 0:
        return None
    jest = lambda s: max(0, min(100, 5 * round(s["volume"] / 12.8)))
    ustaw = lambda v: vlc_pytaj(g, command="volume", val=round(v * 2.56))
    if d == "mute":                                         # VLC nie mowi, czy jest wyciszony, wiec cisza to glosnosc 0
        ustaw(GLOS["v"] if GLOS["cisza"] else 0)
        return GLOS["v"] if GLOS["cisza"] else jest(s)
    if GLOS["cisza"]:
        ustaw(GLOS["v"])
        time.sleep(.15)
    vlc_pytaj(g, command="key", val="vol-" + d)
    time.sleep(.15)                                         # VLC zmienia glosnosc chwile po odpowiedzi
    s = vlc_pytaj(g)
    return jest(s) if s else None


def vlc_miejsce(g):
    if g.get("t") and g["t"] != g.get("zapisane"):
        g["zapisane"] = g["t"]
        try:
            zapamietaj({"z": g["z"], "p": g["sc"], "t": g["t"], "d": g["d"]})
        except (OSError, ValueError, KeyError):             # pendrive wyjety
            pass


def vlc_pilnuj(g):
    """co sekunde: gdzie jest film; bez tego po Esc w VLC nie wiadomo, na czym skonczyl"""
    glos, n = False, 0
    while g["p"].poll() is None:
        s = vlc_pytaj(g)
        if s and not glos and s.get("state") == "playing":
            glos = bool(vlc_pytaj(g, command="volume", val=0 if GLOS["cisza"] else round(GLOS["v"] * 2.56)))
        n += 1
        if n % 15 == 0:
            vlc_miejsce(g)
        time.sleep(1 if glos else .3)
    vlc_miejsce(g)


def graj_vlc(f, od, z, sc):
    v = vlc()
    if not v:
        return "Tego pliku Brave nie zagra. Zainstaluj VLC: menu Start, „Przygotowanie telewizji”"
    with BLOK:
        stop()
        g = {"port": wolny_port(), "haslo": secrets.token_hex(16), "z": z, "sc": sc, "n": os.path.basename(f), "t": 0, "d": 0, "pauza": False}
        p = g["p"] = subprocess.Popen([v, "--ignore-config", "--no-one-instance", "--no-qt-privacy-ask", "--no-qt-updates-notif", "--fullscreen", "--video-on-top", "--play-and-exit", "--no-video-title-show",
                                         "--key-quit=Esc", "--key-leave-fullscreen=", "--key-vol-up=Right", "--key-vol-down=Left", "--short-jump-size=30", "--key-jump-short=a", "--key-jump+short=d",
                                         "--extraintf=http", "--http-host=127.0.0.1", "--http-port=%d" % g["port"], "--http-password=" + g["haslo"],
                                         "--sub-language=pl,pol", "--audio-language=pl,pol", "--start-time=%d" % od, *os.environ.get("VLC_DODATKOWE", "").split(), f],
                                      stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        VLC["g"] = g
    threading.Thread(target=vlc_pilnuj, args=(g,), daemon=True).start()

    def pokaz():                                            # okno na wierzch i klawisze do niego
        for _ in range(40):
            time.sleep(.25)
            if p.poll() is not None or okno.na_wierzch(p.pid):
                return
    threading.Thread(target=pokaz, daemon=True).start()
    return ""


def stop():
    with BLOK:
        g, VLC["g"] = VLC["g"], None
    if g and g["p"].poll() is None:
        vlc_miejsce(g)
        g["p"].terminate()


def stan():
    """dla telefonu: co gra w VLC"""
    g = vlc_gra()
    return {k: g[k] for k in ("n", "t", "d", "pauza")} if g else None


# ---- odpowiedzi dla strony ----
def wolno(h):
    """obca strona w przegladarce (takze z podstawionym adresem) nie ma prawa zagladac do plikow"""
    return re.fullmatch(r"(localhost|127\.0\.0\.1)(:\d+)?", h.headers.get("Host") or "") and h.headers.get("Sec-Fetch-Site", "none") in ("same-origin", "none")


def wyslij(h, dane, typ, nag=(), kod=200):
    h.send_response(kod)
    h.send_header("Content-Type", typ)
    h.send_header("Content-Length", str(len(dane)))
    h.send_header("X-Content-Type-Options", "nosniff")
    for n in nag:
        h.send_header(*n)
    h.end_headers()
    h.wfile.write(dane)


def kawalek(h, f):
    """plik; przegladarka prosi o kawalki (Range), zeby dalo sie przewijac"""
    with open(f, "rb") as o:
        ile = os.fstat(o.fileno()).st_size
        m = re.fullmatch(r"bytes=(\d+)-(\d*)", h.headers.get("Range") or "")
        od = int(m[1]) if m else 0
        do = min(int(m[2]), ile - 1) if m and m[2] else ile - 1
        if m and od > do:
            h.send_response(416)
            h.send_header("Content-Range", "bytes */%d" % ile)
            h.send_header("Content-Length", "0")
            h.end_headers()
            return
        h.send_response(206 if m else 200)
        h.send_header("Content-Type", W_BRAVE.get(kon(f)) or ("image/" + FOTO[kon(f)] if kon(f) in FOTO else "application/octet-stream"))
        h.send_header("X-Content-Type-Options", "nosniff")
        h.send_header("Accept-Ranges", "bytes")
        h.send_header("Content-Length", str(do - od + 1))
        if m:
            h.send_header("Content-Range", "bytes %d-%d/%d" % (od, do, ile))
        h.end_headers()
        o.seek(od)
        zostalo = do - od + 1
        try:
            while zostalo > 0:
                b = o.read(min(262144, zostalo))
                if not b:
                    h.close_connection = True
                    break
                h.wfile.write(b)
                zostalo -= len(b)
        except OSError:                                     # pendrive wyjety albo przegladarka przewinela
            h.close_connection = True


def get(h, co, q):
    if not wolno(h):
        return h.send_error(403)
    try:
        if co == "zrodla":
            return h._json([{"id": i, "n": m["nazwa"], "op": m["opis"], "k": m["k"]} for i, m in miejsca().items()])
        if co == "lista":
            return h._json(lista(q.get("z"), q.get("p", ""), q.get("s", "")))
        if co == "vlc":
            g = VLC["g"]
            if g and g["p"].poll() is not None:
                vlc_miejsce(g)                              # zanim strona wczyta liste z miejscami
            return h._json({"gra": bool(vlc_gra()), "jest": bool(vlc())})
        if co == "plik":
            return kawalek(h, plik(q.get("z"), q.get("p", "")))
        if co == "mini":
            b = miniatura(plik(q.get("z"), q.get("p", "")))
            if b:
                return wyslij(h, b, "image/bmp", [("Cache-Control", "private, max-age=3600")])
    except (OSError, ValueError):
        pass
    h.send_error(404)


def post(h, co, tresc):
    if not wolno(h):
        return h.send_error(403)
    blad = ""
    try:
        d = json.loads(tresc)
        if co == "miejsce":
            zapamietaj(d)
        elif co == "vlc":
            blad = graj_vlc(plik(d["z"], d["p"]), max(0, int(d.get("od") or 0)), d["z"], d["p"])
        elif co == "steruj":
            vlc_klawisz({"pauza": "play-pause", "wstecz": "jump-short", "dalej": "jump+short"}[d["co"]])
        elif co == "stop":
            stop()
        elif co == "siec":
            blad = siec_dodaj(d)
        elif co == "usun":
            with BLOK:
                zapisz(SIEC, [y for y in wczytaj(SIEC, []) if y["id"] != d["id"]])
        else:
            return h.send_error(404)
    except (OSError, ValueError, KeyError, TypeError) as e:
        print("Pliki:", repr(e)[:150], flush=True)
        blad = str(e) if type(e) is ValueError else "Nie udało się"
    h._json({"ok": not blad, "blad": blad})
