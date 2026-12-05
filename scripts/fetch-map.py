import json, pathlib, urllib.request, urllib.parse
bbox = '46.4085,30.7335,46.421,30.7505'
query = f'[out:json][timeout:60];(way["building"]({bbox});way["highway"]({bbox});way["barrier"~"^(fence|wall|hedge)$"]({bbox});node["natural"="tree"]({bbox}););out geom;'
for base in ['https://overpass.private.coffee/api/interpreter', 'https://overpass-api.de/api/interpreter']:
    try:
        url = base + '?' + urllib.parse.urlencode({'data': query})
        req = urllib.request.Request(url, headers={'User-Agent': 'Walks Odesa snapshot (https://github.com/sunmeat/walks)'})
        with urllib.request.urlopen(req, timeout=75) as response:
            data = json.load(response)
        ways = data['elements']
        if data.get('remark') or not any(e.get('tags', {}).get('building') for e in ways) or not any(e.get('tags', {}).get('highway') and 'китоб' in e.get('tags', {}).get('name', '').lower() for e in ways):
            raise ValueError('Incomplete map or Kitobiina street absent')
        pathlib.Path('data').mkdir(exist_ok=True)
        pathlib.Path('data/odesa.json').write_text(json.dumps(data, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
        print('Saved', len(ways), 'OSM objects')
        break
    except Exception as exc:
        print(base, exc)
else:
    raise SystemExit('No verified snapshot; leaving any previous data intact')
