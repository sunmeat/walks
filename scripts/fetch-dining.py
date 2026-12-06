#!/usr/bin/env python3
"""Offline public dining POI snapshot for the current Walks map, ODbL."""
import json,pathlib,time,urllib.parse,urllib.request
ROOT=pathlib.Path(__file__).resolve().parents[1]
ENDPOINTS=("https://overpass.private.coffee/api/interpreter","https://overpass-api.de/api/interpreter")
TILES=[(46.365,30.684,46.395,30.735),(46.394,30.684,46.425,30.735),(46.365,30.734,46.425,30.780),(46.424,30.725,46.480,30.785)]
def query(b):
    q='[out:json][timeout:55];nwr["amenity"~"^(restaurant|cafe|fast_food|pub|bar|biergarten|food_court)$"]('+','.join(map(str,b))+');out center;'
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
            if not (t.get("name") or t.get("name:uk") or t.get("brand")): continue
            index[(e["type"],e["id"])]=e
    elements=list(index.values())
    if len(elements)<25: raise ValueError("Incomplete dining snapshot")
    print("Named dining POIs:",len(elements),flush=True)
    path=ROOT/"data"/"dining.json";tmp=path.with_suffix(".tmp")
    tmp.write_text(json.dumps({"elements":elements,"walks":{"region":"dining-v1","source":"OpenStreetMap contributors; ODbL"}},ensure_ascii=False,separators=(",",":"))+"\n",encoding="utf-8")
    tmp.replace(path)
if __name__=="__main__": main()
