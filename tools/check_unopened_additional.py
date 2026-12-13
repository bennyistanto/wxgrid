"""The workbooks in additional-sources that the full recheck could not open (F56, F86): what they hold.

1. MUARA/MRA73-94.XLS (password-protected; unlocked copy dumped by tools/unlock_dump_xls.ps1 to
   F:/temp/station/additional_recheck/unlocked/MRA73-94__<sheet>.csv): parsed per year sheet (day-of-month blocks
   or day-of-year rows; columns found by the header names CH, Tmax, Tmin) and compared with agro:MUARA:RR in the
   release long table on the raw date (date_raw).
2. DATA IKLIM/CH_IND/CH INDO19 98.xls (xlrd IndexError without ragged rows) and its copy CHIN1998.XLS: the daily
   value rows of sheet 1998 against 1998.XLS, which the chind reader reads.
3. The three workbooks Excel could not open with the known password, saved by the user as unlocked .xlsx copies
   next to the originals (<name>_nopassword.xlsx):
   - Data Stasiun/METKLIM/MUARA-77: Sheet1 day-of-year CH, Tmax, Tmin against the 1977 sheet of MRA73-94 (part 1)
     and against agro:MUARA:RR in the release.
   - DATA IKLIM/CH_IND/CH99FORMAT: sheet HUJAN99 (station-month rows, R1..R31) against sheet CH 1999 of 1999.xls in
     CH_IND.zip, which the chind reader reads; matched on station number and month, 9999 read as missing.
   - Data Stasiun/GMD80-94: every cell of every sheet against Data Stasiun/GNGMEDAN/GMD80-94.XLS, which the
     agro reader reads.
Reads only. Usage: python tools/check_unopened_additional.py
"""
import glob
import sys
import zipfile

import numpy as np
import pandas as pd
import xlrd

sys.stdout.reconfigure(encoding="utf-8")
U = "F:/temp/station/additional_recheck/unlocked/"
E = "F:/temp/station/compiled/export/idn_rr_daily_1866_2025_long.csv.gz"


def num(x):
    try:
        return float(x)
    except ValueError:
        return np.nan


rows = []
for f in sorted(glob.glob(U + "MRA73-94__*.csv")):
    df = pd.read_csv(f, header=None, dtype=str, keep_default_na=False)
    head = [c.strip() for c in df.iloc[1]]
    ci = {k: head.index(k) for k in ("CH", "Tmax", "Tmin") if k in head}
    year = int(float(df.iloc[3, 0]))
    data = df.iloc[3:]
    hari = pd.to_numeric(data[1], errors="coerce")
    doy = hari.max() > 31
    mon, prev = 0, 99
    for (_, r), hd in zip(data.iterrows(), hari):
        if np.isnan(hd):
            continue
        hd = int(hd)
        if doy:
            dt = pd.Timestamp(year, 1, 1) + pd.Timedelta(days=hd - 1)
            if dt.year != year:
                continue
        else:
            if hd < prev:
                mon += 1
            prev = hd
            if mon > 12:
                break
            try:
                dt = pd.Timestamp(year, mon, hd)
            except ValueError:
                continue
        rows.append(dict(date=dt.strftime("%Y-%m-%d"), RR=num(r[ci["CH"]]),
                         TX=num(r[ci["Tmax"]]) if "Tmax" in ci else np.nan, TN=num(r[ci["Tmin"]]) if "Tmin" in ci else np.nan))
m = pd.DataFrame(rows).drop_duplicates("date")
L = pd.read_csv(E, usecols=["rr_mm", "date_raw", "series_id"])
b = L[L.series_id == "agro:MUARA:RR"].drop_duplicates("date_raw")
j = m.merge(b[["date_raw", "rr_mm"]], left_on="date", right_on="date_raw", how="left")
both = j.RR.notna() & j.rr_mm.notna()
only = j.RR.notna() & j.rr_mm.isna()
print(f"MRA73-94: {len(m)} days {m.date.min()} to {m.date.max()}; RR {int(m.RR.notna().sum())}, TX {int(m.TX.notna().sum())}, "
      f"TN {int(m.TN.notna().sum())}")
print(f"  shared RR days with agro:MUARA:RR (same raw date): {int(both.sum())}, equal {int((both & (j.RR == j.rr_mm)).sum())}")
print(f"  RR days absent from the release series: {int(only.sum())}, by year "
      f"{j[only].date.str[:4].value_counts().sort_index().to_dict()}")
y77 = m[m.date.str[:4] == "1977"]
print(f"  1977: RR {int(y77.RR.notna().sum())}, TX {int(y77.TX.notna().sum())}, TN {int(y77.TN.notna().sum())} days")

z = zipfile.ZipFile("F:/temp/station/additional-sources/DATA IKLIM/CH_IND.zip")


def value_rows(sh, start):
    out = []
    for r in range(sh.nrows):
        v = tuple(str(sh.cell_value(r, c)).strip() for c in range(start, min(start + 31, sh.row_len(r))))
        if sum(x != "" for x in v) >= 20:
            out.append(v)
    return out


ref = set(value_rows(xlrd.open_workbook(file_contents=z.read("1998.XLS"), ragged_rows=True).sheet_by_index(0), 4))
for name, data in (("CH INDO19 98.xls", z.read("CH INDO19 98.xls")), ("CHIN1998.XLS", z.read("CHIN1998.XLS"))):
    sh = xlrd.open_workbook(file_contents=data, ragged_rows=True, ignore_workbook_corruption=True).sheet_by_name("1998")
    va = value_rows(sh, 3)
    print(f"{name} sheet 1998: {len(va)} station-month value rows, {sum(v in ref for v in va)} identical to a row of 1998.XLS")


# 3. unlocked copies saved by the user
import openpyxl
import warnings
warnings.simplefilter("ignore")
A = "F:/temp/station/additional-sources/"


def norm(x):
    """Cell value as a comparable token: numbers rounded to 0.01, text stripped, empty as ''."""
    if x is None:
        return ""
    try:
        return round(float(x), 2)
    except (TypeError, ValueError):
        return str(x).strip()


# 3a. MUARA-77
ws = openpyxl.load_workbook(A + "Data Stasiun/METKLIM/MUARA-77_nopassword.xlsx", read_only=True, data_only=True)
nonempty = {w.title: sum(any(c is not None for c in r) for r in w.iter_rows(values_only=True)) for w in ws.worksheets}
r77 = list(ws["Sheet1"].iter_rows(values_only=True))
h = list(r77[1])
mu = []
for r in r77[2:]:
    if isinstance(r[1], (int, float)):
        dt = pd.Timestamp(1977, 1, 1) + pd.Timedelta(days=int(r[1]) - 1)
        mu.append(dict(date=dt.strftime("%Y-%m-%d"), RR=num(r[h.index("CH")]) if r[h.index("CH")] is not None else np.nan,
                       RRraw=r[h.index("CH")], TX=num(r[h.index("Tmax")]) if r[h.index("Tmax")] is not None else np.nan,
                       TN=num(r[h.index("Tmin")]) if r[h.index("Tmin")] is not None else np.nan))
mu = pd.DataFrame(mu)
print(f"\nMUARA-77: non-empty rows per sheet {nonempty}")
print(f"  Sheet1: {len(mu)} days {mu.date.min()} to {mu.date.max()}; RR numeric {int(mu.RR.notna().sum())}, "
      f"RR text codes {mu[mu.RR.isna()].RRraw.astype(str).value_counts().to_dict()}; TX {int(mu.TX.notna().sum())}, TN {int(mu.TN.notna().sum())}")
k = mu.merge(y77, on="date", suffixes=("", "_mra"), how="outer", indicator=True)
print(f"  vs MRA73-94 sheet 1977: dates in both {int((k._merge == 'both').sum())}, only MUARA-77 {int((k._merge == 'left_only').sum())}, "
      f"only MRA73-94 {int((k._merge == 'right_only').sum())}")
for v in ("RR", "TX", "TN"):
    bb = k[v].notna() & k[v + "_mra"].notna()
    print(f"    {v}: both valued {int(bb.sum())}, equal {int((bb & (k[v] == k[v + '_mra'])).sum())}, "
          f"valued here only {int((k[v].notna() & k[v + '_mra'].isna()).sum())}, valued in MRA only {int((k[v].isna() & k[v + '_mra'].notna()).sum())}")
rel77 = b[b.date_raw.astype(str).str[:4] == "1977"]
print(f"  agro:MUARA:RR in the release, raw dates in 1977: {len(rel77)}")

# 3b. CH99FORMAT
ws = openpyxl.load_workbook(A + "DATA IKLIM/CH_IND/CH99FORMAT_nopassword.xlsx", read_only=True, data_only=True)
nonempty = {w.title: sum(any(c is not None for c in r) for r in w.iter_rows(values_only=True)) for w in ws.worksheets}
rr = list(ws["HUJAN99"].iter_rows(values_only=True))
hh = list(rr[0])
d0 = hh.index("R1")


def day_vals(vals):
    out = []
    for x in vals:
        f = num(x) if x is not None else np.nan
        out.append(np.nan if f == 9999 else f)
    return out


fm = {}
for r in rr[1:]:
    if r[0] is None or r[3] is None:
        continue
    fm[(int(float(r[0])), int(float(r[3])))] = day_vals(r[d0:d0 + 31])
ref99 = xlrd.open_workbook(file_contents=z.read("1999.xls"), ragged_rows=True).sheet_by_name("CH 1999")
rh = [str(ref99.cell_value(0, c)).strip() for c in range(ref99.row_len(0))]
c0 = rh.index("R1")
rm = {}
for r in range(1, ref99.nrows):
    row = [ref99.cell_value(r, c) for c in range(ref99.row_len(r))]
    try:
        key = (int(float(row[rh.index("NO STA")])), int(float(row[rh.index("BULAN")])))
    except (ValueError, IndexError):
        continue
    rm[key] = day_vals([x if x != "" else None for x in (row[c0:c0 + 31] + [None] * 31)[:31]])
shared = set(fm) & set(rm)
nd = eq = here_only = ref_only = 0
for key in shared:
    for a_, b_ in zip(fm[key], rm[key]):
        if not np.isnan(a_) and not np.isnan(b_):
            nd += 1
            eq += a_ == b_
        elif not np.isnan(a_):
            here_only += 1
        elif not np.isnan(b_):
            ref_only += 1
valued = lambda m_, ks: sum(sum(not np.isnan(x) for x in m_[q]) for q in ks)
print(f"\nCH99FORMAT: non-empty rows per sheet {nonempty}")
print(f"  HUJAN99: {len(fm)} station-months ({len({q[0] for q in fm})} stations), valued days {valued(fm, fm)}; "
      f"1999.xls CH 1999: {len(rm)} station-months ({len({q[0] for q in rm})} stations), valued days {valued(rm, rm)}")
print(f"  station-months in both {len(shared)}, only CH99FORMAT {len(set(fm) - set(rm))} (valued days {valued(fm, set(fm) - set(rm))}), "
      f"only 1999.xls {len(set(rm) - set(fm))}")
print(f"  shared station-months: days valued in both {nd}, equal {eq}; valued only in CH99FORMAT {here_only}, only in 1999.xls {ref_only}")

# 3c. GMD80-94
wx = openpyxl.load_workbook(A + "Data Stasiun/GMD80-94_nopassword.xlsx", read_only=True, data_only=True)
wr = xlrd.open_workbook(A + "Data Stasiun/GNGMEDAN/GMD80-94.XLS")
print(f"\nGMD80-94: sheets unlocked {wx.sheetnames == wr.sheet_names()} same names ({len(wx.sheetnames)})")
tot = diff = 0
for name in wx.sheetnames:
    gx = [[norm(c) for c in r] for r in wx[name].iter_rows(values_only=True)]
    sr = wr.sheet_by_name(name)
    gr = [[norm(sr.cell_value(i, j)) if sr.cell_value(i, j) != "" else "" for j in range(sr.ncols)] for i in range(sr.nrows)]
    nr, nc = max(len(gx), len(gr)), max([len(r) for r in gx + gr] or [0])
    pad = lambda g: [(r + [""] * nc)[:nc] for r in g] + [[""] * nc] * (nr - len(g))
    gx, gr = pad(gx), pad(gr)
    cells = [(i, j) for i in range(nr) for j in range(nc) if gx[i][j] != "" or gr[i][j] != ""]
    bad = [(i, j) for i, j in cells if gx[i][j] != gr[i][j]]
    tot += len(cells)
    diff += len(bad)
    if bad:
        print(f"  {name}: {len(bad)} of {len(cells)} non-empty cells differ, first {[(i + 1, j + 1, gx[i][j], gr[i][j]) for i, j in bad[:3]]}")
print(f"  all sheets: {tot} non-empty cells, {diff} differ")
