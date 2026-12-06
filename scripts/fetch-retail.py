#!/usr/bin/env python3
"""Offline public retail and pharmacy POI snapshot for the current Walks map, ODbL."""
import json,pathlib,time,urllib.parse,urllib.request
ROOT=pathlib.Path(__file__).resolve().parents[1]
ENDPOINTS=("https://overpass.private.coffee/api/interpreter","https://overpass-api.de/api/interpreter")
TILES=[(46.33,30.64,46.37,30.70),(46.33,30.70,46.39,30.75),(46.37,30.66,46.405,30.72),(46.39,30.72,46.425,30.75),(46.365,30.75,46.425,30.79),(46.425,30.72,46.48,30.79)]
def query(b):
    box=','.join(map(str,b))
    q='[out:json][timeout:65];(nwr["amenity"~"^(pharmacy|restaurant|cafe|fast_food|food_court)$"]('+box+');nwr["healthcare"="pharmacy"]('+box+');nwr["shop"]('+box+'););out center;'
    last=None
    for ep in ENDPOINTS*3:
        try:
            req=urllib.request.Request(ep,data=urllib.parse.urlencode({"data":q}).encode(),headers={"User-Agent":"WalksMapSnapshot/2.0 (+https://github.com/sunmeat/walks)"})
            with urllib.request.urlopen(req,timeout=80) as r: d=json.load(r)
            if d.get("remark") or not isinstance(d.get("elements"),list): raise ValueError(str(d.get("remark")))
            return d["elements"]
        except Exception as exc:
            last=exc; print(ep,exc,flush=True);time.sleep(3)
    raise RuntimeError(last)
def main():
    index={}
    for b in TILES:
        for e in query(b):
            t=e.get("tags",{})
            if not (t.get("name") or t.get("name:uk") or t.get("brand") or t.get("amenity")=="pharmacy" or t.get("healthcare")=="pharmacy" or t.get("shop") in ("chemist","supermarket","convenience","bakery","coffee")): continue
            index[(e["type"],e["id"])]=e
    elements=list(index.values())
    if len(elements)<25: raise ValueError("Incomplete retail snapshot")
    print("Retail and pharmacy POIs:",len(elements),flush=True)
    path=ROOT/"data"/"retail.json";tmp=path.with_suffix(".tmp")
    tmp.write_text(json.dumps({"elements":elements,"walks":{"region":"retail-v1","source":"OpenStreetMap contributors; ODbL"}},ensure_ascii=False,separators=(",",":"))+"\n",encoding="utf-8")
    tmp.replace(path)
if __name__=="__main__": main()
