# -*- coding: utf-8 -*-
"""
experiment_blend.py - czy usrednienie starej i nowej metody daje lepsza prognoze?

Dla kazdego horyzontu waga starej metody (0..1) jest wybierana walidacja krzyzowa po miesiacach:
ustalamy ja na pozostalych miesiacach, a oceniamy na pominietym. Dzieki temu waga nie jest
dopasowana do danych, na ktorych liczymy blad.

Uzycie:
    py src/experiment_blend.py stara_raw.csv nowa_raw.csv --out mieszana_raw.csv
Potem: py src/compare_experiments.py nowa_raw.csv mieszana_raw.csv
"""
import argparse

import numpy as np
import pandas as pd

WAGI = np.linspace(0.0, 1.0, 21)


def blend(stara: pd.DataFrame, nowa: pd.DataFrame) -> pd.DataFrame:
    m = stara.merge(nowa[["origin", "h", "pred"]], on=["origin", "h"], suffixes=("_stara", "_nowa"))
    m["miesiac"] = pd.to_datetime(m["origin"]).dt.to_period("M")
    if m["miesiac"].nunique() < 2:
        raise ValueError("Potrzebny co najmniej drugi miesiac wspolnych danych")
    czesci = []
    for _, g in m.groupby("h"):
        for mies in g["miesiac"].unique():
            reszta, test = g[g["miesiac"] != mies], g[g["miesiac"] == mies]
            kandydaci = np.outer(WAGI, reszta["pred_stara"]) + np.outer(1 - WAGI, reszta["pred_nowa"])
            w = WAGI[np.argmin(np.abs(kandydaci - reszta["y_true"].to_numpy()).mean(axis=1))]
            czesci.append(test.assign(pred=w * test["pred_stara"] + (1 - w) * test["pred_nowa"]))
    out = pd.concat(czesci).sort_values(["h", "origin"])
    return out[["origin", "h", "y_true", "pred", "base"]].reset_index(drop=True)


def main():
    ap = argparse.ArgumentParser(description="Mieszanie starej i nowej metody prognozy")
    ap.add_argument("stara_raw")
    ap.add_argument("nowa_raw")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    blend(pd.read_csv(a.stara_raw, parse_dates=["origin"]),
          pd.read_csv(a.nowa_raw, parse_dates=["origin"])).to_csv(a.out, index=False)
    print(f"[OK] Zapisano {a.out}")


if __name__ == "__main__":
    main()
