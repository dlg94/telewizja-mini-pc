# Sterowanie z telefonu: osobny, maly serwer w sieci domowej. Domyslnie wylaczony, wlacza sie go w ustawieniach.
# Wpuszcza po PIN-ie z ekranu i przekazuje tylko polecenia z listy; logowania do WP ani strumieni nie udostepnia.
import json, os, secrets, socket, threading, time, urllib.error, urllib.parse, urllib.request
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

TU = os.path.dirname(os.path.abspath(__file__))
PORT = int(os.environ.get("TV_PILOT_PORT", 8920))
HOST = os.environ.get("TV_PILOT_HOST", "0.0.0.0")
K = {"plik": None, "serwer": None, "maks": 12, "s": None, "zle": 0, "stop": 0.0}
U = {"wl": False, "pin": "", "klucz": ""}
BLOKADA = threading.RLock()
POLECENIA = ("graj", "skocz", "pauza", "klawisz", "ytgraj", "ytzak", "ytlista", "ytskok", "ytprzewin", "ytcaly")
KLAWISZE = ("ArrowUp", "ArrowDown", "ArrowLeft", "ArrowRight", "Enter", "Escape", "F1", "F2", "F7", "a", "d", "s", "n")


def nowy_pin():
    return "%04d" % secrets.randbelow(10000)


def zapisz():
    with open(K["plik"] + ".tmp", "w") as f:
        json.dump(U, f)
    os.replace(K["plik"] + ".tmp", K["plik"])


def ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("192.0.2.1", 9))       # nic nie wysyla, tylko wybiera karte sieciowa
        return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        s.close()


def stan():
    wl = K["s"] is not None
    return {"wl": wl, "adres": "%s:%d" % (ip(), PORT) if wl else "", "pin": U["pin"] if wl else ""}


def ustaw(wl):
    with BLOKADA:
        if wl and not K["s"]:
            s = Serwer((HOST, PORT), Pilot)
            threading.Thread(target=s.serve_forever, daemon=True).start()
            K["s"] = s
        elif not wl and K["s"]:
            s, K["s"] = K["s"], None
            s.shutdown(); s.server_close()
        U["wl"] = bool(wl)
        zapisz()
    return stan()


def start(katalog, adres_serwera, maks):
    """adres_serwera: glowny program na tym komputerze, np. http://127.0.0.1:8901"""
    K.update(plik=os.path.join(katalog, "pilot.json"), serwer=adres_serwera, maks=maks)
    try:
        with open(K["plik"]) as f:
            U.update({k: v for k, v in json.load(f).items() if k in U})
    except (OSError, ValueError, AttributeError):
        pass
    U["pin"] = U["pin"] or nowy_pin()
    U["klucz"] = U["klucz"] or secrets.token_urlsafe(24)
    if U["wl"]:
        try:
            ustaw(True)
        except OSError as e:
            print("Sterowanie z telefonu:", repr(e)[:150], flush=True)


def program(sciezka, q=None, tresc=None):
    u = K["serwer"] + sciezka + ("?" + urllib.parse.urlencode(q) if q else "")
    r = urllib.request.Request(u, data=None if tresc is None else json.dumps(tresc).encode(), headers={"X-TV": "1", "X-Telefon": "1"})
    with urllib.request.urlopen(r, timeout=60 if sciezka == "/yt/sprawdz" else 10) as o:
        return json.load(o)


def odczyt(co):
    if co == "start":
        return {"kanaly": program("/channels"), "ulubione": program("/ulubione"), "maks": K["maks"]}
    if co == "stan":
        s = program("/stan")
        return dict({k: s.get(k) for k in ("tryb", "kanal", "id", "pauza", "yt", "vlc")}, logowanie=bool(s.get("logowanie")))
    if co in ("program", "ulubione", "yt/zakladki", "yt/ustawienia"):
        return program("/" + co)
    raise KeyError(co)


def zmiana(co, d):
    if co == "polecenie":
        c, v = str(d["c"]), str(d.get("v", ""))[:60]
        if c not in POLECENIA or c == "klawisz" and v not in KLAWISZE:
            raise KeyError(c)
        return program("/polecenie", {"c": c, "v": v})
    if co == "glos" and d["d"] in ("up", "down", "mute"):
        return program("/glos", {"d": d["d"]})
    if co == "tryb" and d["v"] in ("gra", "stop", "yt", "pliki"):
        return program("/tryb", {"v": d["v"]})
    if co in ("ulubione", "yt/ustawienia", "yt/sprawdz"):
        return program("/" + co, tresc=d)
    raise KeyError(co)


class Serwer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = os.name != "nt"

    def handle_error(self, request, client_address):
        pass                              # telefon zerwal polaczenie


class Pilot(BaseHTTPRequestHandler):
    timeout = 15

    def log_message(self, *a):
        pass

    def odp(self, dane, kod=200, typ="application/json; charset=utf-8", **nag):
        if not isinstance(dane, bytes):
            dane = json.dumps(dane).encode()
        self.send_response(kod)
        for k, v in dict({"Content-Type": typ, "Content-Length": str(len(dane)), "Cache-Control": "no-store",
                          "X-Frame-Options": "DENY", "X-Content-Type-Options": "nosniff"},
                         **{k.replace("_", "-"): v for k, v in nag.items()}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(dane)

    def wpuszczony(self):
        try:
            c = SimpleCookie(self.headers.get("Cookie", "")).get("tv")
        except Exception:
            c = None
        return bool(c) and secrets.compare_digest(c.value.encode(), U["klucz"].encode())

    def wykonaj(self, f, *a):
        if not self.wpuszczony():
            return self.odp({"pin": True}, 401)
        try:
            w = f(*a)
        except (KeyError, TypeError, AttributeError):
            return self.odp({}, 400)
        except (OSError, ValueError) as e:
            print("Telefon:", repr(e)[:150], flush=True)
            return self.odp({}, 502)
        self.odp(w)

    def do_GET(self):
        p = self.path.split("?")[0]
        if p == "/":
            with open(os.path.join(TU, "pilot.html"), "rb") as f:
                return self.odp(f.read(), typ="text/html; charset=utf-8")
        if p.startswith("/api/"):
            return self.wykonaj(odczyt, p[5:])
        self.odp({}, 404)

    def do_POST(self):
        try:
            ile = int(self.headers.get("Content-Length") or 0)
            d = json.loads(self.rfile.read(ile)) if 0 < ile <= 200000 else None
        except ValueError:
            d = None
        if self.headers.get("X-TV") != "1" or d is None:      # tego naglowka obca strona nie moze wyslac
            return self.odp({}, 400)
        if self.path == "/api/pin":
            return self.pin(d)
        self.wykonaj(zmiana, self.path[5:], d)

    def pin(self, d):
        with BLOKADA:
            if time.monotonic() < K["stop"]:
                return self.odp({"czekaj": int(K["stop"] - time.monotonic()) + 1}, 429)
            if secrets.compare_digest(str(d).encode(), U["pin"].encode()):
                K["zle"] = 0
                return self.odp({"ok": True}, Set_Cookie="tv=%s; Path=/; Max-Age=31536000; HttpOnly; SameSite=Strict" % U["klucz"])
            K["zle"] += 1
            if K["zle"] % 5 == 0:         # zgadywanie: minuta przerwy i nowy PIN na ekranie
                K["stop"] = time.monotonic() + 60
                U["pin"] = nowy_pin()
                zapisz()
        self.odp({"ok": False}, 403)
