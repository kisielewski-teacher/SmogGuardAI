"""Caly projekt liczy czas w UTC+1 przez caly rok (jak archiwum GIOS).

IMGW podaje UTC, biezace API GIOS i zegar komputera - czas polski (latem UTC+2).
"""
import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import pytest

SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC))
import imgw_fetch  # noqa: E402
import imgw_historical_backfill as archiwum  # noqa: E402
import strefa_czasu  # noqa: E402


@pytest.mark.parametrize("utc, cet", [
    ("2026-01-15 12:00", "2026-01-15 13:00"),
    ("2026-07-15 12:00", "2026-07-15 13:00"),  # latem tez +1, nie +2
    ("2026-03-29 01:00", "2026-03-29 02:00"),  # noc zmiany czasu: godzina istnieje
    ("2026-12-31 23:00", "2027-01-01 00:00"),
])
def test_utc_na_cet(utc, cet):
    assert strefa_czasu.utc_na_cet(pd.Series(pd.to_datetime([utc]))).iloc[0] == pd.Timestamp(cet)


def test_teraz_to_pelna_godzina_utc_plus_1():
    chwila = datetime(2026, 7, 15, 22, 40, 5, tzinfo=timezone.utc)
    assert strefa_czasu.teraz_cet(chwila) == datetime(2026, 7, 15, 23, 40, 5)
    roznica = strefa_czasu.teraz_cet() - datetime.now(timezone.utc).replace(tzinfo=None)
    assert abs(roznica.total_seconds() - 3600) < 5


def test_archiwum_imgw_przelicza_utc():
    wiersz = {c: None for c in archiwum.COLUMNS}
    wiersz.update(POST="USTKA", ROK=2026, MC=7, DZ=1, GG=12, TEMP=20.0)
    out = archiwum._parse_synop(pd.DataFrame([wiersz]))
    assert out["timestamp"].iloc[0] == pd.Timestamp("2026-07-01 13:00")


def test_biezace_imgw_przelicza_utc():
    df = pd.DataFrame([{"stacja": "Ustka", "data_pomiaru": "2026-07-01", "godzina_pomiaru": "23",
                        "temperatura": "20.0"}])
    out = imgw_fetch.normalize(df, stations_filter=["Ustka"])
    assert out["timestamp"].iloc[0] == pd.Timestamp("2026-07-02 00:00")


@pytest.mark.parametrize("plik", ["gios_fetch.py", "syngeos_fetch.py", "predict_pm10.py"])
def test_zadne_zrodlo_nie_uzywa_czasu_letniego(plik):
    kod = (SRC / plik).read_text(encoding="utf-8")
    assert "datetime.now().replace(microsecond=0)" not in kod
    assert 'datetime.now(ZoneInfo("Europe/Warsaw"))' not in kod
    assert "timezone=Europe/Warsaw" not in kod
