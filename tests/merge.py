"""Two devices, one record (v4.3.0). Synthetic answers only; run in repo root."""
import functools,http.server,threading,os,json,tempfile,pathlib
from playwright.sync_api import sync_playwright
class Quiet(http.server.SimpleHTTPRequestHandler):
 def log_message(self,*a): pass
server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=os.getcwd()))
threading.Thread(target=server.serve_forever,daemon=True).start()
tmp=pathlib.Path(tempfile.mkdtemp())
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=os.getenv('CHROME'));err=[]
 def device(w,h):
  c=b.new_context(viewport={'width':w,'height':h},has_touch=True,accept_downloads=True);t=c.new_page()
  t.on('pageerror',lambda e:err.append(str(e)));t.on('dialog',lambda d:d.accept())
  t.goto(f'http://127.0.0.1:{server.server_port}/');t.wait_for_function('cacheReady')
  t.evaluate("""()=>{hideLaunch();const R=Date;window.shift=0;window.Date=class extends R{constructor(...a){a.length?super(...a):super(R.now()+shift)}static now(){return R.now()+shift}};
   window.noon=midnight(Date.now())+12*3600000;
   window.add=(id,d,r,min=0,x={})=>{const a={id:uid(),cardId:id,at:noon-d*DAY+min*60000,mode:'flash',rating:r,correct:r===2,retry:false,answer:'x',seconds:1,...x};state.attempts.push(a);state.attempts.sort((p,q)=>p.at-q.at);schedule(a);save();return a.id};
   window.last=id=>{const a=attempts(id).at(-1);return [a.stage,a.status,a.due,a.independent,a.priorReveal]};
   window.keyed=()=>JSON.stringify([...state.attempts].sort((p,q)=>p.id<q.id?-1:1).map(a=>[a.id,a.stage,a.status,a.due,a.independent]))}""")
  return t
 phone,pad=device(390,844),device(1024,768)
 full=lambda t:t.evaluate('JSON.stringify(state)')
 stored=lambda t:t.evaluate('localStorage.getItem(KEY)')
 click=lambda t,a:t.locator('[data-act="'+a+'"]:visible').first.click()
 def send(t,name):
  t.evaluate("page='settings';render()")
  with t.expect_download() as d:click(t,'merge:send')
  f=tmp/name;d.value.save_as(f);return f
 def receive(t,f):
  t.evaluate("page='settings';render()")
  with t.expect_file_chooser() as c:click(t,'merge:read')
  c.value.set_files(str(f));t.wait_for_function("mergePlan||mergeNote")
 A,B,C='SPR-BIO-03','SPR-BIO-13','SPR-EAR-13'
 # Phone: outside. Pad: at home. One card on both, one only on each.
 phone.evaluate("([A,B])=>{add(A,3,2);add(A,1,0);add(B,2,2);state.mapUnit='b-insect';save()}",[A,B])
 pad.evaluate("([A,C])=>{add(A,2,2);add(C,2,2);add(C,1,2);save()}",[A,C])
 ids=set(json.loads(full(phone))['attempts'][i]['id'] for i in range(3))|set(a['id'] for a in json.loads(full(pad))['attempts'])
 f=send(phone,'phone.json');before=stored(pad);receive(pad,f)
 assert '合わせると' in pad.inner_text('#mergePanel') and stored(pad)==before # preview writes nothing
 click(pad,'merge:apply')
 assert set(a['id'] for a in json.loads(stored(pad))['attempts'])==ids and len(ids)==6
 # Card A: 3 days ago recalled, 2 days ago recalled again (another day), yesterday missed.
 assert pad.evaluate("A=>attempts(A).map(a=>a.stage)",A)==[1,2,0] and pad.evaluate('A=>cardLevel(A)',A)==-1
 assert pad.evaluate("B=>last(B)[0]",B)==1 and pad.evaluate("C=>last(C)[0]",C)==2
 # The same file twice adds nothing and offers nothing to apply.
 now=stored(pad);receive(pad,f);assert 'もう合わせてあります' in pad.inner_text('#mergePanel') and pad.locator('[data-act="merge:apply"]').count()==0 and stored(pad)==now
 # Back to the phone: both hold the same record; a third trip changes nothing.
 receive(phone,send(pad,'pad.json'));click(phone,'merge:apply');assert phone.evaluate('keyed()')==pad.evaluate('keyed()')
 now=stored(pad);receive(pad,send(phone,'phone2.json'));assert 'もう合わせてあります' in pad.inner_text('#mergePanel') and stored(pad)==now
 # Going back restores the exact record, and is no longer offered after a new answer.
 pad.evaluate("()=>add('SPR-CHE-02',0,2)");keep=stored(pad);phone.evaluate("()=>add('SPR-CHE-03',0,2)")
 f=send(phone,'phone3.json');receive(pad,f);click(pad,'merge:apply');assert stored(pad)!=keep
 click(pad,'merge:undo');same=lambda a,b:(lambda x,y:all(x.get(k)==y.get(k) for k in set(x)|set(y)))(json.loads(a),json.loads(b))
 assert same(stored(pad),keep) and pad.evaluate('localStorage.getItem(UNDO)') is None
 receive(pad,f);click(pad,'merge:apply');pad.reload();pad.wait_for_function('cacheReady');pad.evaluate("()=>{hideLaunch();page='settings';render()}");assert pad.locator('[data-act="merge:undo"]').count()==1
 pad.evaluate("()=>{state.attempts.push({...state.attempts[0],id:uid(),at:Date.now()});save();render()}");assert pad.locator('[data-act="merge:undo"]').count()==0
 # The chosen units and the shuffled question travel; the newer choice wins either way.
 assert pad.evaluate("()=>{const a={...fresh(),mapFirst:['e-moon'],mapFirstAt:1,mapSort:{'e-moon':{at:5,ok:true}}},b={...fresh(),mapFirst:['c-gas'],mapFirstAt:2,mapSort:{'e-moon':{at:3,ok:false}}};return [mergeState(a,b).data,mergeState(b,a).data].every(m=>m.mapFirst[0]==='c-gas'&&m.mapSort['e-moon'].ok)&&mergeState(mergeState(a,b).data,b).summary.same}")
 # Order of merging does not matter, with shuffled days, same-day pairs, retries, misses and peeks (400 answers).
 t=device(390,844)
 assert t.evaluate("""()=>{
  let seed=7;const R=()=>(seed=seed*16807%2147483647)/2147483647,ids=base.slice(0,25).map(c=>c.id);
  const make=n=>{state=fresh();const rows=[];for(let i=0;i<n;i++)rows.push([ids[Math.floor(R()*25)],Math.floor(R()*9),Math.floor(R()*3),Math.floor(R()*600)]);
   rows.sort((a,b)=>b[1]-a[1]||a[3]-b[3]);for(const [id,d,r,m] of rows){if(R()<.15)(state.exposures??=[]).push({id,at:noon-d*DAY+m*60000-1});const a={id:uid(),cardId:id,at:noon-d*DAY+m*60000,mode:'flash',rating:r,correct:r===2,retry:R()<.1,answer:'x',seconds:1};state.attempts.push(a);schedule(a)}return copy(state)};
  const x=make(200),y=make(200),xy=mergeState(x,y).data,yx=mergeState(y,x).data;
  const k=s=>JSON.stringify([s.attempts,s.exposures]);
  if(xy.attempts.length!==400||k(xy)!==k(yx))return 'order';
  if(!mergeState(xy,y).summary.same||!mergeState(xy,x).summary.same||k(mergeState(x,xy).data)!==k(xy))return 'twice';
  // The merged schedule equals one device having seen everything in time order.
  state={...fresh(),exposures:[]};const all=[...x.attempts,...y.attempts].map(copy).sort(byTime),ex=[...x.exposures,...y.exposures];
  for(const a of all){const was=a.priorReveal;state.attempts.push(a);state.exposures=ex.filter(e=>e.at<=a.at);if(was)state.exposures.push({id:a.cardId,at:a.at});schedule(a)}
  const bad=all.filter((a,i)=>a.stage!==xy.attempts[i].stage||a.due!==xy.attempts[i].due).length;
  state=fresh();save();return bad||'ok'}""")=='ok'
 # Chests: the same day's chest stays one, opened beats unopened. Diagnosis after a look on the other device is practice.
 assert t.evaluate("""()=>{const chest=(id,rolls,reward)=>({id,rank:rolls.filter(Boolean).length,rolls,reward,earnedAt:1,claimedAt:reward===null?null:2});
  const x={...fresh(),vault:{chests:[chest('2026-12-30:1',[],null),chest('2026-12-29:1',[false,false,false,false],VAULT_RANGE[0][0])]}},y={...fresh(),vault:{chests:[chest('2026-12-30:1',[false,false,false,false],VAULT_RANGE[0][1])]}};
  const m=mergeState(x,y).data.vault.chests;if(m.length!==2||m.find(c=>c.id==='2026-12-30:1').reward!==VAULT_RANGE[0][1])return 'chest';
  const id=base[0].id,p={...fresh(),blindAttempts:[{id:'b1',cardId:id,role:'why',confidence:1,rating:2,at:noon,practice:false}]},q={...fresh(),exposures:[{id,at:noon-60000}]};
  if(!mergeState(p,q).data.blindAttempts[0].practice||!mergeState(q,p).data.blindAttempts[0].practice)return 'practice';return 'ok'}""")=='ok'
 # A lesson in the middle stays; the other device's half-given answer waits for the next file.
 t.evaluate("()=>{state=fresh();start('daily')}");q=t.evaluate('JSON.stringify(state.session.queue)');fx=tmp/'half.json'
 s=json.loads(full(phone));s['attempts'].append({**s['attempts'][0],'id':'half','pending':True});fx.write_text(json.dumps(s));receive(t,fx);click(t,'merge:apply')
 assert t.evaluate('JSON.stringify(state.session.queue)')==q and t.evaluate("state.attempts.some(a=>a.id==='half')") is False and t.evaluate('state.attempts.length')==len(s['attempts'])-1
 # Different content under one card number, a wrong file, and a full device: nothing changes and the app still saves.
 card={'id':'T-1','category':'物理','topic':'x','prompt':'架空の問い','answer':'あ','explanation':'x','options':['あ','い','う','え']}
 t.evaluate("c=>{state={...fresh(),custom:[c]};save();rebuild()}",card);keep=stored(t);bad=tmp/'bad.json'
 for body in [{**s,'attempts':[],'custom':[{**card,'answer':'い'}]},{'hello':1}]:
  bad.write_text(json.dumps(body));t.evaluate("()=>{page='settings';mergePlan=null;mergeNote='';render()}")
  with t.expect_file_chooser() as c:click(t,'merge:read')
  c.value.set_files(str(bad));t.wait_for_selector('#toast.show');t.wait_for_timeout(50);assert stored(t)==keep and t.evaluate('mergePlan') is None;t.evaluate("$('#toast').classList.remove('show')")
 for when in ['UNDO','KEY']:
  receive(t,fx);t.evaluate("k=>{window.real=Storage.prototype.setItem;Storage.prototype.setItem=function(n,v){if(n===(k==='KEY'?KEY:UNDO)&&v.length>(k==='KEY'?snapshot.length+50:0))throw new DOMException('full','QuotaExceededError');return real.call(this,n,v)}}",when)
  click(t,'merge:apply');t.evaluate("()=>{Storage.prototype.setItem=real}");assert stored(t)==keep and t.evaluate('localStorage.getItem(UNDO)') is None,when
  assert t.evaluate("state.attempts.length===0&&storageOK&&save()"),when
  keep=stored(t);t.evaluate("mergePlan=null;mergeNote=''")
 for w,h in [(320,568),(390,844),(1024,768)]:
  t.set_viewport_size({'width':w,'height':h});receive(t,fx);assert t.evaluate('document.documentElement.scrollWidth<=innerWidth') and t.evaluate("[...document.querySelectorAll('#mergePanel button')].every(b=>b.offsetHeight>=44)"),w
  t.evaluate("mergePlan=null;mergeNote='';render()")
 assert not err,err
 b.close()
print('PASS')
