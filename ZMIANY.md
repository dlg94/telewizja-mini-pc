# Dziennik zmian

**Aktualna wersja: 0.0.13** (2027-01-01, testowa)

- Strona programu: https://d4g.pl/filmy/smart-tv-z-laptopa/
- Kod: https://github.com/dlg94/telewizja-mini-pc
- Pobieranie: https://pliki.d4g.pl/udost/minipc/Telewizja-test.zip

Numer wersji jest w pliku `wersja.txt`. Z niego bierze go instalator i program, który sprawdza ten plik na GitHubie i informuje o nowszej wersji.

## Następna wersja (jeszcze bez wydania)
- Poprawka: gdy telewizja stoi albo jest na pauzie, powrót z „Plików”, YouTube, CDA oraz „Filmów i powtórek” nie włącza już kanału. Włącza go spacja albo wybór kanału.
- Kanał na pauzie nie łączy się sam od nowa po zerwaniu połączenia.
- Zatrzymany kanał można włączyć ponownie z listy i z programu TV.
- [Kod zmiany](https://github.com/dlg94/telewizja-mini-pc/commits/main/strona.html)

## 0.0.13 (2027-01-01)
- Pliki (F8): sortowanie po nazwie A–Z i Z–A oraz od największych i od najmniejszych. Przycisk u góry albo klawisz S.
- Pliki: widok „Długie nazwy”, lista zamiast kafelków, w której mieści się cała nazwa pliku. Przycisk albo klawisz N.
- Oba przyciski są też w telefonie, a program pamięta wybór.
- [Kod zmiany](https://github.com/dlg94/telewizja-mini-pc/commits/main/pliki.html)

## 0.0.12 (2026-12-31)
- Filmy otwierane w VLC da się obsługiwać z telefonu: pauza, głośność, przewijanie o 30 s, powrót do listy. Telefon pokazuje tytuł i czas.
- Program pamięta, gdzie film w VLC został przerwany, i pyta, czy kontynuować.
- VLC zaczyna z tą samą głośnością co reszta programu.
- W „Plikach” telefon ma przyciski −30 s i +30 s zamiast zmiany kanału.
- Program zbudowany na Pythonie 3.13.
- [Kod zmiany](https://github.com/dlg94/telewizja-mini-pc/commits/main/pliki.py)

## 0.0.11 (2026-12-31)
- „Cały YouTube” nie zatrzymuje już filmu po kliknięciu poza okno programu.
- Nowe ustawienie w F9: „Co włączać na start” (telewizja, zakładki YouTube, cały YouTube, CDA albo pliki).
- Ikona programu na pasku zadań.
- [Kod zmiany](https://github.com/dlg94/telewizja-mini-pc/commits/main/serwer.py)

## 0.0.10 (2026-12-31)
- YouTube i CDA w małym oknie: przyciski zmniejszają się razem z oknem i mieszczą się na ekranie, a pasek czasu na nie nie nachodzi.
- [Kod zmiany](https://github.com/dlg94/telewizja-mini-pc/commits/main/yt.html)

## 0.0.9 (2026-12-31)
- Poprawka: na niektórych komputerach program kończył się przy pierwszym uruchomieniu błędem „bitmap … not defined”, zanim pokazał przewodnik.
- Gdy antywirus zabierze plik Telewizja.exe, program mówi o tym zamiast kończyć się błędem.
- [Kod zmiany](https://github.com/dlg94/telewizja-mini-pc/commits/main/przewodnik.py)

## 0.0.8 (2026-12-31)
- Numer wersji w Ustawieniach (F9), na końcu listy.
- Informacja w programie, gdy na GitHubie jest nowsza wersja: napis na ekranie, czerwony przycisk Ustawienia i „Pobierz”, które otwiera stronę programu.
- [Kod zmiany](https://github.com/dlg94/telewizja-mini-pc/commits/main/aktualizacja.py)

## 0.0.7 (2026-12-31)
- Poprawka: przy stałej jakości obrazu program sam włączał audiodeskrypcję, np. na TV 4, Polsacie i TVP 1.
- Nowe ustawienie w F9: „Audiodeskrypcja (lektor opisuje obraz)”, domyślnie wyłączona.
- [Kod zmiany](https://github.com/dlg94/telewizja-mini-pc/commit/a0867c5)

## 0.0.6 (2026-12-31)
- Nad paskiem przycisków widać, co teraz gra: tytuł, godziny, postęp i następną audycję. To samo pokazuje klawisz I.
- Pasek postępu audycji na kafelkach ulubionych.
- Przy pierwszym uruchomieniu opis audycji pojawia się szybciej.
- [Kod zmiany](https://github.com/dlg94/telewizja-mini-pc/commit/ae4f9e2)

## 0.0.5 (2026-12-30)
- Kanał kodowany włącza się sam, gdy Brave skończy pobierać Widevine.
- [Kod zmiany](https://github.com/dlg94/telewizja-mini-pc/commit/e3f24d8)

## 0.0.4 (2026-12-30)
- Ostre miniatury filmów z YouTube.
- [Kod zmiany](https://github.com/dlg94/telewizja-mini-pc/commit/13cf988)

## 0.0.3 (2026-12-30)
- Darmowe kanały, YouTube, CDA i pliki bez logowania do WP Pilota.
- „Usuń dane”, skróty na pulpicie i w menu Start, włączanie razem z Windows, ostrzejsze litery.
- [Kod zmiany](https://github.com/dlg94/telewizja-mini-pc/commit/83f6242)

## 0.0.2 (2026-12-30)
- Pierwsza wersja jako zwykły program z przewodnikiem po instalacji, ekran Pliki (F8).
- [Kod zmiany](https://github.com/dlg94/telewizja-mini-pc/commit/4a0c717)
