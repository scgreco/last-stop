"""Apply data/location_fixes.csv to data/food_resources.json: corrected addresses, map pins, phones, websites and the hours text shown to riders.

location_fixes.csv is hand-edited, one row per site that needed a fix (from the Nov 22 re-check, or later phone calls).
Blank cells leave the field alone; "-" clears it (e.g. a dead website). `status`:
  ok / moved   apply the fields
  paused       apply, and add the row's `note` to the site's note so riders see it
  closed       drop the site from the app (the row stays here as the record)
lat/lon must be the building's own pin (checked on a map), not a street's midpoint.

data/audit_fixes.csv (the Dec 3 2026 web audit of every site) has the same columns plus:
  new_note   replaces the note riders see
  who        replaces "who can go"
  sched      replaces the weekly schedule: "Mon,Wed 10:00-14:00 pantry weeks=2,4 appt; Sat 10:00-12:30 pantry" ("-" = none)
It is applied after location_fixes.csv. Every site the audit could confirm gets last_verified = AUDIT_DATE;
UNVERIFIED lists the ones no current source backs up.

Run after 02 (which rewrites food_resources.json) and before 05:
  python3 -I pipeline/03_add_findhelp_sites.py && python3 -I pipeline/03b_add_candidates.py && python3 -I pipeline/02_structure_hours.py \
    && python3 -I pipeline/02b_location_fixes.py && python3 -I pipeline/05_requirements.py && site/build.sh
"""
import csv, json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEXT = ["name", "address", "city", "zip", "phone", "website", "hours_text"]

sites = json.loads((ROOT / "data/food_resources.json").read_text())
by_id = {s["id"]: s for s in sites}
AUDIT_DATE = "2026-12-03"
UNVERIFIED = {"mission-jimmy-hill-house-purple-house", "ypsilanti-health-center"}
DAY = {d: i for i, d in enumerate("Sun Mon Tue Wed Thu Fri Sat".split())}

def parse_sched(txt):
    if txt.strip() == "-": return []
    out = []
    for part in filter(None, (p.strip() for p in txt.split(";"))):
        m = re.fullmatch(r"([A-Za-z,]+) (\d\d):(\d\d)-(\d\d):(\d\d) (pantry|meal|grocery)((?: \S+)*)", part)
        if not m: sys.exit(f"bad sched entry: {part!r}")
        e = {"days": [DAY[d] for d in m[1].split(",")], "open": int(m[2]) * 60 + int(m[3]), "close": int(m[4]) * 60 + int(m[5]), "kind": m[6]}
        for x in m[7].split():
            if x == "appt": e["appt"] = True
            elif x.startswith("weeks="): e["weeks"] = [int(w) for w in x[6:].split(",")]
            else: sys.exit(f"bad sched flag: {x!r}")
        out.append(e)
    return out

rows = list(csv.DictReader(open(ROOT / "data/location_fixes.csv", newline="", encoding="utf-8")))
rows += list(csv.DictReader(open(ROOT / "data/audit_fixes.csv", newline="", encoding="utf-8")))
bad = [r["id"] for r in rows if r["id"] not in by_id]
if bad: sys.exit(f"location_fixes.csv has ids not in food_resources.json: {bad}")

closed = set()
for r in rows:
    s, st = by_id[r["id"]], (r.get("status") or "ok").strip()
    if st == "closed": closed.add(r["id"]); continue
    for k in TEXT:
        v = (r.get(k) or "").strip()
        if v: s[k] = "" if v == "-" else v
    if (r.get("lat") or "").strip():
        la, lo = float(r["lat"]), float(r["lon"])
        if not (41.9 < la < 42.6 and -84.4 < lo < -83.3): sys.exit(f"{r['id']}: pin {la},{lo} is outside the area")
        s["lat"], s["lon"] = round(la, 7), round(lo, 7)
    if st == "paused" and (r.get("note") or "").strip():
        s["note"] = (r["note"].strip() + " " + (s.get("note") or "")).strip()
    if (r.get("new_note") or "").strip(): s["note"] = r["new_note"].strip()
    if (r.get("who") or "").strip(): s["who"] = r["who"].strip()
    if (r.get("sched") or "").strip(): s["sched"] = parse_sched(r["sched"])
    s["location_checked"] = (r.get("checked") or "").strip()

for s in sites:
    if s["id"] not in UNVERIFIED: s["last_verified"] = AUDIT_DATE
out = [s for s in sites if s["id"] not in closed]
(ROOT / "data/food_resources.json").write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n")
print(f"{len(rows)} fixes applied; {len(closed)} closed site(s) removed: {', '.join(sorted(closed)) or 'none'}; {len(out)} sites left.")
