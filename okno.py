# Minimalizacja okna telewizji (strona w przegladarce sama tego nie potrafi)
import os, subprocess


def okna(pid):
    import ctypes
    from ctypes import wintypes
    u, wynik = ctypes.windll.user32, []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def sprawdz(h, _):
        p = wintypes.DWORD()
        u.GetWindowThreadProcessId(h, ctypes.byref(p))
        if p.value == pid and u.IsWindowVisible(h) and u.GetWindowTextLengthW(h):
            wynik.append(h)
        return True
    u.EnumWindows(sprawdz, 0)
    return wynik


def minimalizuj(pid):
    if not pid:
        return False
    if os.name == "nt":
        import ctypes
        w = okna(pid)
        for h in w:
            ctypes.windll.user32.ShowWindowAsync(ctypes.c_void_p(h), 6)
        return bool(w)
    try:
        return subprocess.run(["xdotool", "search", "--onlyvisible", "--pid", str(pid), "windowminimize", "%@"], timeout=5).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False
