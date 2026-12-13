"""Which files of F:/temp/station/additional-sources feed the build, file by file (F86 follow-up).

Runs every reader of configs/idn_bmkg_sacad.yaml whose source points into additional-sources, with the
file-opening calls wrapped (xlrd.open_workbook, openpyxl.load_workbook, zipfile.ZipFile.read, pandas.read_csv /
read_excel, Path.read_bytes), and for the agro reader also counts, per file, the records parsed and the records
that survive its one-value-per-station-day rule. Each item of the completeness audit
(F:/temp/station/additional_recheck/audit_all_files.csv, tools/audit_additional_sources.py) is then marked:
  values      agro: the file gave records (n_parsed, n_kept)
  opened      opened by a reader (source names); for non-agro readers opened means read in full
  opened-0    agro opened it but no sheet gave placed records
  not-opened  no reader touched it
Output: F:/temp/station/additional_recheck/trace_files.csv; prints the not-opened and opened-0 workbooks
grouped by folder. Reads only. Usage (from the repo root): python tools/trace_source_files.py
"""
import sys
import zipfile
from collections import defaultdict
from pathlib import Path

import pandas as pd
import xlrd
import yaml

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from wxgrid.readers import READERS, agro_collection  # noqa: E402

ROOT = Path("F:/temp/station/additional-sources")
OUT = Path("F:/temp/station/additional_recheck")
cfg = yaml.safe_load(open(Path(__file__).resolve().parents[1] / "configs/idn_bmkg_sacad.yaml", encoding="utf-8"))
opened = defaultdict(set)
current = [None]


def rel(p):
    try:
        return Path(str(p)).resolve().relative_to(ROOT.resolve()).as_posix()
    except (ValueError, OSError):
        return None


def wrap(owner, name, label_of):
    f = getattr(owner, name)

    def g(*a, **k):
        lab = label_of(*a, **k)
        if lab and current[0]:
            opened[lab].add(current[0])
        return f(*a, **k)
    setattr(owner, name, g)


wrap(xlrd, "open_workbook", lambda filename=None, *a, **k: rel(filename) if filename else None)
wrap(pd, "read_csv", lambda p, *a, **k: rel(p) if isinstance(p, (str, Path)) else None)
wrap(pd, "read_excel", lambda p, *a, **k: rel(p) if isinstance(p, (str, Path)) else None)
wrap(Path, "read_bytes", lambda self: rel(self))
wrap(zipfile.ZipFile, "read", lambda self, name, *a, **k: (f"{rel(self.filename)}!{getattr(name, 'filename', name)}"
                                                         if rel(self.filename) else None))
try:
    import openpyxl
    wrap(openpyxl, "load_workbook", lambda p, *a, **k: rel(p))
except ImportError:
    pass

agro_counts = {}
_orig_resolve = agro_collection._resolve


def _resolve(allr, winners):
    final = _orig_resolve(allr, winners)
    agro_counts["parsed"] = allr.dropna(subset=["value"]).groupby("file").size()
    agro_counts["kept"] = final.groupby("file").size()
    return final


agro_collection._resolve = _resolve

for src in cfg["sources"]:
    if "additional-sources" not in str(src) or src.get("enabled") is False:
        continue
    current[0] = src["name"]
    print(f"== {src['name']} ({src['reader']})", flush=True)
    READERS[src["reader"]](src, cfg["domain"]["bbox"] if "bbox" in cfg.get("domain", {}) else cfg["domain"])
current[0] = None

a = pd.read_csv(OUT / "audit_all_files.csv")
agro_root = rel(Path(next(s["path"] for s in cfg["sources"] if s["name"] == "agro")))
par = agro_counts.get("parsed", pd.Series(dtype=int))
kep = agro_counts.get("kept", pd.Series(dtype=int))
rows = []
for r in a.itertuples():
    srcs = sorted(opened.get(r.label, set()))
    sub = r.label[len(agro_root) + 1:] if r.label.startswith(agro_root + "/") else None
    n_p, n_k = (int(par.get(sub, 0)), int(kep.get(sub, 0))) if sub is not None else (0, 0)
    if n_p:
        st = "values"
    elif srcs == ["agro"]:
        st = "opened-0"
    elif srcs:
        st = "opened"
    else:
        st = "not-opened"
    rows.append(dict(label=r.label, kind=r.kind, ext=r.ext, size=r.size, audit=r.audit, readers=";".join(srcs),
                     agro_parsed=n_p, agro_kept=n_k, trace=st))
t = pd.DataFrame(rows)
t.to_csv(OUT / "trace_files.csv", index=False)
wb = t[t.ext.isin([".xls", ".xlsx", ".xls1"]) & (t.audit != "project_helper")]
print("\nworkbooks by trace status:", wb.trace.value_counts().to_dict())
for st in ("opened-0", "not-opened"):
    g = wb[wb.trace == st]
    print(f"\n== {st}: {len(g)}")
    for folder, gg in g.groupby(g.label.str.rsplit("/", n=1).str[0]):
        print(f"  {folder} ({len(gg)}): " + ", ".join(gg.label.str.rsplit("/", n=1).str[-1]))
