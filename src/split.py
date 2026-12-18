# -*- coding: utf-8 -*-
"""split.py - jedyny, wspolny podzial czasowy na trening i test (bez oceny na danych treningowych).

Zasady:
  * trening = wszystko PRZED TEST_START (opcjonalnie z odcieciem purge_hours tuz przed testem),
  * test    = od TEST_START do konca pokrycia pogody (nie do konca PM10: bez pogody wynik byloby mylacy),
  * zadnych losowych podzialow: szereg czasowy, wiec test jest zawsze pozniejszy niz trening.

Uzycie:
    py src/split.py [--test-start 2026-01-01] [--purge-hours 72]   # zapisuje outputs/podzial_trening_test.md
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

BASE = Path(__file__).resolve().parents[1]
TEST_START = "2026-01-01"          # zgodne z experiment_direct_horizon.py i planem analizy
PURGE_HOURS = 72                   # = najdluzszy horyzont prognozy: cel treningu nie siega testu
WEATHER_COLS = ("temperatura", "predkosc_wiatru", "cisnienie")
TIME_COL = "timestamp"


def _times(df: pd.DataFrame, time_col: str) -> pd.Series:
    return pd.to_datetime(df[time_col], errors="coerce")


def weather_end(df: pd.DataFrame, time_col: str = TIME_COL, cols=WEATHER_COLS):
    """Ostatnia chwila, w ktorej sa wszystkie kolumny pogody (None, gdy pogody brak)."""
    cols = [c for c in cols if c in df.columns]
    if not cols:
        return None
    t = _times(df, time_col)
    ok = df[cols].apply(pd.to_numeric, errors="coerce").notna().all(axis=1) & t.notna()
    return t[ok].max() if ok.any() else None


def split_frame(df: pd.DataFrame, test_start=TEST_START, test_end=None, purge_hours: int = 0,
                time_col: str = TIME_COL):
    """Zwraca (trening, test). test_end=None -> koniec pokrycia pogody (albo koniec danych, gdy pogody brak)."""
    t = _times(df, time_col)
    df = df.loc[t.notna()].copy()
    df[time_col] = t[t.notna()]
    df = df.sort_values(time_col)
    start = pd.Timestamp(test_start)
    if test_end is None:
        test_end = weather_end(df, time_col)
    end = pd.Timestamp(test_end) if test_end is not None else df[time_col].max()
    train = df[df[time_col] < start - pd.Timedelta(hours=purge_hours)]
    test = df[(df[time_col] >= start) & (df[time_col] <= end)]
    if train.empty or test.empty:
        raise ValueError(f"Pusty podzial: trening={len(train)}, test={len(test)} (test_start={start}, koniec testu={end})")
    assert train[time_col].max() < test[time_col].min()
    return train, test


def _part(d: pd.DataFrame, target: str, time_col: str) -> dict:
    cols = [c for c in WEATHER_COLS if c in d.columns]
    w = d[cols].apply(pd.to_numeric, errors="coerce").notna().all(axis=1).mean() * 100 if cols else float("nan")
    return {"od": d[time_col].min(), "do": d[time_col].max(), "wiersze": int(len(d)),
            "pm10_pokrycie_proc": round(float(pd.to_numeric(d[target], errors="coerce").notna().mean() * 100), 1),
            "pogoda_pokrycie_proc": round(float(w), 1)}


def describe_split(df: pd.DataFrame, test_start=TEST_START, test_end=None, purge_hours: int = 0,
                   target: str = "PM10", time_col: str = TIME_COL) -> dict:
    tr, te = split_frame(df, test_start, test_end, purge_hours, time_col)
    return {"train": _part(tr, target, time_col), "test": _part(te, target, time_col),
            "purge_hours": purge_hours}


def metrics_by_part(out: pd.DataFrame, time_col: str, test_start=TEST_START,
                    y_true: str = "y_true", y_pred: str = "y_pred") -> dict:
    """MAE/RMSE osobno dla czesci treningowej i testowej. Uczciwa jest TYLKO czesc 'test'."""
    t = _times(out, time_col)
    res = {}
    for name, m in (("trening", t < pd.Timestamp(test_start)), ("test", t >= pd.Timestamp(test_start))):
        e = (pd.to_numeric(out.loc[m, y_pred], errors="coerce") - pd.to_numeric(out.loc[m, y_true], errors="coerce")).dropna()
        res[name] = {"n": int(len(e)),
                     "MAE": float(e.abs().mean()) if len(e) else float("nan"),
                     "RMSE": float(np.sqrt((e ** 2).mean())) if len(e) else float("nan")}
    return res


def main() -> int:
    ap = argparse.ArgumentParser(description="Opis podzialu czasowego trening/test")
    ap.add_argument("--csv-path", default=str(BASE / "data" / "merged_hourly.csv"))
    ap.add_argument("--test-start", default=TEST_START)
    ap.add_argument("--purge-hours", type=int, default=PURGE_HOURS)
    ap.add_argument("--out", default=str(BASE / "outputs" / "podzial_trening_test.md"))
    a = ap.parse_args()
    df = pd.read_csv(a.csv_path)
    d = describe_split(df, a.test_start, None, a.purge_hours)
    we = weather_end(df)
    lines = ["# Podział czasowy: trening i test", "",
             f"Test zaczyna się {a.test_start}. Trening kończy się {a.purge_hours} h wcześniej, żeby cel prognozy",
             "(do +72 h) nie sięgał w okres testowy. Test kończy się z ostatnią godziną, dla której jest pogoda.", "",
             "| Część | Od | Do | Wiersze | PM10 [%] | Pogoda [%] |", "|---|---|---|---|---|---|"]
    for k, n in (("train", "Trening"), ("test", "Test")):
        p = d[k]
        lines.append(f"| {n} | {p['od']} | {p['do']} | {p['wiersze']} | {p['pm10_pokrycie_proc']} | {p['pogoda_pokrycie_proc']} |")
    lines += ["", f"Koniec pokrycia pogody w danych: {we}.",
              "Wynik liczony na części „Trening” nie jest oceną modelu; podawać tylko wynik z części „Test”.", ""]
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
