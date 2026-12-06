#!/usr/bin/env python3
"""Small independent OSM API snapshot for Tairove cemetery, not dependent on Overpass."""
import json,pathlib,time,urllib.request
ROOT=pathlib.Path(__file__).resolve().parents[1]
API="https://api.openstreetmap.org/api/0.6"
HEADERS={"User-Agent":"WalksMapSnapshot/2.0 (+https://github.com/sunmeat/walks)"}
def get(path):
    last=None
    for host in (API,"https://www.openstreetmap.org/api/0.6",API):
        try:
            req=urllib.request.Request(host+path,headers=HEADERS)
            with urllib.request.urlopen(req,timeout=90) as r: return json.load(r)["elements"]
        except Exception as exc:
            last=exc;print(path,exc,flush=True);time.sleep(3)
    raise RuntimeError(last)
def main():
    raw={}
    def merge(elements):
        for e in elements: raw[(e["type"],e["id"])]=e
    merge(get("/relation/2248817/full.json"))
    rel=raw[("relation",2248817)]
    nodes=[e for e in raw.values() if e["type"]=="node"]
    south=min(e["lat"] for e in nodes)-.0007;north=max(e["lat"] for e in nodes)+.0007
    west=min(e["lon"] for e in nodes)-.001;east=max(e["lon"] for e in nodes)+.001
    if north-south>.04 or east-west>.05: raise ValueError("Unexpected cemetery extent")
    import math
    ny=math.ceil((north-south)/.005);nx=math.ceil((east-west)/.006)
    for y in range(ny):
        for x in range(nx):
            box=[west+(east-west)*x/nx,south+(north-south)*y/ny,west+(east-west)*(x+1)/nx,south+(north-south)*(y+1)/ny]
            merge(get("/map.json?bbox="+",".join(f"{v:.7f}" for v in box)))
    def geom(e):
        return [{"lat":raw[("node",n)]["lat"],"lon":raw[("node",n)]["lon"]} for n in e.get("nodes",[]) if ("node",n) in raw]
    out=[]
    for e in raw.values():
        t=e.get("tags",{})
        if e["type"]=="way" and any(k in t for k in ("highway","building","barrier","landuse","leisure","natural","amenity")):
            if t.get("historic")=="grave" or t.get("landuse")=="military": continue
            g=geom(e)
            if len(g)>=2: out.append({"type":"way","id":e["id"],"tags":t,"geometry":g})
        elif e["type"]=="node" and any(k in t for k in ("barrier","natural","amenity")) and t.get("historic")!="grave":
            out.append({k:e[k] for k in ("type","id","lat","lon","tags")})
    members=[]
    for m in rel["members"]:
        w=raw.get(("way",m["ref"]))
        if m["type"]=="way" and w: members.append({**m,"geometry":geom(w)})
    out.append({"type":"relation","id":2248817,"tags":rel["tags"],"members":members})
    if len([e for e in out if e.get("tags",{}).get("highway")])<20 or not any(m["geometry"] for m in members): raise ValueError("Incomplete cemetery")
    path=ROOT/"data"/"cemetery.json";tmp=path.with_suffix(".tmp")
    tmp.write_text(json.dumps({"elements":out,"walks":{"region":"cemetery-v1","bbox":[south,west,north,east],"source":"OpenStreetMap contributors; ODbL"}},ensure_ascii=False,separators=(",",":"))+"\n",encoding="utf-8")
    tmp.replace(path);print("Cemetery mapped objects:",len(out),flush=True)
if __name__=="__main__": main()
