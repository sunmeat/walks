const CACHE='walks-v62', MAP_CACHE='walksMap-v1', ASSET_CACHE='walksAssets-v1';
const ROOT=new URL('./',self.location.href);
const core=['./','./index.html','./manifest.webmanifest','./icon-192.svg','./icon-512.svg'];
const requiredMaps=['./data/odesa.json','./data/fontan.json'];
const optionalMaps=['./data/coast.json','./data/south.json','./data/tram-stops.json','./data/liustdorf.json','./data/tairov.json','./data/trolley-gtfs.json','./data/dining.json','./data/cemetery.json','./data/chornomorka.json','./data/chornomorka-elevation.json','./data/retail.json','./data/corridor.json','./data/route27-north.json'];
const modules=['https://cdn.jsdelivr.net/npm/three@0.180.0/build/three.module.js','https://cdn.jsdelivr.net/npm/three@0.180.0/build/three.core.js'];
const absolute=x=>new URL(x,ROOT).href;
const isMap=u=>u.origin===ROOT.origin&&u.pathname.startsWith(new URL('data/',ROOT).pathname)&&u.pathname.endsWith('.json')&&!u.search;
const isAsset=u=>modules.includes(u.href)||(u.hostname==='cdn.jsdelivr.net'&&u.pathname.startsWith('/npm/three@0.180.0/'))||u.hostname==='dl.polyhaven.org';
async function lookup(name,key){try{if(!(await caches.has(name)))return undefined;return await (await caches.open(name)).match(key)}catch{return undefined}}
async function store(name,key,response){try{await (await caches.open(name)).put(key,response.clone())}catch{}}
async function mapResponse(request){
 const key=request.url;
 // Migrate an already downloaded map from a previous app cache, if present.
 const old=await lookup(MAP_CACHE,key)||await lookup('walks-v46',key);
 const headers=new Headers(request.headers),etag=old?.headers.get('ETag'),modified=old?.headers.get('Last-Modified');
 if(etag)headers.set('If-None-Match',etag);
 else if(modified)headers.set('If-Modified-Since',modified);
 try{
  const response=await fetch(request,{headers,cache:'no-store',signal:AbortSignal.timeout(5000)});
  if(response.status===304&&old){await store(MAP_CACHE,key,old);return old}
  if(response.ok&&response.status===200){await store(MAP_CACHE,key,response);return response}
  if(response.status>=500&&old){await store(MAP_CACHE,key,old);return old}
  return response;
 }catch(error){if(old){await store(MAP_CACHE,key,old);return old}throw error}
}
async function assetResponse(request){
 const old=await lookup(ASSET_CACHE,request)||await lookup('walks-v46',request);
 if(old){await store(ASSET_CACHE,request,old);return old}
 const response=await fetch(request);
 if(response.ok&&response.status===200)await store(ASSET_CACHE,request,response);
 return response;
}
self.addEventListener('install',e=>e.waitUntil((async()=>{
 const c=await caches.open(CACHE);
 await c.addAll(core.map(x=>new Request(absolute(x),{cache:'reload'})));
 // Map availability must not block updating the application shell.
 await Promise.allSettled([...requiredMaps,...optionalMaps].map(x=>mapResponse(new Request(absolute(x)))));
 await Promise.allSettled(modules.map(x=>assetResponse(new Request(x,{mode:'cors'}))));
 await self.skipWaiting();
})()));
self.addEventListener('activate',e=>e.waitUntil((async()=>{
 for(const k of await caches.keys())if(/^walks-v\d+$/.test(k)&&k!==CACHE)await caches.delete(k);
 await self.clients.claim();
})()));
self.addEventListener('fetch',e=>{
 if(e.request.method!=='GET')return;
 const u=new URL(e.request.url),same=u.origin===ROOT.origin,nav=e.request.mode==='navigate',force=u.searchParams.has('walks-refresh');
 if(!force&&!nav&&isMap(u)){e.respondWith(mapResponse(e.request));return}
 if(!force&&!nav&&isAsset(u)){e.respondWith(assetResponse(e.request));return}
 if(!nav&&!same)return;
 e.respondWith((async()=>{
  const key=nav?absolute('index.html'):e.request;
  try{const response=await fetch(e.request,{cache:'no-store'});if(response.ok&&!force)await store(CACHE,key,response);return response}
  catch(error){if(!force){const old=await lookup(CACHE,key);if(old)return old}throw error}
 })());
});
