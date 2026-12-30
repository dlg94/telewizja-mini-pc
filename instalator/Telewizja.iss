; Instalator dla jednego konta Windows, bez uprawnien administratora. Budowanie: iscc /DWERSJA=1.0.0 instalator\Telewizja.iss
#ifndef WERSJA
  #define WERSJA "0.0.0"
#endif
[Setup]
AppId={{6E0B7B0C-52E5-4C57-9B39-7C7A3C1E8A10}
AppName=Telewizja
AppVersion={#WERSJA}
AppVerName=Telewizja {#WERSJA}
AppPublisher=dlg94
AppPublisherURL=https://github.com/dlg94/telewizja-mini-pc
DefaultDirName={localappdata}\Programs\Telewizja
DisableDirPage=yes
DisableProgramGroupPage=yes
DefaultGroupName=Telewizja
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
AppMutex=TelewizjaMiniPC
InfoBeforeFile=wstep.txt
SetupIconFile=ikona.ico
UninstallDisplayIcon={app}\Telewizja.exe
OutputDir=..\dist
OutputBaseFilename=Telewizja-instalator-{#WERSJA}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern

[Languages]
Name: "pl"; MessagesFile: "compiler:Languages\Polish.isl"

[Messages]
pl.WizardInfoBefore=Zanim zaczniesz
pl.InfoBeforeLabel=Krótko: co zrobi instalator i co będzie dalej.
pl.InfoBeforeClickLabel=Kliknij Dalej, żeby kontynuować.
pl.SetupAppRunningError=Telewizja jest teraz włączona.%n%nZamknij ją (F9, Zamknij program), a także okna „Przygotowanie telewizji” i „Zakładki YouTube”, potem kliknij OK.
pl.UninstallAppRunningError=Telewizja jest teraz włączona.%n%nZamknij ją (F9, Zamknij program), a także okna „Przygotowanie telewizji” i „Zakładki YouTube”, potem kliknij OK.

[Tasks]
Name: "pulpit"; Description: "Skrót „Telewizja” na pulpicie"
Name: "autostart"; Description: "Włączaj telewizję razem z komputerem"; Flags: unchecked

[InstallDelete]
Type: filesandordirs; Name: "{app}\_internal"

[Files]
Source: "..\dist\Telewizja\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion
Source: "..\CZYTAJ.txt"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\Telewizja"; Filename: "{app}\Telewizja.exe"
Name: "{group}\Przygotowanie telewizji"; Filename: "{app}\Telewizja.exe"; Parameters: "przygotuj"
Name: "{group}\Zakładki YouTube"; Filename: "{app}\Telewizja.exe"; Parameters: "zakladki"
Name: "{group}\Instrukcja i klawisze"; Filename: "{app}\CZYTAJ.txt"
Name: "{userdesktop}\Telewizja"; Filename: "{app}\Telewizja.exe"; Tasks: pulpit
Name: "{userstartup}\Telewizja"; Filename: "{app}\Telewizja.exe"; Tasks: autostart

[Run]
Filename: "{app}\Telewizja.exe"; Parameters: "przygotuj"; Description: "Otwórz przewodnik i dokończ przygotowanie"; Flags: postinstall nowait skipifsilent

[Code]
procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  Kod: Integer;
begin
  if (CurUninstallStep <> usPostUninstall) or UninstallSilent then
    exit;
  if DirExists(ExpandConstant('{localappdata}\Telewizja')) then
    if MsgBox('Usunąć także logowanie, ulubione i ustawienia telewizji?' + #13#10 + 'Wybierz Nie, jeśli zamierzasz zainstalować program ponownie.', mbConfirmation, MB_YESNO or MB_DEFBUTTON2) = IDYES then
      DelTree(ExpandConstant('{localappdata}\Telewizja'), True, True, True);
  if Exec(ExpandConstant('{sys}\netsh.exe'), 'advfirewall firewall show rule name="Telewizja - sterowanie z telefonu"', '', SW_HIDE, ewWaitUntilTerminated, Kod) and (Kod = 0) then
    if MsgBox('Usunąć z zapory Windows zgodę na sterowanie z telefonu?' + #13#10 + 'Windows zapyta o uprawnienia administratora.', mbConfirmation, MB_YESNO) = IDYES then
      ShellExec('runas', ExpandConstant('{sys}\netsh.exe'), 'advfirewall firewall delete rule name="Telewizja - sterowanie z telefonu"', '', SW_HIDE, ewWaitUntilTerminated, Kod);
end;
