"""Unlocked .xlsx copies read through the xlrd-like adapter in agro_collection (F86)."""
import glob
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from wxgrid.readers.agro_collection import _XlsxSheet
from wxgrid.readers.agro_sheets import parse_sheet

MUARA77 = Path("F:/temp/station/additional-sources/Data Stasiun/METKLIM/MUARA-77_nopassword.xlsx")
MRA_DUMP = "F:/temp/station/additional_recheck/unlocked/MRA73-94__muara-77.csv"


class _WS:
    """Minimal stand-in for an openpyxl worksheet."""
    title = "Sheet1"

    def __init__(self, rows):
        self._rows = rows

    def iter_rows(self, values_only=True):
        return iter(self._rows)


def test_adapter_matches_xlrd_conventions():
    sh = _XlsxSheet(_WS([("a", 1, None), (2.5, True)]))
    assert (sh.nrows, sh.ncols, sh.name) == (2, 3, "Sheet1")
    assert sh.cell_value(0, 1) == 1.0 and isinstance(sh.cell_value(0, 1), float)
    assert sh.cell_value(0, 2) == "" and sh.cell_value(1, 2) == ""
    assert sh.cell_value(1, 1) is True


@pytest.mark.skipif(not MUARA77.exists(), reason="source file not on this machine")
def test_muara77_parses_like_the_mra_compilation():
    import openpyxl
    ws = openpyxl.load_workbook(MUARA77, read_only=True, data_only=True)["Sheet1"]
    df, _ = parse_sheet(_XlsxSheet(ws), 0, year_hint=1977)
    assert df["date"].min() == pd.Timestamp("1977-01-01") and df["date"].max() == pd.Timestamp("1977-12-31")
    n = df.groupby("var")["value"].count()
    assert (n["RR"], n["TX"], n["TN"]) == (351, 364, 364)
    if glob.glob(MRA_DUMP):   # the 1977 sheet of MRA73-94, dumped by tools/unlock_dump_xls.ps1
        d = pd.read_csv(MRA_DUMP, header=None, dtype=str, keep_default_na=False).iloc[3:]
        doy = pd.to_numeric(d[1], errors="coerce").max() > 31   # day of year, else day of month
        mon, prev, ref = 0, 99, {}
        for _, r in d.iterrows():
            try:
                hd = int(float(r[1]))
            except ValueError:
                continue
            mon, prev = (mon + 1 if hd < prev else mon), hd
            try:
                dt = pd.Timestamp(1977, 1, 1) + pd.Timedelta(days=hd - 1) if doy else pd.Timestamp(1977, mon, hd)
                ref[dt] = float(r[13])
            except ValueError:
                pass
        rr = df[df["var"] == "RR"].set_index("date")["value"]
        common = rr.index.intersection(list(ref))
        assert len(common) == 351
        assert np.allclose(rr[common].values, [ref[k] for k in common])
