import json, pathlib, urllib.request, urllib.parse, time
BBOX = (46.398, 30.727, 46.432, 30.775)
# Four smaller Overpass requests are less likely to exceed public instance limits.
lat0, lon0, lat1, lon1 = BBOX
midlat, midlon = (lat0+lat1)/2, (lon0+lon1)/2
boxes = [(a,b,c,d) for a,c in [(lat0,midlat),(midlat,lat1)] for b,d in [(lon0,midlon),(midlon,lon1)]]
all_elements = {}
for box in boxes:
    bbox = ','.join(map(str,box))
    query = f'[out:json][timeout:90];(way["building"]({bbox});way["highway"]({bbox});way["barrier"~"^(fence|wall|hedge)$"]({bbox});node["natural"="tree"]({bbox});way["natural"~"^(coastline|beach)$"]({bbox}););out geom;'
    for base in ['https://overpass.private.coffee/api/interpreter','https://overpass-api.de/api/interpreter']:
        try:
            req = urllib.request.Request(base+'?'+urllib.parse.urlencode({'data':query}),headers={'User-Agent':'Walks Fontan map snapshot (https://github.com/sunmeat/walks)'})
            with urllib.request.urlopen(req,timeout=110) as response:
                data=json.load(response)
            if data.get('remark') or not data.get('elements'):
                raise ValueError('Incomplete tile')
            for e in data['elements']:
                all_elements[(e['type'],e['id'])]=e
            print('Tile',bbox,len(data['elements']),flush=True)
            break
        except Exception as exc:
            print(base,exc,flush=True)
    else:
        raise SystemExit('Expanded snapshot incomplete; previous map preserved')
    time.sleep(2)
elements=list(all_elements.values())
if sum(bool(e.get('tags',{}).get('building')) for e in elements)<700 or not any(e.get('tags',{}).get('natural')=='coastline' for e in elements) or not any('китоб' in e.get('tags',{}).get('name','').lower() for e in elements):
    raise SystemExit('Expanded snapshot failed validation')
out=pathlib.Path('data/fontan.json')
out.parent.mkdir(exist_ok=True)
out.write_text(json.dumps({'walks':{'region':'fontan-v1','bbox':BBOX},'elements':elements},ensure_ascii=False,separators=(',',':')),encoding='utf-8')
print('Saved',len(elements),'OSM objects',out.stat().st_size,'bytes')
