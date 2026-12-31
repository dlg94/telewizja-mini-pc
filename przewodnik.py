# Przewodnik po pierwszym uruchomieniu: pokazuje, co juz jest, a czego brakuje, i pomaga to doinstalowac.
import ctypes, glob, json, os, shutil, subprocess, sys, threading, tkinter as tk, webbrowser
from tkinter import messagebox
from dane_folder import DANE, EXE, TU, polecenie, widevine_wlaczone

GOTOWE = os.path.join(DANE, "przewodnik.json")
REGULA = "Telewizja - sterowanie z telefonu"
BEZ_OKNA = 0x08000000
TLO, KARTA, TEKST, SZARY, ZIEL, CZERW = "#14161c", "#1f232c", "#ffffff", "#aab0bd", "#3ddc84", "#b0202a"


def brave():
    if os.environ.get("BRAVE"):
        return os.environ["BRAVE"]
    for z in ("PROGRAMFILES", "PROGRAMFILES(X86)", "PROGRAMW6432", "LOCALAPPDATA"):
        p = os.path.join(os.environ.get(z, ""), "BraveSoftware", "Brave-Browser", "Application", "brave.exe")
        if os.environ.get(z) and os.path.exists(p):
            return p
    return shutil.which("brave-browser") or shutil.which("brave")


def widevine():
    return bool(glob.glob(os.path.join(DANE, "brave", "WidevineCdm", "*", "manifest.json")))


def vlc():
    import pliki
    return pliki.vlc()


def zapora():
    if os.name != "nt":
        return True
    return subprocess.run(["netsh", "advfirewall", "firewall", "show", "rule", "name=" + REGULA], capture_output=True, creationflags=BEZ_OKNA).returncode == 0


def potrzebny():
    return not brave() or os.name == "nt" and not os.path.exists(GOTOWE)


def winget(ident):
    """instalacja w widocznym oknie, zeby bylo widac postep; False, gdy nie ma wingeta"""
    w = shutil.which("winget") or os.path.join(os.environ.get("LOCALAPPDATA", ""), "Microsoft", "WindowsApps", "winget.exe")
    if not os.path.lexists(w):
        return False
    try:
        subprocess.Popen([w, "install", "--id", ident, "-e", "--source", "winget", "--accept-source-agreements", "--accept-package-agreements"], creationflags=0x10)
        return True
    except OSError:
        return False


def otworz_zapore():
    r = 'netsh advfirewall firewall %s rule name="' + REGULA + '"'
    ctypes.windll.shell32.ShellExecuteW(None, "runas", "cmd.exe", '/c "' + r % "delete" + " & " + r % "add"
                                        + ' dir=in action=allow protocol=TCP localport=8920 profile=private remoteip=localsubnet"', None, 0)


ZNIKNAL = ("Plik Telewizja.exe zniknął zaraz po uruchomieniu. Zwykle zabiera go antywirus, bo program nie ma płatnego podpisu.\n\n"
           "Zajrzyj do historii ochrony w Zabezpieczeniach Windows albo do swojego antywirusa i zobacz, co zgłosił. "
           "Jeśli plik został przeniesiony, uruchom go z nowego miejsca.")


def jest_program():
    """False, gdy exe zniknelo z dysku w trakcie dzialania; wtedy mowi, co sie stalo"""
    if not EXE or os.path.exists(sys.executable):
        return True
    messagebox.showwarning("Telewizja", ZNIKNAL)
    return False


class Krok:
    def __init__(self, okno, nr, tytul, opis, sprawdz, guziki, jest, waga="niekonieczne"):
        self.sprawdz, self.opis, self.jest, self.stan = sprawdz, opis, jest, None
        r = tk.Frame(okno.r, bg=KARTA, padx=16, pady=9)
        r.pack(fill="x", padx=22, pady=4)
        g = tk.Frame(r, bg=KARTA)
        g.pack(fill="x")
        self.znak = tk.Label(g, text=str(nr), bg=KARTA, fg=SZARY, font=("Segoe UI", 16, "bold"), width=2)
        self.znak.pack(side="left", padx=(0, 10))
        tk.Label(g, text=tytul, bg=KARTA, fg=TEKST, font=("Segoe UI", 12, "bold")).pack(side="left")
        tk.Label(g, text=waga, bg=KARTA, fg=SZARY if waga == "niekonieczne" else "#ffd54a", font=("Segoe UI", 9)).pack(side="left", padx=10)
        self.nr, self.guziki = str(nr), []
        for t, f in reversed(guziki):
            b = okno.guzik(g, t, f)
            b.pack(side="right", padx=(8, 0))
            self.guziki.append(b)
        self.t = tk.Label(r, text=opis, bg=KARTA, fg=SZARY, font=("Segoe UI", 10), justify="left", anchor="w", wraplength=okno.szer)
        self.t.pack(fill="x", padx=(44, 0), pady=(2, 0))

    def pokaz(self, stan):
        if stan == self.stan:
            return
        self.stan = stan
        self.znak.config(text="✓" if stan else self.nr, fg=ZIEL if stan else SZARY)
        self.t.config(text=self.jest if stan else self.opis, fg=ZIEL if stan else SZARY)
        for b in self.guziki:
            b.config(state="disabled" if stan else "normal")

    def napisz(self, t):
        self.t.config(text=t, fg="#ffd54a")


class Okno:
    def __init__(self, r):
        self.r, self.stany, self.szer = r, {}, int(r.winfo_fpixels("1i") * 8)
        r.title("Przygotowanie telewizji")
        r.configure(bg=TLO)
        r.resizable(False, False)
        tk.Label(r, text="Przygotowanie telewizji", bg=TLO, fg=TEKST, font=("Segoe UI", 18, "bold")).pack(anchor="w", padx=24, pady=(14, 0))
        tk.Label(r, text="Przejdź po kolei. Zielony znak pojawia się sam, gdy krok jest gotowy.", bg=TLO, fg=SZARY, font=("Segoe UI", 11)).pack(anchor="w", padx=24, pady=(0, 6))
        self.kroki = {
            "brave": Krok(self, 1, "Przeglądarka Brave", "W niej działa telewizja. Program używa osobnego profilu, więc nie rusza Twoich kart ani haseł.\n„Zainstaluj” pobiera Brave z oficjalnego źródła i akceptuje warunki jego licencji.",
                          lambda: bool(brave()), [("Zainstaluj", self.brave), ("brave.com", lambda: webbrowser.open("https://brave.com/pl/download/"))], "Brave jest zainstalowany.", "konieczne"),
            "widevine": Krok(self, 2, "Kanały kodowane (Widevine)", "Potrzebne np. do TVN i Pulsa oraz do filmów i powtórek. „Włącz” otworzy ustawienia Brave: przesuń przełącznik\n„Widevine”, poczekaj minutę, aż ten krok zmieni się na zielony, i zamknij okno Brave.",
                             widevine, [("Włącz", self.widevine)], "Widevine jest pobrane, kanały kodowane będą działać.", "zalecane"),
            "vlc": Krok(self, 3, "VLC do własnych plików", "Tylko gdy chcesz oglądać filmy z dysku, pendrive'a albo sieci (F8), których nie zagra Brave, np. AVI albo z dźwiękiem AC3.",
                        lambda: bool(vlc()), [("Zainstaluj", self.vlc), ("videolan.org", lambda: webbrowser.open("https://www.videolan.org/vlc/"))], "VLC jest zainstalowany."),
            "zapora": Krok(self, 4, "Telefon jako pilot", "Pozwala telefonowi z domowego Wi-Fi łączyć się z telewizją (port 8920, tylko sieć prywatna). Windows zapyta o zgodę.\nPotem włącz w telewizji: F9, Sterowanie z telefonu.",
                           zapora, [("Zezwól", self.telefon)], "Zapora przepuszcza telefon. Włącz jeszcze w telewizji: F9, Sterowanie z telefonu."),
        }
        d = tk.Frame(r, bg=TLO)
        d.pack(fill="x", padx=22, pady=(8, 16))
        self.start = self.guzik(d, "Włącz telewizję", self.wlacz, CZERW, 13)
        self.start.pack(side="right")
        self.info = tk.Label(d, text="Potem na ekranie pojawi się kod do WP Pilota: wpisz go na telefonie i zatwierdź.\nTo okno otworzysz znowu z menu Start: „Przygotowanie telewizji”.",
                             bg=TLO, fg=SZARY, font=("Segoe UI", 10), justify="left")
        self.info.pack(side="left")
        self.zamkniete = self.pobiera = False
        threading.Thread(target=self.sprawdzaj, daemon=True).start()
        self.odswiez()

    def guzik(self, w, t, f, tlo="#2b3a55", ile=10):
        return tk.Button(w, text=t, command=f, bg=tlo, fg=TEKST, activebackground=CZERW, activeforeground=TEKST, disabledforeground="#777", relief="flat", bd=0, padx=14, pady=5, font=("Segoe UI", ile, "bold"), cursor="hand2")

    def sprawdzaj(self):
        import time
        while not self.zamkniete:
            for k, x in self.kroki.items():
                try:
                    self.stany[k] = x.sprawdz()
                except OSError:
                    self.stany[k] = False
            self.pobiera = widevine_wlaczone()
            time.sleep(1.5)

    def odswiez(self):
        for k, s in list(self.stany.items()):
            self.kroki[k].pokaz(s)
        if self.pobiera and not self.stany.get("widevine"):
            self.kroki["widevine"].napisz("Włączone. Brave pobiera teraz Widevine, trwa to do kilku minut. Zostaw okno Brave otwarte albo od razu włącz\ntelewizję: pobieranie dokończy się w tle, a kanały kodowane ruszą same.")
        jest = self.stany.get("brave", False)
        self.start.config(state="normal" if jest else "disabled", bg=CZERW if jest else "#333")
        for b in self.kroki["widevine"].guziki:
            b.config(state="normal" if jest and not self.stany.get("widevine") else "disabled")
        self.r.after(500, self.odswiez)

    def instaluj(self, krok, ident, adres):
        if winget(ident):
            self.kroki[krok].napisz("Instaluję w osobnym oknie. Jeśli Windows zapyta o zgodę, kliknij Tak.\nGdy się nie uda, pobierz program przyciskiem ze stroną.")
        else:
            self.kroki[krok].napisz("Ten Windows nie ma jeszcze instalatora programów. Otwieram stronę: pobierz program, uruchom plik i wróć tutaj.")
            webbrowser.open(adres)

    def brave(self):
        self.instaluj("brave", "Brave.Brave", "https://brave.com/pl/download/")

    def vlc(self):
        self.instaluj("vlc", "VideoLAN.VLC", "https://www.videolan.org/vlc/")

    def widevine(self):
        if not jest_program():
            return
        subprocess.Popen(polecenie("widevine"))
        self.kroki["widevine"].napisz("Otwieram ustawienia Brave. Przesuń przełącznik „Widevine”, a jeśli Brave zapyta, zgódź się na instalację.\nPoczekaj, aż tu pojawi się zielony znak (do minuty), potem zamknij okno Brave.")

    def telefon(self):
        otworz_zapore()

    def wlacz(self):
        if not jest_program():
            return
        with open(GOTOWE, "w") as f:
            json.dump(True, f)
        subprocess.Popen(polecenie())
        self.zamkniete = True
        self.r.destroy()


def main():
    if os.name == "nt":
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except (AttributeError, OSError):
            pass
    r = tk.Tk()
    if os.name == "nt":
        try:
            r.iconbitmap(os.path.join(TU, "instalator", "ikona.ico"))
        except tk.TclError:           # sama ozdoba: bez niej okno ma dzialac tak samo
            pass
    Okno(r)
    r.update_idletasks()
    w, h = r.winfo_reqwidth(), r.winfo_reqheight()
    r.geometry("+%d+%d" % (max(0, (r.winfo_screenwidth() - w) // 2), max(0, (r.winfo_screenheight() - h) // 3)))
    r.lift()
    r.focus_force()
    r.after(1500, jest_program)
    r.mainloop()
