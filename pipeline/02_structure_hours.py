"""Turn data/food_resources_raw.json into data/food_resources.json with structured hours.

Hours were read by hand from each listing's "Program Type & Hours" text on foodgatherers.org
(copied 2026-10-28). The original text is kept in `hours_text`, and the app shows it as the
source of truth. When a listing changes, edit the matching entry in SCHED below and re-run.

Schedule entry: (days, open, close, kind, extra)
  days   0=Sun ... 6=Sat
  kind   "pantry" | "meal" | "grocery"
  extra  optional dict: weeks=[n,...] (nth weekday of the month; -1 = the last one), appt=True (appointment only),
         rule="after3rdThu" (the Saturday after the 3rd Thursday)

Usage: python3 -I pipeline/02_structure_hours.py
"""
import json, re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MON, TUE, WED, THU, FRI, SAT, SUN = 1, 2, 3, 4, 5, 6, 0
WEEKDAYS = [MON, TUE, WED, THU, FRI]

# index in food_resources_raw.json -> (schedule entries, eligibility / access note)
SCHED = {
    0: ([([THU], "16:00", "19:00", "pantry")], "No ID required. All are welcome."),
    1: ([([TUE], "14:00", "17:30", "pantry"), ([THU], "10:00", "14:30", "pantry")], ""),
    2: ([([MON, TUE, WED, THU], "10:00", "15:00", "pantry"), ([FRI], "10:00", "14:00", "pantry")], ""),
    3: ([([WED], "12:00", "13:00", "meal")], "Free hot meal. Pauses in winter; call or check FedUp's calendar."),
    4: ([(WEEKDAYS, "12:00", "13:00", "meal"), (WEEKDAYS, "17:30", "18:30", "meal"), ([SAT, SUN], "15:00", "16:00", "meal")],
        "Inside the Delonis Center. Closed Thanksgiving."),
    5: ([([SAT], "10:30", "11:30", "pantry", {"weeks": [1, 3]})], ""),
    6: ([(WEEKDAYS, "12:00", "15:30", "pantry")], "Outside these hours, call for an appointment."),
    7: ([([SAT], "11:00", "14:00", "pantry", {"weeks": [3]})], "All are welcome."),
    8: ([([FRI], "11:00", "12:30", "pantry")], ""),
    9: ([([SAT], "10:30", "12:00", "pantry", {"weeks": [2, 4]})], "Emergency help: leave a message to arrange an appointment."),
    10: ([([FRI], "12:00", "13:30", "pantry", {"weeks": [1, 3]})], ""),
    11: ([([SAT], "10:00", "12:00", "pantry", {"weeks": [1, 2]})], ""),
    12: ([([WED], "15:00", "17:00", "pantry")], "One visit per week."),
    13: ([([MON, TUE, WED, THU], "12:00", "17:00", "pantry")], "For EMU students, alumni, and staff with an EMU ID. Others can get a one-time community box."),
    14: ([([WED], "17:00", "18:00", "meal")], "Free hot meal."),
    15: ([([TUE], "13:00", "15:00", "pantry")], "All are welcome. Delivery available for neighbors who can't pick up."),
    16: ([([SUN, MON, TUE, THU, FRI, SAT], "17:00", "18:00", "meal"),
          ([TUE], "12:30", "14:30", "pantry", {"appt": True}), ([WED], "16:00", "18:00", "pantry", {"appt": True}),
          ([FRI], "09:30", "11:30", "pantry", {"appt": True}), ([SAT], "10:00", "11:30", "pantry", {"appt": True})],
         "Carry-out meals need no appointment. Food pantry is by appointment only."),
    17: ([([MON], "09:30", "12:00", "grocery"), ([THU], "12:30", "15:00", "grocery"), ([SAT], "11:00", "12:30", "grocery"),
          ([MON, TUE, FRI], "16:00", "18:00", "grocery", {"appt": True})],
         "Walk-up groceries need no appointment. Farm Stand produce needs a reserved spot."),
    18: ([([THU], "13:00", "15:00", "pantry", {"weeks": [2, 4]})], "Open to everyone. Emergency help available."),
    19: ([([TUE], "11:00", "13:00", "pantry")], "Every other Tuesday. Call to see if it's open this week."),
    20: ([([MON], "14:30", "16:00", "pantry")], "Hot meal on 1st and 3rd Mondays, October to March."),
    21: ([([SAT], "09:30", "11:30", "pantry", {"weeks": [2, 4]})], ""),
    22: ([([MON, TUE], "13:00", "16:00", "pantry"), ([THU], "09:00", "12:00", "pantry"), ([THU], "13:00", "16:00", "pantry")],
         "Hours depend on staffing; call ahead. One visit per week across Packard Health pantries."),
    23: ([([MON], "11:00", "13:00", "pantry"), ([THU], "15:00", "18:00", "pantry"), ([TUE], "17:00", "18:30", "meal")], "Choice walk-in pantry."),
    24: ([([FRI], "16:30", "18:00", "pantry", {"weeks": [2, 4]})], ""),
    25: ([([MON], "11:30", "12:30", "pantry")], ""),
    26: ([([TUE], "13:00", "18:30", "pantry", {"appt": True}), ([WED], "09:00", "13:00", "pantry", {"appt": True})],
         "Sign up ahead for a pickup time."),
    27: ([([THU], "18:00", "19:30", "pantry")], ""),
    28: ([([WED], "14:00", "18:00", "pantry")], "Open April to December."),
    29: ([([TUE], "18:00", "19:30", "pantry", {"weeks": [2, 3]})], ""),
    30: ([([TUE], "11:30", "13:00", "pantry", {"weeks": [2]})], ""),
    31: ([([SAT], "11:00", "13:00", "pantry", {"weeks": [4]})], "All are welcome."),
    32: ([([THU], "14:00", "15:00", "pantry", {"weeks": [3]}), ([SAT], "10:30", "11:30", "pantry", {"rule": "after3rdThu"})], "All are welcome."),
    33: ([([MON, FRI], "10:30", "16:00", "pantry")], "Maggie's Marketplace, 4th floor by Family Medicine. Hours may vary."),
    34: ([([MON], "11:00", "18:00", "pantry", {"appt": True})], "Appointment only."),
    35: ([([TUE], "17:00", "19:00", "pantry"), ([WED], "10:00", "14:00", "pantry"), ([THU], "10:00", "15:00", "pantry")], "Thursday hours are summer hours."),
    36: ([([SAT], "09:30", "11:30", "pantry", {"weeks": [1, 2, 3, 4]})], "Serves the Milan area."),
    37: ([([MON, TUE, THU], "09:00", "16:00", "pantry"), ([WED], "12:00", "19:00", "pantry"), ([FRI], "11:00", "16:00", "pantry")], "Serves Dexter and Chelsea."),
    38: ([([MON, TUE, THU, FRI], "09:00", "16:00", "pantry"), ([WED], "09:00", "19:00", "pantry")], "Serves Dexter and Chelsea."),
    39: ([([WED], "20:15", "20:45", "pantry"), ([SUN], "12:30", "13:00", "pantry")], "Call for details."),
    40: ([([MON, WED, THU], "09:00", "16:00", "pantry", {"appt": True}), ([TUE], "12:00", "19:00", "pantry", {"appt": True})],
         "Manchester school district residents (48158). By appointment."),
    41: ([([WED], "13:00", "15:00", "pantry", {"weeks": [3]})], "Location changes monthly. Call for this month's address."),
    42: ([([MON], "10:00", "12:00", "pantry"), ([MON], "13:00", "18:00", "pantry"), ([TUE, WED], "10:00", "12:00", "pantry"),
          ([TUE, WED], "13:00", "16:00", "pantry"), ([THU], "10:00", "12:00", "pantry")], "Families in the Saline Area School District."),
    43: ([([TUE], "15:30", "17:30", "pantry", {"weeks": [4]})], ""),
    44: ([([TUE], "10:00", "18:00", "pantry")], "Northfield Township and the Whitmore Lake area."),
}


def mins(hhmm):
    h, m = hhmm.split(":")
    return int(h) * 60 + int(m)


def slug(name):
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:48]


raw = json.load(open(ROOT / "data/food_resources_raw.json"))
assert len(raw) == len(SCHED), f"{len(raw)} listings but {len(SCHED)} schedules: update SCHED"
out = []
for i, r in enumerate(raw):
    entries, note = SCHED[i]
    sched = []
    for e in entries:
        days, o, c, kind = e[:4]
        extra = e[4] if len(e) > 4 else {}
        sched.append({"days": days, "open": mins(o), "close": mins(c), "kind": kind, **extra})
    kinds = {s["kind"] for s in sched}
    out.append({
        "id": slug(r["name"]),
        "name": r["name"].replace("Serivce", "Service"),
        "type": "Hot meal" if kinds == {"meal"} else "Groceries" if kinds == {"grocery"} else "Pantry + meals" if "meal" in kinds else "Pantry",
        "address": r["address"], "city": r["city"], "zip": r["zip"],
        "lat": r["lat"], "lon": r["lon"],
        "phone": r["phone"], "website": r["website"],
        "hours_text": r["hours_text"], "note": note,
        "emergency": r["emergency"].lower().startswith("yes"),
        "snap_help": r["snap_help"].lower().startswith("yes"),
        "sched": sched,
        "source": "foodgatherers.org food list",
        "copied": "2026-10-28",
        "last_verified": "",
    })
extra_path = ROOT / "data/food_resources_extra.json"  # written by 03_add_findhelp_sites.py
if extra_path.exists():
    extra = json.load(open(extra_path))
    for r in out:
        r.update(extra["extra_fields"].get(r["id"], {}))
    out += extra["sites"]
added_path = ROOT / "data/food_resources_added.json"  # written by 03b_add_candidates.py
if added_path.exists():
    added = json.load(open(added_path))
    for r in out:
        r.update(added["extra_fields"].get(r["id"], {}))
    out += added["sites"]
json.dump(out, open(ROOT / "data/food_resources.json", "w"), indent=1, ensure_ascii=False)
print(len(out), "sites written")
