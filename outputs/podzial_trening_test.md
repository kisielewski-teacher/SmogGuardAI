# Podział czasowy: trening i test

Test zaczyna się 2026-01-01. Trening kończy się 72 h wcześniej, żeby cel prognozy
(do +72 h) nie sięgał w okres testowy. Test kończy się z ostatnią godziną, dla której jest pogoda.

| Część | Od | Do | Wiersze | PM10 [%] | Pogoda [%] |
|---|---|---|---|---|---|
| Trening | 2022-01-01 00:00:00 | 2025-12-28 23:00:00 | 34992 | 93.5 | 100.0 |
| Test | 2026-01-01 00:00:00 | 2026-12-01 01:00:00 | 8017 | 98.9 | 100.0 |

Koniec pokrycia pogody w danych: 2026-12-01 01:00:00.
Wynik liczony na części „Trening” nie jest oceną modelu; podawać tylko wynik z części „Test”.
