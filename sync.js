'use strict';
/* v5.1 — the same record on two devices, by itself.
   Each device writes one encrypted file of its own in a private GitHub repository and reads the other devices' files.
   No device ever overwrites another one's file, and what arrives is only added (mergeState in index.html).
   The key to the storage and the key to the encryption stay in this device's localStorage: they are in no backup, no record and no source file.
   If anything here fails, learning and saving on the device go on as before. */
window.SprintSync=(()=>{
const CFG='science-sprint-sync-v1',API='https://api.github.com',REPO='science-sprint-sync',DIR='records',AAD=new TextEncoder().encode(CFG);
const OWNER=/^[a-z0-9-]+\.github\.io$/i.test(location.hostname)?location.hostname.split('.')[0]:'local';
const TOKEN=/^github_pat_[A-Za-z0-9_]{20,300}$/,FILE=/^[a-z0-9]{16}\.txt$/,GAP=60000;
const FIELDS=['version','attempts','custom','packs','focus','exposures','blindAttempts','shown','vault','exam','mapUnit','mapFirst','mapFirstAt','mapSort','whyTests','whyMarks','road','gemBase'];
const SAY={key:'合かぎが使えなくなっています。新しい合かぎを下に貼ると、続きからそろえられます。',gone:'置き場が見つかりません。合かぎが「science-sprint-sync」だけに使える物かを確かめてください。',write:'この合かぎでは書きこめません。「Contents」が「Read and write」の物を作り直してください。',public:'置き場が公開になっています。記録を守るため、送るのを止めました。',
 secret:'暗号の鍵が合いません。もう1台の「もう1台に渡す」で出した文字を貼ってください。',second:'置き場には、もう1台の記録があります。合かぎではなく、もう1台の「もう1台に渡す」で出した文字を貼ってください。',form:'文字の形がちがいます。全部をコピーできているか確かめてください。',
 net:'いまはつながりません。あとで自動でやり直します。',merge:'届いた記録を合わせられませんでした。この端末の記録はそのままです。',store:'端末の空きが足りません。'};
let cfg=null,busy=false,waiting=false,timer=0,due=0,lastPush=0,fails=0,notBefore=0,told=false,note='';
try{const c=JSON.parse(localStorage.getItem(CFG));if(c&&TOKEN.test(c.token)&&c.key&&c.dev&&c.owner)cfg=c}catch{}
const fail=code=>Object.assign(Error(code),{code});
const keep=()=>{try{localStorage.setItem(CFG,JSON.stringify(cfg));return true}catch{return false}};
const b64=u=>{let s='';for(let i=0;i<u.length;i+=32768)s+=String.fromCharCode(...u.subarray(i,i+32768));return btoa(s)};
const un64=s=>Uint8Array.from(atob(s.replace(/-/g,'+').replace(/_/g,'/')),c=>c.charCodeAt(0));
const url64=u=>b64(u).replace(/\+/g,'-').replace(/\//g,'_').replace(/=+$/,'');
const random=n=>crypto.getRandomValues(new Uint8Array(n));
// Only what the other device needs. The name, the settings of this device and an open lesson stay here.
function record(){
 const out={};for(const k of FIELDS)if(state[k]!==undefined)out[k]=state[k];
 out.exposures=[...(state.exposures||[])];const s=state.session,q=s?.revealed&&!s.committed&&s.queue?.[s.pos];
 if(q&&Number.isFinite(s.revealedAt)&&!out.exposures.some(x=>x.id===q.id&&x.at===s.revealedAt))out.exposures.push({id:q.id,at:s.revealedAt});
 out.attempts=state.attempts.filter(a=>!a.pending);return JSON.stringify(out);
}
function mark(s){let a=0xdeadbeef,b=0x41c6ce57;for(let i=0;i<s.length;i++){const c=s.charCodeAt(i);a=Math.imul(a^c,2654435761);b=Math.imul(b^c,1597334677)}return s.length+'-'+(a>>>0).toString(36)+(b>>>0).toString(36)}
const pipe=async(bytes,s)=>new Uint8Array(await new Response(new Blob([bytes]).stream().pipeThrough(s)).arrayBuffer());
const aes=(k,use)=>crypto.subtle.importKey('raw',un64(k),'AES-GCM',false,[use]);
async function seal(text,k){
 let body=new TextEncoder().encode(text),zip=0;if(window.CompressionStream){body=await pipe(body,new CompressionStream('gzip'));zip=1}
 const iv=random(12),box=new Uint8Array(await crypto.subtle.encrypt({name:'AES-GCM',iv,additionalData:AAD},await aes(k,'encrypt'),body)),out=new Uint8Array(14+box.length);
 out[0]=1;out[1]=zip;out.set(iv,2);out.set(box,14);return out;
}
async function unseal(text,k){
 let body,u;try{u=un64(text.trim());if(u[0]!==1)throw 0;body=new Uint8Array(await crypto.subtle.decrypt({name:'AES-GCM',iv:u.slice(2,14),additionalData:AAD},await aes(k,'decrypt'),u.slice(14)))}catch{throw fail('secret')}
 if(u[1])body=await pipe(body,new DecompressionStream('gzip'));return JSON.parse(new TextDecoder().decode(body));
}
async function call(c,path,{raw,body}={}){
 const stop=new AbortController(),t=setTimeout(()=>stop.abort(),45000);
 try{
  let r;try{r=await fetch(API+'/repos/'+c.owner+'/'+REPO+path,{method:body?'PUT':'GET',cache:'no-store',credentials:'omit',referrerPolicy:'no-referrer',signal:stop.signal,headers:{Authorization:'Bearer '+c.token,Accept:raw?'application/vnd.github.raw+json':'application/vnd.github+json'},body:body&&JSON.stringify(body)})}catch{throw fail('net')}
  if(r.status===401)throw fail('key');if(r.status===404)throw fail('gone');if(r.status===403&&r.headers.get('x-ratelimit-remaining')!=='0'&&!r.headers.get('retry-after'))throw fail('write');if([409,422].includes(r.status))throw fail('busy');if(!r.ok)throw fail('net');
  try{return raw?await r.text():await r.json()}catch{throw fail('net')}
 }finally{clearTimeout(t)}
}
async function files(c){try{const l=await call(c,'/contents/'+DIR);return Array.isArray(l)?l.filter(f=>FILE.test(f.name)):[]}catch(e){if(e.code==='gone')return [];throw e}}
const load=(c,f)=>call(c,'/contents/'+DIR+'/'+f.name,{raw:true}).then(t=>unseal(t,c.key));
// Records are joined only between lessons: nothing moves while a question is on the screen.
const free=()=>!document.documentElement.classList.contains('lesson-mode')&&page!=='vault'&&!roadPop&&!document.activeElement?.matches?.('input,textarea,select')&&!mergePlan;
function join(other){
 if(!validState(other))throw fail('merge');
 const settled=mark(record())===cfg.sent,had=state.attempts.map(a=>a.id);let plan;
 try{plan=mergeState(state,cleanRoad(other))}catch{throw fail('merge')}
 const ids=new Set(plan.data.attempts.map(a=>a.id));if(had.some(id=>!ids.has(id)))throw fail('merge');
 if(plan.summary.same)return 0;
 try{install(plan.data)}catch{
  try{if(localStorage.getItem(KEY)===snapshot){storageOK=true;loadError=''}}catch{}
  throw fail('merge');
 }
 // What came from there need not be sent back.
 if(settled)cfg.sent=mark(record());
 const y=main.scrollTop;render();main.scrollTop=y;return Math.max(0,plan.summary.added);
}
async function run(hand){
 if(!cfg||busy||!storageOK||!hand&&(cfg.stop||Date.now()<notBefore))return;
 if(!navigator.onLine){note='net';return show()}
 busy=true;show();const me=cfg;let added=0,bad='';
 try{
  if(!me.checked||Date.now()-me.checked>DAY){const r=await call(me,'');if(r.private!==true)throw fail('public');me.checked=Date.now()}
  const list=await files(me);waiting=false;
  for(const f of list){
   if(f.name===me.dev+'.txt'||me.seen[f.name]===f.sha)continue;
   let other;try{other=await load(me,f)}catch(e){if(e.code!=='secret')throw e;bad='secret';continue}
   if(cfg!==me)return;
   if(!free()){waiting=true;continue}
   try{added+=join(other);me.seen[f.name]=f.sha}catch(e){bad=e.code}
  }
  const text=record(),now=mark(text);
  if(now!==me.sent){
   const own=list.find(f=>f.name===me.dev+'.txt'),content=btoa(b64(await seal(text,me.key)));if(cfg!==me)return;
   await call(me,'/contents/'+DIR+'/'+me.dev+'.txt',{body:{message:'sync',content,...(own&&{sha:own.sha})}});me.sent=now;lastPush=Date.now();
  }
  if(cfg!==me)return;
  fails=0;notBefore=0;me.stop='';note=bad;if(!bad&&!waiting)me.at=Date.now();
  if(added)toast('もう1台の記録 '+added+'件を合わせました');
 }catch(e){
  if(cfg!==me)return;
  note=e.code==='busy'?'net':e.code||'net';fails++;notBefore=Date.now()+(e.code==='busy'?5000:Math.min(1800000,15000*2**fails));
  if(['key','gone','public','write'].includes(note)){me.stop=note;if(!told){told=true;toast('2台をそろえるのが止まっています。設定を見てください')}}
 }finally{busy=false;if(cfg===me){keep();show();if(!cfg.stop&&(note==='net'||mark(record())!==cfg.sent))plan(Math.max(GAP/4,notBefore-Date.now()))}}
}
function plan(ms){const at=Date.now()+ms;if(timer&&due<=at)return;clearTimeout(timer);due=at;timer=setTimeout(()=>{timer=0;run()},ms)}
// Called after every save. In a lesson at most once a minute, otherwise soon.
function touch(){if(cfg&&!busy)plan(document.documentElement.classList.contains('lesson-mode')&&page!=='result'?Math.max(8000,GAP-(Date.now()-lastPush)):2000)}
function drawn(){if(cfg&&!busy&&(waiting&&free()||page==='result'))plan(1200)}
async function connect(text){
 text=String(text||'').replace(/\s+/g,'');let next;
 if(TOKEN.test(text))next={owner:cfg?.owner||OWNER,token:text,key:cfg?.key||'',dev:cfg?.dev};
 else try{if(!text.startsWith('SS1.'))throw 0;const c=JSON.parse(new TextDecoder().decode(un64(text.slice(4))));if(!/^[A-Za-z0-9-]{1,39}$/.test(c.o)||!TOKEN.test(c.t)||un64(c.k).length!==32)throw 0;next={owner:c.o,token:c.t,key:c.k}}catch{throw fail('form')}
 const r=await call(next,'');if(r.private!==true)throw fail('public');
 const list=await files(next);
 if(!next.key){if(list.length)throw fail('second');next.key=url64(random(32))}
 else if(list.length)await load(next,list[0]);
 next={...next,dev:next.dev||[...random(16)].map(n=>(n%36).toString(36)).join(''),seen:{},sent:'',at:0,checked:Date.now(),stop:''};
 const old=cfg;cfg=next;if(!keep()){cfg=old;throw fail('store')}
 fails=0;notBefore=0;note='';told=false;
}
const code=()=>'SS1.'+url64(new TextEncoder().encode(JSON.stringify({o:cfg.owner,t:cfg.token,k:cfg.key})));
function off(){cfg=null;clearTimeout(timer);timer=0;note='';waiting=false;try{localStorage.removeItem(CFG)}catch{}}
const when=t=>{const d=new Date(t);return dateText(t)+' '+d.getHours()+':'+String(d.getMinutes()).padStart(2,'0')};
const status=()=>busy?'そろえています…':note||cfg?.stop?SAY[note||cfg.stop]||SAY.net:waiting?'レッスンが終わったら、届いた記録を合わせます。':cfg?.at?'さいごにそろえた時：'+when(cfg.at):'これからそろえます。';
const show=()=>{const e=$('#syncState');if(e&&e.textContent!==status())e.textContent=status()};
const entry=(label)=>'<label>'+label+'<input id="syncKey" type="password" autocomplete="off" autocapitalize="off" spellcheck="false"></label>'+btn('つなぐ','sync:join',cfg?'secondary':'primary');
function panel(){
 return '<section class="panel stack" id="syncPanel"><h2>2台を自動でそろえる</h2>'+(cfg
 ?'<p id="syncState" role="status">'+esc(status())+'</p>'+btn('いま、そろえる','sync:now')+btn('もう1台に渡す','sync:share','secondary')+(['key','write','gone'].includes(cfg.stop)?entry('新しい合かぎ'):'')+'<small>「もう1台に渡す」で出る文字は、かぎと同じです。家族のほかの人に見せないでください。</small>'+btn('この端末では、やめる','sync:off','plain')
 :'<p>iPhoneとiPadの両方をつなぐと、電波のある所で開いた時に、進み具合が自動でそろいます。電波がない時も、いつも通り勉強できます。</p>'+entry('合かぎ、または「もう1台に渡す」の文字')+'<p id="syncState" role="status">'+esc(note?SAY[note]||SAY.net:'')+'</p>')+'</section>';
}
async function act(a){
 if(a==='sync:now')return run(true);
 if(a==='sync:off'){if(confirm('この端末では、自動でそろえるのをやめますか？記録は残ります。')){off();render();toast('やめました。記録はそのままです')}return}
 if(a==='sync:share'){
  if(!cfg)return;const text=code();
  try{if(navigator.share){await navigator.share({text});return}}catch(e){if(e.name==='AbortError')return}
  try{await navigator.clipboard.writeText(text);toast('コピーしました。もう1台で貼ってください')}catch{toast('渡せませんでした。もう一度押してください')}
  return;
 }
 if(a==='sync:join'){
  if(busy)return;const v=$('#syncKey')?.value;if(!v)return $('#syncKey')?.focus();
  busy=true;const e=$('#syncState');if(e)e.textContent='つないでいます…';
  try{await connect(v);busy=false;document.activeElement?.blur();if(page==='settings')render();await run(true)}
  catch(x){busy=false;note=x.code||'net';show();const s=$('#syncState');if(s)s.textContent=SAY[note]||SAY.net;if(!cfg)note=''}
 }
}
document.addEventListener('visibilitychange',()=>{if(cfg){if(!document.hidden)fails=0;if(!document.hidden||mark(record())!==cfg.sent)run()}});
window.addEventListener('online',()=>{notBefore=0;run()});
setInterval(()=>{if(!document.hidden&&free())run()},GAP);
if(cfg)plan(600);
return {panel,act,touch,drawn,off,on:()=>Boolean(cfg)};
})();
