# Okienko na pulpit: zakladki YouTube bez wlaczania telewizji. Wklej linki, wybierz zakladke, gotowe.
# Zapisuje ten sam plik, co ustawienia w telewizji; wlaczona telewizja zauwazy zmiany sama.
# --tablet Y: na ekranie dotykowym tabletu (uruchamia panel.py; linia "koniec" na stdin zamyka okno).
import os, queue, re, subprocess, sys, threading, time, tkinter as tk
from tkinter import messagebox, ttk

if sys.stdout is None:
    sys.stdout = sys.stderr = open(os.devnull, "w")
import yt

TU = os.path.dirname(os.path.abspath(__file__))
W, H, KLAW_W, KLAW_H = 1920, 1200, 1600, 430      # ekran tabletu i klawiatura na jego dole


class Okno:
    def __init__(self, r, y=None):
        self.y, self.klaw, self.pewne = y, None, (None, 0)      # y: polozenie ekranu tabletu, None = komputer
        tablet = y is not None
        self.r, self.nr, self.kol, self.szuka, self.rysuje = r, 0, queue.Queue(), 0, False
        self.dane = yt.wszystkie()
        r.title("Zakładki YouTube")
        pismo = ("DejaVu Sans", 20) if tablet else ("Segoe UI", 11)
        st = ttk.Style()
        if tablet:
            st.theme_use("clam")
            r.overrideredirect(True)      # samo nie zabiera klawiszy pilota telewizji
            r.configure(bg=st.lookup(".", "background"))
            st.configure("TButton", padding=(10, 14))
            st.configure("TCheckbutton", indicatorsize=34, padding=8)
            st.configure("TSpinbox", arrowsize=44)
            st.configure("Vertical.TScrollbar", arrowsize=44)
            self.rozmiar()
        else:
            r.geometry("1000x680")
            r.minsize(860, 600)
        st.configure(".", font=pismo)
        st.configure("Treeview", rowheight=58 if tablet else int(r.winfo_fpixels("1c") * 0.75))
        st.configure("Treeview.Heading", font=pismo)
        r.option_add("*Font", pismo)

        dol = ttk.Frame(r, padding=10)
        dol.pack(side="bottom", fill="x")
        self.info = ttk.Label(dol, text="Zmiany zapisują się same.")
        self.info.pack(side="left")
        if tablet:
            ttk.Button(dol, text="Gotowe", command=self.koniec).pack(side="right")
            self.chowaj = ttk.Button(dol, text="Schowaj klawiaturę", command=self.koniec_pisania)
        else:
            ttk.Button(dol, text="Uruchom telewizję", command=self.telewizja).pack(side="right")

        lewa = ttk.Frame(r, padding=(10, 10, 0, 0))
        lewa.pack(side="left", fill="y")
        ttk.Label(lewa, text="Zakładki").pack(anchor="w")
        self.lista = tk.Listbox(lewa, width=17 if tablet else 22, exportselection=False, activestyle="none", **({"font": ("DejaVu Sans", 28)} if tablet else {}))
        self.lista.pack(fill="y", expand=True, pady=6)
        self.lista.bind("<<ListboxSelect>>", self.wybrano)
        rz = ttk.Frame(lewa)
        rz.pack(fill="x")
        for t, f in (("Nowa", self.nowa), ("▲", lambda: self.przesun(-1)), ("▼", lambda: self.przesun(1)), ("Usuń", self.usun_zak)):
            ttk.Button(rz, text=t, command=f, width=3 if len(t) == 1 else 6).pack(side="left", padx=1)

        p = self.prawa = ttk.Frame(r, padding=10)
        p.pack(side="left", fill="both", expand=True)
        rz = ttk.Frame(p)
        rz.pack(fill="x")
        ttk.Label(rz, text="Nazwa").pack(side="left")
        self.nazwa, self.shorts, self.ukryta = tk.StringVar(), tk.BooleanVar(), tk.BooleanVar()
        self.pole = ttk.Entry(rz, textvariable=self.nazwa, width=24)
        self.pole.pack(side="left", padx=8)
        self.pole.bind("<Return>", self.zmien_nazwe)
        self.pole.bind("<FocusOut>", self.zmien_nazwe)
        ttk.Checkbutton(rz, text="Pomijaj Shorts", variable=self.shorts, command=self.opcje).pack(side="left", padx=8)
        ttk.Checkbutton(rz, text="Ukryta", variable=self.ukryta, command=self.opcje).pack(side="left")

        # dolne czesci pakowane pierwsze, zeby przy malym oknie kurczyla sie tabela, a nie przyciski
        wkl = ttk.LabelFrame(p, text="Wklej linki do kanałów albo filmów, po jednym w linii", padding=8)
        wkl.pack(side="bottom", fill="x")
        self.linki = tk.Text(wkl, height=2 if tablet else 5, wrap="none", undo=True)
        self.linki.pack(fill="x")
        rz = ttk.Frame(wkl)
        rz.pack(fill="x", pady=(8, 0))
        ttk.Button(rz, text="Wklej ze schowka", command=self.wklej).pack(side="left")
        self.guzik = ttk.Button(rz, text="Dodaj do zakładki", command=self.dodaj)
        self.guzik.pack(side="right")

        rz = ttk.Frame(p)
        rz.pack(side="bottom", fill="x", pady=8)
        ttk.Label(rz, text="Zaznaczony kanał:  filmów").pack(side="left")
        self.ile, self.slowo = tk.StringVar(), tk.StringVar()
        s = ttk.Spinbox(rz, from_=1, to=15, width=4, textvariable=self.ile, command=self.zmien_kanal)
        s.pack(side="left", padx=6)
        ttk.Label(rz, text="tylko ze słowem w tytule").pack(side="left")
        f = ttk.Entry(rz, textvariable=self.slowo, width=20)
        f.pack(side="left", padx=6)
        for w in (s, f):
            w.bind("<Return>", self.zmien_kanal)
            w.bind("<FocusOut>", self.zmien_kanal)
        ttk.Button(rz, text="Usuń kanał", command=self.usun_kanal).pack(side="right")

        self.tab = ttk.Treeview(p, columns=("ile", "slowo"), selectmode="browse", height=4)
        for k, t, sz in (("#0", "Kanał", 340), ("ile", "Filmów", 140 if tablet else 80), ("slowo", "Słowo w tytule", 200)):
            self.tab.heading(k, text=t, anchor="w")
            self.tab.column(k, width=sz, stretch=k != "ile")
        self.tab.pack(fill="both", expand=True, pady=(10, 0))
        self.tab.bind("<<TreeviewSelect>>", self.wybrano_kanal)
        self.tab.bind("<Delete>", lambda e: self.usun_kanal())
        self.rysuj()
        self.odbierz()
        if tablet:
            for w in (self.pole, self.linki, s, f):
                w.bind("<Button-1>", lambda e, w=w: self.pisz(w), add="+")
            r.bind("<Escape>", lambda e: self.koniec_pisania())

    # ---- tablet: klawiatura ekranowa ----
    def rozmiar(self):                    # przy pisaniu miejsce na klawiature, inaczej na przycisk Panel TV
        wys = H - (KLAW_H if self.klaw else 150)
        self.r.geometry("%dx%d+0+%d" % (W, wys, self.y))
        self.r.lift()

    def pisz(self, w):
        if w.instate(["disabled"]) if isinstance(w, ttk.Widget) else False:
            return
        if not self.klaw:
            self.klaw = subprocess.Popen(["onboard", "-x", "0", "-y", str(self.y + H - KLAW_H), "-s", "%dx%d" % (KLAW_W, KLAW_H)],
                                         stderr=subprocess.DEVNULL)
            self.chowaj.pack(side="right", padx=20)
            self.rozmiar()
            self.straz = self.r.after(1000, self.pilnuj_fokusu)
        w.focus_force()

    def pilnuj_fokusu(self):              # przegladarka na TV nie moze zabierac liter w trakcie pisania
        if self.klaw:
            if self.r.focus_displayof() is None:
                (self.r.focus_lastfor() or self.pole).focus_force()
            self.straz = self.r.after(1000, self.pilnuj_fokusu)

    def koniec_pisania(self):
        if not self.klaw:
            return
        self.r.after_cancel(self.straz)
        self.klaw.terminate()
        self.klaw.wait()
        self.klaw = None
        self.zmien_nazwe()
        self.zmien_kanal()
        self.chowaj.pack_forget()
        self.rozmiar()
        self.r.focus_set()
        subprocess.Popen(["xdotool", "search", "--onlyvisible", "--class", "firefox", "windowfocus"], stderr=subprocess.DEVNULL)

    def koniec(self):
        self.koniec_pisania()
        self.zmien_nazwe()
        self.zmien_kanal()
        self.r.destroy()

    def na_pewno(self, t):
        if self.y is None:
            return messagebox.askyesno("Zakładki YouTube", t)
        co, kiedy = self.pewne            # na tablecie okienko z pytaniem schowaloby sie pod spodem
        self.pewne = (t, time.time())
        if co == t and time.time() - kiedy < 5:
            self.pewne = (None, 0)
            return True
        self.info["text"] = "Dotknij „Usuń” jeszcze raz, żeby potwierdzić."
        return False

    # ---- rysowanie ----
    def zak(self):
        return self.dane[self.nr] if self.dane else None

    def rysuj(self, kanal=None):
        self.rysuje = True
        self.nr = max(0, min(self.nr, len(self.dane) - 1))
        self.lista.delete(0, "end")
        for z in self.dane:
            self.lista.insert("end", z["name"] + ("" if z.get("enabled", True) else "  (ukryta)"))
        z = self.zak()
        self.tab.delete(*self.tab.get_children())
        self.ile.set("")
        self.slowo.set("")
        if z:
            self.lista.selection_set(self.nr)
            self.nazwa.set(z["name"])
            self.shorts.set(bool(z.get("exclude_shorts")))
            self.ukryta.set(not z.get("enabled", True))
            for i, s in enumerate(z["sources"]):
                self.tab.insert("", "end", iid=str(i), text=s.get("nazwa") or s["channel_url"].rsplit("/", 1)[1],
                                values=(s.get("count", 10), s.get("title_filter", "")))
            if kanal is not None and kanal < len(z["sources"]):
                self.tab.selection_set(str(kanal))
                self.pokaz_kanal(kanal)
        else:
            self.nazwa.set("")
        self.rysuje = False

    def pokaz_kanal(self, i):
        s = self.zak()["sources"][i]
        self.ile.set(str(s.get("count", 10)))
        self.slowo.set(s.get("title_filter", ""))

    def zapisz(self, t="Zapisane."):
        try:
            yt.zapisz(self.dane)
            self.info["text"] = t
        except (OSError, ValueError) as e:
            self.info["text"] = "Nie zapisałem zmian: %s" % e

    # ---- zakladki ----
    def wybrano(self, e=None):
        w = self.lista.curselection()
        if w and w[0] != self.nr:
            nowy = w[0]
            self.zmien_nazwe()
            self.zmien_kanal()
            self.nr = nowy
            self.rysuj()

    def nowa(self):
        if len(self.dane) >= yt.MAKS:
            self.info["text"] = "Może być najwyżej %d zakładek." % yt.MAKS
            return
        self.dane.append({"name": "Nowa zakładka", "enabled": True, "exclude_shorts": True, "sources": []})
        self.nr = len(self.dane) - 1
        self.rysuj()
        self.zapisz()
        if self.y is None:
            self.pole.focus_set()
        else:
            self.pisz(self.pole)
        self.pole.selection_range(0, "end")

    def przesun(self, o):
        j = self.nr + o
        if self.dane and 0 <= j < len(self.dane):
            self.dane[self.nr], self.dane[j] = self.dane[j], self.dane[self.nr]
            self.nr = j
            self.rysuj()
            self.zapisz()

    def usun_zak(self):
        z = self.zak()
        if z and self.na_pewno("Usunąć zakładkę „%s” i jej kanały?" % z["name"]):
            self.dane.remove(z)
            self.nr -= 1
            self.rysuj()
            self.zapisz()

    def zmien_nazwe(self, e=None):
        z, n = self.zak(), self.nazwa.get().strip()[:30]
        if z and n and n != z["name"]:
            z["name"] = n
            self.lista.delete(self.nr)
            self.lista.insert(self.nr, n + ("" if z.get("enabled", True) else "  (ukryta)"))
            self.lista.selection_set(self.nr)
            self.zapisz()

    def opcje(self):
        z = self.zak()
        if z:
            z["exclude_shorts"], z["enabled"] = self.shorts.get(), not self.ukryta.get()
            self.rysuj()
            self.zapisz()

    # ---- kanaly ----
    def zazn(self):
        w = self.tab.selection()
        return int(w[0]) if w else None

    def wybrano_kanal(self, e=None):
        if not self.rysuje and self.zazn() is not None:
            self.pokaz_kanal(self.zazn())

    def zmien_kanal(self, e=None):
        i = self.zazn()
        if i is None:
            return
        s = self.zak()["sources"][i]
        try:
            n = max(1, min(15, int(self.ile.get())))
        except ValueError:
            n = s.get("count", 10)
        f = self.slowo.get().strip()
        if (n, f) != (s.get("count", 10), s.get("title_filter", "")):
            s["count"], s["title_filter"] = n, f
            self.tab.item(str(i), values=(n, f))
            self.zapisz()

    def usun_kanal(self):
        i = self.zazn()
        if i is not None:
            del self.zak()["sources"][i]
            self.rysuj()
            self.zapisz("Kanał usunięty.")

    def wklej(self):
        try:
            t = self.r.clipboard_get().strip()
        except tk.TclError:
            t = ""
        if not t:
            self.info["text"] = "Schowek jest pusty."
            return
        if self.linki.get("1.0", "end").strip():
            t = "\n" + t
        self.linki.insert("end-1c", t)

    def dodaj(self):
        linie = [x for x in re.split(r"\s+", self.linki.get("1.0", "end")) if x]
        if not linie or self.szuka:
            return
        if not self.dane:
            self.nowa()
        z, self.szuka = self.zak(), len(linie)
        self.zle, self.dodane, self.byly = [], 0, 0
        self.guzik["state"] = "disabled"
        self.info["text"] = "Szukam kanałów..."

        def praca():
            for x in linie:
                try:
                    self.kol.put((z, x, yt.sprawdz(x), None))
                except Exception as e:
                    siec = isinstance(e, OSError) and getattr(e, "code", 0) not in (400, 401, 403, 404)
                    self.kol.put((z, x, None, "brak połączenia" if siec else "nie znalazłem kanału"))
        threading.Thread(target=praca, daemon=True).start()

    def odbierz(self):
        while not self.kol.empty():
            x = self.kol.get()
            if x is None:
                return self.koniec()
            z, x, w, blad = x
            self.szuka -= 1
            if blad:
                self.zle.append((x, blad))
            elif any(s["channel_url"] == w["url"] for s in z["sources"]):
                self.byly += 1
            elif len(z["sources"]) >= 25:
                self.zle.append((x, "w zakładce jest już 25 kanałów"))
            else:
                z["sources"].append({"channel_url": w["url"], "nazwa": w["nazwa"], "count": 10})
                self.dodane += 1
            if not self.szuka:
                self.guzik["state"] = "normal"
                self.linki.delete("1.0", "end")
                self.linki.insert("1.0", "\n".join(x for x, _ in self.zle))   # nieudane zostaja do poprawy
                t = "Dodane kanały: %d." % self.dodane
                if self.byly:
                    t += " Już były: %d." % self.byly
                if self.zle:
                    t += " Nieudane: %d (%s)." % (len(self.zle), self.zle[0][1])
                self.rysuj()
                self.zapisz(t)
        self.r.after(150, self.odbierz)

    def telewizja(self):
        self.zmien_nazwe()
        self.zmien_kanal()
        from dane_folder import polecenie
        subprocess.Popen(polecenie(), cwd=TU)
        self.r.destroy()


def tablet(y):
    r = tk.Tk()
    o = Okno(r, y)

    def sluchaj():                        # panel prosi o zamkniecie albo sam sie zamknal
        sys.stdin.readline()
        o.kol.put(None)
    threading.Thread(target=sluchaj, daemon=True).start()
    r.mainloop()


def main():
    if len(sys.argv) > 2 and sys.argv[1] == "--tablet":
        return tablet(int(sys.argv[2]))
    if os.name == "nt":
        import ctypes
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except (AttributeError, OSError):
            pass
    r = tk.Tk()
    o = Okno(r)

    def zamknij():
        if o.szuka and not messagebox.askyesno("Zakładki YouTube", "Jeszcze szukam kanałów. Zamknąć mimo to?"):
            return
        o.zmien_nazwe()
        o.zmien_kanal()
        r.destroy()
    r.protocol("WM_DELETE_WINDOW", zamknij)
    r.mainloop()


if __name__ == "__main__":
    main()
