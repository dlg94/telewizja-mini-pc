# Program TV z serwisu WP (tv.wp.pl), dopasowany po numerze kanalu w Pilocie.
# Pobierany w tle co kilka godzin i trzymany w epg.json, zeby dzialal od razu po starcie.
import datetime, json, os, re, threading, time
import requests

from dane_folder import DANE as TU, zamien
PLIK = os.path.join(TU, "epg.json")
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64; rv:140.0) Gecko/20100101 Firefox/140.0",
      "Referer": "https://pilot.wp.pl/program-tv/"}
CO_ILE = 4 * 3600
PACZKA = 10                    # serwis odrzuca zbyt dlugie listy kanalow
DANE = {"czas": 0, "mapa": {}, "mapa_czas": 0, "program": {}}


def czas(s):
    return int(datetime.datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ")
               .replace(tzinfo=datetime.timezone.utc).timestamp())


def pobierz_mape():
    """{numer w Pilocie: [numery w programie TV]}"""
    r = requests.get("https://pilot.wp.pl/program-tv/", headers=UA, timeout=20)
    r.encoding = "utf-8"
    m = re.search(r'<script id="__PRELOAD_STATE__"[^>]*>(.*?)</script>', r.text, re.S)
    mapa = {}
    for k in json.loads(m.group(1))["ChannelsStore"]["channels"]:
        if k.get("pilot_id"):
            mapa.setdefault(str(k["pilot_id"]), []).append(k["id"])
    return mapa


def z_tvp(kanaly):
    """Program kanalow TVP z internetu; TVP oddaje najwyzej dobe naraz"""
    odp, wpisy = {k["tvp"]: k["id"] for k in kanaly}, {k["id"]: {} for k in kanaly}
    od = datetime.datetime.now(datetime.timezone.utc).replace(minute=0, second=0, microsecond=0) - datetime.timedelta(hours=1)
    for d in (0, 1):
        a = od + datetime.timedelta(d)
        r = requests.get("https://vod.tvp.pl/api/products/lives/programmes", headers={"User-Agent": UA["User-Agent"]}, timeout=20,
                         params={"lang": "PL", "platform": "BROWSER", "since": a.strftime("%Y-%m-%dT%H:%M+0000"),
                                 "till": (a + datetime.timedelta(1)).strftime("%Y-%m-%dT%H:%M+0000"), "liveId[]": list(odp)})
        r.raise_for_status()
        for e in r.json():
            c = odp.get((e.get("live") or {}).get("id"))
            if c:
                s, ko = (int(datetime.datetime.fromisoformat(e[x]).timestamp()) for x in ("since", "till"))
                g = e.get("genres") or [{}]
                wpisy[c][s] = [s, ko, e.get("title") or "", g[0].get("name") or ""]
    return {c: [w[s] for s in sorted(w)] for c, w in wpisy.items() if w}


def odswiez(ids, darmowe=()):
    teraz = time.time()
    if teraz - DANE["mapa_czas"] > 7 * 86400 or not DANE["mapa"]:
        DANE["mapa"], DANE["mapa_czas"] = pobierz_mape(), teraz
    odwrotnie = {n: p for p in map(str, ids) for n in DANE["mapa"].get(p, [])}
    odwrotnie.update({k["wp"]: k["id"] for k in darmowe if "wp" in k})      # kanaly z internetu, ktore WP ma w programie
    numery, zebrane = sorted(odwrotnie), {}
    dzis = datetime.date.today()
    for dzien in (dzis - datetime.timedelta(1), dzis, dzis + datetime.timedelta(1)):
        for i in range(0, len(numery), PACZKA):
            url = "https://tv.wp.pl/api/v1/program/%s/%s" % (dzien, ",".join(map(str, numery[i:i + PACZKA])))
            r = requests.get(url, headers=UA, timeout=20)
            r.raise_for_status()
            for k in r.json().get("data") or []:
                wpisy = zebrane.setdefault(k["channel_id"], {})
                for e in k.get("entries") or []:
                    s, ko = czas(e["start"]), czas(e["end"])
                    if ko > teraz - 3600:
                        wpisy[s] = [s, ko, e.get("title") or "", e.get("genre") or ""]
            time.sleep(0.3)
    program = {}
    for n, wpisy in zebrane.items():      # kanal bywa wpisany podwojnie (SD i HD): bierzemy pelniejszy
        p = odwrotnie.get(n)
        if p and len(wpisy) > len(program.get(p, [])):
            program[p] = [wpisy[s] for s in sorted(wpisy)]
    if not program:
        raise RuntimeError("pusty program TV")
    tvp, czas_ok = [k for k in darmowe if "tvp" in k], teraz
    if tvp:
        try:
            program.update(z_tvp(tvp))
        except Exception as e:            # program WP ma dzialac dalej; stary TVP zostaje, nowa proba za pol godziny
            print("Program TVP - blad:", repr(e)[:200], flush=True)
            program.update({k["id"]: DANE["program"][k["id"]] for k in tvp if k["id"] in DANE["program"]})
            czas_ok = teraz - CO_ILE + 1800
    DANE["program"], DANE["czas"] = program, czas_ok
    with open(PLIK + ".tmp", "w", encoding="utf-8") as f:
        json.dump(DANE, f, ensure_ascii=False)
    zamien(PLIK + ".tmp", PLIK)


OBUDZ = threading.Event()


def od_nowa():
    """doszly kanaly WP: pobierz program od razu"""
    DANE["czas"] = 0
    OBUDZ.set()


def start(ids, darmowe=()):
    try:
        with open(PLIK, encoding="utf-8") as f:
            DANE.update(json.load(f))
    except (OSError, ValueError):
        pass

    if any(("tvp" in k or "wp" in k) and k["id"] not in DANE["program"] for k in darmowe):
        DANE["czas"] = 0                  # doszly nowe kanaly: nie czekaj z programem

    def petla():
        while True:
            czekaj = CO_ILE - (time.time() - DANE["czas"])
            if czekaj <= 0:
                try:
                    odswiez(ids, darmowe)
                    print("Program TV: %d kanalow" % len(DANE["program"]), flush=True)
                    continue
                except Exception as e:
                    print("Program TV - blad:", repr(e)[:200], flush=True)
                    czekaj = 600
            OBUDZ.wait(min(max(czekaj, 1), 600))
            OBUDZ.clear()
    threading.Thread(target=petla, daemon=True).start()


def plan(cid, ile=12):
    t = time.time()
    return [w for w in DANE["program"].get(str(cid), []) if w[1] > t][:ile]


def teraz():
    """{id: [biezacy albo null, nastepny albo null]}"""
    t, wynik = time.time(), {}
    for cid in list(DANE["program"]):
        p = plan(cid, 2)
        if p:
            wynik[cid] = [p[0], p[1] if len(p) > 1 else None] if p[0][0] <= t else [None, p[0]]
    return wynik


def okno(od, do):
    """{id: pozycje programu, ktore zahaczaja o podany czas} - do siatki EPG na TV"""
    return {c: [w for w in p if w[1] > od and w[0] < do] for c, p in list(DANE["program"].items())}
