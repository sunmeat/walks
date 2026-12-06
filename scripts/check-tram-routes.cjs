// Regression test of the actual browser route planner against committed OSM snapshots.
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const root=path.resolve(__dirname,'..');
const read=p=>fs.readFileSync(path.join(root,p),'utf8');
const html=read('index.html'),coast=JSON.parse(read('data/coast.json')),south=JSON.parse(read('data/south.json')),tram=JSON.parse(read('data/tram-stops.json'));
const west=fs.existsSync(path.join(root,'data/liustdorf.json'))?JSON.parse(read('data/liustdorf.json')):null;
const coverage=[...coast.walks.coverage,south.walks.bbox,...(west?[west.walks.bbox]:[])];
const covered=p=>coverage.some(b=>p.lat>=b[0]&&p.lat<=b[2]&&p.lon>=b[1]&&p.lon<=b[3]);
const index=new Map();
for(const e of [...coast.elements,...south.elements,...(west?.elements||[]),...tram.elements]){
  const k=e.type+':'+e.id,old=index.get(k);
  if(!old||(e.geometry?.length||0)>=(old.geometry?.length||0))index.set(k,e);
}
const elements=[...index.values()],ways=elements.filter(e=>e.type==='way'&&e.geometry?.length>1);
class V {
  constructor(x,y){this.x=x;this.y=y}
  clone(){return new V(this.x,this.y)}
  lerp(v,t){this.x+=(v.x-this.x)*t;this.y+=(v.y-this.y)*t;return this}
  sub(v){this.x-=v.x;this.y-=v.y;return this}
  multiplyScalar(s){this.x*=s;this.y*=s;return this}
  normalize(){return this.multiplyScalar(1/(this.length()||1))}
  dot(v){return this.x*v.x+this.y*v.y}
  lengthSq(){return this.dot(this)}
  length(){return Math.sqrt(this.lengthSq())}
  distanceToSquared(v){return (v.x-this.x)**2+(v.y-this.y)**2}
  distanceTo(v){return Math.sqrt(this.distanceToSquared(v))}
  addScaledVector(v,t){this.x+=v.x*t;this.y+=v.y*t;return this}
}
const toLocal=p=>new V((p.lon-30.74)*76000,(46.41-p.lat)*111000);
const T={MathUtils:{clamp:(x,a,b)=>Math.max(a,Math.min(x,b))}};
function section(a,b){const i=html.indexOf(a),j=html.indexOf(b,i);assert(i>=0&&j>i,'Missing planner '+a);return html.slice(i,j)}
const helpers=section('function actorPath','function pathPosition')+section('function closestPathDistance','// Exact OSM topology');
const runPlanner=new Function('elements','ways','covered','toLocal','T',helpers+section('function mappedTramRuns','const routeSignCache')+'return mappedTramRuns(elements,ways,covered)');
const runs=runPlanner(elements,ways,covered,toLocal,T);
assert.equal(new Set(runs.filter(r=>['17','18'].includes(r.ref)).map(r=>r.relation)).size,4,'All four directional relations must have runs');
const edges=new Set();
const key=p=>p.x.toFixed(4)+','+p.y.toFixed(4);
for(const e of ways.filter(e=>e.tags?.railway==='tram'))for(let i=1;i<e.geometry.length;i++){
  const a=key(toLocal(e.geometry[i-1])),b=key(toLocal(e.geometry[i]));
  edges.add(a+'|'+b);edges.add(b+'|'+a);
}
function validatePath(p){assert(p.total>50);for(let i=1;i<p.pts.length;i++)assert(edges.has(key(p.pts[i-1])+'|'+key(p.pts[i])),'Invented rail segment')}
for(const r of runs){validatePath(r.path);if(['17','18'].includes(r.ref))assert(r.stops.length>0,'No mapped stops');assert(r.stops.every((x,i)=>x.at>0&&x.at<r.path.total&&(!i||x.at>r.stops[i-1].at)));console.log(r.ref,r.relation,Math.round(r.path.total)+'m',r.stops.length+' stops')}
const historic=new Function('elements','ways','toLocal','T',helpers+section('function historicRoute19','function planRoute19')+'return historicRoute19(ways,elements)')(elements,ways,toLocal,T);
assert(historic,'Historic 19 missing');validatePath(historic);
assert(historic.railIds.length>0,'Route 19 needs reserved rail ways');
for(const id of [109274778,389572878,484763006])assert(historic.railIds.includes(id),'Bridge not reserved for route 19');
const nextStop=new Function(section('function nextTransitStop','function updateCityLife')+'return nextTransitStop')();
assert.equal(nextStop([10,20,30,40],35,-1,null),30,'Nearest reverse stop');
assert.equal(nextStop([10,20,30,40],35,-1,30),20,'Skip last reverse stop');
assert.equal(nextStop([10,20,30,40],15,1,null),20,'Nearest forward stop');
const points=new Set(historic.pts.map(key));
for(const id of [109274778,389572878,484763006]){const e=ways.find(e=>e.id===id&&e.tags?.railway==='tram');assert(e&&e.geometry.every(p=>points.has(key(toLocal(p)))),'Historic bridge missing: '+id)}
console.log('19',Math.round(historic.total)+'m','three bridges confirmed');
const rounded=new Function('ways','toLocal','origin','scale','lonScale',section('function roundWayGeometry','function renderData')+'return roundWayGeometry(ways)')(ways,toLocal,{lat:46.41,lon:30.74},111000,76000);
const roundedEdges=new Set();
let changed=0;
for(let i=0;i<ways.length;i++){
  const a=ways[i],b=rounded[i];assert.equal(b.id,a.id);assert.deepEqual(b.geometry[0],a.geometry[0]);assert.deepEqual(b.geometry.at(-1),a.geometry.at(-1));
  if(a.tags?.bridge&&a.tags.bridge!=='no')assert.deepEqual(b.geometry,a.geometry,'Bridge geometry must be preserved');
  if(a!==b&&b.geometry.length>a.geometry.length)changed++;
  if(b.tags?.railway==='tram')for(let j=1;j<b.geometry.length;j++){const A=key(toLocal(b.geometry[j-1])),B=key(toLocal(b.geometry[j]));roundedEdges.add(A+'|'+B);roundedEdges.add(B+'|'+A)}
}
assert(changed>0,'Expected rounded corners');
const roundedRuns=runPlanner(elements,rounded,covered,toLocal,T);
assert.equal(new Set(roundedRuns.filter(r=>['17','18'].includes(r.ref)).map(r=>r.relation)).size,4);
const rounded19=new Function('elements','ways','toLocal','T',helpers+section('function historicRoute19','function planRoute19')+'return historicRoute19(ways,elements)')(elements,rounded,toLocal,T);
assert(rounded19,'Rounded geometry must retain historical route 19');
for(const id of [109274778,389572878,484763006])assert(rounded19.railIds.includes(id),'Rounded route lost bridge');
for(const p of [...roundedRuns.map(r=>r.path),rounded19])for(let i=1;i<p.pts.length;i++)assert(roundedEdges.has(key(p.pts[i-1])+'|'+key(p.pts[i])),'Vehicle path must use rendered rail geometry');
const choose=new Function('T','valid',section('function safePlacement','let blockedWalkSeconds')+'return safePlacement')({Vector2:V},(x,y)=>x>=2&&Math.abs(y)<1);
assert.equal(choose(new V(0,0),1),null);
assert.equal(choose(new V(0,0),4).x,2);
assert.equal(choose(new V(3,0),4).x,3);
assert.notEqual(choose(new V(3,0),4,true).x,3);
console.log('Rounded routes, bridge continuity and safe placement checks passed');
const spans=new Function(section('function clearFenceSpans','function planMappedFences')+'return clearFenceSpans')();
const clear=spans(new V(0,0),new V(20,0),p=>p.x>=7&&p.x<=13);
assert.equal(clear.length,2);
assert(clear[0][1].x<7 && clear[1][0].x>13,'Fence collision and mesh must leave road clear');
assert.equal(spans(new V(0,0),new V(5,0),()=>true).length,0);
if(west){
 assert(west.elements.some(e=>e.tags?.amenity==='school'),'Missing west schools');
 for(const ref of ['13','27']){
   const rr=runs.filter(r=>r.ref===ref);
   console.log('Liustdorfska route '+ref+': '+rr.length+' covered segments (0 = not available from OSM)');
   if(ref==='27'){assert(rr.length>0,'Missing reconstructed corridor 27');assert(roundedRuns.some(r=>r.ref==='27'),'Rounded track lost corridor 27');for(const r of rr)console.log('27 corridor',Math.round(r.path.total)+'m',r.stops.length+' intermediate stop positions');}
 }
}
const moduleCode=html.match(/<script type="module">([\s\S]*?)<\/script>/)[1];
new (Object.getPrototypeOf(async function(){}).constructor)(moduleCode.replace(/^\s*import .*?;\s*$/gm,''));
new Function(read('sw.js'));
console.log('Route and syntax regression checks passed');
