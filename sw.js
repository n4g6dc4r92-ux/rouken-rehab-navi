// Bump the release when changing any file in the offline set.
const prefix="rouken-rehab-navi-";
const version=prefix+"1.0.0";
const assets=["index.html","questions.json","materials.json","manifest.webmanifest",
 "icon-180.png","icon-192.png","icon-512.png"];
const scope=self.registration.scope;
self.addEventListener("install",event=>{
 event.waitUntil((async()=>{
  const cache=await caches.open(version);
  await cache.addAll(assets.map(name=>new Request(scope+name+"?v="+version,{cache:"reload"})));
 })());
});
self.addEventListener("activate",event=>{
 event.waitUntil((async()=>{
  for(const key of await caches.keys()){
   if(key.startsWith(prefix)&&key!==version)await caches.delete(key);
  }
  await self.clients.claim();
 })());
});
self.addEventListener("fetch",event=>{
 const url=new URL(event.request.url);
 url.search="";
 if(event.request.method!=="GET"||!url.href.startsWith(scope))return;
 const file=url.href.slice(scope.length)||"index.html";
 if(!assets.includes(file))return;
 event.respondWith((async()=>{
  const cache=await caches.open(version);
  return await cache.match(scope+file,{ignoreSearch:true})||fetch(event.request);
 })());
});
