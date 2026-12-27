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


def odswiez(ids):
    teraz = time.time()
    if teraz - DANE["mapa_czas"] > 7 * 86400 or not DANE["mapa"]:
        DANE["mapa"], DANE["mapa_czas"] = pobierz_mape(), teraz
    odwrotnie = {n: p for p in map(str, ids) for n in DANE["mapa"].get(p, [])}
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
    DANE["program"], DANE["czas"] = program, teraz
    with open(PLIK + ".tmp", "w", encoding="utf-8") as f:
        json.dump(DANE, f, ensure_ascii=False)
    zamien(PLIK + ".tmp", PLIK)


def start(ids):
    try:
        with open(PLIK, encoding="utf-8") as f:
            DANE.update(json.load(f))
    except (OSError, ValueError):
        pass

    def petla():
        while True:
            czekaj = CO_ILE - (time.time() - DANE["czas"])
            if czekaj <= 0:
                try:
                    odswiez(ids)
                    print("Program TV: %d kanalow" % len(DANE["program"]), flush=True)
                    continue
                except Exception as e:
                    print("Program TV - blad:", repr(e)[:200], flush=True)
                    czekaj = 600
            time.sleep(min(max(czekaj, 1), 600))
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
