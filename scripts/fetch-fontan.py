import json, pathlib, urllib.request, urllib.parse, time
BBOX=(46.398,30.727,46.432,30.775)
lat0,lon0,lat1,lon1=BBOX
# Smaller tiles, resumable checkpoint cache, multiple mirrors with bounded retries.
boxes=[(lat0+(lat1-lat0)*i/3,lon0+(lon1-lon0)*j/3,lat0+(lat1-lat0)*(i+1)/3,lon0+(lon1-lon0)*(j+1)/3) for i in range(3) for j in range(3)]
cache=pathlib.Path('.fontan-cache-v2')
cache.mkdir(exist_ok=True)
all_elements={}
for index,box in enumerate(boxes):
    path=cache/f'tile-{index}.json'
    data=None
    if path.exists():
        try:
            candidate=json.loads(path.read_text())
            if candidate.get('elements') and not candidate.get('remark'):
                data=candidate
        except Exception:
            pass
    if data is None:
        bbox=','.join(f'{v:.7f}' for v in box)
        query=f'[out:json][timeout:55];(way["building"]({bbox});way["highway"]({bbox});way["barrier"~"^(fence|wall|hedge)$"]({bbox});node["natural"="tree"]({bbox});way["natural"~"^(coastline|beach)$"]({bbox}););out geom;'
        for attempt in range(6):
            base=['https://overpass-api.de/api/interpreter','https://overpass.kumi.systems/api/interpreter','https://overpass.private.coffee/api/interpreter'][attempt%3]
            try:
                req=urllib.request.Request(base+'?'+urllib.parse.urlencode({'data':query}),headers={'User-Agent':'Walks Fontan map snapshot (https://github.com/sunmeat/walks)','Accept':'application/json'})
                with urllib.request.urlopen(req,timeout=70) as response:
                    candidate=json.load(response)
                if candidate.get('remark') or not isinstance(candidate.get('elements'),list):
                    raise ValueError('Incomplete tile')
                data=candidate
                path.write_text(json.dumps(data,ensure_ascii=False,separators=(',',':')))
                break
            except Exception as exc:
                print('Tile',index,base,exc,flush=True)
                time.sleep(3+attempt*3)
        if data is None:
            raise SystemExit('Expanded snapshot incomplete; checkpoints preserved by workflow')
    for e in data['elements']:
        all_elements[(e['type'],e['id'])]=e
    print('Tile',index,len(data['elements']),flush=True)
    time.sleep(2)
elements=list(all_elements.values())
if sum(bool(e.get('tags',{}).get('building')) for e in elements)<700 or not any(e.get('tags',{}).get('natural')=='coastline' for e in elements) or not any('китоб' in e.get('tags',{}).get('name','').lower() for e in elements):
    raise SystemExit('Expanded snapshot failed validation')
out=pathlib.Path('data/fontan.json')
out.parent.mkdir(exist_ok=True)
out.write_text(json.dumps({'walks':{'region':'fontan-v1','bbox':BBOX},'elements':elements},ensure_ascii=False,separators=(',',':')),encoding='utf-8')
print('Saved',len(elements),'OSM objects',out.stat().st_size,'bytes')
