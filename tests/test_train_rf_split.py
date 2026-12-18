"""train_pm10_rf: twardy podzial po dacie (--test-start) zamiast 'pierwsze 80% wierszy'."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import train_pm10_rf as t  # noqa: E402


def _df(n=24 * 400, start="2025-01-01"):
    idx = pd.date_range(start, periods=n, freq="h")
    return pd.DataFrame({"timestamp": idx, "PM10": np.arange(n, dtype=float)})


def test_bez_test_start_dziala_jak_dawniej():
    tr, va = t.split_train_valid(_df(), "timestamp", test_size=0.2, test_start=None)
    assert len(tr) == int(len(_df()) * 0.8) and len(va) == len(_df()) - len(tr)


def test_z_test_start_trening_tylko_przed_data():
    tr, va = t.split_train_valid(_df(), "timestamp", test_size=0.2, test_start="2026-01-01")
    assert tr["timestamp"].max() < pd.Timestamp("2026-01-01")
    assert va["timestamp"].min() == pd.Timestamp("2026-01-01")


def test_granica_nie_zalezy_od_ilosci_danych():
    # po dopisaniu nowych danych granica zostaje (przy 80% wierszy by sie przesuwala)
    a = t.split_train_valid(_df(24 * 400), "timestamp", 0.2, "2026-01-01")[0]["timestamp"].max()
    b = t.split_train_valid(_df(24 * 700), "timestamp", 0.2, "2026-01-01")[0]["timestamp"].max()
    assert a == b


def test_za_krotka_historia_przed_data_wraca_do_80_proc_z_ostrzezeniem(capsys):
    # np. PM2.5 ma dane dopiero od 2026-02: przed 2026-01-01 nie ma nic
    d = _df(24 * 100, start="2026-02-01")
    tr, va = t.split_train_valid(d, "timestamp", 0.2, "2026-01-01")
    assert len(tr) == int(len(d) * 0.8) and len(va) > 0
    assert "WARN" in capsys.readouterr().out


def test_raport_testu_poza_proba_powstaje_przy_treningu(tmp_path):
    """train() zapisuje logs/<prefix>_model_report.txt z wynikiem na tescie (od --test-start); panel go cytuje."""
    rng = np.random.default_rng(0)
    idx = pd.date_range("2025-06-01", "2026-03-01", freq="h")
    pm = 20 + 5 * np.sin(np.arange(len(idx)) / 24) + rng.normal(0, 1, len(idx))
    csv = tmp_path / "m.csv"
    pd.DataFrame({"timestamp": idx, "PM10": pm, "temperatura": 5.0}).to_csv(csv, index=False)
    out = tmp_path / "models" / "pm10_pipeline.pkl"
    t.train(str(csv), target="PM10", time_col="timestamp", n_estimators=10, test_start="2026-01-01",
            model_out=str(out), trees_to_print=0)
    rep = (tmp_path / "logs" / "pm10_model_report.txt").read_text(encoding="utf-8")
    assert "RMSE test poza próbą (od 2026-01-01)" in rep and "MAE" in rep
    tr, te = [int(x) for x in rep.split("wiersze trening/test:")[1].split()[0].split("/")]
    assert tr > 0 and te > 0 and tr + te <= len(idx)


def test_bez_daty_brak_raportu_poza_proba(tmp_path):
    idx = pd.date_range("2025-06-01", periods=24 * 60, freq="h")
    csv = tmp_path / "m.csv"
    pd.DataFrame({"timestamp": idx, "PM10": np.linspace(5, 30, len(idx)), "temperatura": 5.0}).to_csv(csv, index=False)
    t.train(str(csv), target="PM10", time_col="timestamp", n_estimators=5, model_out=str(tmp_path / "models" / "pm10_pipeline.pkl"),
            trees_to_print=0)
    assert not (tmp_path / "logs" / "pm10_model_report.txt").exists()
