"""Write data/food_resources_extra.json: walk-in food sites that are not on the Food Gatherers list.

Source: the Trinity Health Community Resources directory (a findhelp.org site), "Food" search for
48103, read 2026-10-28. Only Washtenaw walk-in or pickup food is kept here. Delivery programs, WIC,
and clinic-only programs belong in the app's "Can't make the trip?" list instead.

Hours come from each listing's hours grid plus its Notes field. When the Notes field narrows the
grid (e.g. "third Wednesday only"), the note wins. 02_structure_hours.py appends these rows to
data/food_resources.json, so run this script first, then 02.

Geocodes come from OpenStreetMap Nominatim and are cached in data/geocode_cache.json.

Usage: python3 -I pipeline/03_add_findhelp_sites.py
"""
import json, re, time, urllib.parse, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MON, TUE, WED, THU, FRI, SAT, SUN = 1, 2, 3, 4, 5, 6, 0
WEEKDAYS = [MON, TUE, WED, THU, FRI]
SRC = "Trinity Health Community Resources (findhelp.org)"

# (name, address, city, zip, phone, website, schedule entries, who can go, good to know, hours as listed)
# schedule entry: (days, open, close, kind, extra) as in 02_structure_hours.py; weeks=[-1] means the last one of the month
SITES = [
    ("Packard Health – West Pantry", "1915 Pauline Blvd", "Ann Arbor", "48103", "734-971-1073", "https://packardhealth.org/new-pantry-hours/",
     [([THU], "10:00", "16:00", "pantry")],
     "Adults 18+. Patients and non-patients welcome.", "One visit per week across all Packard Health pantries. Call before you go.",
     "Thursday 10:00 AM – 4:00 PM"),
    ("Packard Health – Carpenter Pantry", "2650 Carpenter Rd", "Ann Arbor", "48108", "734-971-1073", "https://packardhealth.org/new-pantry-hours/",
     [([MON], "10:00", "12:00", "pantry"), ([MON], "13:00", "16:00", "pantry"), ([TUE, FRI], "13:00", "16:00", "pantry"), ([WED], "08:00", "12:00", "pantry")],
     "Adults 18+. Patients and non-patients welcome.", "One visit per week across all Packard Health pantries. Closed 12–1 on Mondays. Call before you go.",
     "Monday 10:00 AM – 4:00 PM (closed 12–1)\nTuesday 1:00 – 4:00 PM\nWednesday 8:00 AM – 12:00 PM\nFriday 1:00 – 4:00 PM"),
    ("JFS Specialty Food Pantry", "2245 S State St", "Ann Arbor", "48104", "734-769-0209", "https://www.jfsannarbor.org/nourish.html#pantry",
     [([THU], "11:00", "16:00", "pantry")],
     "Washtenaw County residents, up to twice a month.", "Halal, kosher, and allergy-friendly options. Curbside pickup, no appointment. You can also order ahead online.",
     "Thursday 11:00 AM – 4:00 PM"),
    ("Community Action Network – Brick Community Center", "8970 Whittaker Rd", "Ypsilanti", "48197", "734-263-1629", "https://www.canwashtenaw.org/food-assistance",
     [([TUE, WED], "10:00", "14:00", "pantry"), ([THU], "11:00", "15:00", "pantry")],
     "Washtenaw County residents.", "",
     "Tuesday & Wednesday 10:00 AM – 2:00 PM\nThursday 11:00 AM – 3:00 PM"),
    ("Salvation Army – Ann Arbor", "100 Arbana Dr", "Ann Arbor", "48103", "734-668-8353", "https://www.salvationarmyusa.org/usa-central-territory/great-lakes/washtenaw-county-area-command/",
     [([TUE], "09:30", "11:45", "pantry"), ([TUE], "13:15", "15:00", "pantry"), ([THU], "09:00", "16:00", "pantry", {"weeks": [3]})],
     "Anyone in need.", "Weekly pantry on Tuesdays (closed 11:45–1:15). Bags of non-perishables on the third Thursday. Families can get a food basket once a month.",
     "Tuesday 9:30 AM – 3:00 PM (closed 11:45–1:15)\nThird Thursday 9:00 AM – 4:00 PM"),
    ("Ann Arbor Community Center", "625 N Main St", "Ann Arbor", "48104", "734-662-3128", "https://annarbor-communitycenter.org/community-services/",
     [([MON, TUE], "09:00", "12:00", "pantry")],
     "Singles, families, and people experiencing homelessness.", "Call first with your address, phone number, and the names and ages of your household.",
     "Monday & Tuesday 9:00 AM – 12:00 PM"),
    ("Masjid At-Taqwa Food Pantry", "2680 Golfside Rd", "Ann Arbor", "48108", "734-277-5683", "https://masjidattaqwa.org/",
     [([SAT], "15:00", "17:00", "pantry", {"weeks": [-1]})],
     "Michigan residents.", "Last Saturday of the month only.",
     "Last Saturday of the month, 3:00 – 5:00 PM"),
    ("New Progressive Missionary Baptist Church", "5055 Platt Rd", "Ann Arbor", "48108", "734-973-2740", "https://www.npmbcannarbor.com/food-gatherers",
     [([WED], "11:00", "13:00", "pantry", {"weeks": [3]})],
     "Anyone in need.", "Food and clothing. Third Wednesday of the month only.",
     "Third Wednesday, 11:00 AM – 1:00 PM"),
    ("WCC Student Emergency Food Pantry", "4800 E Huron River Dr", "Ann Arbor", "48105", "734-677-5105", "https://www.wccnet.edu/succeed/personal/student-resource-center/",
     [(WEEKDAYS, "08:00", "17:00", "pantry")],
     "Students enrolled in credit classes at Washtenaw Community College.", "Student Resource Center, Room 206. Two bags, twice a semester.",
     "Monday – Friday 8:00 AM – 5:00 PM"),
    ("Maize & Blue Cupboard", "420 S State St", "Ann Arbor", "48109", "734-936-2794", "https://mbc.studentlife.umich.edu/",
     [(WEEKDAYS, "15:00", "19:00", "pantry", {"appt": True}), ([SAT], "14:00", "20:00", "pantry", {"appt": True})],
     "University of Michigan community. Valid U-M ID required.", "Shopping is by appointment (book online). Emergency food bags without one. Basement of Betsy Barbour; use the Maynard entrance.",
     "Monday – Friday 3:00 – 7:00 PM\nSaturday 2:00 – 8:00 PM"),
    ("Journey of Faith – Homelessness Services", "1900 Manchester Rd", "Ann Arbor", "48104", "", "https://www.journeyoffaitha2.org/ministrieshomelessness",
     [([TUE, WED, THU, FRI, SAT], "10:00", "10:30", "pantry", {"appt": True}), ([TUE, WED, THU, FRI, SAT], "13:30", "14:00", "pantry", {"appt": True})],
     "People experiencing homelessness.", "Call ahead for an appointment (10:00 AM or 1:30 PM). Food pantry, meals, showers, laundry, and clothing at one visit.",
     "Appointments Tuesday – Saturday at 10:00 AM and 1:30 PM"),
    ("Ozone House Drop-In Center", "102 N Hamilton St", "Ypsilanti", "48197", "734-485-2222", "https://ozonehouse.org/how-we-help/eat-drop-in/",
     [(WEEKDAYS, "16:00", "16:30", "meal"), ([MON, TUE, WED, FRI], "15:00", "18:00", "pantry"), ([THU], "15:00", "20:00", "pantry")],
     "Youth ages 13–20.", "Meals 4:00–4:30 every weekday. Food pantry, showers, laundry, and phone/internet during drop-in hours.",
     "Drop-in: Monday – Friday 3:00 – 6:00 PM (Thursday until 8:00)\nMeals: weekdays 4:00 – 4:30 PM"),
    ("MISSION – Jimmy Hill House (Purple House)", "3501 Stone School Rd", "Ann Arbor", "48108", "", "http://www.missiona2.org/jimmy-hill-house.html",
     [([SUN], "12:00", "20:00", "pantry"), ([WED, THU, FRI], "10:00", "17:00", "pantry")],
     "People experiencing homelessness.", "Drop-in food, clothing, laundry, and showers. A group meal at 5:45 PM includes free rides home in the Ann Arbor–Ypsi area.",
     "Sunday 12:00 – 8:00 PM\nWednesday – Friday 10:00 AM – 5:00 PM"),
]

# Extra details for sites already on the Food Gatherers list, from the same directory.
EXTRA_FIELDS = {
    "back-door-food-pantry": {"languages": "Arabic, Chinese, English, Spanish"},
    "sos-community-services": {"languages": "Arabic, English, Spanish"},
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


out = []
for name, addr, city, zp, phone, web, entries, who, note, hours_text in SITES:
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
        "source": SRC, "copied": "2026-10-28", "last_verified": "",
    })

json.dump(cache, open(cache_path, "w"), indent=1)
json.dump({"sites": out, "extra_fields": EXTRA_FIELDS}, open(ROOT / "data/food_resources_extra.json", "w"), indent=1, ensure_ascii=False)
print(len(out), "extra sites written")
