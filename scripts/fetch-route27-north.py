#!/usr/bin/env python3
"""Fetch actual OSM streets/buildings/rails within ~400m of GTFS tram 27 north corridor."""
import json,math,pathlib,time,urllib.request
ROOT=pathlib.Path(__file__).resolve().parents[1]
HEADERS={"User-Agent":"WalksMapSnapshot/2.1 (+https://github.com/sunmeat/walks)"}
DY,DX=.004,.0055
def fetch(s,w,n,e):
    bbox=",".join(f"{v:.7f}" for v in (w,s,e,n))
    url="https://api.openstreetmap.org/api/0.6/map.json?bbox="+bbox
    for k in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url,headers=HEADERS),timeout=90) as r:
                data=json.load(r)["elements"]
            if not any(x["type"]=="way" for x in data): raise ValueError("No mapped ways")
            return data
        except Exception as exc:
            print(bbox,exc,flush=True)
            if k==3: raise
            time.sleep(5*(k+1))
def main():
    variants=json.loads((ROOT/"data/chornomorka.json").read_text())["walks"]["tram27GTFS"]
    tiles=set()
    def around(lat,lon,margin=400):
        if lat<46.412 or lat>46.475:return
        dy=margin/111000;dx=margin/76000
        for i in range(math.floor((lat-dy)/DY),math.floor((lat+dy)/DY)+1):
            for j in range(math.floor((lon-dx)/DX),math.floor((lon+dx)/DX)+1):tiles.add((i,j))
    for v in variants:
        for (a,b),(c,d) in zip(v["points"],v["points"][1:]):
            steps=max(1,math.ceil(math.hypot((a-c)*111000,(b-d)*76000)/120))
            for k in range(steps+1):around(a+(c-a)*k/steps,b+(d-b)*k/steps)
        for stop in v["stops"]:
            if stop["lat"]>46.464:around(stop["lat"],stop["lon"],550)
    if not tiles:raise ValueError("No route 27 northern tiles")
    raw={};coverage=[]
    for i,j in sorted(tiles):
        box=[i*DY,j*DX,(i+1)*DY,(j+1)*DX]
        es=fetch(*box)
        for e in es:raw[(e["type"],e["id"])]=e
        coverage.append(box);print("Verified",box,len(es),flush=True)
        time.sleep(.6)
    out=[]
    for e in raw.values():
        t=e.get("tags",{})
        if e["type"]=="way" and any(k in t for k in ("highway","building","railway","natural","barrier","leisure","landuse","amenity","shop","man_made")):
            if any(("node",n) not in raw for n in e.get("nodes",[])):continue
            g=[{"lat":raw[("node",n)]["lat"],"lon":raw[("node",n)]["lon"]} for n in e.get("nodes",[])]
            if len(g)>=2:out.append({"type":"way","id":e["id"],"tags":t,"geometry":g})
        elif e["type"]=="node" and any(k in t for k in ("amenity","shop","railway","public_transport","natural","addr:housenumber","highway","traffic_sign")):
            out.append({k:e[k] for k in ("type","id","lat","lon","tags")})
    if not any(e["tags"].get("railway")=="tram" for e in out) or not any(e["tags"].get("highway") for e in out):raise ValueError("Missing rails or streets")
    path=ROOT/"data/route27-north.json";tmp=path.with_suffix(".tmp")
    tmp.write_text(json.dumps({"elements":out,"walks":{"region":"route27-north-v1","coverage":coverage,"source":"OpenStreetMap contributors; ODbL; Odesa GTFS 2026-12-05","tram27GTFS":variants}},ensure_ascii=False,separators=(",",":"))+"\n",encoding="utf-8")
    tmp.replace(path);print("Published",len(coverage),"tiles",len(out),"objects",flush=True)
if __name__=="__main__":main()
