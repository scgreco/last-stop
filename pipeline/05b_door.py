"""Merge data/door.csv ("at the door": the six questions) into data/food_resources.json as each site's `door` object.

door.csv is hand-checked from published sources (web, Dec 2026; no phone calls). One row per site id.
Each question has an answer code and the words a rider sees:
  who_a     restricted | open | not_posted      who_t, who_tag (short card tag, restricted only)
  appt_a    required | some_services | not_required | not_posted      appt_t
  signup_a  required | not_required | not_posted                      signup_t
  visits_a  limit | no_limit | not_posted                             visits_t
  signup_url, appt_url (+ signup_label)   optional link to the site's own online sign-up / booking form (PDF links are marked)
  kind_t    optional override of the "Food" line (meal you eat there / groceries to take home)
"not_posted" means no source says; the app shows "Not posted. Ask when you call." Never fill one by guessing.
Run after 05_requirements.py.
"""
import csv, json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CODES = {
    "who": {"restricted", "open", "not_posted"},
    "appt": {"required", "some_services", "not_required", "not_posted"},
    "signup": {"required", "not_required", "not_posted"},
    "visits": {"limit", "no_limit", "not_posted"},
}

sites = json.loads((ROOT / "data/food_resources.json").read_text())
by_id = {s["id"]: s for s in sites}
rows = [r for r in csv.DictReader(open(ROOT / "data/door.csv", newline="", encoding="utf-8")) if r["id"] in by_id]

for r in rows:
    door = {}
    for q, ok in CODES.items():
        a, t = (r.get(f"{q}_a") or "not_posted").strip(), (r.get(f"{q}_t") or "").strip()
        if a not in ok: sys.exit(f"{r['id']}: {q}_a must be one of {sorted(ok)}, got {a!r}")
        if a != "not_posted" and not t: sys.exit(f"{r['id']}: {q}_t is empty but {q}_a is {a}")
        door[q] = {"a": a, "t": t} if a != "not_posted" else {"a": a}
    for q in ("signup", "appt"):  # optional link to the site's own online form (checked by hand; never a guess)
        u = (r.get(f"{q}_url") or "").strip()
        if u:
            if not u.startswith("https://") and not u.startswith("http://"): sys.exit(f"{r['id']}: {q}_url must be a web address")
            door[q]["url"] = u
            if u.lower().split("?")[0].endswith(".pdf"): door[q]["pdf"] = True
            lab = (r.get(f"{q}_label") or "").strip()
            if lab: door[q]["lt"] = lab
    if (r.get("who_tag") or "").strip(): door["who"]["tag"] = r["who_tag"].strip()
    if (r.get("kind_t") or "").strip(): door["kind"] = {"t": r["kind_t"].strip()}
    by_id[r["id"]]["door"] = door

missing = [s["id"] for s in sites if "door" not in s]
(ROOT / "data/food_resources.json").write_text(json.dumps(sites, indent=1, ensure_ascii=False))
print(f"{len(rows)} sites got door answers; missing: {', '.join(missing) or 'none'}")
for q in CODES:
    n = sum(1 for s in sites if s.get("door", {}).get(q, {}).get("a", "not_posted") == "not_posted")
    print(f"  {q}: {len(sites) - n} answered, {n} not posted")
