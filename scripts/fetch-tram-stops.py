#!/usr/bin/env python3
"""Snapshot public transport stops, shelters, and cultural landmarks for Walks."""
import json
import pathlib
import urllib.parse
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[1]
BBOX = "46.365,30.709,46.476,30.790"
SELECTORS = [
    'node["railway"="tram_stop"]',
    'node["public_transport"="stop_position"]["tram"="yes"]',
    'nwr["public_transport"="platform"]["tram"="yes"]',
    'nwr["amenity"="shelter"]["shelter_type"="public_transport"]',
    'relation["route"="tram"]["ref"~"^(17|18|19)$"]',
    'nwr["historic"~"^(monument|memorial)$"]',
    'nwr["tourism"~"^(artwork|attraction|museum|viewpoint)$"]',
]
query = "[out:json][timeout:60];(" + "".join(f"{s}({BBOX});" for s in SELECTORS) + ");out geom;"
last = None
for endpoint in ("https://overpass-api.de/api/interpreter", "https://overpass.private.coffee/api/interpreter"):
    try:
        req = urllib.request.Request(endpoint, data=urllib.parse.urlencode({"data":query}).encode(), headers={"User-Agent":"WalksMapSnapshot/2.0 (+https://github.com/sunmeat/walks)"})
        with urllib.request.urlopen(req, timeout=100) as response:
            data = json.load(response)
        stops = [e for e in data["elements"] if e.get("tags",{}).get("railway") == "tram_stop"]
        if len(stops) < 25 or not any(46.401 < e.get("lat",0) < 46.43 and 30.73 < e.get("lon",0) < 30.77 for e in stops):
            raise ValueError("Stop coverage incomplete")
        data["walks"] = {"source":"OpenStreetMap contributors; ODbL","bbox":[float(v) for v in BBOX.split(",")]}
        dest = ROOT / "data" / "tram-stops.json"
        tmp = dest.with_suffix(".tmp")
        tmp.write_text(json.dumps(data,ensure_ascii=False,separators=(",",":"))+"\n",encoding="utf-8")
        tmp.replace(dest)
        print(f"Saved {len(stops)} tram stops and {len(data['elements'])} objects")
        break
    except Exception as exc:
        print(endpoint, exc)
        last = exc
else:
    raise SystemExit(f"Snapshot not changed: {last}")
