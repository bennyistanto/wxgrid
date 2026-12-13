"""FDRS 24 h rain (RAIN_0UTC, tables FWIInputWx2002..2005 of DATA_FDRS (2004-2005, BMG).mdb, exported to
F:/temp/station/other_vars/ with tools/export_mdb_query.ps1): coverage, codes, and agreement with the release at
the same WMO site for lags -1, 0, +1; station-days the release lacks. Reads only.
Usage: python tools/check_fdrs_rain.py
"""
import glob, numpy as np, pandas as pd
F = pd.concat([pd.read_csv(f, dtype={"STATION": str}) for f in sorted(glob.glob("F:/temp/station/other_vars/fdrs_FWI*.csv"))])
F["date"] = pd.to_datetime(F.DATE_LST.str[:10], format="%m/%d/%Y")
F["rr"] = pd.to_numeric(F.RAIN_0UTC, errors="coerce")
F = F[F.STATION.str.match(r"^9[67]\d{3}$")]
print("Indonesian rows", len(F), "stations", F.STATION.nunique(), F.date.min().date(), F.date.max().date())
print("dup station-date", int(F.duplicated(["STATION", "date"]).sum()))
F = F.drop_duplicates(["STATION", "date"])
print("RAIN_0UTC: -9999", int((F.rr == -9999).sum()), "NaN", int(F.rr.isna().sum()), "zero", int((F.rr == 0).sum()),
      ">0", int((F.rr > 0).sum()), "max", F.rr.max())
v = F[F.rr >= 0]
print("valid", len(v), "zero share", round((v.rr == 0).mean(), 3), "quantiles", v.rr.quantile([.5, .9, .99]).round(1).to_dict())
print("non-integer share of >0", round((v.rr[v.rr > 0] % 1 != 0).mean(), 3))
# release by WMO
S = pd.read_csv("F:/temp/station/compiled/export/idn_rr_daily_1866_2025_sites.csv", dtype={"wmo_id": str})
S = S[S.wmo_id.notna()]
S["wmo"] = S.wmo_id.str.replace(r"\.0$", "", regex=True)
L = pd.read_csv("F:/temp/station/compiled/export/idn_rr_daily_1866_2025_long.csv.gz", usecols=["site_id", "date", "rr_mm"])
L = L[L.site_id.isin(S.site_id) & (L.date >= "2001-12-01") & (L.date <= "2006-01-31")]
L["date"] = pd.to_datetime(L.date)
L = L.merge(S[["site_id", "wmo"]], on="site_id")
print("FDRS stations with a release site by WMO:", v.STATION.isin(S.wmo).sum() and v.STATION[v.STATION.isin(S.wmo)].nunique(), "of", v.STATION.nunique())
for lag in (-1, 0, 1):
    vv = v.assign(date=v.date + pd.Timedelta(days=lag))
    m = vv.merge(L, left_on=["STATION", "date"], right_on=["wmo", "date"])
    m = m[m.rr_mm.notna()]
    print(f" lag {lag:+d}: shared {len(m)}, equal {(abs(m.rr - m.rr_mm) < 0.05).mean():.3f}, "
          f"r {np.corrcoef(m.rr, m.rr_mm)[0,1]:.3f}, both wet-dry agree {((m.rr > 0) == (m.rr_mm > 0)).mean():.3f}, "
          f"FDRS zero where release > 1 mm {((m.rr == 0) & (m.rr_mm > 1)).mean():.3f}")
m = v.merge(L, left_on=["STATION", "date"], right_on=["wmo", "date"], how="left")
new = m[m.rr_mm.isna()]
print("valid FDRS station-days with no release value on that date (lag 0):", len(new),
      "at", new.STATION.nunique(), "stations; of which at WMO with no release site:", int((~new.STATION.isin(S.wmo)).sum()),
      "stations", new.STATION[~new.STATION.isin(S.wmo)].nunique())
print("new by year", new.date.dt.year.value_counts().sort_index().to_dict())
