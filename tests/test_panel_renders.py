from pathlib import Path

import pytest

APP = Path(__file__).resolve().parents[1] / "app" / "app_extended_multi.py"


@pytest.mark.skipif(not (APP.parent.parent / "data" / "merged_hourly.csv").exists(), reason="brak danych do panelu")
def test_panel_renders_without_exceptions_and_has_wind_rose_tab():
    from streamlit.testing.v1 import AppTest

    at = AppTest.from_file(str(APP), default_timeout=180)
    at.run()
    assert not at.exception, [str(e.value)[:200] for e in at.exception]
    labels = [t.label for t in at.tabs]
    assert "Róża wiatrów" in labels
    assert "Dokładność prognozy" in labels
    texts = " ".join([c.value for c in at.caption] + [m.value for m in at.markdown])
    assert "Open-Meteo" not in texts            # nie uzywamy juz Open-Meteo (licencja niekomercyjna)


@pytest.mark.skipif(not (APP.parent.parent / "data" / "merged_hourly.csv").exists(), reason="brak danych do panelu")
def test_panel_rozdziela_dopasowanie_i_test():
    from streamlit.testing.v1 import AppTest

    at = AppTest.from_file(str(APP), default_timeout=180)
    at.run()
    assert not at.exception, [str(e.value)[:200] for e in at.exception]
    labels = [t.label for t in at.tabs]
    assert "Dopasowanie do historii" in labels
    assert "Test i prognoza (od 2026)" in labels
    assert "Rzeczywiste vs prognoza" not in labels
    # ostrzezenie, ze dopasowanie nie jest ocena, oraz metryki w obu zakladkach
    assert any("NIE jest ocena" in w.value for w in at.warning)
    names = [m.label for m in at.metric]
    assert any("dopasowanie" in n for n in names)
    assert any("okres testowy" in n for n in names)
