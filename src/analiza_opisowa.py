# -*- coding: utf-8 -*-
"""
analiza_opisowa.py — jak PM10 w Slupsku zalezy od pogody (konkurs "Fizyka a Ekologia").

Czyta data/merged_hourly.csv i zapisuje do outputs/analiza/ wykresy PNG (300 dpi) oraz
tabele CSV z liczba obserwacji w kazdym przedziale.

Zasady liczenia (warto je podac w prezentacji):
- przedzialy z mniej niz 30 godzinami nie sa pokazywane (w CSV: pominiety=True, bez wartosci),
- cisza (0 m/s) nie ma kierunku, wiec nie wchodzi do rozy wiatrow,
- predkosc na granicy przedzialu nalezy do nizszego (4 m/s to "2–4"),
- temperatura na granicy nalezy do wyzszego (5 °C to "5…10"),
- sezon grzewczy: pazdziernik–marzec, letni: kwiecien–wrzesien.

Uzycie: py src/analiza_opisowa.py [--dane plik.csv] [--wyjscie katalog]
"""
from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

BASE = Path(__file__).resolve().parents[1]
MIN_N = 30
DPI = 300
KOLUMNY = ["timestamp", "PM10", "temperatura", "predkosc_wiatru", "kierunek_wiatru",
           "cisnienie", "wilgotnosc_wzgledna"]
SEKTORY = ["N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE",
           "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW"]
PREDKOSCI = ["0–2", "2–4", "4–6", "6–8", ">8"]
SEZONY = {"grzewczy": ("Sezon grzewczy (X–III)", "#2a78d6"),
          "letni": ("Sezon letni (IV–IX)", "#eb6834")}
MIESIACE = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI", "XII"]
PM = "PM10 (µg/m³)"
KOLOR = SEZONY["grzewczy"][1]


def wczytaj(sciezka) -> pd.DataFrame:
    df = pd.read_csv(sciezka, low_memory=False)
    brak = [k for k in KOLUMNY if k not in df.columns]
    if brak:
        raise ValueError(f"W pliku {sciezka} brakuje kolumn: {', '.join(brak)}")
    df = df[KOLUMNY].copy()
    df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce")
    for k in KOLUMNY[1:]:
        df[k] = pd.to_numeric(df[k], errors="coerce")
    # wartosci fizycznie niemozliwe traktujemy jak brak pomiaru
    df.loc[df["PM10"] < 0, "PM10"] = np.nan
    df.loc[df["predkosc_wiatru"] < 0, "predkosc_wiatru"] = np.nan
    df.loc[~df["kierunek_wiatru"].between(0, 360), "kierunek_wiatru"] = np.nan
    return df.dropna(subset=["timestamp"]).reset_index(drop=True)


def sektor_wiatru(kierunek: pd.Series) -> pd.Series:
    numer = ((kierunek + 11.25) % 360 // 22.5)
    return numer.map(lambda i: SEKTORY[int(i)], na_action="ignore")


def przedzial_predkosci(v: pd.Series) -> pd.Series:
    return pd.cut(v, [-np.inf, 2, 4, 6, 8, np.inf], labels=PREDKOSCI).astype(object)


def przedzial_temperatury(t: pd.Series) -> pd.Series:
    """Dolna granica przedzialu o szerokosci 5 °C."""
    return t // 5 * 5


def sezon(ts: pd.Series) -> pd.Series:
    return pd.Series(np.where(ts.dt.month.isin([10, 11, 12, 1, 2, 3]), "grzewczy", "letni"),
                     index=ts.index)


def statystyki(df: pd.DataFrame, by, porzadek) -> pd.DataFrame:
    """Liczba godzin, srednia i kwartyle PM10 w kazdym przedziale z `porzadek`."""
    nazwy = [by] if isinstance(by, str) else list(by)
    g = df.dropna(subset=["PM10"]).groupby(nazwy)["PM10"]
    t = pd.DataFrame({"n": g.size(), "srednia": g.mean(), "q1": g.quantile(0.25),
                      "mediana": g.median(), "q3": g.quantile(0.75)})
    indeks = (pd.Index(porzadek, name=nazwy[0]) if len(nazwy) == 1
              else pd.MultiIndex.from_tuples(porzadek, names=nazwy))
    t = t.reindex(indeks)
    t["n"] = t["n"].fillna(0).astype(int)
    t["pominiety"] = t["n"] < MIN_N
    t.loc[t["pominiety"], ["srednia", "q1", "mediana", "q3"]] = np.nan
    return t.reset_index()


def tabela_rozy(df: pd.DataFrame) -> pd.DataFrame:
    w = df[(df["predkosc_wiatru"] > 0) & df["kierunek_wiatru"].notna()]
    w = w.assign(sezon=sezon(w["timestamp"]), sektor=sektor_wiatru(w["kierunek_wiatru"]))
    return statystyki(w, ["sezon", "sektor"], [(s, k) for s in SEZONY for k in SEKTORY])


def tabela_temperatury(df: pd.DataFrame) -> pd.DataFrame:
    w = df.assign(od_C=przedzial_temperatury(df["temperatura"])).dropna(subset=["od_C"])
    granice = np.arange(w["od_C"].min(), w["od_C"].max() + 1, 5) if len(w) else [0]
    return statystyki(w, "od_C", [int(g) for g in granice])


def tabela_cisnienia(df: pd.DataFrame) -> pd.DataFrame:
    """Przedzialy co 10 hPa, osobno dla sezonow (zimowy wyz dziala inaczej niz letni)."""
    w = df.assign(sezon=sezon(df["timestamp"]), od_hPa=df["cisnienie"] // 10 * 10).dropna(subset=["od_hPa"])
    granice = np.arange(w["od_hPa"].min(), w["od_hPa"].max() + 1, 10) if len(w) else [1010]
    return statystyki(w, ["sezon", "od_hPa"], [(s, int(g)) for s in SEZONY for g in granice])


def etykieta_temp(od) -> str:
    return f"{int(od)}…{int(od) + 5}"


def _zapisz(fig, tabela, katalog: Path, nazwa: str, okres: str, uwaga: str = "") -> None:
    fig.text(0.01, 0.01, f"PM10: GIOŚ, Słupsk, ul. Kniaziewicza; pogoda: IMGW. Dane {okres}. "
             f"Pominięto przedziały z n < {MIN_N} godzin. {uwaga}", fontsize=7, color="#555555")
    fig.savefig(katalog / f"{nazwa}.png", dpi=DPI)
    plt.close(fig)
    tabela.to_csv(katalog / f"{nazwa}.csv", index=False, float_format="%.2f", encoding="utf-8-sig")


def _os(ax) -> None:
    ax.set_ylabel(PM)
    ax.set_ylim(bottom=0)
    ax.grid(axis="y", alpha=0.3)
    ax.set_axisbelow(True)
    ax.spines[["top", "right"]].set_visible(False)


def wykres_rozy(df, katalog, okres):
    t = tabela_rozy(df)
    fig, osie = plt.subplots(1, 2, figsize=(11, 6), subplot_kw={"projection": "polar"})
    gora = t["srednia"].max()
    gora = 1 if pd.isna(gora) else gora * 1.1
    katy = np.radians(np.arange(16) * 22.5)
    for ax, (klucz, (tytul, kolor)) in zip(osie, SEZONY.items()):
        w = t[t["sezon"] == klucz]
        ax.set_theta_zero_location("N")
        ax.set_theta_direction(-1)
        ax.bar(katy, w["srednia"].fillna(0).to_numpy(), width=np.radians(20), color=kolor)
        ax.set_xticks(katy, SEKTORY, fontsize=8)
        ax.set_ylim(0, gora)  # ta sama skala w obu sezonach
        ax.set_rlabel_position(292.5)
        ax.tick_params(axis="y", labelsize=8)
        for liczba in ax.get_yticklabels():  # biale tlo, zeby skala byla czytelna na slupkach
            liczba.set_bbox({"facecolor": "white", "edgecolor": "none", "alpha": 0.85, "pad": 1})
        ax.set_axisbelow(False)  # siatka i skala nad slupkami
        ax.grid(alpha=0.4)
        ax.set_title(tytul, pad=18)
    fig.suptitle("Średnie PM10 (µg/m³) w zależności od tego, skąd wieje wiatr")
    fig.subplots_adjust(left=0.05, right=0.95, top=0.82, bottom=0.1, wspace=0.3)
    _zapisz(fig, t, katalog, "01_roza_wiatrow", okres, "Bez godzin z ciszą (0 m/s).")


def wykres_kwartyli(t, etykiety, xlabel, tytul, katalog, nazwa, okres, uwaga=""):
    fig, ax = plt.subplots(figsize=(9, 5.5))
    x = np.arange(len(t))
    ax.vlines(x, t["q1"], t["q3"], color=KOLOR, alpha=0.35, lw=10,
              label="od 1. do 3. kwartyla (środkowe 50% godzin)")
    ax.plot(x, t["mediana"], "o", color=KOLOR, ms=9, label="mediana")
    ax.set_xticks(x, [f"{e}\nn={n}" for e, n in zip(etykiety, t["n"])], fontsize=8)
    ax.set_xlim(-0.6, len(t) - 0.4)
    ax.set_xlabel(xlabel)
    ax.set_title(tytul)
    _os(ax)
    if t["mediana"].notna().any():
        ax.legend(frameon=False)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    _zapisz(fig, t, katalog, nazwa, okres, uwaga)


def wykres_przebiegu(t, x, etykiety, xlabel, tytul, katalog, nazwa, okres, uwaga=""):
    fig, ax = plt.subplots(figsize=(9, 5))
    ax.plot(x, t["srednia"], "-o", color=KOLOR, lw=2, ms=6)
    ax.set_xticks(x, etykiety, fontsize=8)
    ax.set_xlabel(xlabel)
    ax.set_title(tytul)
    _os(ax)
    ax.set_ylabel(f"Średnie {PM}")
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    _zapisz(fig, t, katalog, nazwa, okres, uwaga)


def wykres_cisnienia(df, katalog, okres):
    t = tabela_cisnienia(df)
    fig, ax = plt.subplots(figsize=(9, 5.5))
    for przesuniecie, (klucz, (tytul, kolor)) in zip((-0.15, 0.15), SEZONY.items()):
        w = t[t["sezon"] == klucz]
        x = np.arange(len(w)) + przesuniecie
        ax.vlines(x, w["q1"], w["q3"], color=kolor, alpha=0.35, lw=8)
        ax.plot(x, w["mediana"], "o" if klucz == "grzewczy" else "s", color=kolor, ms=8,
                label=f"{tytul}: mediana i kwartyle")
    grzewczy, letni = t[t["sezon"] == "grzewczy"], t[t["sezon"] == "letni"]
    ax.set_xticks(np.arange(len(grzewczy)),
                  [f"{od}…{od + 10}\nn={a}\nn={b}" for od, a, b in
                   zip(grzewczy["od_hPa"], grzewczy["n"], letni["n"])], fontsize=8)
    ax.set_xlabel("Ciśnienie na poziomie morza (hPa); n: sezon grzewczy, pod nim letni")
    ax.set_title("PM10 a ciśnienie atmosferyczne")
    _os(ax)
    if t["mediana"].notna().any():
        ax.legend(frameon=False, loc="upper left")
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    _zapisz(fig, t, katalog, "06_pm10_cisnienie", okres)


def wykres_mapy(df, katalog, okres):
    temp = [int(v) for v in tabela_temperatury(df)["od_C"]]
    w = df.assign(od_C=przedzial_temperatury(df["temperatura"]),
                  predkosc=przedzial_predkosci(df["predkosc_wiatru"])).dropna(subset=["od_C", "predkosc"])
    t = statystyki(w, ["od_C", "predkosc"], [(a, b) for a in temp for b in PREDKOSCI])
    m = t["mediana"].to_numpy(dtype=float).reshape(len(temp), len(PREDKOSCI))
    n = t["n"].to_numpy().reshape(m.shape)

    fig, ax = plt.subplots(figsize=(8.5, 7.5))
    cmap = plt.get_cmap("Blues").with_extremes(bad="#eeeeee")
    gora = np.nanmax(m) if np.isfinite(m).any() else 1
    obraz = ax.imshow(np.ma.masked_invalid(m), cmap=cmap, vmin=0, vmax=gora,
                      origin="lower", aspect="auto")
    for i in range(len(temp)):
        for j in range(len(PREDKOSCI)):
            if np.isfinite(m[i, j]):
                ax.text(j, i, f"{m[i, j]:.0f}\nn={n[i, j]}", ha="center", va="center", fontsize=7,
                        color="white" if m[i, j] > 0.6 * gora else "black")
    ax.set_xticks(range(len(PREDKOSCI)), PREDKOSCI)
    ax.set_yticks(range(len(temp)), [etykieta_temp(v) for v in temp])
    ax.set_xlabel("Prędkość wiatru (m/s)")
    ax.set_ylabel("Temperatura (°C)")
    ax.set_title("Mediana PM10 w zależności od wiatru i temperatury\n(szare pola: za mało danych)")
    fig.colorbar(obraz, ax=ax, label=f"Mediana {PM}")
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    _zapisz(fig, t, katalog, "05_mapa_cieplna", okres)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Analiza opisowa PM10 (wykresy i tabele).")
    ap.add_argument("--dane", default=str(BASE / "data" / "merged_hourly.csv"))
    ap.add_argument("--wyjscie", default=str(BASE / "outputs" / "analiza"))
    a = ap.parse_args(argv)

    df = wczytaj(a.dane)
    katalog = Path(a.wyjscie)
    katalog.mkdir(parents=True, exist_ok=True)
    zakres = df.loc[df["PM10"].notna(), "timestamp"]
    okres = f"{zakres.min():%d.%m.%Y}–{zakres.max():%d.%m.%Y}" if len(zakres) else "(brak)"

    wykres_rozy(df, katalog, okres)

    predkosc = statystyki(df.assign(predkosc=przedzial_predkosci(df["predkosc_wiatru"])),
                          "predkosc", PREDKOSCI)
    wykres_kwartyli(predkosc, PREDKOSCI, "Prędkość wiatru (m/s)", "PM10 a prędkość wiatru",
                    katalog, "02_pm10_predkosc_wiatru", okres, "Granica należy do niższego przedziału.")

    temp = tabela_temperatury(df)
    wykres_kwartyli(temp, [etykieta_temp(v) for v in temp["od_C"]], "Temperatura (°C)",
                    "PM10 a temperatura powietrza", katalog, "03_pm10_temperatura", okres)

    dobowy = statystyki(df.assign(godzina=df["timestamp"].dt.hour), "godzina", list(range(24)))
    wykres_przebiegu(dobowy, np.arange(24), list(range(24)), "Godzina doby (czas zimowy, UTC+1, przez cały rok)",
                     "Przebieg dobowy PM10", katalog, "04a_przebieg_dobowy", okres)

    roczny = statystyki(df.assign(miesiac=df["timestamp"].dt.month), "miesiac", list(range(1, 13)))
    wykres_przebiegu(roczny, np.arange(1, 13), MIESIACE, "Miesiąc", "Przebieg roczny PM10",
                     katalog, "04b_przebieg_roczny", okres)

    wykres_mapy(df, katalog, okres)
    wykres_cisnienia(df, katalog, okres)
    print(f"[OK] Wykresy i tabele zapisane w {katalog}")


if __name__ == "__main__":
    main()
