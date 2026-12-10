"""Mieszanie starej i nowej metody: wagi wybierane poza ocenianym miesiacem."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import experiment_blend as eb  # noqa: E402


def surowe(pred, miesiace=(1, 2, 3), h=24):
    origin = [pd.Timestamp(2026, m, d) for m in miesiace for d in range(1, 11)]
    return pd.DataFrame({"origin": origin, "h": h, "y_true": 10.0, "pred": pred, "base": 0.0})


def test_lepsza_metoda_dostaje_cala_wage():
    wynik = eb.blend(surowe(10.0), surowe(20.0))  # stara trafia, nowa myli sie o 10
    assert np.allclose(wynik["pred"], 10.0) and len(wynik) == 30


def test_bledy_w_przeciwne_strony_daja_srednia():
    wynik = eb.blend(surowe(8.0), surowe(12.0))
    assert np.allclose(wynik["pred"], 10.0)


def test_waga_miesiaca_nie_zalezy_od_jego_wlasnych_danych():
    stara, nowa = surowe(10.0), surowe(20.0)
    stycz = stara["origin"].dt.month == 1
    stara.loc[stycz, "pred"], nowa.loc[stycz, "pred"] = 20.0, 10.0  # w styczniu odwrotnie
    wynik = eb.blend(stara, nowa)
    # waga dla stycznia wybrana na lutym i marcu (tam dobra jest "stara"), wiec bierze stara
    assert np.allclose(wynik.loc[wynik["origin"].dt.month == 1, "pred"], 20.0)


def test_tylko_wspolne_punkty_i_za_malo_miesiecy():
    assert len(eb.blend(surowe(1.0), surowe(2.0, (2, 3, 4)))) == 20
    with pytest.raises(ValueError, match="miesiac"):
        eb.blend(surowe(1.0, (1,)), surowe(2.0, (1,)))
