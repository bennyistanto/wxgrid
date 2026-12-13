"""Inventory of the unread sources of non-rainfall daily station data (F81, plan docs/other-variables.md).

For each source: Indonesian stations, elements, period, and how many station-days would be new, i.e. fall on a
day where the build's merged series at the same site (matched by WMO number) has no value for that element.
Sources:
  SACA&D 2013 blends   F:/temp/station/sacad_bigc/SACA_blend_{tg,tn,tx}.zip (daily TG, TN, TX)
  SACA&D custom blends F:/temp/station/sacad_bigc/SACA_blended_custom_*.zip (elements listed from member names)
  SYNOP sheets         .../DATA IKLIM/CH_IND/synop96xxx.xls (sub-daily reports; a day counts if any temperature)
  CMSS                 CMSSData.mdb, decoded SYNOP (exported by tools/export_mdb_query.ps1 to
                       F:/temp/station/other_vars/cmss_*.csv); a day counts if any air temperature is reported
                       (max / min air temperature are never filled)
  FDRS                 DATA_FDRS mdb, noon (12 LST) weather for the fire-danger index (fdrs_*.csv); interpolated
                       values counted separately (TEMP_INTP_CODE)
  Baranangsiang        .../DATA IKLIM/rini/Data Stasiun Klimatologi Baranangsiang.xls (daily TX, TN, fixed-hour T and RH)
  PU SIHKA             climatology publications listed in the 2026-11-25 catalogue (not downloaded)
Reads only. Usage: python tools/inventory_other_sources.py
"""
import glob
import json
import math
import re
import sys
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import pandas as pd
import xlrd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from wxgrid.readers.sacad_zip import _data, _meta  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")
C = "F:/temp/station/compiled/"
A = "F:/temp/station/additional-sources/"
O = "F:/temp/station/other_vars/"

st = pd.read_csv(C + "stations.csv.gz", dtype={"wmo_id": str})
st["wmo"] = pd.to_numeric(st.wmo_id, errors="coerce")
wmo_site = st.dropna(subset=["wmo"]).groupby("wmo").site_id.agg(lambda s: s.mode().iloc[0]).to_dict()


def merged_days(var):
    m = pd.read_csv(C + f"merged_{var}.csv.gz", usecols=["site_id", "date", "value"])
    m = m.dropna(subset=["value"])
    return m.groupby("site_id").date.apply(set).to_dict()


MD = {v: merged_days(v) for v in ("TG", "TN", "TX", "HU")}
rows = []


def add(source, element, station, wmo, days, note="", site=None):
    days = set(days)
    if not days:
        return
    if site is None and wmo is not None and not (isinstance(wmo, float) and math.isnan(wmo)):
        site = wmo_site.get(wmo)
    have = MD.get(element, {}).get(site, set()) if site else set()
    rows.append(dict(source=source, element=element, station=station, wmo=wmo, site=site or "", n_days=len(days),
                     first=min(days), last=max(days), new_days=len(days - have), note=note))


# SACA&D 2013 blends: TG, TN, TX
for var in ("tg", "tn", "tx"):
    z = zipfile.ZipFile(f"F:/temp/station/sacad_bigc/SACA_blend_{var}.zip")
    meta = {r["ids"][0]: r for r in _meta(z, "stations.txt", 1) if r["country"] == "ID"}
    staid_site = {int(k.split(":")[1]): v for k, v in zip(st.station_key, st.site_id) if re.fullmatch(r"sacad:\d+", k)}
    for sid, r in meta.items():
        member = f"{var.upper()}_STAID{sid:06d}.txt"
        if member not in z.namelist():
            continue
        df = _data(z, member)
        col = var.upper()
        ok = df[(df[col] != -9999) & (df[f"Q_{col}"] != 9)]
        add("sacad2013_blend", col, f"{sid} {r['name']}", None, ok.date.dt.strftime("%Y-%m-%d"),
            "site of the build's SACA&D station with the same STAID", site=staid_site.get(sid))

custom = Counter()
for f in sorted(glob.glob("F:/temp/station/sacad_bigc/SACA_blended_custom_*.zip")):
    for n in zipfile.ZipFile(f).namelist():
        m = re.match(r"([A-Z]+)_STAID", n)
        if m:
            custom[(Path(f).name, m.group(1))] += 1

# SYNOP sheets (sub-daily)
for f in sorted(glob.glob(A + "DATA IKLIM/CH_IND/synop96*.xls")):
    sh = xlrd.open_workbook(f).sheet_by_index(0)
    hdr = [str(sh.cell_value(0, c)).strip() for c in range(sh.ncols)]
    ix = {h: k for k, h in enumerate(hdr)}
    days, hours = set(), Counter()
    wmo = int(re.search(r"synop(\d+)", f).group(1))
    for r in range(1, sh.nrows):
        try:
            y, mo, d, h = (int(float(sh.cell_value(r, ix[k]))) for k in ("YY", "MM", "DD", "HH"))
            t = sh.cell_value(r, ix["Temp"])
        except (ValueError, KeyError):
            continue
        if isinstance(t, float) and -10 < t < 50:
            days.add(f"{y:04d}-{mo:02d}-{d:02d}")
            hours[h] += 1
    top = ", ".join(f"{h:02d}" for h, _ in hours.most_common(8))
    add("synop_sheets", "TG", f"{wmo}", wmo, days, f"sub-daily; HH values most reported: {top}")

# CMSS decoded SYNOP: station names -> WMO through the FDRS station list
vst = pd.read_csv(O + "fdrs_stations.csv", dtype=str)
vst = vst[vst.COUN.str.strip() == "ID"]
name_wmo = {re.sub(r"\W", "", n.upper()): int(w) for n, w in zip(vst.NAME.str.strip(), vst.CWMO)}
cm = pd.concat(pd.read_csv(f, dtype=str) for f in sorted(glob.glob(O + "cmss_*.csv"))).drop_duplicates()
cm["key"] = cm.station_32.fillna("").str.upper().str.replace(r"\W", "", regex=True)
cm["date"] = pd.to_datetime(cm.DATE_LST, format="%m/%d/%Y %H:%M:%S", errors="coerce").dt.strftime("%Y-%m-%d")
unmatched_cmss = set()
for key, g in cm.groupby("key"):
    w = next((v for n, v in name_wmo.items() if n.startswith(key) or key.startswith(n)), None)
    if w is None:
        unmatched_cmss.add(key)
        continue
    t = pd.to_numeric(g.air_temp, errors="coerce")   # max_air_temp / min_air_temp are never reported (-9999)
    add("cmss", "TG", g.station_32.iloc[0], w, g.date[(t > -10) & (t < 50)].dropna(), "sub-daily air temperature")

# FDRS noon weather
fd = pd.concat(pd.read_csv(f, dtype=str) for f in sorted(glob.glob(O + "fdrs_FWI*.csv"))).drop_duplicates(["STATION", "DATE_LST"])
fd["wmo"] = pd.to_numeric(fd.STATION, errors="coerce")
fd = fd[fd.wmo.between(96000, 97999)]
fd["date"] = pd.to_datetime(fd.DATE_LST, format="%m/%d/%Y %H:%M:%S", errors="coerce").dt.strftime("%Y-%m-%d")
t12 = pd.to_numeric(fd.TEMP_12, errors="coerce")
fd_interp = int((fd.TEMP_INTP_CODE.fillna("").str.strip() != "").sum())
for w, g in fd[(t12 > -100) & (t12 < 50)].groupby("wmo"):
    add("fdrs", "TG", f"{int(w)}", int(w), g.date.dropna(), "noon temperature only (TEMP_12), not a daily mean")

# Baranangsiang
bk = xlrd.open_workbook(A + "DATA IKLIM/rini/Data Stasiun Klimatologi Baranangsiang.xls")
MONTHS = {m: k + 1 for k, m in enumerate(["januari", "februari", "maret", "april", "mei", "juni", "juli", "agustus",
                                         "september", "oktober", "november", "desember"])}
bdays = set()
for sh in bk.sheets():
    mo = yr = None
    for r in range(sh.nrows):
        row = [sh.cell_value(r, c) for c in range(sh.ncols)]
        txt = " ".join(str(x) for x in row).lower()
        mm = re.search(r"bulan\s*:\s*([a-z]+)", txt)
        yy = re.search(r"tahun\s*:\s*(\d{4})", txt)
        if mm:
            mo = MONTHS.get(mm.group(1))
        if yy:
            yr = int(yy.group(1))
        if mo and yr and isinstance(row[0], float) and 1 <= row[0] <= 31 and isinstance(row[1], float):
            try:
                bdays.add(pd.Timestamp(yr, mo, int(row[0])).strftime("%Y-%m-%d"))
            except ValueError:
                pass
add("baranangsiang", "TX", "Baranangsiang (Bogor)", None, bdays, "no WMO number; TX, TN, T and RH at 07:30/13:30/17:30, RR")

out = pd.DataFrame(rows)
out.to_csv(O + "inventory_other_sources.csv", index=False)
print("Per source and element: stations, station-days, period, station-days new to the build's merged series")
g = out.groupby(["source", "element"]).agg(stations=("station", "nunique"), matched=("site", lambda s: int((s != "").sum())),
                                           days=("n_days", "sum"), new=("new_days", "sum"), first=("first", "min"), last=("last", "max"))
print(g.to_string())
print("\nSACA&D custom blends, members per element:", dict(custom))
print(f"CMSS: {cm.key.nunique()} station names (ASEAN and beyond); {len(unmatched_cmss)} without an Indonesian WMO match")
print(f"FDRS Indonesian rows with an interpolation code on TEMP_12: {fd_interp} of {len(fd)}")

cat = json.load(open(sorted(glob.glob("F:/temp/station/pu_sihka/raw/catalogue_*.json"))[-1], encoding="utf-8"))
pv = defaultdict(set)
for s in cat:
    if s["hidrologi_type"] != "KLIMATOLOGI":
        continue
    for d in s["data"]:
        if d["variable"] != "Rainfall":
            pv[d["variable"]].add((s["integration_id"], d["year"]))
print("\nPU SIHKA climatology publications (catalogue 2026-11-25, not downloaded): variable -> posts, post-years")
for v, s in sorted(pv.items(), key=lambda x: -len(x[1])):
    print(f"  {v}: {len({p for p, _ in s})} posts, {len(s)} post-years, years {sorted({y for _, y in s})}")
