# ToDo

## Funkcje

- Biała strona panelu (zgłoszona przy Edge): uczniowie pracują na Chrome, więc Edge pomijamy. Gdyby biała strona wystąpiła w Chrome, poprosić o zrzut konsoli (F12) i wersję z `chrome://version`. Gdy `translate="no"` okaże się zbędne, usunąć je z aplikacji.
- Prognoza w repo się starzeje: `START.bat` odświeża ją teraz sam (`odswiez_prognoze.bat`, gdy plik ma więcej niż 6 godzin), ale bez treningu. Model `pm10_pipeline.pkl` jest z 29.10.2026, więc co kilka tygodni trzeba uruchomić `run_full_pipeline.bat` i wydać nową wersję. Rozważyć też komunikat w panelu, gdy prognoza jest starsza niż 24 godziny, zamiast ogólnego "zwiększ horyzont".
- Komunikat "Brak prognozy dla wybranego horyzontu — zwiększ horyzont" w zakładce Predykcja jest mylący: zwiększenie horyzontu nie pomaga, gdy prognoza jest przeterminowana. Zmienić treść na "Prognoza jest nieaktualna, uruchom odswiez_prognoze.bat".
- Ostrzeżenie `use_container_width` w aplikacji: zastąpić `width="stretch"`, bo parametr został usunięty po 2025-12-31.

## Testy

- Dopisać test przeglądarkowy (Edge bez okna przez `playwright-core`), który otwiera panel i sprawdza, że pojawia się tekst "SmogGuardAI" oraz brak błędów w konsoli.

## Sprzedaż i monetyzacja

- Model płatności (jednorazowo, subskrypcja, licencje szkolne), konta i logowanie, ochrona przed kopiowaniem, regulamin i polityka prywatności (RODO), sklep Google Play, hosting i domena, wsparcie klienta: do zaplanowania.

## Analiza do konkursu (Fizyka a Ekologia)

- H2 w planie mówi o wietrze poniżej 2 m/s, a przedział "0–2" na wykresach zawiera 2 m/s (prędkości są liczbami całkowitymi). Ujednolicić zapis hipotezy.
- Liczba godzin (n) to nie liczba niezależnych zdarzeń: sąsiednie godziny są podobne, a w mroźnych przedziałach to kilka epizodów. Powiedzieć o tym w prezentacji przy wnioskach.
- PM10 kończy się na 26.11.2026. Dociągnąć grudzień i styczeń (`py src/gios_backfill.py`), a po publikacji archiwum IMGW także pogodę (`py src/imgw_historical_backfill.py`).

## Czas w danych (po poprawce na UTC+1)

- `src/gios_fetch.py` przypisuje ostatni pomiar do godziny pobrania, a nie do godziny pomiaru z API. Brać pole daty z odpowiedzi i przeliczać z czasu polskiego na UTC+1. Wiersze z archiwum (`gios_backfill.py`) są poprawne.
- Starsze wiersze Syngeos (`data/syngeos_all.csv`) mają czas komputera (latem UTC+2); wpływa to tylko na szacowanie PM2.5. `src/airly_fetch.py` i `src/sensor_community_fetch.py` (dziś nieużywane) nadal zapisują czas polski.
- Panel pokazuje godziny w UTC+1, więc latem różnią się o 1 h od zegara. Dodać podpis przy wykresach albo przeliczać przy wyświetlaniu.

## Po wydaniu 1.3.0

- Wypchnąć gałąź i otagować: `git push origin source:main`, `git tag -a v1.3.0`, `git push origin v1.3.0`. Link instalatora pobiera `main`, więc do tego czasu uczniowie mają starą wersję.
- Przetestować pogodę z przyszłości na prawdziwych prognozach (np. MET Norway), bo test z idealną pogodą obniża błąd o 3–6%. Prognozy trzeba zbierać na bieżąco, żeby ocena była uczciwa.
- Eksperymenty powinny same ostrzegać, gdy w okresie testowym brakuje pogody (to dało dwa błędne wnioski). Dodać kontrolę w `experiment_direct_horizon.py`.
- Stara metoda (`backtest_horizon.py`) liczy horyzont po wierszach, więc po brakującej godzinie przesuwa się o godzinę. Przed kolejnym porównaniem metod wyrównać dane do pełnej siatki godzinowej.
- Modele binarne (`models/*.pkl`, razem ok. 100 MB) trafiają do historii git przy każdym treningu; `pm10_direct.pkl` przekracza próg ostrzeżenia GitHuba (50 MB). Rozważyć Git LFS albo pliki w wydaniach.
- Zrzut panelu na slajdzie 8 (`docs/prezentacja/obrazy/panel_prognoza.png`) jest z października; podmienić przed konkursem.
