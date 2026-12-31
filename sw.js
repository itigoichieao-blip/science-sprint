'use strict';
const CACHE = 'science-sprint-v5.1.0';
const CORE = ["./index.html", "./manifest.webmanifest", "./icon-192.png", "./icon-512.png", "./apple-touch-icon.png", "./logo.webp", "./fx.js", "./sync.js", "./why-kit.js", "./why-kit.css", "./vendor/pixi.min.js", "./assets/chest-0.webp", "./assets/chest-1.webp", "./assets/chest-2.webp", "./assets/chest-3.webp"];
const indexURL = () => new URL('./index.html', self.registration.scope).href;
const expected = {
  "index.html": "a34a453b3f283114320fee0d0e246f21909209e7c7cd3c78505674100b3459eb",
  "manifest.webmanifest": "75ccff3393f6141096820e61a5fed796fb78ed479f05bad515d7b1528658774a",
  "icon-192.png": "e8e54585df4c7ce2e82e93412f248f5a994b48cba806459f32b545087e5d7255",
  "icon-512.png": "91491042639cbec18d21e9084c7687df6644f2e34db38bb664ed02d1da6d5b2a",
  "apple-touch-icon.png": "14ce848193f535d8cdfce82dc6454a832dade9b5e380b4dc5e75086007f40af0",
  "logo.webp": "984f84a38727c09414605de036772b8e6035b93e5f66cefabc7ddfd826759370",
  "sync.js": "901307a3f383e5557b4c5e47f02973bc96d60c637b7a2cffc72ec292475a78f0",
  "fx.js": "d0d68747d4c11b5645cc0305af3d2a9f48fae9249269ef78bd82ff90ec353f22",
  "why-kit.js": "85ea4be867ca465026a600b9e094fb852af50c60fde3bb74591ffd4538edb6b4",
  "why-kit.css": "20eb441ef9addaee86af6a68872fc0c5221fc4dadcf6548bc7e5328d752f10d1",
  "vendor/pixi.min.js": "f049bd1ae2a586a7eb5c66ade02636149e02215f8c524d7863cdbbc5a17efbe1",
  "assets/chest-0.webp": "552f29fa9f63acda8f2bf11ca7cabea266ed8ce6445fafc94ef70814ba7852c5",
  "assets/chest-1.webp": "5073bf72df0929a2ccba2a9a602256ce90ac472884f5468820534e3d75aa6b47",
  "assets/chest-2.webp": "888ca5c078a45ead88e097dfd217c037d5da95669c55327e3bd199265cad28c0",
  "assets/chest-3.webp": "2923a284198241c9b44dff5e64b51332818eb026be579b93e0d7518b3aba11e7"
};
self.addEventListener('message',event=>{
 if(event.data==='version')event.ports[0]?.postMessage(CACHE);
});
self.addEventListener('install', event => event.waitUntil((async () => {
 const cache=await caches.open(CACHE);
 const assets=await Promise.all(CORE.map(async path=>{
  const url=new URL(path,self.registration.scope).href;
  const response=await fetch(url,{cache:'reload'});
  if(!response.ok)throw Error('Missing '+path);
  const digest=await crypto.subtle.digest('SHA-256',await response.clone().arrayBuffer());
  const hash=Array.from(new Uint8Array(digest),byte=>byte.toString(16).padStart(2,'0')).join('');
  if(hash!==expected[path.slice(2)])throw Error('Release mismatch '+path);
  return [url,response];
 }));
 await Promise.all(assets.map(([url,response])=>cache.put(url,response)));
  // Everything is stored and checked, so the new version can take over at once. The page decides when to change to it.
 await self.skipWaiting();
})()));
// Keep the version before this one for recovery; drop older ones. Learning records are not in these caches.
self.addEventListener('activate',event=>event.waitUntil((async()=>{
 const keep=[CACHE,'science-sprint-v5.0.0'];
 for(const k of await caches.keys())if(k.startsWith('science-sprint-')&&!keep.includes(k))await caches.delete(k);
 await self.clients.claim();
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
