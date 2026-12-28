'use strict';
const CACHE = 'science-sprint-v3.0.0';
const CORE = ['./index.html','./manifest.webmanifest','./icon-192.png','./icon-512.png','./apple-touch-icon.png','./launch.jpg'];
const indexURL = () => new URL('./index.html', self.registration.scope).href;
const expected = {
  "index.html": "7c47905590396e2eddeb84b490b2dddec2ccb95ea7add57b50c6d12c7a10ac5b",
  "manifest.webmanifest": "75ccff3393f6141096820e61a5fed796fb78ed479f05bad515d7b1528658774a",
  "icon-192.png": "e8e54585df4c7ce2e82e93412f248f5a994b48cba806459f32b545087e5d7255",
  "icon-512.png": "91491042639cbec18d21e9084c7687df6644f2e34db38bb664ed02d1da6d5b2a",
  "apple-touch-icon.png": "14ce848193f535d8cdfce82dc6454a832dade9b5e380b4dc5e75086007f40af0",
  "launch.jpg": "94ebcb564459b9e581400ec5c5d691a914f6f05907ac67495bdaa4ba452cd89a"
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
})()));
// Wait for old tabs to close. Retain the previous cache for recovery.
self.addEventListener('activate',event=>event.waitUntil(self.clients.claim()));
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
