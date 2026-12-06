#!/usr/bin/env python3
"""Convert the official Odesa GTFS archive to a compact, versioned trolleybus snapshot."""
import csv, io, json, pathlib, urllib.request, zipfile
from collections import Counter, defaultdict
ROOT=pathlib.Path(__file__).resolve().parents[1]
URL="https://files.mobilitydatabase.org/mdb-2946/mdb-2946-202612050151/mdb-2946-202612050151.zip"
def main():
    req=urllib.request.Request(URL,headers={"User-Agent":"Walks/55 (+https://github.com/sunmeat/walks)"})
    with urllib.request.urlopen(req,timeout=90) as res:
        raw=res.read(35_000_001)
    if len(raw)>35_000_000: raise ValueError("Archive too large")
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        def rows(name):
            with z.open(name+".txt") as f:
                yield from csv.DictReader(io.TextIOWrapper(f,encoding="utf-8-sig"))
        routes={}
        for r in rows("routes"):
            t=int(r["route_type"])
            if t==11 or 800<=t<900: routes[r["route_id"]]=r["route_short_name"]
        trips={r["trip_id"]:r for r in rows("trips") if r["route_id"] in routes and r.get("shape_id")}
        groups=defaultdict(Counter)
        for r in trips.values(): groups[(r["route_id"],r.get("direction_id","0"))][r["shape_id"]]+=1
        # Use the two most frequent distinct shapes per route/direction, not all historical variants.
        selected={shape for c in groups.values() for shape,_ in c.most_common(2)}
        shapes=defaultdict(list)
        for r in rows("shapes"):
            if r["shape_id"] in selected: shapes[r["shape_id"]].append((int(r["shape_pt_sequence"]),round(float(r["shape_pt_lat"]),6),round(float(r["shape_pt_lon"]),6)))
        stop_coords={r["stop_id"]:[round(float(r["stop_lat"]),6),round(float(r["stop_lon"]),6)] for r in rows("stops") if r.get("stop_lat") and r.get("stop_lon")}
        representatives={}
        for tid,t in trips.items():
            if t["shape_id"] in selected: representatives.setdefault((t["route_id"],t.get("direction_id","0"),t["shape_id"]),tid)
        wanted=set(representatives.values());stops=defaultdict(list)
        for r in rows("stop_times"):
            if r["trip_id"] in wanted and r["stop_id"] in stop_coords: stops[r["trip_id"]].append((int(r["stop_sequence"]),stop_coords[r["stop_id"]]))
        out=[]
        for (rid,direction,shape),tid in representatives.items():
            points=[[lat,lon] for _,lat,lon in sorted(shapes[shape])]
            if len(points)<2 or not all(46.2<lat<46.8 and 30.3<lon<31.1 for lat,lon in points): continue
            out.append({"ref":routes[rid],"direction":direction,"points":points,"stops":[p for _,p in sorted(stops[tid])]})
    if len({r["ref"] for r in out})<3: raise ValueError("Insufficient official trolleybus routes")
    print("Official trolleybus refs:",sorted({r["ref"] for r in out}),"shapes:",len(out))
    path=ROOT/"data"/"trolley-gtfs.json"
    temp=path.with_suffix(".tmp")
    temp.write_text(json.dumps({"schema":1,"snapshot":"2026-12-05","source":URL,"routes":out},ensure_ascii=False,separators=(",",":"))+"\n",encoding="utf-8")
    temp.replace(path)
if __name__=="__main__": main()
