'use strict';
const CACHE = 'science-sprint-v4.2.0';
const CORE = ["./index.html", "./manifest.webmanifest", "./icon-192.png", "./icon-512.png", "./apple-touch-icon.png", "./launch.jpg", "./assets/chest-0.webp", "./assets/chest-1.webp", "./assets/chest-2.webp", "./assets/chest-3.webp"];
const indexURL = () => new URL('./index.html', self.registration.scope).href;
const expected = {
  "index.html": "0b266e606cea13d8a34e32e899fb259d705e51315b2e0b28798d16cfcedacd02",
  "manifest.webmanifest": "75ccff3393f6141096820e61a5fed796fb78ed479f05bad515d7b1528658774a",
  "icon-192.png": "e8e54585df4c7ce2e82e93412f248f5a994b48cba806459f32b545087e5d7255",
  "icon-512.png": "91491042639cbec18d21e9084c7687df6644f2e34db38bb664ed02d1da6d5b2a",
  "apple-touch-icon.png": "14ce848193f535d8cdfce82dc6454a832dade9b5e380b4dc5e75086007f40af0",
  "launch.jpg": "94ebcb564459b9e581400ec5c5d691a914f6f05907ac67495bdaa4ba452cd89a",
  "assets/chest-0.webp": "6d374a9504d4afef7b680167013e98303c475921ed375a99c600df1b877d63cf",
  "assets/chest-1.webp": "a15a438e8495abf0b69ff1694dd2ff7cca44b6c667f77c63b3c86cd4dd24ac72",
  "assets/chest-2.webp": "d67ec960038979b22980501e0a8456402793e274449a20c17cb36ad8f948a60c",
  "assets/chest-3.webp": "bc8af3a8dab147015ae7b769dbbcc61bdcf4f89cd0bf359b47a7d74cf2f879fa"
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
