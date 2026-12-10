# SmogGuardAI — streszczenie dla komisji (1 strona)

## Co zrobiliśmy

**SmogGuardAI** przewiduje **stężenie pyłu PM10 w Słupsku na najbliższe 72 godziny** i pokazuje je
w panelu w przeglądarce razem z **przedziałem niepewności** (pas, w którym z prawdopodobieństwem
ok. 80% znajdzie się rzeczywista wartość). Panel działa na rzeczywistych, publicznych danych:
pomiary stacji **GIOŚ** (ul. Kniaziewicza) od 2022 roku (ponad 40 tysięcy godzin) i pogoda **IMGW**
(w tym kierunek wiatru).

## Najważniejsze wyniki (test na danych z 2026 roku, których modele nie widziały)

| Za ile godzin | Zgadywanie „bez zmian” | Nasz model | Poprawa |
| --- | --- | --- | --- |
| 24 | 7,05 µg/m³ | **5,53** | o 22% |
| 72 | 7,96 µg/m³ | **5,87** | o 26% |

Błąd = średnie odchylenie prognozy od pomiaru. Zgadywanie „bez zmian” to punkt odniesienia:
model musi je pokonać, inaczej nie ma sensu. Panel pokazuje te liczby na żywo (zakładka
„Dokładność prognozy”); panel liczy je z ostatnich 300 dni, więc różnią się od tabeli o kilka dziesiątych µg/m³; procent poprawy
jest podobny.

## Co poprawiło prognozę (sprawdzone testem)

- **Nowa metoda:** osobny model na każdą godzinę prognozy zamiast pętli, w której błędy się kumulują
  (na 72 h błąd spadł z 7,05 do 5,87 µg/m³).
- **Wspólny czas danych:** pogoda była przesunięta o godzinę względem PM10. Poprawiliśmy to; błąd
  prognozy prawie się przez to nie zmienił.
- **Więcej lat danych** i naprawa błędu w danych IMGW z 2024 roku.

**Wiatr a smog:** PM10 jest najwyższe, gdy wieje znad lądu (południe, południowy wschód), najniższe
znad Bałtyku. W samej prognozie kierunek wiatru daje niewiele (ok. 1%, na granicy szumu). Panel ma
„różę wiatrów” na żywych danych.

## Co sprawdziliśmy i czego nie wdrożyliśmy

- Dane z sąsiednich stacji (Koszalin, Gdynia…) oraz mieszanie metod **nie poprawiły** wyników.
- Pogoda z przyszłości **mogłaby pomóc** (o 3–6% przy idealnej prognozie). Prawdziwych prognoz jeszcze
  nie testowaliśmy.

## Uczciwość i ograniczenia

- Oceniamy **poza próbą**: model uczy się na starszych danych, a błąd mierzymy na późniejszych.
- Przedział 80% w teście trafił w **78%** pomiarów; jest szeroki (ok. 16 µg/m³), bo smogu z jednej
  stacji nie da się dokładnie przewidzieć.
- Test obejmuje **jeden sezon** (1.01–29.10.2026); wynik warto potwierdzić po następnej zimie.
- To narzędzie informacyjne, nie zastępuje komunikatów GIOŚ ani porady lekarza.

## Jak to sprawdzić

Pełny opis i wykresy: `docs/Jak_poprawilismy_prognoze.md`. Uruchomienie programu:
`SmogGuardAI\run_full_pipeline.bat`; kontrola gotowości: `SmogGuardAI\demo_check.bat`; testy:
`SmogGuardAI\run_tests.bat`. Źródła danych: GIOŚ (`powietrze.gios.gov.pl`), IMGW-PIB (`danepubliczne.imgw.pl`).
