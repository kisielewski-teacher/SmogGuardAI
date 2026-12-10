"""Testy analizy opisowej (src/analiza_opisowa.py). Pracuja tylko na danych w tmp_path."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import analiza_opisowa as ao  # noqa: E402

PLIKI = [
    "01_roza_wiatrow",
    "02_pm10_predkosc_wiatru",
    "03_pm10_temperatura",
    "04a_przebieg_dobowy",
    "04b_przebieg_roczny",
    "05_mapa_cieplna",
    "06_pm10_cisnienie",
]


def dane(n=24 * 800, seed=1):
    rng = np.random.default_rng(seed)
    return pd.DataFrame({
        "timestamp": pd.date_range("2022-01-01", periods=n, freq="h"),
        "PM10": rng.gamma(3.0, 6.0, n),
        "temperatura": rng.uniform(-15, 32, n),
        "predkosc_wiatru": rng.integers(0, 14, n).astype(float),
        "kierunek_wiatru": rng.integers(1, 361, n).astype(float),
        "cisnienie": rng.normal(1013, 10, n),
        "wilgotnosc_wzgledna": rng.uniform(30, 100, n),
    })


def zapisz(df, tmp_path):
    p = tmp_path / "merged.csv"
    df.to_csv(p, index=False)
    return p


@pytest.mark.parametrize("kierunek, sektor", [
    (360, "N"), (1, "N"), (11, "N"), (11.25, "NNE"), (22.5, "NNE"), (90, "E"),
    (180, "S"), (270, "W"), (348, "NNW"), (348.75, "N"),
])
def test_sektor_wiatru_16(kierunek, sektor):
    assert ao.sektor_wiatru(pd.Series([kierunek], dtype=float)).iloc[0] == sektor


@pytest.mark.parametrize("v, etykieta", [
    (0, "0–2"), (2, "0–2"), (3, "2–4"), (4, "2–4"), (6, "4–6"), (8, "6–8"), (9, ">8"), (22, ">8"),
])
def test_przedzial_predkosci_granica_nalezy_do_nizszego(v, etykieta):
    assert ao.przedzial_predkosci(pd.Series([v], dtype=float)).iloc[0] == etykieta


def test_przedzial_temperatury_co_5_stopni():
    s = pd.Series([-16.2, -5.0, -0.1, 0.0, 4.9, 5.0, np.nan])
    wynik = ao.przedzial_temperatury(s)
    assert list(wynik[:6]) == [-20, -5, -5, 0, 0, 5]
    assert pd.isna(wynik.iloc[6])


def test_sezon_grzewczy_od_pazdziernika_do_marca():
    ts = pd.Series(pd.to_datetime([f"2025-{m:02d}-15" for m in range(1, 13)]))
    grzewcze = [m for m, s in zip(range(1, 13), ao.sezon(ts)) if s == "grzewczy"]
    assert grzewcze == [1, 2, 3, 10, 11, 12]


def test_statystyki_prog_30_obserwacji():
    df = pd.DataFrame({"k": ["a"] * 30 + ["b"] * 29, "PM10": list(range(30)) + list(range(29))})
    t = ao.statystyki(df, "k", ["a", "b", "c"]).set_index("k")
    assert t.loc["a", "n"] == 30 and t.loc["a", "mediana"] == 14.5
    assert t.loc["a", "q1"] <= t.loc["a", "mediana"] <= t.loc["a", "q3"]
    assert t.loc["b", "n"] == 29 and t.loc["c", "n"] == 0
    assert t.loc[["b", "c"], ["srednia", "q1", "mediana", "q3"]].isna().all().all()
    assert list(t["pominiety"]) == [False, True, True]


def test_statystyki_nie_licza_brakow_pm10():
    df = pd.DataFrame({"k": ["a"] * 40, "PM10": [1.0] * 29 + [np.nan] * 11})
    t = ao.statystyki(df, "k", ["a"])
    assert t.loc[0, "n"] == 29 and t.loc[0, "pominiety"]


def test_wczytaj_czysci_uszkodzone_wartosci(tmp_path):
    df = dane(6).astype(object)
    df.loc[0, "PM10"] = -5
    df.loc[1, "PM10"] = "blad"
    df.loc[2, "predkosc_wiatru"] = -1
    df.loc[3, "kierunek_wiatru"] = 999
    df.loc[4, "timestamp"] = "nie data"
    out = ao.wczytaj(zapisz(df, tmp_path))
    assert len(out) == 5
    assert out["PM10"].isna().sum() == 2
    assert out["predkosc_wiatru"].isna().sum() == 1
    assert out["kierunek_wiatru"].isna().sum() == 1


def test_wczytaj_brak_kolumny_mowi_ktorej(tmp_path):
    with pytest.raises(ValueError, match="kierunek_wiatru"):
        ao.wczytaj(zapisz(dane(5).drop(columns="kierunek_wiatru"), tmp_path))


def test_cisza_nie_jest_liczona_jako_polnoc():
    df = dane(200)
    df["predkosc_wiatru"] = 0.0
    df["kierunek_wiatru"] = 0.0
    assert ao.tabela_rozy(df)["n"].sum() == 0


def test_main_tworzy_wykresy_i_tabele(tmp_path):
    wyj = tmp_path / "analiza"
    ao.main(["--dane", str(zapisz(dane(), tmp_path)), "--wyjscie", str(wyj)])
    for nazwa in PLIKI:
        png = (wyj / f"{nazwa}.png").read_bytes()
        assert png[:8] == b"\x89PNG\r\n\x1a\n"
        # chunk pHYs: 300 dpi = 11811 pikseli na metr
        i = png.index(b"pHYs")
        assert int.from_bytes(png[i + 4:i + 8], "big") == 11811
        tabela = pd.read_csv(wyj / f"{nazwa}.csv")
        assert {"n", "pominiety"} <= set(tabela.columns)
    assert len(pd.read_csv(wyj / "01_roza_wiatrow.csv")) == 32
    assert len(pd.read_csv(wyj / "04a_przebieg_dobowy.csv")) == 24
    assert len(pd.read_csv(wyj / "04b_przebieg_roczny.csv")) == 12


def test_main_przy_zbyt_malej_liczbie_danych_nie_pada(tmp_path):
    wyj = tmp_path / "analiza"
    ao.main(["--dane", str(zapisz(dane(10), tmp_path)), "--wyjscie", str(wyj)])
    for nazwa in PLIKI:
        assert (wyj / f"{nazwa}.png").exists()
        assert pd.read_csv(wyj / f"{nazwa}.csv")["pominiety"].all()


def test_tabela_cisnienia_osobno_dla_sezonow():
    df = pd.DataFrame({
        "timestamp": pd.to_datetime(["2025-01-10"] * 30 + ["2025-07-10"] * 30),
        "PM10": [20.0] * 30 + [10.0] * 30,
        "cisnienie": [1029.9] * 30 + [1030.0] * 30,
    })
    t = ao.tabela_cisnienia(df).set_index(["sezon", "od_hPa"])
    assert t.loc[("grzewczy", 1020), "mediana"] == 20.0
    assert t.loc[("letni", 1030), "mediana"] == 10.0
    assert t.loc[("grzewczy", 1030), "n"] == 0 and t.loc[("grzewczy", 1030), "pominiety"]


def test_tabela_cisnienia_bez_pomiarow_nie_pada():
    df = pd.DataFrame({"timestamp": pd.to_datetime(["2025-01-10"]), "PM10": [1.0], "cisnienie": [np.nan]})
    assert ao.tabela_cisnienia(df)["pominiety"].all()
