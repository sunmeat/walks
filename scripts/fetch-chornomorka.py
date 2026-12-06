#!/usr/bin/env python3
"""Map the southern section of tram 27 and Chornomorka with real OSM geometry.
Official GTFS establishes the corridor; never substitute a line for mapped rails.
"""
import csv,io,json,math,pathlib,time,urllib.request,zipfile
from collections import Counter
ROOT=pathlib.Path(__file__).resolve().parents[1]
GTFS="https://files.mobilitydatabase.org/mdb-2946/mdb-2946-202612050151/mdb-2946-202612050151.zip"
HEADERS={"User-Agent":"WalksMapSnapshot/2.0 (+https://github.com/sunmeat/walks)"}
def read(url,limit=40_000_000):
    last=None
    for attempt in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url,headers=HEADERS),timeout=80) as r: data=r.read(limit+1)
            if len(data)>limit: raise ValueError("Response too large")
            return data
        except Exception as exc:
            last=exc;print(url,exc,flush=True);time.sleep(2+attempt)
    raise RuntimeError(last)
def official():
    with zipfile.ZipFile(io.BytesIO(read(GTFS))) as z:
        def rows(n):
            with z.open(n+".txt") as f: yield from csv.DictReader(io.TextIOWrapper(f,encoding="utf-8-sig"))
        ids={r["route_id"] for r in rows("routes") if r["route_short_name"].strip()=="27" and (int(r["route_type"])==0 or 900<=int(r["route_type"])<1000)}
        trips=[r for r in rows("trips") if r["route_id"] in ids and r.get("shape_id")]
        chosen={shape for shape,_ in Counter(t["shape_id"] for t in trips).most_common(4)}
        reps={shape:next(t["trip_id"] for t in trips if t["shape_id"]==shape) for shape in chosen}
        points={shape:[] for shape in chosen}
        for r in rows("shapes"):
            if r["shape_id"] in chosen: points[r["shape_id"]].append((int(r["shape_pt_sequence"]),float(r["shape_pt_lat"]),float(r["shape_pt_lon"])))
        coords={r["stop_id"]:{"lat":float(r["stop_lat"]),"lon":float(r["stop_lon"]),"name":r["stop_name"]} for r in rows("stops") if r.get("stop_lat") and r.get("stop_lon")}
        bytrip={t:[] for t in reps.values()}
        for r in rows("stop_times"):
            if r["trip_id"] in bytrip and r["stop_id"] in coords: bytrip[r["trip_id"]].append((int(r["stop_sequence"]),coords[r["stop_id"]]))
        variants=[{"points":[[a,b] for _,a,b in sorted(points[sh])],"stops":[p for _,p in sorted(bytrip[tid],key=lambda x:x[0])]} for sh,tid in reps.items() if len(points[sh])>2]
    if not variants: raise ValueError("Route 27 unavailable in official archive")
    return variants
def main():
    variants=official()
    # Small tiles around the rail corridor, the inhabited Chornomorka area and beach.
    dy,dx=.007,.009
    tiles=set()
    def tile(a,b): return math.floor(a/dy),math.floor(b/dx)
    for v in variants:
        for a,b in v["points"]:
            if 46.31<a<46.386 and 30.62<b<30.75: tiles.add(tile(a,b))
    for a in [46.347,46.354,46.361,46.368,46.375,46.382]:
        for b in [30.693,30.702,30.711,30.720]:
            tiles.add(tile(a,b))
    raw={};coverage=[]
    # Each tile is independently verified. Failed tiles do not enlarge walkable coverage.
    for i,j in sorted(tiles,key=lambda p:(abs(p[0]*dy-46.36)+abs(p[1]*dx-30.70))):
        south,west,north,east=i*dy,j*dx,(i+1)*dy,(j+1)*dx
        bbox=",".join(f"{v:.7f}" for v in (west,south,east,north))
        try:
            d=json.loads(read("https://api.openstreetmap.org/api/0.6/map.json?bbox="+bbox))
            es=d["elements"]
            if not any(e["type"]=="way" for e in es): continue
            for e in es: raw[(e["type"],e["id"])]=e
            coverage.append([south,west,north,east]);print("Tile",bbox,len(es),flush=True)
        except Exception as exc: print("Skipped tile",bbox,exc,flush=True)
    out=[]
    for e in raw.values():
        t=e.get("tags",{})
        if e["type"]=="way" and any(k in t for k in ("highway","building","railway","natural","barrier","leisure","landuse","amenity","shop","man_made")):
            if any(("node",n) not in raw for n in e.get("nodes",[])): continue
            g=[{"lat":raw[("node",n)]["lat"],"lon":raw[("node",n)]["lon"]} for n in e.get("nodes",[])]
            if len(g)>=2: out.append({"type":"way","id":e["id"],"tags":t,"geometry":g})
        elif e["type"]=="node" and any(k in t for k in ("amenity","shop","railway","public_transport","natural","addr:housenumber","highway","traffic_sign")):
            out.append({k:e[k] for k in ("type","id","lat","lon","tags")})
    if not coverage or not any(e["tags"].get("railway")=="tram" for e in out) or not any(e["tags"].get("natural")=="coastline" for e in out): raise ValueError("Missing mapped rails or coastline")
    print("Verified tiles:",len(coverage),"/",len(tiles),"objects",len(out),flush=True)
    path=ROOT/"data"/"chornomorka.json";tmp=path.with_suffix(".tmp")
    tmp.write_text(json.dumps({"elements":out,"walks":{"region":"chornomorka-v1","coverage":coverage,"source":"OpenStreetMap contributors; ODbL; official Odesa GTFS 2026-12-05","tram27GTFS":variants}},ensure_ascii=False,separators=(",",":"))+"\n",encoding="utf-8")
    tmp.replace(path)
if __name__=="__main__": main()
