# Skrot na pulpicie, w menu Start i w autostarcie Windows. Te same nazwy tworzy instalator, wiec Ustawienia widza tez jego skroty.
import base64, json, os, subprocess
from dane_folder import EXE, TU, polecenie

# Rusza tylko skroty do tego programu. Gdy "Telewizja.lnk" prowadzi do czegos innego, nasz dostaje druga nazwe.
SKRYPT = r"""
$ErrorActionPreference='Stop'; $ProgressPreference='SilentlyContinue'; [Console]::OutputEncoding=[Text.Encoding]::UTF8
$w=New-Object -ComObject WScript.Shell
function Nasz($p) { if (-not (Test-Path -LiteralPath $p)) { return $false }; $s=$w.CreateShortcut($p); return ($s.TargetPath -eq $env:S_CEL) -and ($s.Arguments -eq $env:S_ARG) }
$wynik=@{}
foreach ($g in 'Desktop','Programs','Startup') {
  $k=[Environment]::GetFolderPath($g); $sciezki='Telewizja.lnk','Telewizja mini-PC.lnk' | ForEach-Object { Join-Path $k $_ }
  $szukaj=@($sciezki); if ($g -eq 'Programs') { $szukaj+=Join-Path $k 'Telewizja\Telewizja.lnk' }      # tam wklada go instalator
  $sa=@($szukaj | Where-Object { Nasz $_ })
  if ($env:S_GDZIE -eq $g) {
    if ($env:S_WL -eq '1' -and -not $sa) {
      $p=$sciezki | Where-Object { -not (Test-Path -LiteralPath $_) } | Select-Object -First 1
      if (-not $p) { throw 'zajete nazwy' }
      $s=$w.CreateShortcut($p); $s.TargetPath=$env:S_CEL; $s.Arguments=$env:S_ARG; $s.WorkingDirectory=$env:S_KAT; $s.IconLocation=$env:S_IKONA; $s.Save()
    }
    if ($env:S_WL -eq '0') { $sa | ForEach-Object { Remove-Item -LiteralPath $_ } }
    $sa=@($szukaj | Where-Object { Nasz $_ })
  }
  $wynik[$g]=[bool]$sa
}
$wynik | ConvertTo-Json -Compress
"""
FOLDERY = {"pulpit": "Desktop", "menu": "Programs", "autostart": "Startup"}


def skroty(gdzie=None, wlacz=False):
    """stan skrotow; z gdzie najpierw dodaje albo usuwa jeden z nich"""
    cel, *arg = polecenie()
    if not EXE:
        bez_konsoli = os.path.join(os.path.dirname(cel), "pythonw.exe")
        cel = bez_konsoli if os.path.exists(bez_konsoli) else cel
    env = dict(os.environ, S_CEL=cel, S_ARG=subprocess.list2cmdline(arg), S_KAT=os.path.dirname(cel) if EXE else TU,
               S_IKONA=(cel if EXE else os.path.join(TU, "instalator", "ikona.ico")) + ",0", S_GDZIE=FOLDERY.get(gdzie, ""), S_WL="1" if wlacz else "0")
    r = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-EncodedCommand", base64.b64encode(SKRYPT.encode("utf-16-le")).decode()],
                       env=env, capture_output=True, stdin=subprocess.DEVNULL, timeout=30, creationflags=0x08000000)
    if r.returncode:
        raise OSError(r.stderr.decode("utf-8", "replace")[:1500])
    w = json.loads(r.stdout.decode("utf-8-sig"))
    return {k: bool(w[f]) for k, f in FOLDERY.items()}
