"""Two devices kept the same by themselves (v5.1). A stand-in for the private storage runs in this test: nothing leaves this computer.
Synthetic answers only; run in repo root."""
import functools,http.server,threading,os,json,base64,hashlib,re
from playwright.sync_api import sync_playwright
class Quiet(http.server.SimpleHTTPRequestHandler):
 def log_message(self,*a):pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=os.getcwd()));threading.Thread(target=srv.serve_forever,daemon=True).start()
URL=f'http://127.0.0.1:{srv.server_port}/';KEY1='github_pat_'+'A'*40;KEY2='github_pat_'+'B'*40
class Hub:
 """Answers like the repository contents API: list, raw file, create or replace with the current sha."""
 def __init__(s):s.files={};s.keys={KEY1};s.private=True;s.down=False;s.clash=0;s.readonly=False;s.puts=0;s.calls=0;s.seen=[]
 def __call__(s,route):
  q=route.request;s.calls+=1;head={'access-control-allow-origin':'*','access-control-allow-headers':'*','access-control-allow-methods':'*'}
  def out(code,body,kind='application/json'):route.fulfill(status=code,headers={**head,'content-type':kind},body=body if isinstance(body,(bytes,str)) else json.dumps(body))
  if s.down:return route.abort()
  if q.method=='OPTIONS':return out(204,'')
  s.seen.append((q.method,q.url,q.post_data or ''))
  if q.headers.get('authorization','')[7:] not in s.keys:return out(401,{})
  m=re.fullmatch(r'https://api\.github\.com/repos/local/science-sprint-sync(?:/contents/records(?:/([a-z0-9]{16}\.txt))?)?',q.url)
  if not m:return out(404,{})
  if '/contents' not in q.url:return out(200,{'private':s.private})
  if q.method=='PUT':
   if s.readonly:return out(403,{})
   d=json.loads(q.post_data);old=s.files.get(m[1])
   if s.clash:s.clash-=1;return out(409,{})
   if (old and old[0])!=d.get('sha'):return out(409,{})
   b=base64.b64decode(d['content']);s.files[m[1]]=(hashlib.sha1(b).hexdigest(),b);s.puts+=1;return out(200,{})
  if m[1]:return out(200,s.files[m[1]][1],'application/octet-stream') if m[1] in s.files else out(404,{})
  return out(200,[{'name':n,'sha':f[0]} for n,f in s.files.items()]) if s.files else out(404,{})
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=os.getenv('CHROME'));err=[]
 def device(hub,w=390,h=844):
  c=b.new_context(viewport={'width':w,'height':h},has_touch=True,service_workers='block',timezone_id='Asia/Tokyo');c.route('https://api.github.com/**',hub);t=c.new_page()
  t.on('pageerror',lambda e:err.append(str(e)));t.on('dialog',lambda d:d.accept());opened(t);return t
 def opened(t):
  t.goto(URL);t.wait_for_function("document.querySelector('#launch').hidden&&base.length===260&&!!window.SprintSync")
  t.evaluate("""()=>{window.add=(i,r=2,h=0,x={})=>{const a={id:uid(),cardId:base[i].id,at:Date.now()-h*3600000,mode:'flash',rating:r,correct:r===2,retry:false,answer:'x',seconds:1,...x};state.attempts.push(a);state.attempts.sort((p,q)=>p.at-q.at);schedule(a);save();return a.id};
   Object.defineProperty(navigator,'share',{value:async d=>{window.shared=d.text},configurable:true});window.core=()=>JSON.stringify([state.attempts.map(a=>[a.id,a.stage,a.status,a.due]),state.road||0,state.vault||0,state.custom.map(c=>c.id)])}""")
 click=lambda t,a:t.locator(f'[data-act="{a}"]:visible').first.click()
 def settings(t):t.evaluate("page='settings';render()")
 said=lambda t:t.inner_text('#syncState')
 def join(t,text,want):settings(t);t.fill('#syncKey',text);click(t,'sync:join');t.wait_for_function("w=>document.querySelector('#syncState')?.textContent.includes(w)",arg=want,timeout=6000)
 def now(t,want='さいごにそろえた'):settings(t);click(t,'sync:now');t.wait_for_function("w=>{const s=document.querySelector('#syncState').textContent;return !s.includes('…')&&s.includes(w)}",arg=want,timeout=6000)
 n=lambda t:t.evaluate('state.attempts.length')

 hub=Hub();phone,pad=device(hub),device(hub,1024,768)
 # Off by default: no call leaves the device.
 phone.evaluate("add(0)");phone.wait_for_timeout(300);assert hub.calls==0
 # Wrong text, a refused key and a public storage are all turned down, and nothing is kept.
 join(phone,'abc','形がちがいます');join(phone,KEY2,'使えなくなっています');hub.private=False;join(phone,KEY1,'公開になっています');hub.private=True
 assert hub.puts==0 and phone.evaluate("localStorage.getItem('science-sprint-sync-v1')") is None
 # First device: key. Second device: the text of the first, not the key.
 phone.evaluate("state.nick='なまえ';add(1,0,30);state.custom.push({...base[0],id:'T-9',topic:'ひみつの教材'});save();rebuild()");join(phone,KEY1,'さいごに');assert len(hub.files)==1
 pad.evaluate("add(2);add(1,2,2);roadSet('done','e-quake.why',5)");join(pad,KEY1,'もう1台に渡す');assert hub.puts==1
 click(phone,'sync:share');phone.wait_for_function('window.shared');text=phone.evaluate('shared');assert text.startswith('SS1.')
 join(pad,text[:-6]+'\n','形がちがいます');join(pad,text[:20]+'\n '+text[20:],'さいごに')
 assert n(pad)==4 and pad.evaluate("state.custom.length")==1 and not pad.evaluate("state.nick");now(phone);assert n(phone)==4 and phone.evaluate('core()')==pad.evaluate('core()') and phone.evaluate("nodeDone(roadNode('e-quake.why'))")
 # Only encrypted bytes reach the storage; the key, the name and the text do not, nor are they in a backup.
 key=phone.evaluate("JSON.parse(localStorage.getItem('science-sprint-sync-v1')).key");sent=''.join(x[1]+x[2] for x in hub.seen)
 raw=b''.join(base64.b64decode(f[1]) for f in hub.files.values());assert key not in sent and b'SPR-' not in raw and 'ひみつ'.encode() not in raw and 'なまえ'.encode() not in raw
 assert not phone.evaluate("k=>JSON.stringify(state).includes(k)||JSON.stringify(state).includes('github_pat')",key)
 # A file of 「テストのなぜ」 read on one device reaches the other one with its marks, and only as encrypted bytes.
 pad.evaluate("""()=>{const q={no:'1',q:'ひみつの問い',opts:['あ','い'],ans:0,fig:{type:'table',rows:[['a',['b','c']]]},steps:[{t:'1',n:'1'},{t:'2',n:'2'}],say:'言う',why:'わけ',sum:{first:'見る',eq:['1'],ans:'あ'}};readData(JSON.stringify({format:TestWhy.FORMAT,v:1,tests:[{id:'s-1',rev:1,title:'ためし',subject:'math',questions:[q]}]}),'pack');TestWhy.act('tw:open:s-1');TestWhy.act('tw:pick:0')}""")
 now(pad);now(phone);assert phone.evaluate("state.whyTests['s-1'].questions[0].q==='ひみつの問い'&&state.whyMarks['s-1|1'].pick")
 raw=b''.join(base64.b64decode(f[1]) for f in hub.files.values());assert 'ひみつ'.encode() not in raw and b'whyTests' not in raw and 'ひみつ' not in ''.join(x[1]+x[2] for x in hub.seen)
 # Settled: more rounds write nothing.
 now(pad);now(phone);k=hub.puts
 for _ in range(3):now(pad);now(phone)
 assert hub.puts==k,(k,hub.puts)
 # By itself: an answer on the phone arrives when the iPad is opened again.
 phone.evaluate("page='home';render();add(5)");phone.wait_for_timeout(3000);assert hub.puts==k+1;opened(pad);pad.wait_for_function('state.attempts.length===5',timeout=5000);assert pad.evaluate('page')=='home'
 # While a question is open nothing is joined; afterwards it is. The open lesson is kept.
 pad.evaluate("roadStart(nowNode('science').id)");q=pad.evaluate('JSON.stringify(state.session.queue)');phone.evaluate('add(6)');now(phone);pad.evaluate("document.dispatchEvent(new Event('visibilitychange'))");pad.wait_for_timeout(700)
 assert n(pad)==5 and pad.evaluate('page')=='study';click(pad,'pause');pad.wait_for_function('state.attempts.length===6',timeout=5000);assert pad.evaluate('JSON.stringify(state.session.queue)')==q
 # No signal: both go on learning, then both have everything.
 for t in (phone,pad):t.context.set_offline(True)
 phone.evaluate("add(7);add(8,0)");pad.evaluate("add(9);add(8,2)");now(phone,'つながりません');assert phone.evaluate('storageOK') and n(phone)==8
 for t in (phone,pad):t.context.set_offline(False)
 now(phone);now(pad);now(phone);assert n(phone)==n(pad)==10 and phone.evaluate('core()')==pad.evaluate('core()')
 # Storage down, a clash with the other device, then recovery.
 hub.down=True;phone.evaluate('add(10)');now(phone,'つながりません');hub.down=False;hub.clash=1;now(phone,'つながりません');now(phone);now(pad);assert n(pad)==11
 # A damaged or foreign file changes nothing here, and the good one is still read.
 keep=pad.evaluate('localStorage.getItem(KEY)');hub.files['z'*16+'.txt']=('q',base64.b64encode(b'\x01\x01'+b'x'*60));phone.evaluate('add(11)');now(phone,'鍵が合いません');now(pad,'鍵が合いません');assert n(pad)==12 and len(keep)<len(pad.evaluate('localStorage.getItem(KEY)'));del hub.files['z'*16+'.txt'];now(pad)
 # A record that cannot be joined leaves this device as it was and saving still works.
 phone.evaluate("add(12)");now(phone);was=pad.evaluate('localStorage.getItem(KEY)');pad.evaluate("window.keepMerge=mergeState;mergeState=()=>{throw Error('x')};1");now(pad,'そのまま');assert pad.evaluate('localStorage.getItem(KEY)')==was and pad.evaluate('storageOK');pad.evaluate('mergeState=keepMerge;1');now(pad);assert n(pad)==13
 # The key runs out: learning goes on, the settings say so, a new key continues with the same record.
 hub.keys={KEY2};phone.evaluate("page='home';render();add(13)");phone.wait_for_timeout(2600);assert 'そろえるのが止まっています' in phone.inner_text('#toast') and n(phone)==14
 c=hub.calls;phone.evaluate("add(14)");phone.wait_for_timeout(2600);assert hub.calls==c;settings(phone);assert '新しい合かぎ' in phone.inner_text('#syncPanel');join(phone,KEY2,'さいごに')
 click(phone,'sync:share');phone.wait_for_timeout(100);now(pad,'使えなくなっています');join(pad,KEY2,'さいごに');assert n(pad)==15
 # A key that may only read is named as such.
 hub.readonly=True;phone.evaluate('add(14)');now(phone,'書きこめません');hub.readonly=False;now(phone);now(pad);assert n(pad)==16
 # Clearing one device stops it there and keeps the other; joining again brings the record back.
 settings(pad);click(pad,'reset');pad.wait_for_timeout(200);assert n(pad)==0 and not pad.evaluate('SprintSync.on()');c=hub.puts;now(phone);assert n(phone)==16 and hub.puts==c
 phone.evaluate('window.shared=0');click(phone,'sync:share');phone.wait_for_function('window.shared');join(pad,phone.evaluate('shared'),'さいごに');assert n(pad)==16
 # Stop: no more calls, record stays.
 settings(pad);click(pad,'sync:off');went=[];pad.on('request',lambda q:went.append(q.url));pad.evaluate('add(15)');pad.wait_for_timeout(2500);assert not went and n(pad)==17
 for t,s in ((phone,'on'),(pad,'off')):
  settings(t);assert t.evaluate("document.querySelector('#main').scrollWidth<=document.querySelector('#main').clientWidth+1")
  if os.getenv('SHOTS'):t.locator('#syncPanel').scroll_into_view_if_needed();t.screenshot(path=os.environ['SHOTS']+f'/sync-{s}.png')
 # Months of answers: size and speed.
 r=phone.evaluate("""async()=>{for(let i=0;i<6000;i++){const c=base[i%60];state.attempts.push({id:uid(),cardId:c.id,at:Date.now()-(6000-i)*1200000,mode:'quiz',rating:2,correct:true,retry:false,answer:c.answer,seconds:9,stage:1,status:'x',due:1,independent:true,priorReveal:false})}state.attempts.sort((a,b)=>a.at-b.at);return save()}""");assert r
 now(phone);size=max(len(f[1]) for f in hub.files.values());settings(pad);join(pad,phone.evaluate('shared'),'さいごに');ms=pad.evaluate("(()=>{const o=JSON.parse(JSON.stringify(state)),t=performance.now();mergeState(state,o);return Math.round(performance.now()-t)})()");assert n(pad)>=6016,n(pad)
 assert not err,err;print(f'PASS sync: 6000 answers = {size//1024} KB sent, joined in {ms} ms')
