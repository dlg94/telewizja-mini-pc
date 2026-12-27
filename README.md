# Telewizja na mini PC

Zamienia komputer z Windows podłączony do telewizora w prosty odbiornik: kanały z **Twojego konta WP Pilot**, program TV i YouTube na jednym pełnym ekranie. Sterujesz klawiaturą, myszą, pilotem USB albo telefonem.

> **Projekt nieoficjalny.** Nie jest powiązany z Wirtualną Polską, WP Pilotem, YouTube, Google, Brave ani Allegro. Wymaga własnego konta WP Pilot i pokazuje tylko kanały, które to konto obejmuje. Nie omija zabezpieczeń: kanały kodowane odtwarza Widevine w przeglądarce. Sprawdź regulaminy usług, z których korzystasz. Używasz na własną odpowiedzialność.

![Ustawienia](zrzuty/ustawienia.png)

## Co potrafi

- Lista kanałów, 12 ulubionych pod literami, program TV z podglądem kolejnych audycji.
- Zakładki YouTube: własne grupy kanałów z najnowszymi filmami, bez logowania. Jest też „Cały YouTube” w wersji na telewizor.
- Sterowanie z telefonu w domowym Wi-Fi, chronione PIN-em. Domyślnie wyłączone.
- Wyłącznik czasowy, regulowana ramka dla telewizorów, które ucinają brzegi, jakość do 1080p.
- Edycja zakładek YouTube na telewizorze, w okienku na pulpicie i z telefonu.

<img src="zrzuty/telefon.png" alt="Pilot w telefonie" width="260">

## Czego potrzebujesz

- Windows 10 lub 11
- [Brave](https://brave.com)
- Python 3: `winget install Python.Python.3.12`
- konto [WP Pilot](https://pilot.wp.pl)

## Instalacja

1. Pobierz projekt (**Code → Download ZIP**) i rozpakuj w stałym miejscu.
2. Uruchom `1-Instaluj.bat`. Na pulpicie pojawią się skróty **Telewizja** i **Zakladki YouTube**.
3. Uruchom `2-Wlacz-Widevine.bat`, włącz w Brave przełącznik Widevine, odczekaj minutę i zamknij okno. Robisz to raz, bez tego nie ruszą kanały kodowane.
4. Uruchom **Telewizja**. Na ekranie pojawi się kod logowania do WP Pilota, który zatwierdzasz na telefonie.
5. Opcjonalnie: `Autostart-wlacz.bat` uruchamia telewizję razem z komputerem.

Windows może ostrzec przed plikami `.bat` pobranymi z internetu. To zwykłe pliki tekstowe, możesz je najpierw otworzyć w Notatniku.

## Klawisze

| Klawisz | Działanie |
|---|---|
| ▲ ▼ | kanał |
| ◀ ▶ | głośność |
| Enter lub F1 | lista kanałów |
| U | ulubione |
| Q W E R / A S D F / Z X C V | kanał ulubiony |
| 0–9 | numer kanału |
| F2 | program TV |
| F3 | YouTube |
| F4 | kalendarz i powrót |
| F9 | ustawienia |
| spacja | pauza |
| M | wycisz |
| Esc | zamknij okno, wstecz |

Mysz: po jej ruszeniu na dole pojawia się pasek przycisków. Na YouTube prawy przycisk to wstecz.

## Telefon jako pilot

1. Uruchom raz `5-Telefon-zapora.bat` i zgódź się na zmianę. Dodaje jedną regułę zapory: port 8920, tylko sieć prywatna i tylko urządzenia z Twojej sieci.
2. W ustawieniach (F9) włącz **Sterowanie z telefonu**.
3. Otwórz na telefonie adres widoczny na ekranie i wpisz PIN.

Połączenie z telefonem nie jest szyfrowane, dlatego używaj go tylko we własnej sieci i nie wystawiaj portu do internetu.

## Prywatność

- Logowanie, profil przeglądarki i ustawienia są tylko na Twoim komputerze, w folderze `dane`. **Nie wysyłaj go nikomu.**
- Program łączy się z WP Pilotem, YouTube i cdn.jsdelivr.net, skąd pobiera odtwarzacz.
- Po otwarciu ustawień wczytuje karuzelę ofert z api-allegro.d4g.pl. Klawisz F4 otwiera kalendarz.d4g.pl.

## Wsparcie rozwoju (reklama)

W rogu ustawień są oferty Allegro z kodem QR. To **linki partnerskie**: kupując przez nie, wspierasz projekt, a Ciebie nic to nie kosztuje. Nie chcesz ich widzieć? W pliku `strona.html` ustaw `const OFERTY='';`.

## Gdy coś nie działa

| Objaw | Co zrobić |
|---|---|
| „Kanał kodowany, a w Brave jest wyłączone Widevine” | zamknij program i uruchom `2-Wlacz-Widevine.bat` |
| Telefon nie otwiera strony | uruchom `5-Telefon-zapora.bat`, sprawdź, czy telefon jest w tym samym Wi-Fi |
| „Telewizja jest już uruchomiona” | wróć do okna przez Alt+Tab albo zamknij je i uruchom ponownie |
| Inny problem | zajrzyj do `dane\log.txt` |

Dla Linuksa jest `uruchom-linux.sh`, ale **nie był testowany**.

## Aktualizacja

Pobierz nową wersję i nadpisz pliki. Folder `dane` zostaw, wtedy logowanie i ustawienia przetrwają.

## Licencja

[MIT](LICENSE)
