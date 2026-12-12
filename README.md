# Last Stop: Food

**Free food you can reach by bus, while it's still open.**
Live at **https://laststop.shawngreco.dev**

Last Stop shows the food pantries and free meals in Washtenaw County, Michigan, that you can actually get to on TheRide buses before they close. Type an address, drop a pin, or use your location; pick a day and time; and it lists the places you can reach, with the bus trip there and back, hours, and what to bring. A county map shows which areas can't reach any free food by bus at a given time.

It started as a student project at the University of Michigan School of Social Work.

Need food right now? Call or text **211**.

## How it works

- **One page, no server logic.** The whole app is `prototype/last-stop-prototype.html` (HTML, CSS and JavaScript in one file). Trips are worked out in the browser from TheRide's published timetable, so a visitor's location never leaves their device.
- **Data:** food sites come from the Food Gatherers food list and the Trinity Health resource directory, with hours and requirements structured by the scripts in `pipeline/`. Bus schedules come from TheRide's GTFS feed (`pipeline/04_parse_gtfs.py` → `data/transit.json`).
- **Maps:** MapLibre with OpenFreeMap tiles. Typed addresses are looked up with OpenStreetMap Nominatim.
- **Hosting:** a Cloudflare Worker (`site/src/index.js`) serves the page with security headers and a strict Content-Security-Policy.

## Build and deploy

```bash
cd site
npm install
sh build.sh          # wraps the app into public/index.html, inlines the data, writes src/csp.js
npx cf deploy        # or: CI=1 cf deploy
```

`build.sh` must run before every deploy: the CSP pins a hash of each inline script.

## Limits

- Trips follow TheRide's published schedule, not live bus times. Walks are estimated.
- The site list and schedules are a snapshot (December 2026), and hours and rules change. Call ahead.
- Not affiliated with TheRide (AAATA) or Food Gatherers. Transit scheduling, geographic, and real-time data provided by permission of AAATA/TheRide.

## Credits

Code was written with AI help (Claude). The food-site research and checking were done by people.
