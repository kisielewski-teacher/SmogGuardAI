# ToDo

Zrobione punkty usuwamy, nowe problemy i pomysły dopisujemy od razu. Stan na 2026-12-19.

## Najpilniejsze (przed prezentacją i dla ciągłości danych)

- Przed prezentacją: `demo_check.bat` (kontrola gotowości), potem według `docs/Scenariusz_prezentacji.md`.
- Przetestować `Instaluj_SmogGuardAI.bat` na czystym komputerze z Windows (bez Pythona): winget, SmartScreen, pobranie ZIP,
  pobranie modeli skryptem `pobierz_modele_lfs.ps1`, skrót na pulpicie. Sprawdzono tylko pobieranie ZIP i modeli w katalogu
  tymczasowym oraz start panelu z czystej kopii, nie całą instalację.
- Stan danych: PM10 z GIOŚ jest do bieżącej doby (`src/gios_backfill.py`), ale pogoda IMGW kończy się 1.12.2026 01:00
  (archiwum synop za grudzień nieopublikowane, żywe API daje tylko bieżącą godzinę). Po publikacji archiwum uruchomić
  `src/imgw_historical_backfill.py --start-year 2026 --start-month 12` i `src/merge_hourly.py`; do tego czasu nie
  retrenować na grudniu (temperatura, wiatr i ciśnienie puste).
- Harmonogram: zadanie `Powietrze_SmogGuard_Hourly` (konto użytkownika, bez administratora, bez okna przez
  `run_hidden.vbs`, `StartWhenAvailable`) działa samo od 18.12.2026. `run_pipeline_scheduled.bat` ma blokadę
  `logs/pipeline.lock`. Do sprawdzenia po przerwie świątecznej: czy godziny pominięte po wyłączeniu lub uśpieniu komputera
  się nadrabiają. Po każdej dłuższej przerwie uruchomić `src/gios_backfill.py` ręcznie albo dodać go do `run_hourly.bat`.
- Luki PM10 w historii: 464 h (6-25.04.2023), 360 h (7-22.06.2023), 347 h (29.08-13.09.2024), 286 h (30.07-11.08.2023),
  157 h (16-23.06.2022); razem 5,5% braków. Opisać je w dokumentacji i nie uczyć modelu przez te okna (lagi). PM2.5, NO2
  i O3 z GIOŚ są puste w całości; PM2.5 ma tylko 2.02-29.10.2026 (bootstrap z czujników). Syngeos nie ma historii w API.
- `data/gios_slupsk.csv` ma 24 brakujące wiersze godzinowe w zakresie (sprawdzić, czy to przejścia czasu letniego/zimowego).
- Lokalna gałąź to `source`, a link pobiera `main`: wypychać przez `git push origin source:main` albo ujednolicić gałęzie.
- Dane z harmonogramu zmieniają się co godzinę (`data/*.csv`, `models/pm25_pipeline.pkl`). Commitować je rzadko (np. raz na
  dobę lub przy wydaniu), bo każdy commit modelu zużywa ok. 25 MB limitu LFS, a przepisywane pliki puchną w historii.

## Funkcje

- Biała strona panelu (zgłoszona przy Edge): uczniowie pracują na Chrome, więc Edge pomijamy. Gdyby biała strona wystąpiła w
  Chrome, poprosić o zrzut konsoli (F12) i wersję z `chrome://version`. Gdy `translate="no"` okaże się zbędne, usunąć je z aplikacji.
- Prognoza w repo się starzeje: `START.bat` odświeża ją sam (`odswiez_prognoze.bat`, gdy plik ma więcej niż 6 godzin), ale bez
  treningu. Co kilka tygodni uruchomić `run_full_pipeline.bat` i wydać nową wersję. Rozważyć komunikat w panelu, gdy prognoza
  jest starsza niż 24 godziny.
- Komunikat "Brak prognozy dla wybranego horyzontu — zwiększ horyzont" w zakładce Predykcja jest mylący: zwiększenie horyzontu
  nie pomaga, gdy prognoza jest przeterminowana. Zmienić treść na "Prognoza jest nieaktualna, uruchom odswiez_prognoze.bat".
- Ostrzeżenie `use_container_width` w aplikacji: zastąpić `width="stretch"`, bo parametr został usunięty po 2025-12-31.
  Ostrzeżenie `Timestamp.utcnow` w `app/app_extended_multi.py` (pandas 4): użyć `Timestamp.now('UTC')`.
- Podział trening/test jest w `src/split.py` (test od 1.01.2026, trening kończy się 72 h wcześniej; opis w
  `outputs/podzial_trening_test.md`). Historia w panelu pochodzi z `pm10_pipeline.pkl` uczonego tylko przed 2026
  (`train_pm10_rf.py --test-start 2026-01-01`); MAE 2,69 (trening) wobec 3,32 (test). Pilnują tego testy w
  `tests/test_bat_files_ascii_crlf.py`. Nie obejrzano zakładek panelu w przeglądarce (brak `playwright-core`).
- Test od 1.01.2026 to jeden rok (bez pełnej zimy 2026/27). Po zimie przesunąć `TEST_START` w `src/split.py` i w trzech
  `.bat` albo dodać drugi test na zimie 2026/27; odświeżyć `data/features_pm10.csv` po uzupełnieniu pogody z grudnia.
- Przedział niepewności: zmierzone pokrycie 78% (cel 80%) na jednej zimie i 477 skorelowanych punktach; powtórzyć po zimie
  2026/27. Pokazać pokrycie i szerokość pasa w zakładce „Dokładność prognozy” (`--intervals`).
- Wybór stacji pogodowej w `merge_hourly.py` jest jawny (Ustka, potem Koszalin, potem Chojnice). Sprawdzić uśrednianie stacji
  albo różnicę Chojnice−Ustka (sygnał inwersji); przypadkowa mieszanka dała wcześniej nieco niższy błąd (5,54 wobec 5,70 µg/m³
  na +24 h; liczby sprzed poprawek danych z grudnia 2026, do powtórzenia).
- Róża wiatrów: dodać podział na prędkość wiatru (cisza sprzyja smogowi) i, gdy będzie źródło, kierunek wiatru z prognozy.
- Rekurencyjny model pomocniczy (`train_pm10_rf.py`) wyrzuca wiersze bez PM10 przed liczeniem lagów, więc po lukach lagi łączą
  nieprzylegające godziny. Rozważyć jego usunięcie, gdy panel przejdzie w pełni na nową metodę.
- Po przejściu `.venv` na pandas 3.x i 4.x porównać jakość modeli (MAE/RMSE) z pandas 2.3 (testy przechodzą, jakości nikt nie
  porównał). Zakres w `requirements.txt`: `pandas>=2.3,<3.2`.
- Stacja Kniaziewicza nie mierzy PM2.5, NO2 ani O3; PM2.5 jest szacowane z PM10 (`estimate_pm25_from_pm10.py`). Airly jako źródło
  NO2/O3 wymaga ręcznej rejestracji konta i klucza `AIRLY_KEY` (kod `src/airly_fetch.py` jest gotowy).

## Testy

- Dopisać test przeglądarkowy (Edge lub Chrome bez okna przez `playwright-core`), który otwiera panel, sprawdza tekst
  "SmogGuardAI" i brak błędów w konsoli oraz obejrzeć nowe zakładki „Dopasowanie do historii” i „Test i prognoza (od 2026)”.
- Testy z pięciu plików (`test_bugfixes`, `test_fetchers_mocked`, `test_pipeline_integration`, `test_predict_pm25_fallback`,
  `test_train_pm25_min_rows`) podmieniają prawdziwe `data/`, `models/`, `outputs/`. Działają tylko przez
  `tests/run_isolated.py` (kopia projektu); zwykły `pytest tests` je pomija. Docelowo przekazywać ścieżki przez zmienne
  środowiskowe w skryptach, żeby działały bez kopii.
- Powtórzyć wszystkie eksperymenty po zimie 2026/27 i potwierdzić przewagę metody bezpośredniej (dziś jeden sezon testowy).

## Analiza do konkursu (Fizyka a Ekologia)

- H2 w planie mówi o wietrze poniżej 2 m/s, a przedział "0–2" na wykresach zawiera 2 m/s (prędkości są liczbami całkowitymi).
  Ujednolicić zapis hipotezy.
- Liczba godzin (n) to nie liczba niezależnych zdarzeń: sąsiednie godziny są podobne, a w mroźnych przedziałach to kilka
  epizodów. Powiedzieć o tym w prezentacji przy wnioskach.
- Zrzut panelu na slajdzie 8 (`docs/prezentacja/obrazy/panel_prognoza.png`) jest z października; podmienić przed konkursem.
- Dokument dla komisji i scenariusz prezentacji są w `docs/`; uzupełniać o nowe wyniki po każdej zmianie modelu.

## Czas w danych (po poprawce na UTC+1)

- `src/gios_fetch.py` przypisuje ostatni pomiar do godziny pobrania, a nie do godziny pomiaru z API. Brać pole daty z odpowiedzi
  i przeliczać z czasu polskiego na UTC+1. Wiersze z archiwum (`gios_backfill.py`) są poprawne.
- Starsze wiersze Syngeos (`data/syngeos_all.csv`) mają czas komputera (latem UTC+2); wpływa to tylko na szacowanie PM2.5.
  `src/airly_fetch.py` i `src/sensor_community_fetch.py` (dziś nieużywane) nadal zapisują czas polski.
- Panel pokazuje godziny w UTC+1, więc latem różnią się o 1 h od zegara. Dodać podpis przy wykresach albo przeliczać przy
  wyświetlaniu.

## Pomysły sprawdzone i do sprawdzenia

- Prognoza pogody: z idealną pogodą z przyszłości błąd niższy o 3–6%, z symulowanymi błędami zysk w szumie. Sprawdzić
  prawdziwe prognozy: MET Norway (`api.met.no/weatherapi/locationforecast/2.0`) na licencji CC BY 4.0 / NLOD 2.0 (podanie
  źródła, nagłówek User-Agent z kontaktem, buforowanie wg `Expires`); przed sprzedażą potwierdzić, że użycie komercyjne jest
  dozwolone. Prognozy trzeba zbierać na bieżąco, żeby ocena była uczciwa.
- Sąsiednie stacje GIOŚ (`src/gios_neighbors_fetch.py`) i mieszanie metod nie poprawiają prognozy.
- Eksperymenty powinny same ostrzegać, gdy w okresie testowym brakuje pogody (to dało dwa błędne wnioski). Dodać kontrolę w
  `experiment_direct_horizon.py`.
- Stara metoda (`backtest_horizon.py`) liczy horyzont po wierszach, więc po brakującej godzinie przesuwa się o godzinę. Przed
  kolejnym porównaniem metod wyrównać dane do pełnej siatki godzinowej.

## Wydanie i dystrybucja

- Modele `models/*.pkl` są w Git LFS (od commita `74bc629`), a instalator pobiera je przez API LFS. Limit darmowego konta to
  1 GB transferu miesięcznie, a jedna instalacja zużywa ok. 100 MB: przy większej liczbie użytkowników przenieść modele do
  GitHub Releases.
- Historia git nadal zawiera pełne stare wersje modeli (w tym `pm10_direct.pkl` 52 MB). Odchudzenie wymaga `git filter-repo`
  i `force push` do publicznego repozytorium, więc tylko z wyraźną decyzją.
- Zdecydować model dystrybucji: kod źródłowy (Python) czy instalator (np. PyInstaller). Dziś klient musiałby sam zainstalować
  Pythona i zależności (`ensure_env.bat` robi to półautomatycznie).
- Przejrzeć `run_full_pipeline.bat`, `run_pipeline_scheduled.bat` i `setup_scheduler.bat` pod kątem klienta końcowego (dziś
  pisane dla dewelopera).
- Nie podbito `VERSION` ani `CHANGELOG.md` po zmianach z 18-19.12.2026 (podział trening/test, harmonogram, LFS); zrobić przy
  następnym wydaniu (`tests/test_versioning.py` pilnuje spójności).

## Sprzedaż i monetyzacja

- Model płatności: jednorazowa licencja, subskrypcja albo licencje szkolne/organizacyjne (np. dla szkół i gmin).
- Konta i logowanie (panel jest dziś bez logowania); jedna baza kodu dla WWW i aplikacji.
- Ochrona przed kopiowaniem (licencja, klucz, ewentualnie wersja usługowa zamiast kodu); repozytorium jest publiczne.
- Regulamin i polityka prywatności (RODO), jeśli pojawią się konta użytkowników.
- Sklep Google Play (jeśli powstanie aplikacja mobilna), hosting i domena dla wersji WWW.
- Polityka wsparcia i aktualizacji dla klientów oraz materiały sprzedażowe (opis, cennik, zrzuty ekranu); istniejące
  prezentacje są pisane pod konkurs szkolny, nie pod sprzedaż.
- Syngeos nie ma jawnego regulaminu API/widgetu dla użycia komercyjnego; ich strona prosi o kontakt w sprawie
  systematycznego dostępu. Przed sprzedażą ustalić zasady (dane Syngeos są ważne dla kalibracji PM2.5).
- Źródła danych: GIOŚ i IMGW to dane publiczne (podanie źródła). Zapisano w `THIRD_PARTY_LICENSES.md`.

## Dokumentacja i prawo

- Szkic licencji `LICENSE` (EULA, własnościowa, produkt płatny) jest w publicznym repozytorium z niewypełnionymi polami; wymaga uzupełnienia `[UZUPEŁNIĆ]` (nazwa podmiotu, model
  licencjonowania) i przeglądu prawnika przed pierwszą sprzedażą.
- Bezpieczeństwo: w lokalnym `.env` leży aktywny token WAQI (plik nie jest w git). WAQI nie jest już używane, więc unieważnić
  token na aqicn.org i usunąć go z `.env`.
