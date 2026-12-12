"""Parse the Food Gatherers food list page into data/food_resources_raw.json.

Usage: python3 -I pipeline/01_parse_food_list.py <saved list.html> data/food_resources_raw.json
"""
import html, json, re, sys
from html.parser import HTMLParser

src, out = sys.argv[1], sys.argv[2]
s = open(src, encoding="utf-8").read()


def text(fragment):
    fragment = re.sub(r"<br\s*/?>", "\n", fragment)
    fragment = re.sub(r"</(p|li|ul|h\d)>", "\n", fragment)
    fragment = re.sub(r"<li>", "• ", fragment)
    fragment = re.sub(r"<[^>]+>", "", fragment)
    lines = [html.unescape(l).replace("\xa0", " ").strip() for l in fragment.split("\n")]
    return "\n".join(l for l in lines if l)


rows = []
for group in re.finditer(r'<table class="pantry-table ([a-z-]+)">(.*?)</table>', s, re.S):
    area = group.group(1)
    for tr in re.findall(r"<tr>(.*?)</tr>", group.group(2), re.S):
        tds = re.findall(r"<td>(.*?)</td>", tr, re.S)
        if len(tds) < 6:
            continue
        name = text(tds[0])
        desc = text(re.sub(r'<p><a [^>]*title="Learn more[^>]*>.*?</a></p>', "", tds[1], flags=re.S))
        web = re.search(r'<a href="([^"]+)"[^>]*title="Learn more', tds[1])
        contact = tds[2]
        street = re.search(r'tribe-street-address">(.*?)</span>', contact, re.S)
        city = re.search(r'tribe-locality">(.*?)</span>', contact, re.S)
        zipc = re.search(r'tribe-postal-code">(.*?)</span>', contact, re.S)
        ll = re.search(r"query=(-?[\d.]+)%2C(-?[\d.]+)", contact)
        phones = re.findall(r"<p>([\d\-\(\)\s\.ext]+)</p>", contact)
        rows.append({
            "area": area,
            "name": name,
            "description": desc,
            "website": web.group(1) if web else "",
            "address": html.unescape(street.group(1).strip()) if street else "",
            "city": html.unescape(city.group(1).strip()) if city else "",
            "zip": zipc.group(1).strip() if zipc else "",
            "lat": float(ll.group(1)) if ll else None,
            "lon": float(ll.group(2)) if ll else None,
            "phone": phones[0].strip() if phones else "",
            "hours_text": text(tds[3]),
            "emergency": text(tds[4]),
            "snap_help": text(tds[5]),
        })
json.dump(rows, open(out, "w"), indent=1, ensure_ascii=False)
print(len(rows), "rows;", sum(r["lat"] is None for r in rows), "missing coords")
