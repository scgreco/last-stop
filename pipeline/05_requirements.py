"""Merge data/requirements.csv ("what to bring") into data/food_resources.json as each site's `bring` object.

requirements.csv is the hand-edited source: one row per site id. Y/N columns stay as written; a blank
means the source didn't say, and the app shows "Not listed. Ask when you call." Never fill a blank by guessing.
After phone calls, put the date + initials in `verified` and re-run.

02_structure_hours.py rewrites food_resources.json, so run this after it:
  python3 -I pipeline/03_add_findhelp_sites.py && python3 -I pipeline/02_structure_hours.py && python3 -I pipeline/05_requirements.py
"""
import csv, json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FIELDS = ["photo_id", "proof_address", "income_or_eligibility", "residency", "snap_card", "bring_bags",
          "appointment", "limit", "bring_note", "source", "verified"]
YN = {"photo_id", "proof_address", "income_or_eligibility", "snap_card", "bring_bags", "appointment"}

sites = json.loads((ROOT / "data/food_resources.json").read_text())
by_id = {s["id"]: s for s in sites}
rows = list(csv.DictReader(open(ROOT / "data/requirements.csv", newline="", encoding="utf-8")))

gone = [r["id"] for r in rows if r["id"] not in by_id]  # e.g. closed in location_fixes.csv; the row stays as the record
if gone: print(f"Skipped (not in the site list): {', '.join(gone)}")
rows = [r for r in rows if r["id"] in by_id]
for r in rows:
    for k in YN:
        v = (r.get(k) or "").strip().upper()
        if v not in ("", "Y", "N"): sys.exit(f"{r['id']}: {k} must be Y, N or blank, got {r[k]!r}")
    by_id[r["id"]]["bring"] = {k: (r.get(k) or "").strip().upper() if k in YN else (r.get(k) or "").strip()
                               for k in FIELDS if (r.get(k) or "").strip()}

missing = [s["id"] for s in sites if s["id"] not in {r["id"] for r in rows}]
(ROOT / "data/food_resources.json").write_text(json.dumps(sites, indent=1, ensure_ascii=False) + "\n")
filled = sum(1 for s in sites if any(k in s.get("bring", {}) for k in FIELDS[:9]))
print(f"{len(rows)} rows merged; {filled}/{len(sites)} sites have at least one requirement listed.")
if missing: print(f"No requirements row yet (app shows 'Not listed'): {', '.join(missing)}")
