"""Completeness audit of F:/temp/station/additional-sources: is every file accounted for?

Walks every folder to the deepest level and lists every file of any type, plus every member of every archive
(zip, recursively for zips inside zips; rar / 7z / gz detected by signature and listed if a reader exists).
Each item is compared with the ledger of the full Excel recheck (F:/temp/station/additional_recheck/files.csv,
tools/recheck_additional.py) and marked:
  in_recheck   listed there (with its recheck status)
  not_listed   absent from the recheck ledger (new file, or a type the recheck did not open)
Output: F:/temp/station/additional_recheck/audit_all_files.csv; prints counts by extension and status, and every
not_listed item and every item the recheck could not open.
Reads only. Usage: python tools/audit_additional_sources.py
"""
import hashlib
import io
import sys
import zipfile
from collections import Counter
from pathlib import Path

import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path("F:/temp/station/additional-sources")
OUT = Path("F:/temp/station/additional_recheck")
SIG = {b"PK\x03\x04": "zip", b"Rar!": "rar", b"7z\xbc\xaf": "7z", b"\x1f\x8b": "gz",
       b"\xd0\xcf\x11\xe0": "ole", b"\x00\x01\x00\x00Standard Jet": "mdb", b"\x00\x01\x00\x00Standard ACE": "accdb",
       b"%PDF": "pdf"}
OFFICE = (".xlsx", ".xlsm", ".docx")


def sig(head):
    for k, v in SIG.items():
        if head.startswith(k):
            return v
    return "other"


def walk_zip(data, label, rows, depth=1):
    try:
        z = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile as e:
        rows.append(dict(label=label + "!", ext="", size=0, kind="bad-zip", depth=depth, note=str(e)))
        return
    for info in z.infolist():
        if info.is_dir():
            continue
        lab = f"{label}!{info.filename}"
        try:
            b = z.read(info)
        except Exception as e:  # encrypted or unsupported compression
            rows.append(dict(label=lab, ext=Path(info.filename).suffix.lower(), size=info.file_size,
                             kind="unreadable-member", depth=depth, note=str(e)[:80]))
            continue
        k = sig(b[:24])
        rows.append(dict(label=lab, ext=Path(info.filename).suffix.lower(), size=len(b), kind=k, depth=depth,
                         md5=hashlib.md5(b).hexdigest()))
        if k == "zip" and Path(info.filename).suffix.lower() not in OFFICE:
            walk_zip(b, lab, rows, depth + 1)


rows = []
dirs = 0
for p in sorted(ROOT.rglob("*")):
    if p.is_dir():
        dirs += 1
        continue
    rel = p.relative_to(ROOT).as_posix()
    b = p.read_bytes()
    k = sig(b[:24])
    rows.append(dict(label=rel, ext=p.suffix.lower(), size=len(b), kind=k, depth=0, md5=hashlib.md5(b).hexdigest()))
    if k == "zip" and p.suffix.lower() not in OFFICE:   # .xlsx is a zip container, opened as a workbook instead
        walk_zip(b, rel, rows)

a = pd.DataFrame(rows)
rc = pd.read_csv(OUT / "files.csv")
status = dict(zip(rc.label, rc.status))
a["recheck_status"] = a.label.map(status)
a["audit"] = a.recheck_status.notna().map({True: "in_recheck", False: "not_listed"})
# helper tables written by this project into the source folder are not source data
a.loc[(a.depth == 0) & a.label.str.match(r"^_[^/]+\.(csv|json|csv\.gz)$"), "audit"] = "project_helper"
a.to_csv(OUT / "audit_all_files.csv", index=False)

print(f"folders {dirs}; files on disk {int((a.depth == 0).sum())}; archive members {int((a.depth > 0).sum())}; "
      f"max archive nesting {int(a.depth.max())}")
print("\nby kind (signature):", a.kind.value_counts().to_dict())
print("\nby extension, files on disk:", a[a.depth == 0].ext.value_counts().to_dict())
print("\nby extension, archive members:", a[a.depth > 0].ext.value_counts().to_dict())
print("\naudit:", a.audit.value_counts().to_dict())
print("recheck status of listed items:", a.recheck_status.value_counts().to_dict())
nl = a[a.audit == "not_listed"]
print(f"\n== not in the recheck ledger: {len(nl)}")
for r in nl.itertuples():
    print(f"  [{r.kind}] {r.label} ({r.size:,} B)")
gone = sorted(set(rc.label) - set(a.label))
print(f"\n== in the recheck ledger but not on disk now: {len(gone)}")
for g in gone[:40]:
    print("  ", g)
bad = a[a.recheck_status.fillna("").str.match(r"^(error|protected|non-excel|zip-member-listed)")]
print(f"\n== listed, but not opened as Excel by the recheck: {len(bad)}")
for (st, ext), g in bad.groupby(["recheck_status", "ext"]):
    print(f"  {st} {ext}: {len(g)}")
    for lab in g.label.head(12):
        print("     ", lab)
