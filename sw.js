'use strict';
const CACHE = 'science-sprint-v2.0.0';
const CORE = ['./index.html','./manifest.webmanifest','./icon-192.png','./icon-512.png','./apple-touch-icon.png','./launch.jpg'];
const release = 'science-sprint-release-2.0.0';
const indexURL = () => new URL('./index.html', self.registration.scope).href;
self.addEventListener('install', event => event.waitUntil((async () => {
  const cache = await caches.open(CACHE);
  // Confirm the HTML and worker belong to the same version before activation.
  const response = await fetch(indexURL(), {cache:'reload'});
  if (!response.ok || !(await response.clone().text()).includes(release)) throw new Error('Version mismatch');
  await cache.put(indexURL(), response);
  await Promise.all(CORE.slice(1).map(async asset => {
    const url = new URL(asset, self.registration.scope).href;
    const r = await fetch(url, {cache:'reload'});
    if (!r.ok) throw new Error('Missing required asset: '+asset);
    await cache.put(url,r);
  }));
  await self.skipWaiting();
})()));
self.addEventListener('activate', event => event.waitUntil((async () => {
  await self.clients.claim();
  // Keep v1 cache until current verified cache is active. Delete only our own old caches.
  const keys = await caches.keys();
  await Promise.all(keys.filter(k=>/^science-sprint-v\d/.test(k)&&k!==CACHE).map(k=>caches.delete(k)));
})()));
self.addEventListener('fetch', event => {
  const request=event.request, url=new URL(request.url);
  if(request.method!=='GET'||!url.href.startsWith(self.registration.scope)) return;
  if(request.mode==='navigate'){
    event.respondWith((async () => {
      const c=await caches.open(CACHE), hit=await c.match(indexURL());
      // Use a single verified bundle offline and online. New SW installs the next version.
      return hit || fetch(request);
    })());
    return;
  }
  if(CORE.some(a=>new URL(a,self.registration.scope).href===url.href)){
    event.respondWith((async()=>{const c=await caches.open(CACHE);return (await c.match(request))||fetch(request)})());
  }
});
