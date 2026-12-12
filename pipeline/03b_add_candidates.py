"""Write data/food_resources_added.json: food sites found in the Nov 22 discovery pass (data/candidates.csv), approved by review.

Also carries CORRECTIONS for a site already on the Food Gatherers list (matched by id). Those fields
are applied by 02_structure_hours.py. The id does not change.

Run order: 03 -> 03b -> 02 -> 05. 02_structure_hours.py appends these rows to data/food_resources.json,
so run this script before 02.

Geocodes come from OpenStreetMap Nominatim and are cached in data/geocode_cache.json.

Usage: python3 -I pipeline/03b_add_candidates.py
"""
import json, re, time, urllib.parse, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MON, TUE, WED, THU, FRI, SAT, SUN = 1, 2, 3, 4, 5, 6, 0
WEEKDAYS = [MON, TUE, WED, THU, FRI]
SRC = "Food Gatherers food list (re-checked 2026-11-22)"

# (name, address, city, zip, phone, website, schedule entries, who can go, good to know, hours as listed[, source])
# schedule entry: (days, open, close, kind, extra) as in 02_structure_hours.py
SITES = [
    ("St. Andrew's Church – Breakfast at St. Andrew's", "306 N Division St", "Ann Arbor", "48104", "734-663-0518", "https://www.standrewsannarbor.org/",
     [([SUN, MON, TUE, WED, THU, FRI, SAT], "07:30", "08:30", "meal")],
     "All are welcome.", "Free breakfast every day.",
     "Breakfast daily 7:30 – 8:30 AM"),
    ("Peace Neighborhood Center", "1111 N Maple Rd", "Ann Arbor", "48103", "734-662-3564", "https://peaceneighborhoodcenter.org/",
     [([FRI], "10:00", "12:00", "pantry")],
     "", "Open September to May only.",
     "Food pantry: Friday 10:00 AM – 12:00 PM (September – May)"),
    ("First United Methodist Church of Ypsilanti", "209 Washtenaw Ave", "Ypsilanti", "48197", "734-482-8374", "",
     [([MON, TUE, WED], "11:30", "13:00", "meal")],
     "All are welcome.", "Free community meal.",
     "Community meal: Monday – Wednesday 11:30 AM – 1:00 PM"),
    ("FedUp Ministries – HUB Center Thursday Meal", "1515 S Harris Rd", "Ypsilanti", "48198", "", "https://fedupministries.org/",
     [([THU], "15:00", "16:30", "meal")],
     "", "Free hot meal at the Peace HUB Center. Check FedUp's calendar before you go.",
     "Thursday 3:00 – 4:30 PM", "fedupministries.org (checked 2026-11-22)"),
]

# Corrections to a site already on the Food Gatherers list. Keyed by existing id (do not change the id).
# lat/lon are added below from geocoding the new address.
CORRECTIONS = {
    "fedup-ministries-s-washington-st": {
        "address": "300 N Washington St",
        "note": "Free hot meal at First Presbyterian Church, year round. Moved from 16 S Washington St in 2026.",
        "name": "FedUp Ministries – N Washington St",
    },
}


def mins(hhmm):
    h, m = hhmm.split(":")
    return int(h) * 60 + int(m)


def slug(name):
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:48]


cache_path = ROOT / "data/geocode_cache.json"
cache = json.load(open(cache_path)) if cache_path.exists() else {}


def geocode(q):
    if q not in cache:
        url = "https://nominatim.openstreetmap.org/search?" + urllib.parse.urlencode({"q": q, "format": "json", "limit": 1, "countrycodes": "us"})
        req = urllib.request.Request(url, headers={"User-Agent": "LastStop (food access map; laststop.shawngreco.dev)"})
        res = json.load(urllib.request.urlopen(req, timeout=20))
        cache[q] = [float(res[0]["lat"]), float(res[0]["lon"])] if res else None
        time.sleep(1.1)  # Nominatim usage policy: at most 1 request per second
    return cache[q]


fix_ll = geocode("300 N Washington St, Ypsilanti, MI 48197")
assert fix_ll, "no geocode for 300 N Washington St"
CORRECTIONS["fedup-ministries-s-washington-st"].update({"lat": round(fix_ll[0], 7), "lon": round(fix_ll[1], 7)})

out = []
for name, addr, city, zp, phone, web, entries, who, note, hours_text, *rest in SITES:
    source = rest[0] if rest else SRC
    long_addr = re.sub(r"\b(Rd|Dr|St|Blvd)$", lambda m: {"Rd": "Road", "Dr": "Drive", "St": "Street", "Blvd": "Boulevard"}[m.group()], addr)
    ll = geocode(f"{addr}, {city}, MI {zp}") or geocode(f"{long_addr}, {city}, Michigan") or geocode(f"{long_addr}, Washtenaw County, Michigan")
    assert ll, f"no geocode for {addr}"
    sched = []
    for e in entries:
        days, o, c, kind = e[:4]
        sched.append({"days": days, "open": mins(o), "close": mins(c), "kind": kind, **(e[4] if len(e) > 4 else {})})
    kinds = {s["kind"] for s in sched}
    out.append({
        "id": slug(name), "name": name,
        "type": "Hot meal" if kinds == {"meal"} else "Pantry + meals" if "meal" in kinds else "Pantry",
        "address": addr, "city": city, "zip": zp, "lat": round(ll[0], 7), "lon": round(ll[1], 7),
        "phone": phone, "website": web, "hours_text": hours_text, "who": who, "note": note,
        "emergency": False, "snap_help": False, "sched": sched,
        "source": source, "copied": "2026-11-22", "last_verified": "",
    })

json.dump(cache, open(cache_path, "w"), indent=1)
json.dump({"sites": out, "extra_fields": CORRECTIONS}, open(ROOT / "data/food_resources_added.json", "w"), indent=1, ensure_ascii=False)
print(len(out), "added sites written")
