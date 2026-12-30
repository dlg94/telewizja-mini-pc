# Proba zainstalowanego programu na serwerze GitHuba: czy przewodnik sie otwiera, a telewizja odpowiada
param([string]$Exe)
$ErrorActionPreference = 'Stop'
if (-not (Test-Path $Exe)) { throw "Brak $Exe" }
$p = Start-Process $Exe 'przygotuj' -PassThru; Start-Sleep 8; $p.Refresh()
if ($p.HasExited -or $p.MainWindowTitle -ne 'Przygotowanie telewizji') { throw "Przewodnik nie dziala: '$($p.MainWindowTitle)'" }
Stop-Process -Id $p.Id
$p = Start-Process $Exe 'zakladki' -PassThru; Start-Sleep 6; $p.Refresh()
if ($p.HasExited -or -not $p.MainWindowTitle) { throw 'Zakladki nie dzialaja' }
Stop-Process -Id $p.Id
$env:TV_DANE = Join-Path $env:TEMP 'tv-proba'; New-Item -ItemType Directory -Force $env:TV_DANE | Out-Null
'true' | Out-File (Join-Path $env:TV_DANE 'przewodnik.json') -Encoding ascii
$env:BRAVE = 'C:\Program Files\Google\Chrome\Application\chrome.exe'; $env:BRAVE_DODATKOWE = '--headless=new'
$p = Start-Process $Exe -PassThru; Start-Sleep 12
foreach ($a in '', 'yt', 'cda', 'pliki', 'pliki/zrodla', 'nowosci.js', 'stan', 'yt/zakladki', 'ulubione') {
  $r = Invoke-WebRequest "http://localhost:8910/$a" -UseBasicParsing -TimeoutSec 20
  if ($r.StatusCode -ne 200) { throw "/$a : $($r.StatusCode)" }; "/$a OK ($($r.RawContentLength))"
}
Invoke-WebRequest 'http://localhost:8910/zamknij' -Method Post -Headers @{'X-TV' = '1'} -Body '' -UseBasicParsing | Out-Null
if (-not $p.WaitForExit(25000)) { throw 'Program sie nie zamknal' }
Get-Content (Join-Path $env:TV_DANE 'log.txt')
if (Select-String -Path (Join-Path $env:TV_DANE 'log.txt') -Pattern 'Traceback' -Quiet) { throw 'Blad w logu' }
