"""Headline numbers cited by the gauge-compilation blog post
(site repo: docs/blog/20261126-ten-archives-one-rain-record.qmd), from the rainfall release.

Input: F:/temp/station/compiled/export/idn_rr_daily_1866_2025_{long.csv.gz,sites.csv} and summary.json of the build.
Prints: release totals; per archive the site-days supplied, sites and first/last year; sites with a value per year;
median sites per day by decade; site-days before 1950; unmeasurable days per archive; day-label shares per year;
the long-record climatology summary used by tools/blog_figures.py.
Usage: python tools/blog_numbers.py
"""
import json
import sys
from pathlib import Path

import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")
C = Path("F:/temp/station/compiled")
E = C / "export"
PREFIX = "idn_rr_daily_1866_2025"

s = json.load(open(C / "summary.json", encoding="utf-8"))
print("== build:", {k: s[k] for k in ("n_stations", "n_sites", "n_series", "n_obs") if k in s})

L = pd.read_csv(E / f"{PREFIX}_long.csv.gz", usecols=["site_id", "date", "rr_mm", "flag", "day_label", "source_dataset"],
                dtype={"flag": str, "day_label": str})
L["year"] = L.date.str[:4].astype(int)
sites = pd.read_csv(E / f"{PREFIX}_sites.csv")
print(f"== release: {len(L):,} site-days at {L.site_id.nunique():,} sites ({len(sites):,} in the site table), "
      f"{L.date.min()} to {L.date.max()}; archives {L.source_dataset.nunique()}")

print("\n== per archive: site-days supplied, sites, first and last year")
g = L.groupby("source_dataset").agg(site_days=("date", "size"), sites=("site_id", "nunique"),
                                    first=("year", "min"), last=("year", "max")).sort_values("site_days", ascending=False)
print(g.to_string())

per_year = L.groupby("year").site_id.nunique()
print("\n== sites with a value, selected years:",
      {y: int(per_year.get(y, 0)) for y in (1870, 1880, 1900, 1920, 1940, 1950, 1960, 1975, 1985, 1990, 1995,
                                            2000, 2005, 2010, 2015, 2018, 2020, 2021, 2022, 2023, 2024, 2025)})
print("peak year:", int(per_year.idxmax()), int(per_year.max()))
per_day = L.groupby("date").size()
dec = (per_day.index.str[:3] + "0s")
print("median sites per day by decade:", per_day.groupby(dec).median().astype(int).to_dict())

pre = L[L.year < 1950]
print(f"\n== before 1950: {len(pre):,} site-days at {pre.site_id.nunique()} sites;",
      pre.source_dataset.value_counts().to_dict())

flags = L.flag.fillna("")
unm = L[flags.str.contains("unmeasurable")]
print(f"\n== unmeasurable days: {len(unm):,};", unm.source_dataset.value_counts().to_dict())
print("flag counts:", flags.str.split(";").explode().replace("", pd.NA).dropna().value_counts().to_dict())

lab = L.assign(day_label=L.day_label.fillna("unverified")).groupby(["year", "day_label"]).size().unstack(fill_value=0)
share = lab.div(lab.sum(axis=1), axis=0).round(2)
print("\n== day-label shares, selected years")
for y in (1975, 1980, 1990, 2000, 2005, 2010, 2015, 2020, 2025):
    print(y, share.loc[y].to_dict())
tot = L.day_label.fillna("unverified").value_counts(normalize=True).round(3).to_dict()
print("all years:", tot)
post79 = L[L.year >= 1979].day_label.fillna("unverified").value_counts(normalize=True).round(3).to_dict()
print("1979 onward:", post79)

# long-record climatology: unflagged values, years with >= 300 values, sites with >= 10 such years
good = L[(flags == "") & L.rr_mm.notna()]
yt = good.groupby(["site_id", "year"]).rr_mm.agg(["sum", "count"])
yt = yt[yt["count"] >= 300]
clim = yt.groupby("site_id")["sum"].agg(["mean", "size"])
clim = clim[clim["size"] >= 10]
print(f"\n== climatology: {len(clim)} sites with >= 10 years of >= 300 unflagged values; mean annual total "
      f"p5 {clim['mean'].quantile(.05):.0f}, median {clim['mean'].median():.0f}, p95 {clim['mean'].quantile(.95):.0f} mm")
