# Zakladka YouTube "Na zywo": kto z listy na-zywo.json wlasnie nadaje. Sprawdza strone kanal/live (bez klucza i logowania),
# ale tylko wtedy, gdy ktos otwiera zakladki, i nie czesciej niz co 10 minut.
import html, json, os, re, threading, time
from concurrent.futures import ThreadPoolExecutor
import yt
from dane_folder import TU

CO_ILE = 600
Z = {"filmy": [], "kiedy": None, "trwa": False}
BLOKADA = threading.Lock()


def transmisja(k):
    """film albo None, gdy kanal nie nadaje; wyjatek, gdy nie wiadomo (brak internetu)"""
    s = yt.pobierz(k["adres"] + "/live")
    m = re.search(r'rel="canonical" href="https://www\.youtube\.com/watch\?v=([\w-]{11})"', s)
    if not m or '"isLiveNow":true' not in s or '"playableInEmbed":false' in s:
        return None
    t = re.search(r'<meta name="title" content="([^"]*)"', s)
    return {"id": m.group(1), "t": html.unescape(t.group(1)) if t else k["nazwa"], "k": k["nazwa"], "zywo": True}


def odswiez():
    byly = {f["k"]: f for f in Z["filmy"]}

    def jeden(k):
        try:
            return transmisja(k)
        except Exception as e:
            print("Na zywo:", k.get("nazwa"), repr(e)[:100], flush=True)
            return byly.get(k.get("nazwa"))
    try:
        with open(os.path.join(TU, "na-zywo.json"), encoding="utf-8") as f:
            lista = json.load(f)
        with ThreadPoolExecutor(3) as x:
            w = [f for f in x.map(jeden, lista) if f]
        for f in w:                       # d: od kiedy widzimy te transmisje (telefon i strona chca jakas date)
            b = byly.get(f["k"]) or {}
            f["d"] = b["d"] if b.get("id") == f["id"] else time.strftime("%Y-%m-%dT%H:%M:%S+00:00", time.gmtime())
        Z["filmy"] = w
    except (OSError, ValueError, TypeError) as e:
        print("na-zywo.json:", repr(e)[:150], flush=True)
    finally:
        Z["kiedy"], Z["trwa"] = time.monotonic(), False


def zakladka():
    with BLOKADA:
        if not Z["trwa"] and (Z["kiedy"] is None or time.monotonic() - Z["kiedy"] > CO_ILE):
            Z["trwa"] = True
            threading.Thread(target=odswiez, daemon=True).start()
    return {"nazwa": "Na żywo", "filmy": Z["filmy"], "zywo": True, "trwa": Z["kiedy"] is None}
