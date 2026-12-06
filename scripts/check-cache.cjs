const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const maps = new Map(), events = new Map();
const key = r => typeof r === 'string' ? r : r.url;
const caches = {
  has: async n => maps.has(n),
  keys: async () => [...maps.keys()],
  delete: async n => maps.delete(n),
  open: async n => {
    if (!maps.has(n)) maps.set(n, new Map());
    const m = maps.get(n);
    return {match: async r => m.get(key(r))?.clone(), put: async (r,v) => m.set(key(r),v.clone())};
  }
};
const self = {location: {href:'https://walks.example/sw.js'}, addEventListener: (n,fn)=>events.set(n,fn), clients:{claim:async()=>{}}};
let fetchImpl;
const ctx = vm.createContext({URL, Request, Response, Headers, AbortSignal, caches, self, fetch:(...a)=>fetchImpl(...a)});
vm.runInContext(fs.readFileSync('sw.js','utf8'),ctx);
async function run() {
  const req = new Request('https://walks.example/data/fontan.json');
  const call = ()=>ctx.mapResponse(req);
  const legacy = await caches.open('walks-v46');
  await legacy.put(req,new Response('old',{headers:{ETag:'"v1"'}}));
  fetchImpl=async (r,opt)=>{assert.equal(opt.headers.get('If-None-Match'),'"v1"');return new Response(null,{status:304})};
  assert.equal(await (await call()).text(),'old');
  assert.equal(await (await (await caches.open('walksMap-v1')).match(req)).text(),'old');
  fetchImpl=async (r,opt)=>{assert.equal(opt.headers.get('If-None-Match'),'"v1"');return new Response('new',{headers:{ETag:'"v2"'}})};
  assert.equal(await (await call()).text(),'new');
  fetchImpl=async()=>{throw Error('offline')};
  assert.equal(await (await call()).text(),'new');
  fetchImpl=async()=>new Response('server down',{status:503});
  assert.equal(await (await call()).text(),'new');
  fetchImpl=async()=>new Response('missing',{status:404});
  assert.equal((await call()).status,404);
  const audio = await caches.open('walksAudio-v1');
  await audio.put('https://example.org/audio.ogg',new Response('audio'));
  const asset = new Request('https://cdn.jsdelivr.net/npm/three@0.180.0/build/three.module.js');
  fetchImpl=async()=>new Response('module');
  assert.equal(await (await ctx.assetResponse(asset)).text(),'module');
  fetchImpl=async()=>{throw Error('asset must not be downloaded again')};
  assert.equal(await (await ctx.assetResponse(asset)).text(),'module');
  let task;
  events.get('activate')({waitUntil:p=>{task=p}});await task;
  assert.equal(await caches.has('walks-v46'),false);
  assert.equal(await caches.has('walksMap-v1'),true);
  assert.equal(await caches.has('walksAssets-v1'),true);
  assert.equal(await caches.has('walksAudio-v1'),true);
  assert.equal(await (await call()).text(),'new');
  assert.equal(await caches.has('walks-v46'),false);
  console.log('Cache regression: conditional request, changed map, offline, HTTP errors, asset reuse and release isolation OK');
}
run().catch(e=>{console.error(e);process.exitCode=1});
