#!/usr/bin/env python3
"""Fetch a reproducible OSM snapshot of the Liustdorfska corridor."""
import json
import pathlib
import time
import urllib.parse
import urllib.request
from collections import defaultdict, deque

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "liustdorf.json"
BBOX = [46.379, 30.699, 46.420, 30.741]
TILES = [[46.379,30.699,46.400,30.741],[46.398,30.699,46.420,30.741]]
ENDPOINTS = ("https://overpass.private.coffee/api/interpreter", "https://overpass-api.de/api/interpreter")
SELECTORS = (
    'way["building"]', 'way["highway"]', 'way["railway"="tram"]',
    'way["barrier"~"^(fence|wall|hedge)$"]', 'way["leisure"="park"]',
    'nwr["amenity"~"^(school|kindergarten|college|university|hospital|clinic)$"]',
    'nwr["shop"]', 'node["natural"="tree"]',
    'node["highway"~"^(crossing|stop|give_way|traffic_signals)$"]',
    'node["traffic_sign"]', 'node["railway"~"^(tram_stop|stop)$"]',
    'node["public_transport"="stop_position"]', 'way["public_transport"="platform"]',
    'way["man_made"="pier"]',
)

def query(q):
    last = None
    for ep in ENDPOINTS:
        try:
            req = urllib.request.Request(ep, data=urllib.parse.urlencode({"data": q}).encode(),
                headers={"User-Agent":"WalksMapSnapshot/2.0 (+https://github.com/sunmeat/walks)"})
            with urllib.request.urlopen(req, timeout=125) as response:
                data = json.load(response)
            if data.get("remark") or not isinstance(data.get("elements"), list):
                raise ValueError(data.get("remark", "Invalid response"))
            return data["elements"]
        except Exception as exc:
            last = exc
            print(ep, exc, flush=True)
            time.sleep(2)
    raise RuntimeError(last)

def distance(a,b):
    return ((a[0]-b[0])*111000)**2 + ((a[1]-b[1])*76000)**2

def validate(elements):
    graph = defaultdict(set)
    for e in elements:
        t = e.get("tags", {})
        if t.get("railway") != "tram" or t.get("service") in ("yard","siding"):
            continue
        pts = [(p["lat"],p["lon"]) for p in e.get("geometry",[])]
        for a,b in zip(pts,pts[1:]):
            graph[a].add(b)
            graph[b].add(a)
    if not graph:
        raise ValueError("No mapped tram tracks")
    # Public stop positions from the existing tram-stops.json snapshot.
    targets = [(46.4143917,30.7272363),(46.3841692,30.7206036)]
    a,b = [min(graph,key=lambda x:distance(x,t)) for t in targets]
    if any(distance(p,t)>100**2 for p,t in zip((a,b),targets)):
        raise ValueError("Missing terminal vicinity")
    seen={a}; queue=deque([a])
    while queue:
        for v in graph[queue.popleft()]-seen:
            seen.add(v);queue.append(v)
    if b not in seen:
        raise ValueError("Disconnected Liustdorfska track")
    streets=[e for e in elements if e.get("tags",{}).get("highway") and e.get("geometry")]
    schools=[e for e in elements if e.get("tags",{}).get("amenity")=="school"]
    if len(streets)<100 or not schools:
        raise ValueError("Missing street or school data")
    refs=sorted({str(e.get("tags",{}).get("ref")) for e in elements if e.get("type")=="relation" and e.get("tags",{}).get("route")=="tram"})
    print(f"Validated {len(elements)} objects; {len(streets)} street ways; {len(schools)} school records; tram relations: {refs}",flush=True)
    return refs

def main():
    index={}
    def merge(items):
        for e in items:
            k=(e["type"],e["id"])
            old=index.get(k)
            if old is None or len(e.get("geometry",[]))>=len(old.get("geometry",[])):
                index[k]=e
    for tile in TILES:
        b=",".join(map(str,tile))
        merge(query("[out:json][timeout:100];("+"".join(f"{s}({b});" for s in SELECTORS)+");out geom;"))
    # Relations are metadata, not fabricated track geometry; only covered member ways are driven.
    b=",".join(map(str,BBOX))
    merge(query('[out:json][timeout:45];relation["route"="tram"]["ref"~"^(13|27)$"]('+b+');out body;'))
    elements=list(index.values())
    refs=validate(elements)
    data={"elements":elements,"walks":{"region":"liustdorf-v1","bbox":BBOX,"source":"OpenStreetMap contributors; ODbL","routeRefs":refs}}
    OUT.parent.mkdir(exist_ok=True)
    tmp=OUT.with_suffix(".tmp")
    tmp.write_text(json.dumps(data,ensure_ascii=False,separators=(",",":"))+"\n",encoding="utf-8")
    tmp.replace(OUT)
if __name__=="__main__":
    main()
