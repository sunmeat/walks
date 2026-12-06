import io, json, math, pathlib, urllib.request, time
from PIL import Image
ORIGIN_LAT,ORIGIN_LON=46.41477,30.74198
SCALE=111320
LON_SCALE=SCALE*math.cos(math.radians(ORIGIN_LAT))
ZOOM=13
SIZE=256*(2**ZOOM)
STEP=24
X0,Z0=-7800,2600
NX,NZ=301,301
tiles={}
def pixel(x,y):
    tx,ty=x//256,y//256
    key=(tx,ty)
    if key not in tiles:
        url=f'https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{ZOOM}/{tx}/{ty}.png'
        for attempt in range(3):
            try:
                with urllib.request.urlopen(url,timeout=25) as r:
                    im=Image.open(io.BytesIO(r.read())).convert('RGB')
                if im.size!=(256,256): raise ValueError('Unexpected DEM tile size')
                tiles[key]=im
                break
            except Exception:
                if attempt==2: raise
                time.sleep(2+attempt*3)
    r,g,b=tiles[key].getpixel((x%256,y%256))
    return r*256+g+b/256-32768
def sample(x,z):
    lat=ORIGIN_LAT-z/SCALE
    lon=ORIGIN_LON+x/LON_SCALE
    px=(lon+180)/360*SIZE-.5
    py=(1-math.asinh(math.tan(math.radians(lat)))/math.pi)/2*SIZE-.5
    i,j=math.floor(px),math.floor(py)
    a,b=px-i,py-j
    return round((pixel(i,j)*(1-a)+pixel(i+1,j)*a)*(1-b)+(pixel(i,j+1)*(1-a)+pixel(i+1,j+1)*a)*b,1)
heights=[sample(X0+i*STEP,Z0+j*STEP) for j in range(NZ) for i in range(NX)]
if not all(math.isfinite(h) and -500<=h<=500 for h in heights) or max(heights)<5:
    raise ValueError('Invalid DEM')
p=pathlib.Path('data/chornomorka-elevation.json')
p.parent.mkdir(exist_ok=True)
p.write_text(json.dumps({'source':'AWS Terrain Tiles / Mapzen Terrarium','zoom':ZOOM,'x0':X0,'z0':Z0,'step':STEP,'nx':NX,'nz':NZ,'heights':heights},separators=(',',':')))
print('DEM',len(heights),'samples',min(heights),max(heights),'m',flush=True)
