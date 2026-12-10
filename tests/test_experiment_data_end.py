"""--data-end obcina dane, zeby wyniki z dokumentow dalo sie powtorzyc po dociagnieciu nowych pomiarow."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import experiment_direct_horizon as direct  # noqa: E402


def test_data_end_ogranicza_okres_testowy(tmp_path, monkeypatch):
    n = 24 * 60
    rng = np.random.default_rng(0)
    pd.DataFrame({
        "timestamp": pd.date_range("2025-12-01", periods=n, freq="h"),
        "PM10": rng.gamma(3, 5, n), "temperatura": rng.normal(0, 5, n), "predkosc_wiatru": rng.integers(0, 9, n),
        "wilgotnosc_wzgledna": rng.uniform(40, 99, n), "suma_opadu": 0.0, "cisnienie": 1013.0,
        "kierunek_wiatru": rng.integers(1, 360, n),
    }).to_csv(tmp_path / "m.csv", index=False)
    wynik = tmp_path / "w.csv"
    monkeypatch.setattr(sys, "argv", [
        "x", "--csv-path", str(tmp_path / "m.csv"), "--test-start", "2026-01-01", "--data-end", "2026-01-10 23:00",
        "--max-horizon", "2", "--step-hours", "24", "--n-estimators", "5", "--out", str(wynik)])
    direct.main()
    t = pd.read_csv(wynik)
    assert t["test_end"].max() <= "2026-01-10"
    assert t["n"].iloc[0] <= 10
