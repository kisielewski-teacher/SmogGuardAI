# -*- coding: utf-8 -*-
"""
strefa_czasu.py — jeden zegar dla wszystkich danych: UTC+1 przez caly rok (czas "zimowy").

Dlaczego tak:
- archiwum GIOS (prawie cala historia PM10) jest podawane w UTC+1 przez caly rok,
- IMGW (archiwum i biezace API) podaje czas UTC,
- biezace API GIOS i zegar komputera podaja czas polski, latem UTC+2.
Staly UTC+1 nie ma tez dziur ani powtorzonych godzin przy zmianie czasu.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pandas as pd

CET = timezone(timedelta(hours=1))


def utc_na_cet(czasy: pd.Series) -> pd.Series:
    """Znaczniki czasu w UTC (bez strefy) -> UTC+1 (bez strefy)."""
    return czasy + pd.Timedelta(hours=1)


def teraz_cet(chwila: datetime | None = None) -> datetime:
    """Biezacy czas w UTC+1, bez strefy."""
    chwila = chwila or datetime.now(timezone.utc)
    return chwila.astimezone(CET).replace(tzinfo=None)
