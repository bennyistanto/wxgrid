"""Prepare the FDRS 24 h rain (RAIN_0UTC) for the build as a cleaned long table (F87).

Input: the four FWIInputWx tables of `DATA_FDRS (2004-2005, BMG).mdb` (2002, 2003, 2004, 2005), exported read-only by
tools/export_mdb_query.ps1 to F:/temp/station/other_vars/fdrs_FWI*.csv. The raw database is not changed.
Rules (measured in tools/check_fdrs_rain.py and F87):
  - stations: WMO numbers present in F:/temp/station/additional-sources/_wmo_catalogue.csv; positions from that
    catalogue, because the FDRS station list is up to 347 km off (median 5 km). This drops the 10 Malaysian and
    Brunei stations of the 96xxx block, which the catalogue does not hold; only the Indonesian blocks 96xxx and 97xxx
    are kept (the catalogue also holds two Philippine stations, 98755 and 98836).
  - position fix: 97146 is the Kendari airport record (matches the airport SYNOP, r 0.82, 81% equal; user 2026-11-27),
    so it takes the airport position of SACA&D SYNOP station 997146 (build stations table), not Geofisika Kendari's,
    which sits 3.6 km from Maritim Kendari and would chain the airport site into it.
  - RAIN_0UTC -9999 = missing; DATE_LST (12 LST) is the day label, lag 0 against the release (r 0.82).
  - stations with fewer than 30 valid days are left out (97114 Soroako and 97406 Galela hold one 0 mm day each among
    otherwise -9999 rows: no record).
  - rows repeated within a table: one value per station-date when all valid copies agree; station-dates whose
    valid copies disagree (120) are dropped and counted.
Outputs (new files, clearly named): F:/temp/station/other_vars/fdrs_rain_idn_daily.csv (station, date, rr_mm) and
fdrs_rain_idn_stations.csv (station, wmo, name, lat, lon, elev); station = WMO number as text (long_csv indexes the id). Usage: python tools/prepare_fdrs_rain.py
"""
import glob
import sys

import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")
D = "F:/temp/station/other_vars/"
F = pd.concat([pd.read_csv(f, dtype={"STATION": str}, usecols=["STATION", "DATE_LST", "RAIN_0UTC"])
               for f in sorted(glob.glob(D + "fdrs_FWI*.csv"))], ignore_index=True)
F["STATION"] = F.STATION.str.strip()
cat = pd.read_csv("F:/temp/station/additional-sources/_wmo_catalogue.csv").assign(wmo=lambda d: d.wmo.astype(int))
F = F[F.STATION.str.fullmatch(r"\d{5}")].assign(wmo=lambda d: d.STATION.astype(int))
print(f"rows {len(F)}, stations {F.wmo.nunique()}")
F = F[F.wmo.isin(cat.wmo) & F.wmo.between(96000, 97999)]
print(f"in the WMO catalogue: rows {len(F)}, stations {F.wmo.nunique()}")
F["date"] = pd.to_datetime(F.DATE_LST.str[:10], format="%m/%d/%Y")
F["rr"] = pd.to_numeric(F.RAIN_0UTC, errors="coerce")
v = F[F.rr.notna() & (F.rr != -9999)]
print(f"valid values {len(v)} (-9999 {int((F.rr == -9999).sum())}, other negative {int((v.rr < 0).sum())})")
v = v[v.rr >= 0]
g = v.groupby(["wmo", "date"]).rr.agg(["nunique", "first"])
bad = g["nunique"] > 1
out = g[~bad]["first"].rename("rr_mm").reset_index()
print(f"station-dates {len(g)}; dropped because copies disagree {int(bad.sum())}; kept {len(out)}; "
      f"{out.date.min().date()} to {out.date.max().date()}; stations {out.wmo.nunique()}")
n = out.groupby("wmo").size()
short = sorted(n[n < 30].index)
out = out[~out.wmo.isin(short)]
print(f"left out, fewer than 30 valid days: {short}")
out["date"] = out.date.dt.strftime("%Y-%m-%d")
out.insert(0, "station", out.wmo.astype(str))
out.sort_values(["wmo", "date"]).drop(columns="wmo").to_csv(D + "fdrs_rain_idn_daily.csv", index=False)
st = cat[cat.wmo.isin(out.wmo)][["wmo", "name", "lat", "lon", "elev"]]
POSITION_FIX = {97146: dict(name="KENDARI/WOLTER MONGINSIDI", lat=-4.099444, lon=122.433056, elev=50.0)}
for w, fix in POSITION_FIX.items():
    for k, x in fix.items():
        st.loc[st.wmo == w, k] = x
st.insert(0, "station", st.wmo.astype(str))
st.to_csv(D + "fdrs_rain_idn_stations.csv", index=False)
print(f"wrote {D}fdrs_rain_idn_daily.csv and fdrs_rain_idn_stations.csv ({len(st)} stations)")
