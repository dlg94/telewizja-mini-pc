# Jeden program, z ktorego powstaje Telewizja.exe:
#   (bez niczego)   telewizja; za pierwszym razem albo bez Brave najpierw przewodnik
#   okno            telewizja w oknie zamiast na pelnym ekranie
#   przygotuj       przewodnik: Brave, Widevine, VLC, telefon
#   widevine        ustawienia Brave, w ktorych wlacza sie Widevine
#   zakladki        edytor zakladek YouTube
import os, sys

if os.name == "nt":
    import ctypes
    BLOKADA = ctypes.windll.kernel32.CreateMutexW(None, False, "TelewizjaMiniPC")      # instalator widzi, ze program dziala


def main():
    co = sys.argv[1] if len(sys.argv) > 1 else ""
    if co == "zakladki":
        import zakladki
        return zakladki.main()
    import przewodnik
    if co == "przygotuj" or co in ("", "okno") and przewodnik.potrzebny():
        return przewodnik.main()
    import start
    start.main()


if __name__ == "__main__":
    main()
