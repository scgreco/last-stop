"""Turn TheRide's GTFS feed (data/gtfs/raw/) into data/transit.json, the compact timetable the app routes on.

The app runs a Connection Scan in the browser, so this only reshapes the feed. It never adds or edits trips.
Display names get light cleanup: "+" becomes "&", "Ctr" becomes "Center", and the temporary Blake Transit Center
stops ("Temp BTC endpt") are labeled as Blake Transit Center.

Output (all indexes are positions in the arrays):
  v, start, end, fetched   feed_version, calendar window, download date
  stops   {n: names, la/lo: lat/lon x 1e5}
  routes  [[short name, long name, color, text color]]
  heads   destination text ("Blake Transit Center")
  trips   [[route, head, service, first departure (s after midnight), [stops], [seconds since the previous stop], flags?]]
          flags: [[position, 1 = no pickup | 2 = no drop-off]], only when a trip has any
  svc     service_ids; cal: {start: date, m: one bitmask per day (bit i = svc[i] runs)}
  xfer    [[from stop, to stop, minutes]] from transfers.txt (min_transfer_time is seconds per the GTFS spec; rounded up)
  flags   {YYYYMMDD: note}: dates with no buses, or with a different schedule than usual for that kind of day
          (holidays, as the feed encodes them)

Usage:
  python3 -I pipeline/04_parse_gtfs.py              # rebuild from data/gtfs/raw/
  python3 -I pipeline/04_parse_gtfs.py --download   # fetch the current feed first (TheRide's terms: refresh within 3 business days)
Then run site/build.sh.
"""
import csv, datetime as dt, io, json, re, sys, urllib.request, zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "gtfs" / "raw"
URL = "https://www.theride.org/sites/default/files/google/google_transit.zip"


def download():
    RAW.mkdir(parents=True, exist_ok=True)
    data = urllib.request.urlopen(URL, timeout=60).read()
    (RAW / "google_transit.zip").write_bytes(data)
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        for n in z.namelist():
            if n.endswith(".txt") and "/" not in n:
                (RAW / n).write_bytes(z.read(n))
    (RAW / "FETCHED").write_text(dt.date.today().isoformat())


def rows(name):
    with open(RAW / name, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def secs(s):
    h, m, x = map(int, s.split(":"))
    return h * 3600 + m * 60 + x


def hexc(c, fallback):
    """A GTFS colour as #rrggbb, or the fallback when the feed sends anything else (the app puts it in a style attribute)."""
    c = (c or "").strip().lower()
    return "#" + (c if re.fullmatch(r"[0-9a-f]{6}", c) else fallback)


def clean(name):
    name = re.sub(r"\s+", " ", name.replace("+", "&")).strip()
    name = re.sub(r"\bCtr\b\.?", "Center", name)
    if name.startswith("Temp BTC endpt"):
        return "Blake Transit Center (temporary stop)"
    if name == "YTC - EndPt":
        return "Ypsilanti Transit Center"
    return re.sub(r"^YTC - ", "Ypsilanti Transit Center, ", name)


def dest(headsign):
    m = re.search(r"\bto\b\s+(.*)", headsign, re.I)
    d = (m.group(1) if m else headsign).replace("+", "&")
    d = re.sub(r"\s+", " ", re.sub(r"\bCtr\b\.?|\bCENTER\b", "Center", d)).strip()
    return d[:1].upper() + d[1:]


def ymd(s):
    return dt.date(int(s[:4]), int(s[4:6]), int(s[6:]))


def main():
    if "--download" in sys.argv:
        download()
    info = rows("feed_info.txt")[0]
    fetched = (RAW / "FETCHED").read_text().strip() if (RAW / "FETCHED").exists() else "2026-11-03"

    stops = rows("stops.txt")
    sidx = {s["stop_id"]: i for i, s in enumerate(stops)}
    routes = sorted(rows("routes.txt"), key=lambda r: (len(r["route_short_name"]), r["route_short_name"]))
    ridx = {r["route_id"]: i for i, r in enumerate(routes)}
    cal = rows("calendar.txt")
    svc = [c["service_id"] for c in cal]
    vidx = {s: i for i, s in enumerate(svc)}

    heads, hidx = [], {}
    trips = {}
    for t in rows("trips.txt"):
        h = dest(t["trip_headsign"])
        if h not in hidx:
            hidx[h] = len(heads); heads.append(h)
        trips[t["trip_id"]] = {"r": ridx[t["route_id"]], "h": hidx[h], "s": vidx[t["service_id"]], "st": []}
    for st in rows("stop_times.txt"):
        trips[st["trip_id"]]["st"].append((int(st["stop_sequence"]), sidx[st["stop_id"]], secs(st["departure_time"]),
                                           (st["pickup_type"] == "1") | (st["drop_off_type"] == "1") << 1))
    out_trips = []
    for t in trips.values():
        st = sorted(t["st"])
        if len(st) < 2:
            continue
        times = [x[2] for x in st]
        row = [t["r"], t["h"], t["s"], times[0], [x[1] for x in st], [b - a for a, b in zip(times, times[1:])]]
        fl = [[i, x[3]] for i, x in enumerate(st) if x[3]]
        if fl:
            row.append(fl)
        out_trips.append(row)
    out_trips.sort(key=lambda r: (r[2], r[0], r[3]))

    start = min(ymd(c["start_date"]) for c in cal)
    end = max(ymd(c["end_date"]) for c in cal)
    removed, added = {}, {}
    for e in rows("calendar_dates.txt"):
        (removed if e["exception_type"] == "2" else added).setdefault(e["date"], set()).add(e["service_id"])
    days = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
    masks, d = [], start
    while d <= end:
        k = d.strftime("%Y%m%d")
        on = {c["service_id"] for c in cal if c[days[d.weekday()]] == "1" and ymd(c["start_date"]) <= d <= ymd(c["end_date"])}
        on = (on - removed.get(k, set())) | added.get(k, set())
        masks.append(sum(1 << vidx[s] for s in on))
        d += dt.timedelta(days=1)

    # Flag only dates that differ from the usual schedule for that kind of day. A feed can switch one service_id
    # off on most days (S1000304's holiday service 4), so "a service was removed" doesn't mean "no buses".
    kind = lambda d: "wk" if d.weekday() < 5 else ("sat" if d.weekday() == 5 else "sun")
    dates = [start + dt.timedelta(days=i) for i in range(len(masks))]
    usual = {}
    for d, m in zip(dates, masks): usual.setdefault(kind(d), []).append(m)
    usual = {k: max(set(v), key=v.count) for k, v in usual.items()}
    flags = {}
    for d, m in zip(dates, masks):
        if m == 0: flags[d.strftime("%Y%m%d")] = "TheRide's published schedule shows no buses on this date."
        elif m != usual[kind(d)]: flags[d.strftime("%Y%m%d")] = "TheRide runs a holiday schedule on this date. Trips may differ from a normal day."

    out = {
        "v": info.get("feed_version", ""), "start": start.isoformat(), "end": end.isoformat(), "fetched": fetched,
        "stops": {"n": [clean(s["stop_name"]) for s in stops],
                  "la": [round(float(s["stop_lat"]) * 1e5) for s in stops],
                  "lo": [round(float(s["stop_lon"]) * 1e5) for s in stops]},
        "routes": [[r["route_short_name"], re.sub(r"\s*-\s*", " - ", r["route_long_name"]).title().replace("U-M", "U-M").replace("U-m", "U-M"),
                    hexc(r["route_color"], "5a6b85"), hexc(r["route_text_color"], "ffffff")] for r in routes],
        "heads": heads, "trips": out_trips,
        "svc": svc, "cal": {"start": start.isoformat(), "m": masks},
        "xfer": [[sidx[x["from_stop_id"]], sidx[x["to_stop_id"]], -(-int(x["min_transfer_time"] or 0) // 60)]
                 for x in rows("transfers.txt") if x["transfer_type"] == "2"],
        "flags": dict(sorted(flags.items())),
    }
    path = ROOT / "data" / "transit.json"
    path.write_text(json.dumps(out, separators=(",", ":")))
    print(f"{path.relative_to(ROOT)}: feed {out['v']}, {len(stops)} stops, {len(routes)} routes, {len(out_trips)} trips, "
          f"{out['start']}..{out['end']}, {path.stat().st_size / 1e6:.2f} MB")


if __name__ == "__main__":
    main()
