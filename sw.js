const CACHE='walks-v44';const ROOT=new URL('./',self.location.href);
const core=['./','./index.html','./manifest.webmanifest','./icon-192.svg','./icon-512.svg','./data/odesa.json','./data/fontan.json'];
const modules=['https://cdn.jsdelivr.net/npm/three@0.180.0/build/three.module.js','https://cdn.jsdelivr.net/npm/three@0.180.0/build/three.core.js'];
self.addEventListener('install',e=>e.waitUntil((async()=>{const c=await caches.open(CACHE);await c.addAll(core.map(x=>new Request(new URL(x,ROOT),{cache:'reload'})));await Promise.allSettled([...modules,'./data/coast.json','./data/south.json','./data/tram-stops.json'].map(x=>c.add(new Request(new URL(x,ROOT),{cache:'reload'}))));await self.skipWaiting()})()));
self.addEventListener('activate',e=>e.waitUntil((async()=>{for(const k of await caches.keys())if(k.startsWith('walks-')&&k!==CACHE)await caches.delete(k);await self.clients.claim()})()));
self.addEventListener('fetch',e=>{if(e.request.method!=='GET')return;const u=new URL(e.request.url),same=u.origin===ROOT.origin,nav=e.request.mode==='navigate',force=u.searchParams.has('walks-refresh');if(!nav&&!same&&!modules.includes(u.href)&&u.hostname!=='dl.polyhaven.org')return;
e.respondWith((async()=>{const c=await caches.open(CACHE),key=nav?new URL('index.html',ROOT):e.request;
if(!same&&!nav){const old=await c.match(key);if(old)return old}
try{const r=await fetch(e.request,same||nav?{cache:'no-store'}:undefined);if(r.ok&&!force)await c.put(key,r.clone());return r}catch(err){if(force)throw err;const old=await c.match(key);if(old)return old;throw err}})())});
