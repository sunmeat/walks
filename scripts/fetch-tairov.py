#!/usr/bin/env python3
"""Fetch a reproducible OSM snapshot of the Liustdorfska corridor."""
import json
import pathlib
import time
import urllib.parse
import urllib.request
from collections import defaultdict, deque

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "tairov.json"
BBOX = [46.373, 30.684, 46.411, 30.730]
TILES = [[round(46.373+i*.0095,6),round(30.684+j*.0115,6),round(46.373+(i+1)*.0095+.0002,6),round(30.684+(j+1)*.0115+.0002,6)] for i in range(4) for j in range(4)]
ENDPOINTS = ("https://overpass.private.coffee/api/interpreter", "https://overpass-api.de/api/interpreter")
SELECTORS = (
    'way["building"]', 'way["highway"]', 'way["railway"="tram"]',
    'way["barrier"~"^(fence|wall|hedge)$"]', 'way["leisure"="park"]',
    'nwr["amenity"~"^(school|kindergarten|college|university|hospital|clinic)$"]',
    'nwr["shop"]', 'node["natural"="tree"]',
    'node["highway"~"^(crossing|stop|give_way|traffic_signals)$"]',
    'node["traffic_sign"]', 'node["railway"~"^(tram_stop|stop)$"]',
    'node["public_transport"="stop_position"]', 'way["public_transport"="platform"]',
    'way["landuse"~"^(cemetery|forest)$"]', 'relation["landuse"="cemetery"]', 'way["natural"="wood"]',
    'nwr["amenity"~"^(fast_food|restaurant|grave_yard)$"]', 'node["highway"="bus_stop"]',
)

def query(q):
    last = None
    for ep in ENDPOINTS * 3:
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
            time.sleep(3)
    raise RuntimeError(last)

def main():
    index={}
    def merge(items):
        for e in items:
            k=(e["type"],e["id"])
            old=index.get(k)
            if old is None or len(e.get("geometry",[]))>=len(old.get("geometry",[])):
                index[k]=e
    checkpoint=ROOT / "data" / ".tairov-checkpoint"
    checkpoint.mkdir(exist_ok=True)
    for i,tile in enumerate(TILES):
        b=",".join(map(str,tile))
        path=checkpoint / f"tile-{i}.json"
        if path.exists():
            merge(json.loads(path.read_text(encoding="utf-8")))
            continue
        items=query("[out:json][timeout:90];("+"".join(f"{s}({b});" for s in SELECTORS)+");out geom;")
        path.write_text(json.dumps(items,ensure_ascii=False),encoding="utf-8")
        merge(items)
        print(f"Tile {i+1}/{len(TILES)}: {len(items)} objects",flush=True)
    b=",".join(map(str,BBOX))
    merge(query('[out:json][timeout:60];rel(2248817);out geom;'))
    try:
        merge(query('[out:json][timeout:60];relation["route"="trolleybus"]('+b+')->.r;(.r;node(r.r););out body;'))
    except Exception as exc:
        print("Optional trolley OSM relations unavailable:",exc,flush=True)
    elements=list(index.values())
    streets=[e for e in elements if e.get("tags",{}).get("highway") and e.get("geometry")]
    cemetery=[e for e in elements if e.get("tags",{}).get("landuse")=="cemetery"]
    refs=sorted({str(e.get("tags",{}).get("ref")) for e in elements if e.get("type")=="relation" and e.get("tags",{}).get("route")=="trolleybus"})
    if len(streets)<200 or not any(e.get("id")==2248817 for e in cemetery):
        raise ValueError(f"Incomplete snapshot: {len(streets)} roads, {len(cemetery)} cemeteries, routes {refs}")
    data={"elements":elements,"walks":{"region":"tairov-v1","bbox":BBOX,"source":"OpenStreetMap contributors; ODbL","routeRefs":refs}}
    OUT.parent.mkdir(exist_ok=True)
    tmp=OUT.with_suffix(".tmp")
    tmp.write_text(json.dumps(data,ensure_ascii=False,separators=(",",":"))+"\n",encoding="utf-8")
    tmp.replace(OUT)
if __name__=="__main__":
    main()
