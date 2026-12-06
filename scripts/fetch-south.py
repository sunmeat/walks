#!/usr/bin/env python3
"""Build the public OSM south-map snapshot; never invent rail geometry."""
import json
import pathlib
import time
import urllib.parse
import urllib.request
from collections import defaultdict, deque

BBOX = "46.365,30.709,46.398,30.758"
ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "south.json"
ENDPOINTS = ("https://overpass.private.coffee/api/interpreter", "https://overpass-api.de/api/interpreter")
SELECTORS = (
    'way["building"]', 'way["highway"]', 'way["railway"="tram"]',
    'way["barrier"~"^(fence|wall|hedge)$"]',
    'way["natural"~"^(coastline|beach|wood)$"]', 'way["landuse"="forest"]',
    'way["leisure"="park"]', 'relation["leisure"="park"]',
    'way["tourism"~"^(museum|attraction)$"]', 'node["tourism"~"^(museum|attraction)$"]',
    'nwr["amenity"~"^(school|kindergarten|hospital|clinic|police)$"]',
    'nwr["shop"]', 'node["natural"="tree"]',
    'node["railway"~"^(tram_stop|stop)$"]',
    'node["public_transport"="stop_position"]',
    'node["highway"~"^(crossing|stop|give_way)$"]',
)
QUERY = "[out:json][timeout:90];(" + "".join(f"{s}({BBOX});" for s in SELECTORS) + ");out geom;"

def distance(p, q):
    return ((p[0]-q[0])*111_000)**2 + ((p[1]-q[1])*76_000)**2

def validate(data):
    elements = data.get("elements", [])
    graph = defaultdict(set)
    for e in elements:
        if e.get("tags", {}).get("railway") != "tram":
            continue
        if e.get("tags", {}).get("service") in ("yard", "siding"):
            continue
        pts = [(p["lat"], p["lon"]) for p in e.get("geometry", [])]
        for a, b in zip(pts, pts[1:]):
            graph[a].add(b)
            graph[b].add(a)
    if not graph:
        raise ValueError("No mapped tracks")
    start = min(graph, key=lambda p: distance(p, (46.3909156, 30.7456058)))
    end = min(graph, key=lambda p: distance(p, (46.3719048, 30.728808)))
    if distance(start, (46.3909156, 30.7456058)) > 220**2 or distance(end, (46.3719048, 30.728808)) > 160**2:
        raise ValueError(f"Terminal coverage incomplete: nearest start {start}, end {end}; distances {distance(start, (46.3909156, 30.7456058))**.5:.1f}m, {distance(end, (46.3719048, 30.728808))**.5:.1f}m")
    seen = {start}
    queue = deque([start])
    while queue:
        a = queue.popleft()
        for b in graph[a] - seen:
            seen.add(b)
            queue.append(b)
    if end not in seen:
        raise ValueError("Mapped tram graph disconnected; do not publish fabricated connection")
    if not any(e.get("tags", {}).get("leisure") == "park" for e in elements):
        raise ValueError("Missing park geometry")
    if not any(e.get("tags", {}).get("highway") and any(p.get("lat", 90) < 46.38 for p in e.get("geometry", [])) for e in elements):
        raise ValueError("Missing south streets")
    print(f"Validated {len(elements)} OSM objects, {len(graph)} mapped rail vertices; terminal vicinity connected; start={start}, end={end}")

def main():
    last = None
    for endpoint in ENDPOINTS:
        try:
            request = urllib.request.Request(endpoint, data=urllib.parse.urlencode({"data": QUERY}).encode(), headers={"User-Agent":"WalksMapSnapshot/2.0 (+https://github.com/sunmeat/walks)"})
            with urllib.request.urlopen(request, timeout=115) as response:
                data = json.load(response)
            validate(data)
            data["walks"] = {"region": "south-v1", "bbox": [float(x) for x in BBOX.split(",")], "source": "OpenStreetMap contributors; ODbL"}
            OUT.parent.mkdir(parents=True, exist_ok=True)
            tmp = OUT.with_suffix(".tmp")
            tmp.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
            tmp.replace(OUT)
            print(f"Saved {OUT.relative_to(ROOT)}")
            return
        except Exception as error:
            last = error
            print(f"{endpoint}: {error}")
            time.sleep(3)
    raise SystemExit(f"Snapshot not changed: {last}")

if __name__ == "__main__":
    main()
