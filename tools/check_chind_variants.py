"""CH_IND workbooks that the chind reader does not read (they are not the 19xx/20xx year files): is their daily
content already in the year files? (F86 follow-up, file by file.)

Reference: every station-month row of the year files in DATA IKLIM/CH_IND.zip that the chind reader reads
(config year_pattern). Each row gives the signature of its first 28 day values (rounded to 0.1 mm, 9999 and text
as missing). For every row of a variant workbook with at least 28 numeric cells, the 28-value windows starting at
each of its first 8 number-or-code cells (contiguous, blanks kept) are looked up in the reference. Rows with fewer than 3 non-zero values in the
window (dry or empty months) cannot be told apart and are counted separately.
Second pass, value by value: sheets with a station-month header (an id column NO STA / NOSTA / No. Sta / NOMOR /
NS, TAHUN, BULAN, and day columns R1..R31, TGL 1..31 or 1..31) are read into (WMO, date) -> value, the id mapped as
the chind reader does (WMO = id if >= 96000, else 96000 + id), and compared with the year files read the same way.
Third pass, against the release (any source): the monthly forms ("JANUARI 1996" title, then rows NO / NO STN / name
/ day 1..31 under a day-number header row) and the day x station matrices ("hujan-harian", Excel dates down, WMO across)
are parsed too, and every (WMO, date) value with no value in the release long table at the site carrying that WMO
is counted as new.
Reads only. Usage: python tools/check_chind_variants.py
"""
import re
import sys
import zipfile

import xlrd

sys.stdout.reconfigure(encoding="utf-8")
Z = zipfile.ZipFile("F:/temp/station/additional-sources/DATA IKLIM/CH_IND.zip")
YEAR = re.compile(r"^(19|20)\d\d\.xls$", re.I)
VARIANTS = ["Aest0210.xls", "AST0210.XLS", "CH 1996.xls", "CH 1996a.xls", "CH 1996F.xls", "CH IND91OKE.xls",
            "CH1992OKE.xls", "CH1993 OKE.xls", "CH1995.XLS", "ch2000B.xls", "CH2000F.XLS", "CH90P.XLS", "CHin 2001.xls",
            "CHIND1993.xls", "CHIND1993A.xls", "CHTH1994 oke.xls", "data CH.xls", "Form0210.xls", "HUJAN 1999.xls",
            "Hujan Probolinggo 1994-2004.xls", "HUJAN90.XLS", "Hujan97 bb.xls", "hujan_jakarta.xls",
            "kompilasi_hujan1990-2001.xls", "Sumbar.xls", "CH INDO19 98.xls", "CHIN1998.XLS"]


def val(x):
    if isinstance(x, float):
        return None if x >= 9999 or x < 0 else round(x, 1)
    try:
        f = float(str(x).strip())
        return None if f >= 9999 or f < 0 else round(f, 1)
    except ValueError:
        return None


def rows(data):
    wb = xlrd.open_workbook(file_contents=data, ragged_rows=True, ignore_workbook_corruption=True)
    for sh in wb.sheets():
        for r in range(sh.nrows):
            yield sh.name, [sh.cell_value(r, c) for c in range(sh.row_len(r))]


def windows(cells, n_start=8):
    # positions of cells that look like day values or missing codes (numbers, 9999, short text)
    idx = [i for i, x in enumerate(cells) if isinstance(x, float) or (isinstance(x, str) and 0 < len(x.strip()) <= 4)]
    for s in idx[:n_start]:          # contiguous 28 cells from each candidate start (blank cells stay in place)
        if s + 28 <= len(cells):
            yield tuple(val(x) for x in cells[s:s + 28])


ref = set()
year_files = [n for n in Z.namelist() if YEAR.match(n.split("/")[-1])]
for n in year_files:
    data = Z.read(n)
    wb = xlrd.open_workbook(file_contents=data, ragged_rows=True)
    for sh in wb.sheets():
        hdr = None
        for r in range(sh.nrows):
            cells = [str(sh.cell_value(r, c)).strip().upper() for c in range(sh.row_len(r))]
            if "R1" in cells:
                hdr = cells.index("R1")
                continue
            if hdr is not None and sh.row_len(r) >= hdr + 28:
                ref.add(tuple(val(sh.cell_value(r, c)) for c in range(hdr, hdr + 28)))
print(f"reference: {len(year_files)} year files, {len(ref)} distinct station-month signatures")

for name in VARIANTS:
    try:
        data = Z.read(name)
    except KeyError:
        print(f"{name}: not in the zip")
        continue
    n = hit = low = 0
    miss_sheets = {}
    for sn, cells in rows(data):
        if sum(isinstance(x, float) for x in cells) < 28:
            continue
        ws = list(windows(cells))
        if not ws:
            continue
        good = [w for w in ws if sum(1 for v in w if v) >= 3]
        if not good:
            low += 1
            continue
        n += 1
        if any(w in ref for w in good):
            hit += 1
        else:
            miss_sheets[sn] = miss_sheets.get(sn, 0) + 1
    share = f"{hit / n:.1%}" if n else "-"
    print(f"{name}: {n} value rows, {hit} found in the year files ({share}); {low} dry/empty rows; "
          f"not found by sheet {miss_sheets}")


# ---- second pass: value by value ----
import pandas as pd

# short ids of the eastern stations (WMO 97xxx), measured: names in the 1994-2001 year files (Manado 14, Kendari 146,
# Ambon 724, ...) and the full numbers the 1990-1993 files write for the same names
EAST = {8, 12, 14, 16, 28, 48, 72, 86, 96, 120, 126, 146, 180, 182, 184, 192, 230, 240, 260, 270, 300, 310, 320, 340, 372,
        374, 378, 380, 385, 388, 390, 395, 406, 430, 460, 502, 530, 560, 570, 580, 600, 630, 682, 686, 690, 692, 698, 700,
        722, 724, 748, 760, 777, 780, 790, 796, 810, 876, 900, 980}
wmo_of = lambda i: i if i >= 96000 else (97000 + i if i in EAST else 96000 + i)
MON = {"JAN": 1, "PEB": 2, "FEB": 2, "MAR": 3, "APR": 4, "MEI": 5, "MAY": 5, "JUN": 6, "JUL": 7, "AGU": 8, "AGT": 8,
       "AGS": 8, "AUG": 8, "SEP": 9, "OKT": 10, "OCT": 10, "NOP": 11, "NOV": 11, "DES": 12, "DEC": 12}
norm = lambda x: re.sub(r"[\s.]", "", str(x)).upper()


def as_int(x):
    try:
        return int(float(str(x).strip()))
    except ValueError:
        return None


def sheet_values(sh):
    """(wmo, date) -> value for one sheet with a station-month header, else None."""
    for h in range(min(sh.nrows, 15)):
        cells = [norm(sh.cell_value(h, c)) for c in range(sh.row_len(h))]
        day = {}
        for c, x in enumerate(cells):
            m = re.fullmatch(r"(R|TGL)?(\d{1,2})", x)
            if m and 1 <= int(m.group(2)) <= 31 and int(m.group(2)) not in day:
                day[int(m.group(2))] = c
        idc = next((cells.index(k) for k in ("NOSTA", "NOMOR", "NS") if k in cells), None)
        if len(day) >= 28 and idc is not None and "TAHUN" in cells and "BULAN" in cells:
            yc, mc = cells.index("TAHUN"), cells.index("BULAN")
            break
    else:
        return None
    out = {}
    for r in range(h + 1, sh.nrows):
        row = [sh.cell_value(r, c) for c in range(sh.row_len(r))]
        get = lambda c: row[c] if c < len(row) else ""
        i, y = as_int(get(idc)), as_int(get(yc))
        mo = as_int(get(mc)) or MON.get(norm(get(mc))[:3])
        if not (i and y and mo) or not 1 <= mo <= 12:
            continue
        w = wmo_of(i)
        y = (2000 + y if y < 50 else 1900 + y) if y < 100 else y
        for d, c in day.items():
            v = val(get(c))
            if v is None:
                continue
            try:
                out[(w, pd.Timestamp(y, mo, d))] = v
            except ValueError:
                pass
    return out


refv = {}
for n in year_files:
    for sh in xlrd.open_workbook(file_contents=Z.read(n), ragged_rows=True).sheets():
        refv.update(sheet_values(sh) or {})
print(f"\nvalue pass: year files give {len(refv)} (WMO, date) values")
for name in VARIANTS:
    data = Z.read(name)
    wb = xlrd.open_workbook(file_contents=data, ragged_rows=True, ignore_workbook_corruption=True)
    parts = []
    for sh in wb.sheets():
        v = sheet_values(sh)
        if v is None:
            if sh.nrows:
                parts.append(f"{sh.name}: no station-month header")
            continue
        shared = [k for k in v if k in refv]
        eq = sum(abs(v[k] - refv[k]) < 0.05 for k in shared)
        new = [k for k in v if k not in refv]
        ys = sorted({k[1].year for k in new})
        parts.append(f"{sh.name}: {len(v)} values, shared {len(shared)}, equal {eq / len(shared):.1%}" if shared else
                     f"{sh.name}: {len(v)} values, shared 0")
        parts[-1] += f", not in year files {len(new)} at {len({k[0] for k in new})} WMO, years {ys[:6]}"
    print(f"{name}: " + "; ".join(parts))


# ---- third pass: forms and matrices, against the release ----
MONTHS = "JANUARI PEBRUARI FEBRUARI MARET APRIL MEI JUNI JULI AGUSTUS SEPTEMBER OKTOBER NOPEMBER NOVEMBER DESEMBER".split()
MNUM = {m: MON[m[:3]] for m in MONTHS}
ROMAN = {"I": 1, "II": 2, "III": 3, "IV": 4, "V": 5, "VI": 6, "VII": 7, "VIII": 8, "IX": 9, "X": 10, "XI": 11, "XII": 12}


def form_values(sh, datemode):
    out, ym, dcols = {}, None, None
    for r in range(sh.nrows):
        row = [sh.cell_value(r, c) for c in range(sh.row_len(r))]
        txt = [str(x).strip().upper().replace("O", "0") if re.search(r"\d", str(x)) else str(x).strip().upper() for x in row]
        for t in txt:
            m = re.search(r"(" + "|".join(MONTHS) + r")\s*(\d{4})", t.replace("2OO", "200"))
            m2 = re.fullmatch(r"(XII|XI|X|IX|VIII|VII|VI|V|IV|III|II|I)\s+(\d{4})", t)
            if m:
                ym = (int(m.group(2)), MNUM[m.group(1)])
            elif m2:
                ym = (int(m2.group(2)), ROMAN[m2.group(1)])
        nums = [(c, x) for c, x in enumerate(row) if isinstance(x, float)]
        seq = [c for c, x in nums if x == int(x) and 1 <= x <= 31]
        if len(seq) >= 28 and all(row[seq[i]] == i + 1 for i in range(28)):
            dcols = {int(row[c]): c for c in seq}
            continue
        if ym is None or dcols is None:
            continue
        first = min(dcols.values())
        ids = [x for x in row[:first] if isinstance(x, float)]
        if len(ids) < 2:
            continue
        w = wmo_of(int(ids[1]))
        for d, c in dcols.items():
            v = val(row[c]) if c < len(row) else None
            if v is None:
                continue
            try:
                out[(w, pd.Timestamp(ym[0], ym[1], d))] = v
            except ValueError:
                pass
    return out


def matrix_values(sh, datemode):
    if sh.nrows < 3 or sh.row_len(1) < 2 or str(sh.cell_value(1, 0)).strip().upper() != "TGL.":
        return {}
    wm = {c: int(sh.cell_value(1, c)) for c in range(1, sh.row_len(1)) if isinstance(sh.cell_value(1, c), float)}
    out = {}
    for r in range(2, sh.nrows):
        d = sh.cell_value(r, 0)
        if not isinstance(d, float):
            continue
        dt = pd.Timestamp(xlrd.xldate_as_datetime(d, datemode))
        for c, w in wm.items():
            v = val(sh.cell_value(r, c)) if c < sh.row_len(r) else None
            if v is not None:
                out[(w, dt)] = v
    return out


S = pd.read_csv("F:/temp/station/compiled/export/idn_rr_daily_1866_2025_sites.csv", dtype={"wmo_id": str})
S = S[S.wmo_id.notna()].assign(wmo=lambda d: d.wmo_id.str.replace(r"\.0$", "", regex=True).astype(int))
site_of = dict(zip(S.wmo, S.site_id))
L = pd.read_csv("F:/temp/station/compiled/export/idn_rr_daily_1866_2025_long.csv.gz", usecols=["site_id", "date", "rr_mm"])
L = L[L.site_id.isin(S.site_id) & L.date.between("1989-12-01", "2002-12-31") & L.rr_mm.notna()]
have = set(zip(L.site_id, pd.to_datetime(L.date)))
print(f"\nagainst the release: {len(site_of)} WMO-carrying sites, {len(have)} site-days 1990-2002")
grand = {}
for name in VARIANTS:
    wb = xlrd.open_workbook(file_contents=Z.read(name), ragged_rows=True, ignore_workbook_corruption=True)
    vals = {}
    for sh in wb.sheets():
        for f in (sheet_values, form_values, matrix_values):
            v = f(sh) if f is sheet_values else f(sh, wb.datemode)
            if v:
                vals.update(v)
                break
    if not vals:
        print(f"{name}: no station-day values found by any layout")
        continue
    new = {k: v for k, v in vals.items() if (site_of.get(k[0]), k[1]) not in have}
    nosite = sum(1 for k in new if k[0] not in site_of)
    yrs = pd.Series([k[1].year for k in new]).value_counts().sort_index().to_dict() if new else {}
    print(f"{name}: {len(vals)} station-day values, {len({k[0] for k in vals})} WMO, years "
          f"{min(k[1].year for k in vals)}-{max(k[1].year for k in vals)}; not in the release {len(new)} "
          f"(at WMO without a release site {nosite}); by year {yrs}")
    grand.update(new)
print(f"all variants together: {len(grand)} distinct (WMO, date) values not in the release, "
      f"{sum(1 for k in grand if k[0] not in site_of)} of them at WMO without a site; "
      f"non-8888 {sum(1 for v in grand.values() if v != 8888)}")
