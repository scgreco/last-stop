# TheRide GTFS feed: snapshot summary

Downloaded from https://www.theride.org/sites/default/files/google/google_transit.zip into `raw/`. Replaces S1000302 (downloaded Nov 3).

| | |
|---|---|
| `feed_info.txt` version | **S1000304** |
| Feed start–end (`feed_info`) | 2026-11-15 – 2027-01-23 |
| Service calendar (`calendar.txt`) | 2026-11-15 – 2027-01-23 |
| Server `Last-Modified` | Sun, 15 Nov 2026 04:10 GMT |
| Zip SHA-256 | `9c51bf75a481fa3cc9768a649d824a2e4ad2fd04353290b3633ade805977bae5` |
| Downloaded | 2026-12-01 |
| Mobility Database (mdb-415) | Not re-checked for S1000304. As of Nov 3 it listed the old feed (S1000302), 30 routes, "No errors" in validation |

## Size

- 30 routes, 1,072 stops (no stations/parent stops), 5,622 trips, 143,216 stop times.
- Connections (stop-to-stop hops) per service day: **weekday (service 3) 50,312 · holiday weekday (service 4) 33,493 · Saturday 30,354 · Sunday 23,435**.
- Latest time in the feed: 24:42 (0:42 AM the next day), unchanged.
- `frequencies.txt`, `fare_attributes.txt`, `fare_rules.txt`: headers only (empty), unchanged.
- 1,287 stop times are drop-off only and 771 pickup only (`pickup_type`/`drop_off_type` = 1). The router must respect these.
- Counts are higher than the Nov 3 feed (weekday 49,558, Saturday 29,928, Sunday 23,148) for two reasons. Service 4 adds trips. Stop lists were also revised on existing trips: 772 of 2,063 weekday trips, 459 of 1,208 Saturday trips and 337 of 964 Sunday trips differ in stops or stop times. Route trip counts and first/last departures are unchanged for services 1–3. Trip IDs were renumbered, so trips can't be matched one-to-one across feeds.

### Stops

1,060 → 1,072. Twelve stops were added and none removed or renamed:

4 Michigan + Prospect · 52 Eisenhower + Waymarket · 193 Broadway + Wall · 474 Glazier Way + Bardstown · 564 Washtenaw + Chalmers · 631 Cross + Courtland · 640 Cross + Courtland · 734 Main + Madison · 896 Summit + Main · 1121 Glazier + Bardstown · 1340 Ellsworth + Ardis · 1570 Fifth + Ann

## Service IDs

| service_id | Days | Exceptions (`calendar_dates.txt`) |
|---|---|---|
| 3 | Mon–Fri | Regular weekday. **Removed:** 2026-11-26 (Thu), 2026-11-27 (Fri), 2026-12-25 (Fri), 2026-12-28 to 12-31 (Mon–Thu), 2027-01-01 (Fri) |
| 4 | Mon–Fri | Holiday weekday schedule. **Added:** 2026-11-27 (Fri), 2026-12-28 to 12-31 (Mon–Thu). **Removed:** the other 45 weekdays in its range (Nov 16 – Jan 22), including Nov 26, Dec 25 and Jan 1 |
| 1 | Sat | none |
| 2 | Sun | none |

Service 4 is the only service with added dates. On a date with no active service, the feed shows **no service at all**. That applies to Nov 26, Dec 25 and Jan 1.

### Holiday flags

- **The new feed encodes holidays correctly.** The Nov 3 feed's removal of Thu Nov 19 is gone, so Nov 19 runs regular weekday service (service 3).
- **Thanksgiving is Thu Nov 26, 2026: no buses.** Services 3 and 4 are both removed that day.
- **Fri Nov 27 runs the holiday weekday schedule (service 4),** not the regular weekday schedule. Service 4 is not the Saturday schedule: it includes routes 61, 62 and 65, which run on no Saturday.
- Dec 25 and Jan 1: no service. Dec 28–31: holiday weekday schedule (service 4).
- **Wed Dec 9 is a normal weekday (service 3).** Service 4 is not active. Each route's trip count and first/last departure match the Nov 3 feed for this day (checked route by route; see Routes).
- The Sep 7 (Labor Day) exception from the Nov 3 feed is gone. The calendar now starts Nov 15.

## Transfers

Unchanged from the Nov 3 feed (`transfers.txt` is byte-identical).

`transfers.txt` has 17 rows, all `transfer_type 2`, with `min_transfer_time` = 10, between the five **Ypsilanti Transit Center** bays (stops 101, 103, 108, 170, 1338).
- The GTFS spec measures `min_transfer_time` in **seconds**, so 10 means 10 seconds. An earlier draft of this summary said 10 minutes; that was wrong.
- Our general transfer rule (walk + 2 minutes) is stricter, so this file has no practical effect on routing.
- There are no rows for Blake Transit Center. In this feed, BTC appears as **"Temp BTC endpt"** (stops 1605, 1606). Buses only arrive there; departures leave from temporary stops on Fifth, Washington and Division.

## Routes: first and last departure at any stop

Times are the earliest and latest departures anywhere on the route. "+1" means after midnight. Recomputed from the new feed for service 3 (weekday), service 1 (Saturday) and service 2 (Sunday). Every trip count and first/last time matches the Nov 3 feed.

| Route | Name | Color | Weekday trips | Weekday span | Sat trips | Sat span | Sun trips | Sun span |
|---|---|---|---|---|---|---|---|---|
| 3 | Huron River | #666633 | 62 | 6:15–0:42+1 | 56 | 7:15–0:42+1 | 46 | 8:15–21:42 |
| 4 | Washtenaw | #993399 | 164 | 6:02–0:26+1 | 68 | 7:00–0:26+1 | 54 | 8:00–21:56 |
| 5 | Packard | #6666ff | 119 | 6:08–0:27+1 | 57 | 7:00–0:12+1 | 48 | 8:00–22:00 |
| 6 | Ellsworth - State | #cc3399 | 122 | 6:15–0:42+1 | 56 | 7:15–0:42+1 | 46 | 8:15–21:42 |
| 22 | Pontiac - Dhu Varren | #6666ff | 60 | 6:05–0:12+1 | 57 | 7:00–23:57 | 49 | 8:00–21:57 |
| 23 | Plymouth | #993399 | 123 | 5:48–0:25+1 | 67 | 7:15–0:19+1 | 48 | 8:15–21:57 |
| 25 | Ann Arbor - Saline Rd | #666633 | 63 | 6:03–0:12+1 | 58 | 7:00–0:12+1 | 49 | 8:00–21:47 |
| 26 | Scio Church | #993399 | 61 | 6:15–23:58 | 57 | 7:15–23:58 | 49 | 7:58–21:12 |
| 27 | W Stadium - Oak Valley | #993300 | 62 | 6:15–0:06+1 | 56 | 7:05–0:06+1 | 47 | 8:05–21:27 |
| 28 | Pauline | #6666ff | 73 | 5:49–23:42 | 56 | 7:15–23:42 | 49 | 7:57–21:42 |
| 30 | Jackson Rd | #993399 | 63 | 6:00–23:57 | 56 | 7:00–23:42 | 48 | 8:00–21:42 |
| 31 | Dexter Ave | #006666 | 59 | 6:24–23:42 | 56 | 7:15–23:42 | 46 | 8:15–20:42 |
| 32 | Miller - Maple | #cc6600 | 61 | 6:15–0:12+1 | 57 | 7:15–0:12+1 | 48 | 8:15–21:38 |
| 33 | Newport | #0080c0 | 62 | 6:15–23:57 | — | — | — | — |
| 34 | Maple - Dexter | #008000 | 22 | 6:11–18:27 | — | — | — | — |
| 42 | Forest - MacArthur | #cc6600 | 61 | 5:56–23:57 | 57 | 6:56–23:57 | 49 | 7:56–21:57 |
| 43 | E Michigan Ave | #666633 | 60 | 6:00–23:27 | 56 | 7:00–23:27 | 48 | 8:00–21:27 |
| 44 | Ecorse - Tyler | #003366 | 61 | 6:15–23:57 | 55 | 7:15–23:57 | 47 | 7:57–21:12 |
| 45 | Grove | #6666ff | 60 | 6:00–23:27 | 56 | 7:00–23:27 | 48 | 8:00–21:27 |
| 46 | Paint Creek | #006666 | 62 | 6:00–23:42 | 56 | 7:00–23:42 | 48 | 8:00–21:42 |
| 47 | Harriet - W Michigan | #993300 | 62 | 6:00–23:57 | 56 | 7:00–23:57 | 47 | 8:00–21:45 |
| 61 | U-M Miller | #993399 | 51 | 6:15–19:12 | — | — | — | — |
| 62 | U-M - State | #cc6600 | 142 | 6:04–23:35 | — | — | — | — |
| 63 | U-M - Pontiac | #cc6600 | 17 | 6:45–18:06 | — | — | — | — |
| 64 | Geddes - E Stadium | #006666 | 21 | 6:24–18:21 | — | — | — | — |
| 65 | U-M - Plymouth - Greenhills | #003366 | 56 | 6:35–21:10 | — | — | — | — |
| 66 | Carpenter - Huron Pkwy | #993300 | 64 | 6:05–0:02+1 | 58 | 7:05–0:02+1 | — | — |
| 67 | Eisenhower - Golfside | #666633 | 61 | 6:18–0:03+1 | 57 | 7:06–0:06+1 | 50 | 7:58–22:06 |
| 68 | Harris - Ford | #00ff00 | 61 | 6:00–23:58 | — | — | — | — |
| 104 | Washtenaw Express | #00ffff | 48 | 6:28–18:45 | — | — | — | — |

Route names are cleaned for display (the feed has "ELLSWORTH - STATE", "U-M - PLYMOUTH - GREENHILLS", "Eisenhower- Golfside").

**Saturday:** 21 routes. **Sunday:** 20 routes, mostly ending 21:00–22:00. Weekday-only routes: 33, 34, 61–65, 68, 104. Route 66 runs Saturday but not Sunday.

**Holiday weekday (service 4):** 24 routes (not 33, 34, 63, 64, 68 or 104). All 24 run fewer trips than on service 3, e.g., route 4: 71 vs 164; route 61: 25 vs 51; route 65: 29 vs 56. Most first departures are 7:00–7:15.

### Colors

Route colors are unchanged: `routes.txt` is byte-identical to the Nov 3 file.

- Colors repeat across routes: #993399 is used by 6 routes and #6666ff by 5.
- Every route has `route_text_color` ffffff. White text fails contrast on 104 (#00ffff, 1.25:1) and 68 (#00ff00, 1.37:1), and is under 4.5:1 on #6666ff, #cc6600 and #0080c0.
- Plan: keep the route color, and pick dark or white chip text by computed contrast. The chip text is the only change.
