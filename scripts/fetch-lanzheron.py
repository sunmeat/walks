import json, pathlib, urllib.request, urllib.parse, time, xml.etree.ElementTree as ET
BBOX=(46.385,30.7335,46.481,30.779)
# Narrow coastal bands, plus a continuous connection to the existing district.
bands=[(46.429,30.750,46.449,30.779),(46.449,30.749,46.466,30.775),(46.466,30.748,46.481,30.774)]
boxes=[]
for s,w,n,e in bands:
    ny=max(1, __import__('math').ceil((n-s)/.004))
    nx=max(1, __import__('math').ceil((e-w)/.006))
    for i in range(ny):
        for j in range(nx):
            boxes.append((s+(n-s)*i/ny,w+(e-w)*j/nx,s+(n-s)*(i+1)/ny,w+(e-w)*(j+1)/nx))
cache=pathlib.Path('.lanzheron-cache-v1')
cache.mkdir(exist_ok=True)
headers={'User-Agent':'Walks Chaika OSM snapshot (https://github.com/sunmeat/walks)'}
def read(url, accept):
    req=urllib.request.Request(url,headers={**headers,'Accept':accept})
    with urllib.request.urlopen(req,timeout=75) as response:
        return response.read()
def wanted(t):
    return bool(t.get('building') or t.get('highway') or t.get('barrier') in ('fence','wall','hedge') or t.get('natural') in ('coastline','beach') or t.get('man_made')=='pier' or t.get('railway')=='tram' or t.get('aerialway') in ('cable_car','gondola','chair_lift','mixed_lift') or t.get('leisure') in ('park','garden') or t.get('man_made') in ('breakwater','groyne'))
def osm_map(box):
    a,b,c,d=box
    url='https://api.openstreetmap.org/api/0.6/map?bbox='+','.join(f'{v:.7f}' for v in (b,a,d,c))
    root=ET.fromstring(read(url,'application/xml'))
    nodes={n.attrib['id']:{'lat':float(n.attrib['lat']),'lon':float(n.attrib['lon'])} for n in root.findall('node')}
    result=[]
    for n in root.findall('node'):
        tags={t.attrib['k']:t.attrib['v'] for t in n.findall('tag')}
        if tags.get('natural')=='tree':
            result.append({'type':'node','id':int(n.attrib['id']),**nodes[n.attrib['id']],'tags':tags})
    for w in root.findall('way'):
        tags={t.attrib['k']:t.attrib['v'] for t in w.findall('tag')}
        if not wanted(tags): continue
        refs=[n.attrib['ref'] for n in w.findall('nd')]
        if not all(ref in nodes for ref in refs): continue
        if len(refs)>1: result.append({'type':'way','id':int(w.attrib['id']),'tags':tags,'geometry':[nodes[ref] for ref in refs]})
    return result
def overpass(box, endpoint):
    bbox=','.join(f'{v:.7f}' for v in box)
    selectors=['way["building"]','way["highway"]','way["barrier"~"^(fence|wall|hedge)$"]','node["natural"="tree"]','way["natural"~"^(coastline|beach)$"]','way["man_made"="pier"]','way["railway"="tram"]','way["aerialway"]','way["leisure"~"^(park|garden)$"]','way["man_made"~"^(breakwater|groyne)$"]']
    q='[out:json][timeout:50];('+''.join(f'{s}({bbox});' for s in selectors)+');out geom;'
    data=json.loads(read(endpoint+'?'+urllib.parse.urlencode({'data':q}),'application/json'))
    if data.get('remark') or not isinstance(data.get('elements'),list): raise ValueError('Incomplete Overpass response')
    return data['elements']

base=json.loads(pathlib.Path('data/coast.json').read_text(encoding='utf-8'))
merged={(e['type'],e['id']):e for e in base['elements']}
for i,box in enumerate(boxes):
    path=cache/f'lanzheron-v1-{i}.json'
    data=None
    if path.exists():
        try:
            v=json.loads(path.read_text())
            if isinstance(v,list): data=v
        except Exception: pass
    if data is None:
        for attempt in range(4):
            try:
                # The XML API returns complete geometry, even for ways crossing tile edges.
                data=osm_map(box) if attempt%2==0 else overpass(box,['https://overpass-api.de/api/interpreter','https://overpass.private.coffee/api/interpreter'][attempt//2])
                path.write_text(json.dumps(data,ensure_ascii=False,separators=(',',':')),encoding='utf-8')
                break
            except Exception as exc:
                print('tile',i,'attempt',attempt,exc,flush=True)
                time.sleep(2+attempt*2)
        if data is None: raise SystemExit('Missing tile; keep previous map')
        time.sleep(1)
    for e in data: merged[(e['type'],e['id'])]=e
    print('Coast tile',i+1,'/',len(boxes),len(data),flush=True)
elements=list(merged.values())
ways=[e for e in elements if e.get('type')=='way' and len(e.get('geometry',[]))>1]
def close(e,lat,lon,r=.004):
    return any(abs(p['lat']-lat)<r and abs(p['lon']-lon)<r for p in e['geometry'])
for label,lat,lon in [('Lanzheron',46.476,30.765),('Otrada',46.4679,30.7614)]:
    if not any(e['tags'].get('natural')=='coastline' and close(e,lat,lon) for e in ways):
        raise SystemExit('Missing coastline: '+label)
    if not any(e['tags'].get('highway') in ('footway','path','pedestrian','cycleway','steps') and close(e,lat,lon,.002) for e in ways):
        raise SystemExit('Missing public paths: '+label)
    if not any(e['tags'].get('natural')=='beach' and close(e,lat,lon,.003) for e in ways):
        raise SystemExit('Missing mapped beach: '+label)
if len(elements)<=len(base['elements']): raise SystemExit('Map did not expand')
if not any(e['tags'].get('aerialway') in ('cable_car','gondola','chair_lift','mixed_lift') for e in ways): raise SystemExit('Missing mapped cable car')
out=pathlib.Path('data/lanzheron.json')
out.write_text(json.dumps({'walks':{'region':'lanzheron-v1','bbox':BBOX,'coverage':[*base['walks']['coverage'],*bands],'source':'OpenStreetMap contributors; ODbL'},'elements':elements},ensure_ascii=False,separators=(',',':')),encoding='utf-8')
print('Saved',len(elements),'OSM objects',out.stat().st_size,'bytes',flush=True)
