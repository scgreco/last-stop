#!/bin/sh
# Wraps the artifact page (which has no <html>/<head>) into a standalone page for Cloudflare.
cd "$(dirname "$0")"
# SRC and OUT can be overridden, e.g. for the glass experiment:
#   SRC=../prototype/experiments/last-stop-glass.html OUT=../site-glass/public/index.html ./site/build.sh
SRC=${SRC:-../prototype/last-stop-prototype.html}
OUT=${OUT:-public/index.html}
{
  printf '<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover, interactive-widget=resizes-content">\n<meta name="color-scheme" content="light dark">\n'
  printf '<style>:root{padding-top:env(safe-area-inset-top,0px);padding-bottom:env(safe-area-inset-bottom,0px)}body{margin:0;font-family:system-ui,sans-serif;font-size:14px}img{max-width:100%%}[hidden]{display:none!important}</style>\n'
  # Share preview (link cards in iMessage, Slack, etc.) and icons. Images live in public/.
  U=https://laststop.shawngreco.dev
  D="Drop a pin and see the free food you can actually reach by bus while it's still open. Washtenaw County."
  printf '<meta name="description" content="%s">\n' "$D"
  printf '<meta property="og:type" content="website">\n<meta property="og:site_name" content="Last Stop">\n'
  printf '<meta property="og:title" content="Last Stop: Food">\n<meta property="og:description" content="%s">\n' "$D"
  printf '<meta property="og:url" content="%s/">\n<meta property="og:image" content="%s/og.png">\n' "$U" "$U"
  printf '<meta property="og:image:width" content="1200">\n<meta property="og:image:height" content="630">\n'
  printf '<meta property="og:image:alt" content="Last Stop on a phone: you can reach 6 places from 826 Madison St, Ypsilanti, Wednesday 5:00 PM.">\n'
  printf '<meta name="twitter:card" content="summary_large_image">\n<meta name="twitter:title" content="Last Stop: Food">\n'
  printf '<meta name="twitter:description" content="%s">\n<meta name="twitter:image" content="%s/og.png">\n' "$D" "$U"
  printf '<link rel="icon" type="image/png" sizes="32x32" href="/favicon-32.png">\n<link rel="icon" type="image/png" sizes="64x64" href="/favicon.png">\n'
  printf '<link rel="apple-touch-icon" href="/apple-touch-icon.png">\n<link rel="manifest" href="/site.webmanifest">\n'
  printf '<meta name="theme-color" content="#03060D">\n<meta name="apple-mobile-web-app-title" content="Last Stop">\n'
  # Title, meta and font links (everything above the first <style>) belong in <head>.
  awk '/<style>/{exit} {print}' "$SRC"
  # Real mode: MapLibre + the Food Gatherers site list (see pipeline/). The artifact copy never gets these.
  # integrity = cdnjs's published SRI for 4.7.1: the browser refuses a changed file.
  printf '<link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/maplibre-gl/4.7.1/maplibre-gl.min.css" integrity="sha512-qN/uDg9bS3IAldWq4lswyC+9ZSoShtfyNDp+FaJhdtXJqdgubHA+s4nB8BajW0m90Y0+RBGbqu2anzbxiQYdHA==" crossorigin="anonymous" referrerpolicy="no-referrer">\n'
  printf '<script src="https://cdnjs.cloudflare.com/ajax/libs/maplibre-gl/4.7.1/maplibre-gl.min.js" integrity="sha512-dXgoFR02YHJ9Fa29P3D/1umNaZ0EXS2N0w29Lm3b/1BK8UDLMdLWDFwuujIyJJdU27/PLuk3dmS1V9NO8ABX1A==" crossorigin="anonymous" referrerpolicy="no-referrer"></script>\n'
  printf '<script>window.LS_REAL=true;window.LS_SITES='
  python3 -I -c 'import json,sys; print(json.dumps(json.load(open(sys.argv[1])), separators=(",", ":")).replace("<", "\\u003c"), end="")' ../data/food_resources.json
  printf ';</script>\n'
  # TheRide's timetable (pipeline/04_parse_gtfs.py): the app routes on it in the browser.
  printf '<script>window.LS_TRANSIT='
  python3 -I -c 'import json,sys; print(json.dumps(json.load(open(sys.argv[1])), separators=(",", ":")).replace("<", "\\u003c"), end="")' ../data/transit.json
  printf ';</script>\n'
  printf '</head>\n<body>\n'
  awk 'f||/<style>/{f=1; print}' "$SRC"
  printf '\n</body>\n</html>\n'
} > "$OUT"

# Content-Security-Policy for the Worker (src/csp.js): only our own inline scripts (by hash) and the hosts the app uses.
# Only for the real site build, not the SRC/OUT experiments.
if [ "$OUT" = "public/index.html" ]; then
python3 -I - "$OUT" src/csp.js <<'PY'
import base64, hashlib, re, sys
html = open(sys.argv[1], encoding="utf-8").read()
inline = re.findall(r"<script>(.*?)</script>", html, flags=re.S)
hashes = " ".join("'sha256-%s'" % base64.b64encode(hashlib.sha256(x.encode()).digest()).decode() for x in inline)
csp = "; ".join([
    "default-src 'self'",
    "script-src 'self' https://cdnjs.cloudflare.com " + hashes,
    "style-src 'self' 'unsafe-inline' https://cdnjs.cloudflare.com https://fonts.googleapis.com",
    "font-src https://fonts.gstatic.com",
    "img-src 'self' data: blob: https://tiles.openfreemap.org",
    "connect-src 'self' https://tiles.openfreemap.org https://nominatim.openstreetmap.org",
    "worker-src blob:", "child-src blob:", "object-src 'none'", "base-uri 'none'",
    "form-action 'self'", "frame-ancestors 'none'", "upgrade-insecure-requests",
])
open(sys.argv[2], "w").write("// Written by build.sh. Do not edit.\nexport const CSP = %r;\n" % csp)
print("csp: %d inline scripts hashed" % len(inline))
PY
fi
