# Telewizja na mini PC

Zamienia komputer z Windows podłączony do telewizora w prosty odbiornik: darmowe kanały z internetu, kanały z **Twojego konta WP Pilot**, program TV, YouTube, CDA i własne pliki na jednym pełnym ekranie. Sterujesz klawiaturą, myszą, pilotem USB albo telefonem.

> **Projekt nieoficjalny.** Nie jest powiązany z Wirtualną Polską, WP Pilotem, YouTube, Google, CDA, Brave, VideoLAN ani Allegro. Kanały z WP Pilota wymagają własnego konta i widać tylko te, które ono obejmuje. Nie omija zabezpieczeń: kanały kodowane odtwarza Widevine w przeglądarce. Sprawdź regulaminy usług, z których korzystasz. Używasz na własną odpowiedzialność.

![Przewodnik po instalacji](zrzuty/przewodnik.png)

## Co potrafi

- Lista kanałów, 12 ulubionych pod literami, program TV z podglądem kolejnych audycji, na ekranie widać, co teraz gra i ile zostało.
- Zakładki YouTube: własne grupy kanałów z najnowszymi filmami, bez logowania. Jest też „Cały YouTube” w wersji na telewizor.
- Filmy i powtórki z ostatnich 7 dni z kanałów w Twoim pakiecie, darmowe filmy z CDA (własne konto) i całe filmy z YouTube.
- Pliki: filmy, muzyka i zdjęcia z dysku, pendrive'a i folderów w sieci. Czego nie zagra Brave, otwiera VLC. Sortowanie po nazwie i wielkości, widok z długimi nazwami.
- Darmowe kanały nadawane w internecie przez same stacje, np. TVP Info, Euronews.
- Dymek o nowych filmach z zakładek YouTube.
- Sterowanie z telefonu w domowym Wi-Fi, chronione PIN-em. Domyślnie wyłączone.
- Wyłącznik czasowy, regulowana ramka dla telewizorów, które ucinają brzegi, jakość do 1080p, audiodeskrypcja na życzenie.
- Edycja zakładek YouTube na telewizorze, w okienku na pulpicie i z telefonu.

<img src="zrzuty/telefon.png" alt="Pilot w telefonie" width="260">

## Instalacja

Potrzebujesz Windows 10 lub 11 (64-bit) i internetu. Konto [WP Pilot](https://pilot.wp.pl) jest opcjonalne: bez niego działają darmowe kanały, YouTube, CDA i własne pliki.

**To wersja testowa.** Opis i lista rzeczy do sprawdzenia: [d4g.pl/filmy/smart-tv-z-laptopa](https://d4g.pl/filmy/smart-tv-z-laptopa/). Co się zmieniło: [dziennik zmian](ZMIANY.md).

1. Pobierz [Telewizja-test.zip](https://pliki.d4g.pl/udost/minipc/Telewizja-test.zip) (ok. 14 MB), kliknij go prawym przyciskiem, wybierz „Wyodrębnij wszystkie” i uruchom `Telewizja.exe`. Nie uruchamiaj programu z wnętrza ZIP-a.
2. Otworzy się okno **Przygotowanie telewizji**. Sprawdzi, czego brakuje, i pomoże: zainstalować [Brave](https://brave.com), włączyć Widevine do kanałów kodowanych, zainstalować [VLC](https://www.videolan.org/vlc/) i przepuścić telefon przez zaporę.
3. Kliknij **Włącz telewizję**. Wybierz „Darmowe kanały bez logowania” albo zatwierdź na telefonie kod do WP Pilota.

Program nie ma płatnego podpisu, więc Windows może ostrzec przed nieznanym wydawcą: **Więcej informacji → Uruchom mimo to**.

Zamiast ZIP-a możesz wypróbować instalator (też testowy): plik **Telewizja-instalator** z zakładki [Releases](../../releases). Nie wymaga uprawnień administratora. Suma SHA-256 leży obok pliku. Buduje go GitHub wprost z tego kodu ([przepis](.github/workflows/instalator.yml)).

Okno **Przygotowanie telewizji** otworzysz ponownie z menu Start (po instalatorze) albo poleceniem `Telewizja.exe przygotuj` w folderze programu (wersja z ZIP-a).

<details><summary>Ze źródeł</summary>

Zainstaluj Python 3 (`winget install Python.Python.3.13`), pobierz projekt, uruchom `1-Instaluj.bat`, a potem `2-Przygotowanie.bat`. Autostart włącza `Autostart-wlacz.bat` albo F9, „Włączaj razem z Windows”. Dane są wtedy w podfolderze `dane`.
</details>

## Klawisze

| Klawisz | Działanie |
|---|---|
| ▲ ▼ | kanał |
| ◀ ▶ | głośność |
| Enter lub F1 | lista kanałów |
| U | ulubione |
| Q W E R / A S D F / Z X C V | kanał ulubiony |
| 0–9 | numer kanału |
| I | co teraz gra |
| F2 | program TV |
| F3 | YouTube |
| F5 | filmy i powtórki |
| F6 | CDA |
| F7 | nowe filmy z YouTube |
| F8 | pliki: dyski, USB, sieć (w folderze S sortuje, N pokazuje długie nazwy) |
| F9 | ustawienia |
| F11 | okno / cały ekran |
| spacja | pauza |
| M | wycisz |
| Esc | zamknij okno, wstecz |

Mysz: po jej ruszeniu na dole pojawia się pasek przycisków, a nad nim kanał, tytuł audycji, postęp i co będzie potem. Na YouTube prawy przycisk to wstecz.

## Telefon jako pilot

1. Otwórz **Przygotowanie telewizji**, przy telefonie kliknij **Zezwól** i zgódź się na zmianę. Dodaje jedną regułę zapory: port 8920, tylko sieć prywatna i tylko urządzenia z Twojej sieci.
2. W ustawieniach (F9) włącz **Sterowanie z telefonu**.
3. Otwórz na telefonie adres widoczny na ekranie i wpisz PIN.

Połączenie z telefonem nie jest szyfrowane, dlatego używaj go tylko we własnej sieci i nie wystawiaj portu do internetu.

## Prywatność

- Logowanie, profil przeglądarki i ustawienia są tylko na Twoim komputerze, w folderze `%LOCALAPPDATA%\Telewizja\dane`. **Nie wysyłaj go nikomu.** Wszystko naraz usuwa F9, „Usuń dane”; Twoich filmów, muzyki i zdjęć to nie rusza.
- Hasła do folderów sieciowych są zaszyfrowane kluczem Twojego konta Windows.
- Program łączy się z WP Pilotem, YouTube, CDA, TVP i innymi stacjami z listy oraz z cdn.jsdelivr.net, skąd pobiera odtwarzacz.
- Dwa razy dziennie sprawdza na GitHubie (plik `wersja.txt`), czy jest nowsza wersja. Tylko o niej informuje, sam niczego nie instaluje.
- Po otwarciu ustawień wczytuje karuzelę ofert z api-allegro.d4g.pl.

## Wsparcie rozwoju (reklama)

W rogu ustawień są oferty Allegro z kodem QR. To **linki partnerskie**: kupując przez nie, wspierasz projekt, a Ciebie nic to nie kosztuje. Nie chcesz ich widzieć? W pliku `strona.html` ustaw `const OFERTY='';`.

## Gdy coś nie działa

| Objaw | Co zrobić |
|---|---|
| „Wymaga Widevine, a w Brave jest ono wyłączone” | zamknij program i otwórz „Przygotowanie telewizji”, krok 2 |
| Telefon nie otwiera strony | otwórz „Przygotowanie telewizji”, krok 4, i sprawdź, czy telefon jest w tym samym Wi-Fi |
| „Telewizja jest już uruchomiona” | wróć do okna przez Alt+Tab albo zamknij je i uruchom ponownie |
| „bitmap … not defined” albo „Plik Telewizja.exe zniknął” | plik zabrał prawdopodobnie antywirus: sprawdź jego historię albo historię ochrony w Zabezpieczeniach Windows |
| Inny problem | zajrzyj do `%LOCALAPPDATA%\Telewizja\dane\log.txt` |

Dla Linuksa jest `uruchom-linux.sh`, ale **nie był testowany**.

## Aktualizacja

Numer wersji jest w Ustawieniach (F9). Gdy pojawi się nowsza, program pokaże krótką informację, a przycisk „Pobierz” otworzy stronę programu.

Zamknij program, pobierz nowszy ZIP i wypakuj go w miejsce starego. Logowanie, ulubione i ustawienia zostają.

## Licencja

[MIT](LICENSE)
