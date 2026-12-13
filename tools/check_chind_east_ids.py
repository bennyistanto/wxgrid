"""Eastern stations in the CH_IND year files 1994-2001: values the chind reader drops, and their overlap with the release.

The 1994-2001 files number eastern stations without the 97 block (Manado 14, Kendari 146, Ambon 724); the reader maps
every id below 96000 to 96000 + id, which matches no catalogue station. Here those ids map to 97000 + id and are
compared with the release long table at the site carrying that WMO number. Reads only.
Usage: python tools/check_chind_east_ids.py
"""
import zipfile, xlrd, re, collections, numpy as np, pandas as pd
Z = zipfile.ZipFile("F:/temp/station/additional-sources/DATA IKLIM/CH_IND.zip")
EAST = [8,12,14,16,28,48,72,86,96,120,126,146,180,182,184,192,230,240,260,270,300,310,320,340,372,374,378,380,388,406,430,460,502,530,560,570,580,600,630,682,686,690,692,698,700,722,724,748,760,780,790,796,810,876,900,980]
cell = lambda sh, r, c: sh.cell_value(r, c) if c < sh.row_len(r) else ""
vals = {}
for n in sorted(x for x in Z.namelist() if re.match(r"^(19|20)\d\d\.xls$", x, re.I)):
    for sh in xlrd.open_workbook(file_contents=Z.read(n), ragged_rows=True).sheets():
        if sh.nrows < 10: continue
        hdr = [re.sub(r"[\s.]", "", str(sh.cell_value(0, c))).upper() for c in range(sh.row_len(0))]
        if "TAHUN" not in hdr: continue
        ic = next((hdr.index(k) for k in ("NOMOR", "NOSTA") if k in hdr), 0)
        yc, mc, d1 = hdr.index("TAHUN"), hdr.index("BULAN"), hdr.index("R1")
        for r in range(1, sh.nrows):
            try:
                i = int(float(str(cell(sh, r, ic)).strip())); y = int(float(str(cell(sh, r, yc)).strip())); m = int(float(str(cell(sh, r, mc)).strip()))
            except ValueError: continue
            if i >= 96000 or i not in EAST: continue
            y = 1900 + y if y < 100 else y
            for d in range(31):
                try: v = float(str(cell(sh, r, d1 + d)).strip())
                except ValueError: continue
                if v >= 9999 or v < 0: continue
                try: vals[(97000 + i, pd.Timestamp(y, m, d + 1))] = v
                except ValueError: pass
v = pd.Series(vals)
print("eastern short-id values in the year files:", len(v), "| 8888:", int((v == 8888).sum()), "| stations", v.index.get_level_values(0).nunique())
print("by year", pd.Series(v.index.get_level_values(1).year).value_counts().sort_index().to_dict())
S = pd.read_csv("F:/temp/station/compiled/export/idn_rr_daily_1866_2025_sites.csv", dtype={"wmo_id": str})
S = S[S.wmo_id.notna()].assign(wmo=lambda d: d.wmo_id.str.replace(r"\.0$", "", regex=True).astype(int))
site_of = dict(zip(S.wmo, S.site_id))
L = pd.read_csv("F:/temp/station/compiled/export/idn_rr_daily_1866_2025_long.csv.gz", usecols=["site_id", "date", "rr_mm"])
L = L[L.site_id.isin(S.site_id) & L.date.between("1994-01-01", "2001-12-31") & L.rr_mm.notna()]
rel = dict(zip(zip(L.site_id, pd.to_datetime(L.date)), L.rr_mm))
w = v.index.get_level_values(0)
print("stations with a release site (by 97xxx WMO):", len({x for x in w if x in site_of}), "of", w.nunique(),
      "| without:", sorted({x for x in w if x not in site_of}))
key = [(site_of.get(a), b) for a, b in v.index]
inrel = np.array([k in rel for k in key])
nosite = np.array([a not in site_of for a in w])
print("values whose site-day the release already has:", int(inrel.sum()), "| new:", int((~inrel).sum()),
      "(at stations without a site:", int((~inrel & nosite).sum()), ")")
both = np.array([(x, rel[k]) for x, k, f in zip(v.values, key, inrel) if f and x != 8888])
print(f"where both: {len(both)}, equal {np.mean(np.abs(both[:,0]-both[:,1]) < 0.05):.1%}, r {np.corrcoef(both[:,0], both[:,1])[0,1]:.2f}")
