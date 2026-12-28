const CACHE='science-sprint-v1.0.0';
const ASSETS=['./','./index.html','./style.css','./app.js','./cards.json','./manifest.webmanifest','./launch.jpg','./icon-192.png','./icon-512.png','./apple-touch-icon.png'];
self.addEventListener('install',event=>event.waitUntil(caches.open(CACHE).then(c=>c.addAll(ASSETS))));
self.addEventListener('activate',event=>event.waitUntil(Promise.all([caches.keys().then(keys=>Promise.all(keys.filter(k=>k.startsWith('science-sprint-')&&k!==CACHE).map(k=>caches.delete(k)))),self.clients.claim()])));
self.addEventListener('fetch',event=>{
 const r=event.request;if(r.method!=='GET'||new URL(r.url).origin!==location.origin)return;
 if(r.mode==='navigate'){event.respondWith(caches.open(CACHE).then(async c=>(await c.match('./index.html'))||fetch(r)));return;}
 if(ASSETS.some(a=>new URL(a,self.registration.scope).href===r.url))event.respondWith(caches.open(CACHE).then(async c=>(await c.match(r))||fetch(r)));
});
