"""12 hours from display, learner-chosen retry, unit judging, subject switching.
Synthetic history only; run in repo root. Fails on v4.1.2 and v4.1.3 by design."""
import functools,http.server,threading,os
from playwright.sync_api import sync_playwright
from common import press
class Quiet(http.server.SimpleHTTPRequestHandler):
 def log_message(self,*a): pass
server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=os.getcwd()))
threading.Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}/'
SETUP="""()=>{hideLaunch();
 window.seed=(ids,h,rating=2)=>{for(const id of ids){const a={id:uid(),cardId:id,at:Date.now()-h*3600000,mode:'flash',rating,correct:rating===2,retry:false,answer:'x',seconds:1};state.attempts.push(a);schedule(a)}};
 window.wipe=()=>{Object.assign(state,{attempts:[],session:null,blindSession:null,blindAttempts:[],exposures:[],focus:[],shown:{}});tab='science';category='物理';page='home';save();render()};
 window.queue=m=>{state.session=null;page='home';start(m);return state.session?state.session.queue.map(q=>q.id):null};window.ids=base.map(c=>c.id)}"""
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=os.getenv('CHROME'))
 ctx=b.new_context(viewport={'width':390,'height':844},has_touch=True);err=[]
 def openapp():
  global t
  t=ctx.new_page();t.on('pageerror',lambda e:err.append(str(e)));t.on('dialog',lambda d:d.accept())
  t.goto(url);t.wait_for_function('cacheReady');t.evaluate(SETUP)
 ev=lambda *a:t.evaluate(*a)
 click=lambda a:press(t,a)
 openapp()
 # A. Left without answering: the shown question is locked, the unseen rest is not.
 ev('wipe()');click('start:daily');first,*rest=ev('state.session.queue.map(q=>q.id)')
 assert ev('attempts(state.session.queue[0].id).length')==0 and ev('id=>locked(id)',first) and not any(ev('id=>locked(id)',x) for x in rest)
 click('pause')
 for m in ['daily','flash']:
  for _ in range(15):assert first not in ev(f'queue("{m}")'),m
 # Same-question resume neither moves the clock nor loses it, across reload and offline restart.
 ev('wipe()');click('start:daily');first=ev('state.session.queue[0].id');at=ev('id=>state.shown[id]',first);click('pause');click('resume')
 assert ev('id=>state.shown[id]',first)==at
 ctx.set_offline(True);t.close();openapp();assert ev('id=>state.shown[id]',first)==at
 click('resume');assert ev('state.session.queue[state.session.pos].id')==first and ev('id=>state.shown[id]',first)==at
 click('pause');ctx.set_offline(False)
 # Boundary with a fixed clock, across a date change; a future time never locks.
 assert ev("""()=>{const real=Date.now,T=+new Date(2030,0,1,20,0,0);const at=n=>{Date.now=()=>T+n;return locked(ids[0])};
  wipe();state.shown={[ids[0]]:T};const r=[at(0),at(LOCK-1),at(LOCK),at(LOCK+1),at(-3600000)];Date.now=real;return r}""")==[True,True,False,False,False]
 # A page that is not visible has not shown anything yet.
 ev("()=>{wipe();Object.defineProperty(document,'hidden',{configurable:true,value:true});start('daily')}");assert ev('Object.keys(state.shown).length')==0
 ev("()=>{delete document.hidden;document.dispatchEvent(new Event('visibilitychange'))}");assert ev('Object.keys(state.shown).length')==1
 # B. Too few candidates: shorten, never top up.
 for m in ['daily','flash','challenge']:
  ev('wipe()');ev('seed(ids.slice(2),1)');assert set(ev(f'queue("{m}")'))==set(ev('ids.slice(0,2)')),m
 ev('wipe()');ev('seed(ids.slice(1),1)');ev('queue("flash")');click('flip');click('rate:2');assert '12時間以内に出た問題を除いた' in t.inner_text('#main')
 # C. Everything locked: no lesson, next time shown, current lesson and chosen review kept.
 for m in ['daily','flash','challenge']:
  ev('wipe()');ev('seed(ids,1,0)');assert ev(f'queue("{m}")') is None and ev('page')=='locked',m
  assert ev('lockedUntil-Date.now()')>10.9*36e5 and 'から出せます' in t.inner_text('#main')
 ev('wipe()');ev('seed(ids.slice(1),1,0)');ev("start('flash')");keep=ev('state.session.queue[0].id');click('pause');ev("start('flash')")
 assert ev('page')=='locked' and ev('state.session.queue[0].id')==keep;click('resume');assert ev('page')=='study';click('pause')
 for m in ['due','weak','quick']:assert ev(f'queue("{m}")'),m
 ev('state.session=null;state.focus=ids.slice(0,2)');assert ev('queue("focus")')==ev('ids.slice(0,2)')
 # Other automatic choosers obey the same rule; one chosen diagnosis does not.
 ev('wipe()');ev('seed(ids.slice(0,58),1)');assert set(ev('blindPlan().map(q=>q.id)'))<=set(ev('ids.slice(58)'));assert set(ev('blindPlan(true).map(q=>q.id)'))<=set(ev('ids.slice(58)'))
 ev('page="blind";blindAction("blind:one:"+ids[0]+":why")');assert ev('state.blindSession.queue[0].id===ids[0]&&locked(ids[0])')
 # D. A miss on the last question ends the lesson; repeating is the learner's choice.
 for r in (0,1):
  ev('wipe()');ev("state.focus=[ids[0]];start('focus')");click('flip');click(f'rate:{r}')
  assert ev('page')=='result' and ev('state.attempts.length')==1
  a=ev('state.attempts[0]');assert ev('dueAt(ids[0])<=Date.now()&&weak().length===1')
  click('retry');assert ev('state.session.queue')==[dict(id=a['cardId'],retry=True,of=a['id'])];assert ev('state.session.mode')=='flash'
  click('flip');click('rate:2');z=ev('state.attempts.at(-1)');assert z['retry'] and z['retryOf']==a['id'] and not z['independent'] and z['due']==a['tomorrow'] and ev('xp()')==0
  assert t.locator('[data-act="retry"]').count()==0
 ev('wipe()');ev('queue("daily")');n=ev('state.session.queue.length')
 for i in range(n):
  t.locator('.option').first.click();click('rate:0' if i<2 else 'rate:2')
 assert ev('page')=='result' and ev('state.attempts.length')==n==5
 # A lesson saved by an older version keeps its already queued retry.
 ev("""()=>{wipe();state.focus=[ids[0]];start('focus');state.session.queue.push({id:ids[0],retry:true});delete state.session.shownPos;save();render()}""")
 t.close();openapp();click('resume');click('flip');click('rate:0');assert ev('page')=='study' and ev('state.session.queue[1].retry');click('flip');click('rate:2');assert ev('page')=='result'
 # A miss returns by itself once 12 hours have passed.
 ev('wipe()');ev('seed(ids.slice(0,1),11,0)');ids0=ev('ids[0]');assert ids0 not in ev('queue("daily")')
 ev('wipe()');ev('seed(ids.slice(0,1),12.01,0)');assert ev('queue("daily")')[0]==ids0
 # Six recall lessons cover all 60 without a repeat; category order is unseen first.
 ev('wipe()');got=[]
 for _ in range(6):
  q=ev('queue("flash")');got+=q;ev('q=>{state.session=null;seed(q,0)}',q)
 assert len(got)==60==len(set(got))
 for m in []: # v5.0: the category list is gone; the road decides what is free (nodeState, testWait) and is checked in v5.py.
  ev('wipe()');ph=ev("cards.filter(c=>c.category==='物理').map(c=>c.id)");ev('x=>{seed(x.slice(0,3),1);seed(x.slice(3,6),72)}',ph);q=ev(f'queue("{m}")')
  assert not set(q)&set(ph[:3]) and set(q[:min(10,len(ph)-6)])<=set(ph[6:]),m
 # Units: natural and echoed units pass, wrong ones do not; Safari IME Enter does not submit.
 g=lambda prompt,ans,x:ev('([p,a,x])=>gradeShort({prompt:p,answer:a,subject:"math"},x).kind',[prompt,ans,x])
 for prompt,ans,good,near,bad in [('混ぜた食塩水の濃度は？','20',['20','20%','２０％'],['20g'],['21%']),('棒の本数は？','7',['7','7本'],['7個'],['8本']),('押しのけた水の質量は？','40',['40g','0.04kg'],['40秒'],['40kg']),
   ('何回転で戻る？','3',['3','3回転'],['3秒'],['4回転']),('元の何倍分増える？','8',['8','8倍分'],[],['8倍分倍']),('AB=□cm','50',['50','50cm'],['50秒','0.5m'],['50cmcm']),('値は？','5',['5'],['5cm'],['6cm']),
   ('長さを単位をつけて書け','0.5m',['0.5m','1/2m','50cm'],['0.5','0.5秒'],['']),('分数で表すと？','1/2',['1/2'],['0.5'],['1/0'])]:
  for kind,xs in (('correct',good),('near',near),('wrong',bad)):
   for x in xs:assert g(prompt,ans,x)==kind,(prompt,x,g(prompt,ans,x))
 # A quantity that is given must not lend its unit to a different quantity that is asked.
 for prompt,ans,x in [('質量80gの物体を水に沈めた。物体の体積は？','40','40g'),('体積10cm3、質量27gの金属の密度は？','2.7','2.7g'),('濃度20%の食塩水100gにとけている食塩は？','20','20%'),
   ('濃度10%の食塩水に加えた水は？','200','200%'),('棒の本数は5本。間隔の数は？','4','4本'),('30分は1時間の□分の1','2','2分'),('5kgの箱の質量は？','5','5g')]:
  assert g(prompt,ans,x)!='correct' and g(prompt,ans,ans)=='correct',(prompt,x)
 for prompt,ans,x in [('円の個数合計は？','91','91個'),('新月までの日数はおよそ？','29.5','29.5日'),('並べる方法は？','6','6通り')]:assert g(prompt,ans,x)=='correct',prompt
 # Same-day repeat of a miss through any review button: no new first answer, no XP; next day it is new again.
 for m in ['due','quick','weak']:
  ev('wipe()');ev('seed(ids.slice(0,1),0.01,0)');o=ev('state.attempts[0].id');assert ev(f'queue("{m}")')==[ids0]
  assert ev('state.session.queue[0]')==dict(id=ids0,retry=True,of=o),m
  t.locator('[data-act="flip"]:visible,.option').first.click();click('rate:2')
  assert ev('xp()')==0 and ev('state.attempts.at(-1).retry') and ev('state.attempts.filter(a=>!a.retry).length')==1,m
 ev('wipe()');ev('seed(ids.slice(0,1),30,0)');ev('queue("due")');assert not ev('state.session.queue[0].retry')
 # Rating long after the answer was revealed still starts the 12 hours at the rating.
 ev("()=>{wipe();state.focus=[ids[0]];start('focus')}");click('flip');ev('()=>{state.session.revealedAt-=13*36e5;state.shown[ids[0]]-=13*36e5}');click('rate:0');assert ev('locked(ids[0])')
 # A clock set back for a while does not erase earlier display times.
 ev("()=>{wipe();state.shown={[ids[0]]:Date.now()+36e5};start('flash')}");assert ev('ids[0] in state.shown')
 # Disabled automatic buttons say why and when; answers that could not be judged are counted openly.
 ev('wipe()');assert '12時間以内' not in ev('blindPanel()');ev('seed(ids,1)');assert '12時間以内' in ev('blindPanel()') and 'から出せます' in ev('blindPanel()')
 ev("()=>{wipe();for(const grade of ['correct','review']){const a={id:uid(),cardId:ids[0],at:Date.now(),mode:'short',rating:grade==='correct'?2:0,correct:grade==='correct',grade,retry:false,answer:'x',seconds:1};state.attempts.push(a);schedule(a)}}")
 assert '判定できない答え 1件を除く' in ev('analytics()')
 # Subject round trip keeps each subject's own place on the road.
 ev("wipe()");ev("()=>{const m=document.querySelector('main');m.scrollTop=700}");t.wait_for_timeout(300);y=ev("document.querySelector('main').scrollTop");assert y>200
 for k in ['japanese','math','science']:click('tab:'+k);t.wait_for_timeout(200)
 assert abs(ev("document.querySelector('main').scrollTop")-y)<=2,(y,ev("document.querySelector('main').scrollTop"))
 # Damaged display times are ignored, reset clears them, a full disk stops recording visibly.
 for x in ['"x"','[1,2]','null','{"a":"b"}']:assert ev('s=>{wipe();state.shown=JSON.parse(s);start("daily");return Object.values(state.shown).length===1&&validState(state)}',x)
 click('pause');click('nav:settings');click('reset');assert ev('state.shown')=={}
 ev("()=>{wipe();start('daily');Storage.prototype.setItem=()=>{throw Error('full')}}");click('answer:0');click('rate:2');assert '保存に失敗' in t.inner_text('[role=alert]') and not ev('storageOK')
 assert not err,err
 print('PASS: display lock, resume, boundary, shortage, all locked, chosen retry, legacy queue, cycle, units, subject switch, damaged and full storage')
