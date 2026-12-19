from pathlib import Path

import pytest

BATS = sorted(Path(__file__).resolve().parents[1].glob("*.bat"))


@pytest.mark.parametrize("bat", BATS, ids=lambda p: p.name)
def test_bat_is_ascii_crlf_without_bom(bat):
    raw = bat.read_bytes()
    # nie-ASCII (np. polskie litery) psuje parsowanie cmd przy chcp 65001
    assert all(b < 128 for b in raw), f"{bat.name}: znaki spoza ASCII"
    assert b"\n" not in raw.replace(b"\r\n", b""), f"{bat.name}: konce linii inne niz CRLF"
    assert b"\x07" not in raw, f"{bat.name}: znak BEL (pomylka \a w sciezce)"


def _lines(bat):
    return bat.read_text(encoding="ascii").splitlines()


@pytest.mark.parametrize("bat", BATS, ids=lambda p: p.name)
def test_trening_pm10_zawsze_z_granica_po_dacie(bat):
    """Kazdy skrypt uczacy pipeline PM10 musi podac --test-start (inaczej historia w panelu nie jest poza proba)."""
    for ln in _lines(bat):
        s = ln.strip()
        if s.upper().startswith("REM") or "train_pm10_rf.py" not in s or "echo" in s.lower().split("train_pm10_rf.py")[0]:
            continue
        if "--target PM2.5" in s:
            continue  # PM2.5 ma dane dopiero od 2026-02, patrz split_train_valid
        assert "--test-start" in s, f"{bat.name}: trening PM10 bez --test-start: {s[:120]}"


@pytest.mark.parametrize("bat", BATS, ids=lambda p: p.name)
def test_pm10_pred_latest_tylko_z_modelu_pipeline(bat):
    """pm10_pred_latest.csv ma powstawac z pm10_pipeline.pkl (uczony przed 2026), nie z pm10_rf.pkl uczonego na calosci."""
    for ln in _lines(bat):
        s = ln.strip()
        if s.upper().startswith("REM") or "pm10_pred_latest.csv" not in s:
            continue
        assert "pm10_rf.pkl" not in s, f"{bat.name}: pm10_pred_latest z pm10_rf.pkl: {s[:120]}"


def test_setup_scheduler_nadrabia_pominiete_uruchomienia():
    root = Path(__file__).resolve().parents[1]
    bat = (root / "setup_scheduler.bat").read_text(encoding="ascii")
    ps1 = (root / "setup_scheduler.ps1").read_bytes()
    assert "setup_scheduler.ps1" in bat
    assert all(b < 128 for b in ps1), "setup_scheduler.ps1: znaki spoza ASCII"
    txt = ps1.decode("ascii")
    for opt in ("-StartWhenAvailable", "-MultipleInstances IgnoreNew", "-AllowStartIfOnBatteries", "RepetitionInterval"):
        assert opt in txt, f"brak {opt} w setup_scheduler.ps1"


def test_pipeline_ma_blokade_jednej_kopii_i_zwalnia_ja():
    root = Path(__file__).resolve().parents[1]
    s = (root / "run_pipeline_scheduled.bat").read_text(encoding="ascii")
    assert 'mkdir "%LOCK%"' in s and s.count('rmdir "%LOCK%"') >= 2, "blokada musi byc zdejmowana na koncu i przy bledzie ensure_env"
    assert s.index('mkdir "%LOCK%"') < s.index("ensure_env.bat"), "blokada przed uruchomieniem czegokolwiek"
    assert "-45" in s, "brak czyszczenia przeterminowanej blokady"


def test_harmonogram_uruchamia_potok_bez_okna():
    root = Path(__file__).resolve().parents[1]
    vbs = (root / "run_hidden.vbs").read_bytes()
    assert all(b < 128 for b in vbs) and b"run_pipeline_scheduled.bat" in vbs and b", 0, True" in vbs
    assert "wscript.exe" in (root / "setup_scheduler.ps1").read_text(encoding="ascii")


def test_instalator_pobiera_modele_lfs():
    # ZIP z GitHuba nie zawiera zawartosci LFS, wiec instalator musi pobrac modele osobno
    from pathlib import Path
    txt = (Path(__file__).resolve().parent.parent / "Instaluj_SmogGuardAI.bat").read_text(encoding="utf-8")
    assert "pobierz_modele_lfs.ps1" in txt
    ps = (Path(__file__).resolve().parent.parent / "pobierz_modele_lfs.ps1").read_text(encoding="utf-8")
    assert "info/lfs/objects/batch" in ps and "SHA256" in ps
    for m in ("pm10_direct.pkl", "pm10_pipeline.pkl", "pm25_pipeline.pkl"):
        assert m in ps
