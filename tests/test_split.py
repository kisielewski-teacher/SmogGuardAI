"""Podział czasowy trening/test (src/split.py): brak przecieku, brak nakładania, granice, dane uszkodzone."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import split as sp  # noqa: E402


def _frame(start="2025-11-01", end="2026-03-01", weather_end=None):
    idx = pd.date_range(start, end, freq="h")
    df = pd.DataFrame({"timestamp": idx, "PM10": np.arange(len(idx), dtype=float), "temperatura": 1.0})
    if weather_end is not None:
        df.loc[df["timestamp"] > pd.Timestamp(weather_end), "temperatura"] = np.nan
    return df


def test_rozlaczne_i_uporzadkowane():
    tr, te = sp.split_frame(_frame(), test_start="2026-01-01")
    assert tr["timestamp"].max() < te["timestamp"].min()
    assert set(tr["timestamp"]).isdisjoint(set(te["timestamp"]))
    assert te["timestamp"].min() == pd.Timestamp("2026-01-01")


def test_purge_odcina_koniec_treningu():
    tr, te = sp.split_frame(_frame(), test_start="2026-01-01", purge_hours=72)
    assert tr["timestamp"].max() <= pd.Timestamp("2026-01-01") - pd.Timedelta(hours=72)
    assert te["timestamp"].min() == pd.Timestamp("2026-01-01")


def test_test_end_wlacznie_i_nie_dalej():
    _, te = sp.split_frame(_frame(), test_start="2026-01-01", test_end="2026-01-31 23:00")
    assert te["timestamp"].max() == pd.Timestamp("2026-01-31 23:00")


def test_weather_end_wykrywa_koniec_pogody():
    df = _frame(weather_end="2026-02-10 05:00")
    assert sp.weather_end(df) == pd.Timestamp("2026-02-10 05:00")


def test_weather_end_bez_pogody_to_none():
    df = _frame()
    df["temperatura"] = np.nan
    assert sp.weather_end(df) is None


def test_test_end_domyslnie_koniec_pogody_a_nie_koniec_pm10():
    df = _frame(weather_end="2026-02-10 05:00")
    _, te = sp.split_frame(df, test_start="2026-01-01")
    assert te["timestamp"].max() == pd.Timestamp("2026-02-10 05:00")


def test_pusty_lub_zly_test_start_daje_blad():
    with pytest.raises(ValueError):
        sp.split_frame(_frame(), test_start="2030-01-01")  # test pusty
    with pytest.raises(ValueError):
        sp.split_frame(_frame(), test_start="2020-01-01")  # trening pusty


def test_nan_i_bledne_znaczniki_czasu_sa_pomijane():
    df = _frame()
    df.loc[5, "timestamp"] = pd.NaT
    tr, te = sp.split_frame(df, test_start="2026-01-01")
    assert tr["timestamp"].notna().all() and te["timestamp"].notna().all()


def test_describe_liczy_braki_osobno_dla_czesci():
    df = _frame()
    df.loc[df["timestamp"] >= "2026-01-01", "PM10"] = np.nan
    d = sp.describe_split(df, test_start="2026-01-01", target="PM10")
    assert d["test"]["pm10_pokrycie_proc"] == 0.0
    assert d["train"]["pm10_pokrycie_proc"] == 100.0
    assert d["train"]["do"] < d["test"]["od"]


def test_metrics_osobno_trening_i_test():
    idx = pd.date_range("2025-12-30", periods=96, freq="h")
    out = pd.DataFrame({"timestamp": idx, "y_true": 10.0, "y_pred": 10.0})
    out.loc[out["timestamp"] >= "2026-01-01", "y_pred"] = 12.0
    m = sp.metrics_by_part(out, "timestamp", "2026-01-01")
    assert m["trening"]["MAE"] == 0.0
    assert m["test"]["MAE"] == pytest.approx(2.0)
    assert m["test"]["n"] == 48
    assert not np.isnan(m["test"]["RMSE"])


def test_metrics_pusta_czesc_daje_nan_a_nie_wyjatek():
    idx = pd.date_range("2026-02-01", periods=10, freq="h")
    out = pd.DataFrame({"timestamp": idx, "y_true": 1.0, "y_pred": 2.0})
    m = sp.metrics_by_part(out, "timestamp", "2026-01-01")
    assert m["trening"]["n"] == 0 and np.isnan(m["trening"]["MAE"])
