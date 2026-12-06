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
TILES = [[46.373,30.684,46.393,30.708],[46.373,30.707,46.393,30.730],[46.392,30.684,46.411,30.708],[46.392,30.707,46.411,30.730]]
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
    b=",".join(map(str,BBOX))
    merge(query('[out:json][timeout:60];relation["route"="trolleybus"]["ref"~"^(7|12)$"]('+b+')->.r;(.r;node(r.r););out body;'))
    elements=list(index.values())
    streets=[e for e in elements if e.get("tags",{}).get("highway") and e.get("geometry")]
    cemetery=[e for e in elements if e.get("tags",{}).get("landuse")=="cemetery"]
    refs=sorted({str(e.get("tags",{}).get("ref")) for e in elements if e.get("type")=="relation" and e.get("tags",{}).get("route")=="trolleybus"})
    if len(streets)<200 or not cemetery or not {"7","12"}.issubset(refs):
        raise ValueError(f"Incomplete snapshot: {len(streets)} roads, {len(cemetery)} cemeteries, routes {refs}")
    data={"elements":elements,"walks":{"region":"tairov-v1","bbox":BBOX,"source":"OpenStreetMap contributors; ODbL","routeRefs":refs}}
    OUT.parent.mkdir(exist_ok=True)
    tmp=OUT.with_suffix(".tmp")
    tmp.write_text(json.dumps(data,ensure_ascii=False,separators=(",",":"))+"\n",encoding="utf-8")
    tmp.replace(OUT)
if __name__=="__main__":
    main()
