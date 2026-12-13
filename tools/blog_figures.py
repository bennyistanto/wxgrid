"""Figures for the gauge-compilation blog post (site repo: docs/blog/20261126-ten-archives-one-rain-record.qmd).

Every figure is a measured summary (shares, counts, correlation statistics, a derived climatology); no daily
station series is plotted.

Input:  F:/temp/station/compiled/export/idn_rr_daily_1866_2025_{long.csv.gz,sites.csv} (release)
        F:/temp/station/compiled/daylabel_imerg_by_year{_before,}.csv (first day-label run, 2026-10-06, F38)
        E:/temp/idn-bnd/idn_bnd_adm0.shp, wld_bnd_adm0.shp (base map)
Output (site repo, docs/assets/image-blog/):
  20261126-ten-archives-01-map-sources.png          sites by the archive family supplying most of their values;
                                                    Dutch-era sites ringed
  20261126-ten-archives-02-coverage.png             sites with a value per year, stacked by the archive family
                                                    supplying most of that site-year
  20261126-ten-archives-03-daylabel-confidence.png  share of release values per day-label class and year
  20261126-ten-archives-04-daylabel-beforeafter.png BMKG workbook station-years by best offset against IMERG
  20261126-ten-archives-05-climatology.png          mean annual rainfall at long-record sites (derived)
  20261126-ten-archives-06-pu-register.png          PU SIHKA positions against the PU register, by distance
Colours: reference palette slots 1-2 (validated all-pairs, light mode); ordinal blue ramp steps 600/400/250 for the
day-label classes (validated --ordinal) with a neutral grey for unverified; sequential blue ramp for rainfall.
Usage: python tools/blog_figures.py
"""
import json
import sys
from pathlib import Path

import geopandas as gpd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")
C = Path("F:/temp/station/compiled")
E = C / "export"
PREFIX = "idn_rr_daily_1866_2025"
OUT = Path("C:/Users/benny/OneDrive/Documents/Github/site/docs/assets/image-blog")
PRE = "20261126-ten-archives"
BND = Path("E:/temp/idn-bnd")
EXTENT = (94.0, 142.0, -11.8, 7.0)

SURFACE, INK, INK2, GRID = "#fcfcfb", "#0b0b0b", "#52514e", "#e4e3df"
BLUE, ORANGE = "#2a78d6", "#eb6834"
RAMP = {"verified": "#184f95", "interpolated": "#3987e5", "uncertain": "#86b6ef", "unverified": "#d6d5d0"}
SEQ = LinearSegmentedColormap.from_list("blue", ["#cde2fb", "#86b6ef", "#3987e5", "#256abf", "#184f95", "#0d366b"])
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11, "axes.edgecolor": GRID, "axes.labelcolor": INK2,
                     "xtick.color": INK2, "ytick.color": INK2, "figure.facecolor": SURFACE, "axes.facecolor": SURFACE,
                     "savefig.dpi": 200, "savefig.bbox": "tight"})
audit = {}


def tidy(ax, grid_axis="y"):
    ax.grid(axis=grid_axis, color=GRID, linewidth=0.6)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)


L = pd.read_csv(E / f"{PREFIX}_long.csv.gz", usecols=["site_id", "date", "rr_mm", "flag", "day_label", "series_id"],
                dtype={"flag": str, "day_label": str})
L["year"] = L.date.str[:4].astype(int)

# Archive families (reference palette slots 1-3). Stack order bottom to top: the oldest family first.
FAMILIES = [("Regional collections and other archives", "#1baf7a"), ("BMKG network", BLUE), ("PU rain posts", ORANGE)]
FAMILY = {**{s: FAMILIES[1][0] for s in ("bmkg_xlsx", "chind", "fklim_sumatera", "agro", "bmg_posts", "sumbar_daily", "fdrs",
                                         "larantuka")},
          **{s: FAMILIES[2][0] for s in ("pu_sihka", "jatim")},
          **{s: FAMILIES[0][0] for s in ("sacad_nonblend", "sacad2013_extra", "sacad_blend_synop", "asean_comp", "knmi",
                                         "sumsel_posts", "ghcnd")}}
sites = pd.read_csv(E / f"{PREFIX}_sites.csv").set_index("site_id")
sites["family"] = sites.source_shares.str.split(";").str[0].str.strip().str.split(" ").str[0].map(FAMILY)
assert sites.family.notna().all(), sites[sites.family.isna()].source_shares.head()
dutch = sites[sites.sources.str.split(";").apply(lambda s: "knmi" in [x.strip() for x in s])]
world = gpd.read_file(BND / "wld_bnd_adm0.shp", bbox=(EXTENT[0] - 2, EXTENT[2] - 2, EXTENT[1] + 2, EXTENT[3] + 2))
world = world[world.iso_3 != "IDN"]
idn = gpd.read_file(BND / "idn_bnd_adm0.shp")
idn["geometry"] = idn.geometry.simplify(0.01)
world["geometry"] = world.geometry.simplify(0.01)


def base_map(ax):
    ax.set_facecolor("#eef4fa")
    world.plot(ax=ax, color="#f3f2ef", edgecolor="#c9c7c0", linewidth=0.4)
    idn.plot(ax=ax, color="#e6e4de", edgecolor="#9a988f", linewidth=0.5)
    ax.set_xlim(EXTENT[0], EXTENT[1]); ax.set_ylim(EXTENT[2], EXTENT[3]); ax.set_aspect("equal", adjustable="box")
    ax.set_xticks([]); ax.set_yticks([])
    for s in ax.spines.values():
        s.set_visible(False)


# ---------------------------------------------------------------- 01 map by archive family
fig, ax = plt.subplots(figsize=(13.0, 5.6))
base_map(ax)
handles = []
for name, col in FAMILIES:
    g = sites[sites.family == name]
    ax.scatter(g.lon, g.lat, s=10, color=col, edgecolors=SURFACE, linewidths=0.35, zorder=3)
    handles.append((plt.Line2D([], [], marker="o", linestyle="", markersize=7, markerfacecolor=col,
                               markeredgecolor=SURFACE), f"{name} ({len(g):,})"))
ax.scatter(dutch.lon, dutch.lat, s=70, facecolors="none", edgecolors=INK, linewidths=0.9, zorder=4)
handles.append((plt.Line2D([], [], marker="o", linestyle="", markersize=9, markerfacecolor="none",
                           markeredgecolor=INK), f"Dutch-era sheets, 1879-1916 ({len(dutch)}, ringed)"))
leg = ax.legend([h for h, _ in handles], [t for _, t in handles], loc="upper center", bbox_to_anchor=(0.5, -0.01),
                ncol=2, frameon=False, fontsize=10, title=f"{len(sites):,} sites, by the archive supplying most values",
                title_fontsize=10.5)
for tx in leg.get_texts():
    tx.set_color(INK)
ax.set_title("Rain gauge sites in the release, by archive", loc="left", color=INK, fontsize=13)
fig.savefig(OUT / f"{PRE}-01-map-sources.png", facecolor=SURFACE)
plt.close(fig)
audit["map_sites_by_family"] = sites.family.value_counts().to_dict()
audit["map_dutch_era_sites"] = int(len(dutch))

# ---------------------------------------------------------------- 02 sites per year by archive family
L["family"] = L.series_id.str.split(":").str[0].map(FAMILY)
sy = L.groupby(["site_id", "year", "family"]).size().reset_index(name="n")
dom = sy.sort_values("n").drop_duplicates(["site_id", "year"], keep="last")
piv = dom.groupby(["year", "family"]).size().unstack(fill_value=0).reindex(columns=[n for n, _ in FAMILIES],
                                                                             fill_value=0)
piv = piv.reindex(range(1866, 2026), fill_value=0)
fig, ax = plt.subplots(figsize=(11.72, 5.0))
ax.stackplot(piv.index, [piv[n].values for n, _ in FAMILIES], colors=[c for _, c in FAMILIES], edgecolor=SURFACE,
             linewidth=1.0)
ax.set_xlim(1866, 2025); ax.set_ylim(0, None)
ax.set_ylabel("Sites with a value in the year"); ax.set_xlabel("Year")
ax.legend([plt.Rectangle((0, 0), 1, 1, color=c) for _, c in FAMILIES[::-1]], [n for n, _ in FAMILIES[::-1]],
          loc="upper left", frameon=False, fontsize=10)   # top-to-bottom, as stacked
tidy(ax)
ax.set_title("Coverage over time, by the archive supplying each site-year", loc="left", color=INK, fontsize=13)
fig.savefig(OUT / f"{PRE}-02-coverage.png", facecolor=SURFACE)
plt.close(fig)
audit["coverage_total"] = {y: int(piv.loc[y].sum()) for y in (1870, 1900, 1940, 1993, 2010, 2021, 2023, 2025)}
audit["coverage_by_family"] = {y: piv.loc[y].astype(int).to_dict() for y in (1940, 1993, 2010, 2021)}

# ---------------------------------------------------------------- 03 day-label confidence per year
lab = L.assign(day_label=L.day_label.fillna("unverified")).groupby(["year", "day_label"]).size().unstack(fill_value=0)
lab = lab.reindex(columns=list(RAMP), fill_value=0)
share = lab.div(lab.sum(axis=1), axis=0)
fig, ax = plt.subplots(figsize=(11.72, 5.0))
ax.stackplot(share.index, [share[k].values for k in RAMP], colors=list(RAMP.values()), edgecolor=SURFACE, linewidth=0.3)
ax.set_xlim(1866, 2025); ax.set_ylim(0, 1)
ax.set_ylabel("Share of the year's daily values"); ax.set_xlabel("Year")
ax.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0))
ax.axvline(1979, color=INK2, linewidth=0.8, linestyle=(0, (3, 3)))
ax.axvline(2001, color=INK2, linewidth=0.8, linestyle=(0, (3, 3)))
ax.annotate("CPC gauge analysis\nfrom 1979", (1979, 0.97), xytext=(-6, 0), textcoords="offset points", ha="right",
            va="top", fontsize=9, color=INK2)
ax.annotate("IMERG satellite\nfrom 2001", (2001, 0.97), xytext=(-6, 0), textcoords="offset points", ha="right",
            va="top", fontsize=9, color=INK2)
ax.legend([plt.Rectangle((0, 0), 1, 1, color=c) for c in RAMP.values()], list(RAMP), loc="upper center",
          bbox_to_anchor=(0.5, -0.14), ncol=4, frameon=False, fontsize=10)
tidy(ax)
ax.set_title("How sure the date is, by year", loc="left", color=INK, fontsize=13)
fig.savefig(OUT / f"{PRE}-03-daylabel-confidence.png", facecolor=SURFACE)
plt.close(fig)
audit["daylabel_share"] = {y: {k: round(float(share.loc[y, k]), 2) for k in RAMP} for y in (1990, 2000, 2010, 2020)}


# ---------------------------------------------------------------- 04 day-label before/after (BMKG workbooks)
def best_offset(path):
    r = pd.read_csv(path)
    r = r[r["source"] == "bmkg_xlsx"]
    b = r.loc[r.groupby(["series_id", "year"])["r"].idxmax()]
    return b["lag"].value_counts()


bef, aft = best_offset(C / "daylabel_imerg_by_year_before.csv"), best_offset(C / "daylabel_imerg_by_year.csv")
lags = [-2, -1, 0, 1]
bv, av = [int(bef.get(k, 0)) for k in lags], [int(aft.get(k, 0)) for k in lags]
x, w = np.arange(len(lags)), 0.38
fig, ax = plt.subplots(figsize=(9, 4.8))
ax.bar(x - w / 2 - 0.01, bv, w, color=ORANGE, label="before correction")
ax.bar(x + w / 2 + 0.01, av, w, color=BLUE, label="after correction")
for xi, v in zip(x, bv):
    ax.annotate(f"{v:,}", (xi - w / 2, v), xytext=(0, 3), textcoords="offset points", ha="center", fontsize=9, color=INK2)
for xi, v in zip(x, av):
    ax.annotate(f"{v:,}", (xi + w / 2, v), xytext=(0, 3), textcoords="offset points", ha="center", fontsize=9, color=INK2)
ax.set_xticks(x); ax.set_xticklabels([f"{k:+d} day" if k else "0 days" for k in lags])
ax.set_xlabel("Best-matching day offset against IMERG (-1 day is the expected offset)")
ax.set_ylabel("BMKG workbook station-years")
ax.legend(frameon=False, loc="upper right")
tidy(ax)
ax.set_title("The date correction, measured against satellite rainfall", loc="left", color=INK, fontsize=13)
fig.savefig(OUT / f"{PRE}-04-daylabel-beforeafter.png", facecolor=SURFACE)
plt.close(fig)
audit["offset_before"], audit["offset_after"] = dict(zip(lags, bv)), dict(zip(lags, av))

# ---------------------------------------------------------------- 05 derived climatology
flags = L.flag.fillna("")
good = L[(flags == "") & L.rr_mm.notna()]
yt = good.groupby(["site_id", "year"]).rr_mm.agg(["sum", "count"])
yt = yt[yt["count"] >= 300]
clim = yt.groupby("site_id")["sum"].agg(["mean", "size"])
clim = clim[clim["size"] >= 10]
clim = clim.join(sites[["lat", "lon"]]).dropna()
fig, ax = plt.subplots(figsize=(13.0, 5.6))
base_map(ax)
clim = clim.sort_values("mean")
sc = ax.scatter(clim.lon, clim.lat, c=clim["mean"], s=16, cmap=SEQ, vmin=1000, vmax=4500, edgecolors=SURFACE,
                linewidths=0.35, zorder=3)
cb = fig.colorbar(sc, ax=ax, fraction=0.025, pad=0.01, extend="both")
cb.set_label("Mean annual rainfall (mm)", color=INK2); cb.outline.set_visible(False)
ax.set_title(f"Mean annual rainfall at {len(clim)} long-record sites (derived)", loc="left", color=INK, fontsize=13)
fig.savefig(OUT / f"{PRE}-05-climatology.png", facecolor=SURFACE)
plt.close(fig)
audit["climatology_sites"] = int(len(clim))
audit["climatology_mm"] = {q: round(float(clim["mean"].quantile(q))) for q in (0.05, 0.5, 0.95)}

# ---------------------------------------------------------------- 06 PU positions against the PU register
# Counts from tools/compare_pu_register.js (register layer pch read in a browser tab 2026-11-26, F77): of the 978
# PU SIHKA posts in the build, 916 match a pch post by name; distance between the SIHKA and register positions.
BANDS = [("under 0.1 km", 649), ("0.1 to 1 km", 95), ("1 to 5 km", 80), ("5 to 25 km", 64), ("over 25 km", 28)]
fig, ax = plt.subplots(figsize=(9, 4.2))
y = np.arange(len(BANDS))[::-1]
ax.barh(y, [n for _, n in BANDS], height=0.62, color=BLUE)
for yi, (_, n) in zip(y, BANDS):
    ax.annotate(f"{n:,}", (n, yi), xytext=(4, 0), textcoords="offset points", va="center", fontsize=10, color=INK)
ax.set_yticks(y); ax.set_yticklabels([b for b, _ in BANDS])
ax.set_xlabel("PU rain posts (916 matched to the register by name)")
ax.set_xlim(0, 720)
tidy(ax, "x")
ax.set_title("Distance between a post's published position and the PU register", loc="left", color=INK, fontsize=13)
fig.savefig(OUT / f"{PRE}-06-pu-register.png", facecolor=SURFACE)
plt.close(fig)
audit["pu_register_bands"] = dict(BANDS)

print(json.dumps(audit, indent=2))
print("wrote 6 figures to", OUT)
