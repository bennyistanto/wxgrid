"""Inventory of the non-rainfall variables already in the compiled build (F80).

Per variable: series, merged sites and values (from summary.json), the sources that carry it, and the first and
last date. Reads F:/temp/station/compiled/ only. Prints a Markdown table.
Usage: python tools/inventory_variables.py
"""
import json
import sys

import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")
C = "F:/temp/station/compiled/"
summ = json.load(open(C + "summary.json", encoding="utf-8"))["variables"]
se = pd.read_csv(C + "series.csv.gz", usecols=["series_id", "source", "variable", "first", "last"])
se = se[se.variable != "RR"].copy()
se["first"], se["last"] = pd.to_datetime(se["first"], errors="coerce"), pd.to_datetime(se["last"], errors="coerce")
print("| Variable | Series | Merged sites | Merged values | Period | Sources (series) |")
print("|---|---|---|---|---|---|")
for v, g in sorted(se.groupby("variable"), key=lambda x: -summ[x[0]]["n_merged_values"]):
    s = summ[v]
    src = ", ".join(f"{k} {n}" for k, n in g.source.value_counts().items())
    print(f"| {v} | {s['n_series']} | {s['n_sites_merged']} | {s['n_merged_values']:,} | {g['first'].min():%Y}-{g['last'].max():%Y} | {src} |")
