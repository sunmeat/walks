"""Download a focused, real OSM corridor from the existing district to Chaika.
No synthetic street or shoreline coordinates are produced.
"""
import json, pathlib, urllib.request, urllib.parse, time, xml.etree.ElementTree as ET
BBOX=(46.4085,30.7335,46.421,30.766)
# Cover the eastern edge of the saved district and the beach. Leave wider Fontan for later.
lat0,lon0,lat1,lon1=46.409,30.748,46.417,30.766
boxes=[(lat0+(lat1-lat0)*i/2,lon0+(lon1-lon0)*j/3,lat0+(lat1-lat0)*(i+1)/2,lon0+(lon1-lon0)*(j+1)/3) for i in range(2) for j in range(3)]
cache=pathlib.Path('.fontan-cache-v2')
cache.mkdir(exist_ok=True)
headers={'User-Agent':'Walks Chaika OSM snapshot (https://github.com/sunmeat/walks)'}
def read(url, accept):
    req=urllib.request.Request(url,headers={**headers,'Accept':accept})
    with urllib.request.urlopen(req,timeout=75) as response:
        return response.read()
def wanted(t):
    return bool(t.get('building') or t.get('highway') or t.get('barrier') in ('fence','wall','hedge') or t.get('natural') in ('coastline','beach') or t.get('man_made')=='pier' or t.get('railway')=='tram')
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
    selectors=['way["building"]','way["highway"]','way["barrier"~"^(fence|wall|hedge)$"]','node["natural"="tree"]','way["natural"~"^(coastline|beach)$"]','way["man_made"="pier"]','way["railway"="tram"]']
    q='[out:json][timeout:50];('+''.join(f'{s}({bbox});' for s in selectors)+');out geom;'
    data=json.loads(read(endpoint+'?'+urllib.parse.urlencode({'data':q}),'application/json'))
    if data.get('remark') or not isinstance(data.get('elements'),list): raise ValueError('Incomplete Overpass response')
    return data['elements']
base=json.loads(pathlib.Path('data/odesa.json').read_text(encoding='utf-8'))
merged={(e['type'],e['id']):e for e in base['elements']}
for i,box in enumerate(boxes):
    path=cache/f'chaika-v1-{i}.json'
    data=None
    if path.exists():
        try:
            candidate=json.loads(path.read_text())
            if isinstance(candidate,list) and candidate: data=candidate
        except Exception: pass
    if data is None:
        for attempt in range(5):
            try:
                if attempt in (0,3): candidate=osm_map(box)
                else: candidate=overpass(box,['https://overpass-api.de/api/interpreter','https://overpass.private.coffee/api/interpreter','https://overpass.kumi.systems/api/interpreter'][attempt%3])
                if not candidate: raise ValueError('Empty tile')
                data=candidate
                path.write_text(json.dumps(data,ensure_ascii=False,separators=(',',':')),encoding='utf-8')
                break
            except Exception as exc:
                print('Tile',i,'attempt',attempt,exc,flush=True)
                time.sleep(3+attempt*2)
        if data is None: raise SystemExit('Chaika tile incomplete; previous map retained')
    for e in data: merged[(e['type'],e['id'])]=e
    print('Chaika tile',i,len(data),flush=True)
    time.sleep(1)
elements=list(merged.values())
ways=[e for e in elements if e.get('type')=='way' and len(e.get('geometry',[]))>1]
def name(e): return e.get('tags',{}).get('name','').lower()
def tagged(k,v): return [e for e in ways if e.get('tags',{}).get(k)==v]
def has_id(ids, k, v): return any(e['id'] in ids for e in tagged(k,v))
for part in ('архітектур','баштан','фонтанськ'):
    if not any(part in name(e) and e.get('tags',{}).get('highway') for e in ways): raise SystemExit('Missing mapped street: '+part)
if not has_id({213162879},'natural','beach') or not has_id({173656654,173656667},'man_made','pier') or not has_id({372041869,372041870,372041871},'highway','steps') or not tagged('natural','coastline'):
    raise SystemExit('Chaika shoreline, beach, steps or pier missing; not publishing incomplete map')
out=pathlib.Path('data/fontan.json')
out.write_text(json.dumps({'walks':{'region':'chaika-v1','bbox':BBOX,'source':'OpenStreetMap contributors; ODbL'},'elements':elements},ensure_ascii=False,separators=(',',':')),encoding='utf-8')
print('Saved',len(elements),'OSM objects',out.stat().st_size,'bytes',flush=True)
