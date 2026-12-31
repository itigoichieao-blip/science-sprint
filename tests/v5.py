"""v5.0 acceptance: fixed shell, road, lessons without scrolling, rewards, update and data. Synthetic answers only.
Run in repo root. `python tests/v5.py [part ...]` runs some parts; PACK=file adds a private pack to the fit check (never commit it).
The update part needs the v4.3.0 commit in git history."""
import functools,http.server,threading,os,sys,json,subprocess,tempfile,shutil,re,hashlib
from playwright.sync_api import sync_playwright
OLD='3ddd7b0b30e2c38b6398baff52567243992bbaeb'
SIZES=[(320,568),(375,667),(390,664),(390,844),(844,390),(768,1024),(1024,768)]
class H(http.server.SimpleHTTPRequestHandler):
 root=os.getcwd()
 def __init__(s,*a,**k):super().__init__(*a,directory=H.root,**k)
 def log_message(s,*a):pass
 def end_headers(s):s.send_header('Cache-Control','no-store');super().end_headers()
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),H);threading.Thread(target=srv.serve_forever,daemon=True).start()
URL=f'http://127.0.0.1:{srv.server_port}/'
def page(b,w=390,h=844,sw='block',**k):
 c=b.new_context(viewport={'width':w,'height':h},has_touch=True,service_workers=sw,timezone_id='Asia/Tokyo',**k);t=c.new_page();t.err=[]
 t.on('pageerror',lambda e:t.err.append(str(e)));t.on('dialog',lambda d:d.accept());return c,t
def go(t,url=URL):t.goto(url);t.wait_for_function("document.querySelector('#launch').hidden&&base.length===60")
CLOCK="""()=>{const R=Date;window.shift=0;window.Date=class extends R{constructor(...a){a.length?super(...a):super(R.now()+shift)}static now(){return R.now()+shift}};shift=new R(2027,0,2,10,0).getTime()-R.now()}"""
click=lambda t,a:t.locator(f'[data-act="{a}"]:visible').first.click()
RECT="""()=>{const r=e=>{const b=document.querySelector(e).getBoundingClientRect();return [b.left,b.top,b.right,b.bottom].map(v=>Math.round(v*10)/10)};return {top:r('#top'),nav:r('#nav'),main:r('#main'),wy:scrollY,over:document.scrollingElement.scrollHeight-innerHeight,h:innerHeight,wide:document.querySelector('#main').scrollWidth-document.querySelector('#main').clientWidth}}"""

def shell(b):
 for w,h in SIZES:
  c,t=page(b,w,h);go(t)
  assert t.locator('#nav button').all_inner_texts()==['ホーム','復習','分析','プロフィール']
  assert t.locator('#main .road .node').count()>30 and '今日の学習' not in t.inner_text('body') and not t.locator('.hero').count()
  for tab in ['home','review','analysis','profile','toc','settings','pick','units']:
   t.evaluate(f"page='{tab}';render()");first=None
   for y in [0,.5,1]:
    t.evaluate("y=>{const m=document.querySelector('#main');m.scrollTop=(m.scrollHeight-m.clientHeight)*y}",y);t.wait_for_timeout(20);g=t.evaluate(RECT);y0=g.pop('main');first=first or (g,y0)
    assert g==first[0] and y0==first[1],(w,h,tab,y,g,first)
   assert g['wy']==0 and g['over']<=0 and g['wide']<=0,(w,h,tab,g)
   assert g['top'][1]==0 and g['nav'][3]==g['h'] and y0[1]>=g['top'][3]-.5 and y0[3]<=g['nav'][1]+.5,(w,h,tab,g,y0)
   # A real wheel moves only the middle.
   t.mouse.move(w/2,h/2);t.mouse.wheel(0,-400);t.wait_for_timeout(30);assert t.evaluate('scrollY')==0
  small=t.evaluate("[...document.querySelectorAll('#top button,#nav button')].map(e=>e.getBoundingClientRect()).filter(r=>r.width&&(r.width<43||r.height<39.5)).length");assert small==0
  assert not t.err,t.err;c.close()
 print('PASS shell: 7 sizes x 8 pages, top and bottom do not move, no sideways overflow')

def road(b):
 c,t=page(b);go(t);t.evaluate(CLOCK);t.evaluate('render()')
 assert t.evaluate("nowNode('science').id")=='e-quake.1'
 # Scrolling changes the unit named above, and each subject keeps its place.
 a=t.inner_text('#unitBar');t.evaluate("main.scrollTop=1500");t.wait_for_timeout(60);assert t.inner_text('#unitBar')!=a and t.locator('#goNow').is_visible()
 y=t.evaluate('main.scrollTop');click(t,'tab:japanese');assert '教材は、この画面にまだありません' in t.inner_text('#main');click(t,'tab:science');assert abs(t.evaluate('main.scrollTop')-y)<2
 click(t,'road:now');t.wait_for_timeout(60);assert not t.locator('#goNow').is_visible()
 # Tap the lesson, start, answer all right.
 click(t,'road:tap:e-quake.1');assert t.locator('.pop').is_visible();click(t,'road:start:e-quake.1');n=t.evaluate('state.session.queue.length')
 for i in range(n):
  j=t.evaluate("state.session.order.indexOf(lookup(state.session.queue[state.session.pos].id).answer)");click(t,f'answer:{j}');assert t.locator('.sheet.good').is_visible()
  click(t,'rate:2')
 assert t.evaluate('page')=='result' and t.evaluate('state.session') is None;click(t,'road:back')
 assert t.evaluate("page==='home'&&nodeDone(roadNode('e-quake.1'))&&nowNode('science').id")=='e-quake.why'
 # The test needs twelve hours of rest; it says when, and practice before that is not a pass.
 assert t.evaluate("nodeState(roadNode('e-quake.test')).s")=='wait'
 click(t,'road:tap:e-quake.test');assert 'から受けられます' in t.inner_text('.pop');click(t,'road:force:e-quake.test')
 def recall(r=2):
  while t.evaluate('page')=='study':
   m=t.evaluate('state.session.mode');assert m=='flash',m
   click(t,'flip');click(t,f'rate:{r}')
 recall();assert t.evaluate("!roadGet('tests')['e-quake.test']");click(t,'road:back')
 t.evaluate('shift+=24*3600e3;render()');assert t.evaluate("nodeState(roadNode('e-quake.test')).s")=='open'
 t.evaluate("roadStart('e-quake.test')");recall();assert t.evaluate("roadGet('tests')['e-quake.test'].ok")
 # Why: picture, table, saying it, done.
 click(t,'road:back');t.evaluate("roadStart('e-quake.why')")
 if t.evaluate("kitHas('e-quake')"):
  assert t.locator('#kitHost .wk').count()==1;t.evaluate("whyRun.step='table';render()")
 click(t,'road:say');click(t,'road:tell');click(t,'road:whydone');assert t.evaluate("nodeDone(roadNode('e-quake.why'))")
 t.evaluate("roadStart('e-quake.use')");assert t.evaluate('page')=='blind'
 while t.evaluate('!!state.blindSession'):click(t,'blind:conf:1');click(t,'blind:rate:2')
 click(t,'road:back');assert t.evaluate("nodeDone(roadNode('e-quake.use'))&&unitOpen(roadOf('science').units[1])")
 g=t.evaluate('allGems()');t.evaluate("roadStart('e-quake.box')");assert t.evaluate('allGems()')==g+10;t.evaluate("roadStart('e-quake.box')");assert t.evaluate('allGems()')==g+10
 # Any locked unit can be started by choice.
 assert t.evaluate("nodeState(roadNode('b-body.1')).s")=='locked';t.evaluate("roadAction('road:jump:b-body')");assert t.evaluate("nodeState(roadNode('b-body.1')).s==='open'&&nowNode('science').unit.id==='b-body'&&document.querySelector('.pop')!==null")
 # A pause returns to the road with 'つづきから' on the lesson.
 click(t,'road:start:b-body.1');click(t,'pause');assert t.evaluate("page")=='home' and 'つづきから' in t.inner_text('.s-run')
 # In the last five days nothing unseen is offered.
 t.evaluate("state.session=null;state.exam='2027-01-06';save();render()");assert t.evaluate("nodeState(roadNode('p-buoy.1')).s!=='open'&&[...roadOf('science').nodes.values()].filter(n=>n.kind==='learn'&&nodeState(n).s==='open').length")==0
 assert not t.err,t.err;c.close();print('PASS road: start, progress, 12-hour test, why, use, chest, jump, resume, last days')

def picks(b):
 c,t=page(b);go(t);t.evaluate(CLOCK)
 r=t.evaluate("""()=>{const add=(id,d,r)=>{shift-=d*DAY;const a={id:uid(),cardId:id,at:Date.now(),mode:'flash',rating:r,correct:r===2,retry:false,answer:'x',seconds:1};state.attempts.push(a);schedule(a);shift+=d*DAY};
  const ids=base.map(c=>c.id);add(ids[0],2,0);add(ids[1],0,2);for(const i of ids.slice(2,40)){add(i,9,2);add(i,1,2)}state.attempts.sort((a,b)=>a.at-b.at);save();
  let missed=0,locks=0,max=0;for(let k=0;k<30;k++){const xs=pickCards(cards.filter(c=>!locked(c.id)),5);missed+=xs.some(c=>c.id===ids[0]);locks+=xs.some(c=>c.id===ids[1]);const u={};for(const c of xs)u[unitOf(c)]=(u[unitOf(c)]||0)+1;max=Math.max(max,...Object.values(u))}
  return {missed,locks,max,why:Object.keys(state.lastPick.why).length}}""")
 assert r['missed']>=28 and r['locks']==0 and r['max']<=2 and r['why']==5,r
 # All out: the lock is never lifted silently, the page says when.
 t.evaluate("state.attempts=[];state.shown=Object.fromEntries(cards.map(c=>[c.id,Date.now()-DAY/4]));save();start('daily')");assert t.evaluate('page')=='locked' and '12時間' in t.inner_text('#main')
 # Matching, graded by the app.
 t.evaluate("state.shown={};save();page='review';render()");click(t,'pair:start');t.wait_for_function("page==='pair'")
 for k,i in enumerate(t.evaluate('pair.ids')):
  click(t,f'pair:l:{i}')
  if k==0:
   wrong=t.evaluate("id=>pair.right.find(r=>lookup(r).answer!==lookup(id).answer)",i);click(t,f'pair:r:{wrong}')
  click(t,f'pair:r:{i}')
 assert t.evaluate("state.attempts.length===5&&state.attempts.filter(a=>a.correct).length===4&&state.attempts.every(validAttempt)")
 # Bonus gems come from distinct answers in a time band, once.
 g=t.evaluate("[bonus().total,allGems()]");assert t.evaluate("""()=>{state.road={...road(),since:1};const n=bonus().total;state.attempts.push({...state.attempts[0],id:'again'});const m=bonus().total;state.attempts.pop();return n===3&&m===3}"""),g
 # Unmeasured is said to be unmeasured.
 t.evaluate("localStorage.removeItem(USE_KEY);page='analysis';render()");assert '未測定' in t.inner_text('#main')
 assert not t.err,t.err;c.close();print('PASS picks: weak first, 12-hour lock, spread, reasons, matching, bonus, unmeasured')

FIT="""()=>{const b=document.querySelector('.lesson-body'),a=document.querySelector('.lesson-actions'),q=[...document.querySelectorAll('.option')].map(e=>Math.round(e.getBoundingClientRect().top)),x=[...b.children].filter(e=>e.offsetParent).map(e=>e.getBoundingClientRect());let lap=0;for(let i=1;i<x.length;i++)if(x[i].top<x[i-1].bottom-1)lap++;
 return {scroll:b.scrollHeight-b.clientHeight>1,q,lap,out:Math.round(a.getBoundingClientRect().bottom)>innerHeight,small:Math.min(...[...document.querySelectorAll('.lesson-body h2,.option,.sheet-t')].map(e=>parseFloat(getComputedStyle(e).fontSize)))}}"""
def fit(b):
 pack=os.getenv('PACK')
 for w,h in [(320,568),(375,667),(390,664),(390,844),(1024,768)]:
  c,t=page(b,w,h);go(t);t.evaluate("SprintFX=undefined")
  if pack:t.evaluate("t=>{window.confirm=()=>true;readData(t,'pack')}",open(pack).read())
  n=scroll=moved=0;ids=t.evaluate("cards.map(c=>c.id)")
  for i in ids:
   r=t.evaluate("""([id,F])=>{const f=eval('('+F+')'),c=lookup(id);state.session=null;openSession({mixed:true,recallIds:[],mode:methodFor({id},[]),queue:[{id,retry:false}]});const out=[f()],s=state.session;
     if(s.mode==='short')s.selected='x',rate(2);else if(selfMode(s.mode)){s.revealed=true;s.revealedAt=Date.now();render()}else{s.selected=s.order[0];recordSelected();render()}out.push(f());state.session=null;state.attempts=[];return out}""",[i,FIT])
   n+=1;scroll+=any(x['scroll'] for x in r);moved+=bool(r[0]['q'] and r[1]['q'] and r[0]['q']!=r[1]['q'])
   assert all(not x['lap'] and not x['out'] and x['small']>=15 for x in r),(w,h,i if not pack else '',r)
  assert scroll==0 or w==320,(w,h,scroll);print(f'  {w}x{h}: {n} questions, {scroll} need scrolling, answers moved in {moved}')
  assert not t.err,t.err;c.close()
 print('PASS fit: question and answer on one screen')

def update(b):
 new=os.getcwd();old=tempfile.mkdtemp();subprocess.run(f'git archive {OLD}|tar -x -C {old}',shell=True,check=True)
 try:
  # v4.3.0 with a record made by v4.3.0 itself, then the same address serves v5.
  H.root=old;c,t=page(b,sw='allow');t.goto(URL);t.wait_for_function('cacheReady')
  t.evaluate("""()=>{for(let d=6;d>=1;d--)for(const c of base.slice(d*4,d*4+7)){const R=Date.now;Date.now=()=>R()-d*DAY;const a={id:uid(),cardId:c.id,at:Date.now(),mode:'quiz',rating:d%3?2:0,correct:d%3>0,retry:false,answer:c.answer,seconds:9};state.attempts.push(a);schedule(a);Date.now=R}
   state.exam='2027-01-16';state.goal=15;state.mapFirst=['p-buoy'];state.mapFirstAt=5;state.mapLesson={'e-weather':0};state.vault={chests:[{id:'2026-12-30:1',rank:1,rolls:[true,false,false,false],reward:20,earnedAt:1,claimedAt:2}]};save();start('daily')}""")
  before=json.loads(t.evaluate('localStorage.getItem(KEY)'));xp,g=t.evaluate('[xp(),gems()]')
  H.root=new;t.close();t=c.new_page();t.err=[];t.on('pageerror',lambda e:t.err.append(str(e)));t.on('dialog',lambda d:d.accept());t.goto(URL);t.wait_for_function("caches.has('science-sprint-v5.3.0')");t.wait_for_timeout(1500)
  t.close();t=c.new_page();t.err=[];t.on('pageerror',lambda e:t.err.append(str(e)));t.on('dialog',lambda d:d.accept());go(t);assert t.evaluate('RELEASE')=='5.3.0';t.wait_for_function('cacheReady')
  after=json.loads(t.evaluate('localStorage.getItem(KEY)'));assert after==before,'record changed on opening'
  assert t.evaluate('[xp(),allGems()]')==[xp,g] and t.evaluate("goal()===15&&firstUnits()[0]==='p-buoy'&&nodeDone(roadNode('e-weather.why'))&&!!state.session")
  click(t,'nav:review');click(t,'resume');assert t.evaluate('page')=='study';click(t,'pause')
  # Offline: every page, a lesson, a picture and the drawn effects.
  c.set_offline(True);t.close();t=c.new_page();t.err=[];t.on('pageerror',lambda e:t.err.append(str(e)));t.on('dialog',lambda d:d.accept());go(t);t.wait_for_function('cacheReady');assert t.evaluate('SprintFX.load()') in (True,False) and t.evaluate("typeof PIXI==='object'&&KIT.units.length>0")
  for x in ['home','review','analysis','profile','settings']:t.evaluate(f"page='{x}';render()")
  t.evaluate("state.session=null;roadStart(nowNode('science').id)");assert t.evaluate("document.querySelectorAll('.lesson-frame').length")==1
  c.set_offline(False)
  # Going back to v4.3.0 still reads the record.
  t.evaluate("state.road={...road(),open:{'e-quake.box':1}};save()");s=t.evaluate('localStorage.getItem(KEY)');assert not t.err,t.err;c.close()
  H.root=old;c,t=page(b);c.add_init_script('localStorage.setItem("science-sprint-web-v3",'+json.dumps(s)+')');t.goto(URL);t.wait_for_timeout(300);assert t.evaluate("storageOK&&RELEASE==='4.3.0'&&state.attempts.length>40") and not t.err,t.err;c.close()
  # A later version replaces an idle page by itself, and waits while a lesson is open.
  nxt=tempfile.mkdtemp();shutil.copytree(new,nxt,dirs_exist_ok=True,ignore=shutil.ignore_patterns('.git'))
  for f in ['index.html','sw.js']:
   p=os.path.join(nxt,f);x=open(p).read().replace('5.3.0','5.3.1')
   if f=='index.html':h=hashlib.sha256(x.encode()).hexdigest()
   else:x=re.sub(r'"index.html": "[0-9a-f]+"',f'"index.html": "{h}"',x)
   open(p,'w').write(x)
  H.root=new;c,t=page(b,sw='allow');go(t);t.wait_for_function('cacheReady');t.evaluate("roadStart(nowNode('science').id)");H.root=nxt;t.evaluate('swRegistration.update()');t.wait_for_function('updateReady');assert t.evaluate("RELEASE==='5.3.0'&&page==='study'")
  with t.expect_navigation():click(t,'pause')
  t.wait_for_function("RELEASE==='5.3.1'");assert t.evaluate('!!state.session')
  c.close();shutil.rmtree(nxt)
 finally:H.root=new;shutil.rmtree(old)
 print('PASS update: v4.3.0 record kept, one reopening is enough, offline, way back, no change during a lesson')

def other(b):
 # Road choices of two devices.
 c,t=page(b);go(t)
 r=t.evaluate("""()=>{const a={...fresh(),road:{jump:{},since:9,done:{x:5},open:{b:7},tests:{t:{at:1,good:5,n:5,ok:true}}}},b={...fresh(),gemBase:30,road:{since:4,done:{x:3,y:8},open:{b:2,c:1},tests:{t:{at:6,good:1,n:5,ok:false}}}};const m=mergeState(a,b).data,k=mergeState(b,a).data;return [m.road,m.gemBase,JSON.stringify(Object.entries(m.road.open).sort())===JSON.stringify(Object.entries(k.road.open).sort()),mergeState(m,b).summary.same]}""")
 assert r[0]=={'since':4,'done':{'x':3,'y':8},'open':{'b':2,'c':1},'jump':{},'tests':{'t':{'at':6,'good':1,'n':5,'ok':True}}} and r[1]==30 and r[2] and r[3],r
 # Without the effects file, or with an effect that throws, learning goes on.
 for bad in ['SprintFX=undefined',"SprintFX={burst(){throw 1},complete(){throw 1},gems(){throw 1},path(){throw 1},chest(){throw 1},load(){}}"]:
  t.evaluate("state=fresh();save();page='home';render()");t.evaluate(bad);t.evaluate("roadStart(nowNode('science').id)")
  while t.evaluate('page')=='study':click(t,'answer:0');click(t,'rate:2')
  assert t.evaluate("page==='result'&&state.attempts.length===3");click(t,'road:back')
  t.evaluate("state.vault={chests:[{id:'2026-12-31:1',rank:0,rolls:[],reward:null,earnedAt:1,claimedAt:null}]};save();vaultAction('vault:open:2026-12-31:1')")
  for _ in range(4):
   if t.evaluate('vaultItems()[0].reward===null'):click(t,'vault:tap');t.wait_for_timeout(30)
  assert t.evaluate('vaultItems()[0].reward>0') and t.locator('.reward-count').is_visible()
 assert not t.err,t.err;c.close()
 # Less motion: by the app's own switch and by the device.
 c,t=page(b);go(t);t.evaluate("page='settings';render()");t.locator('#calm').check();assert t.evaluate("document.documentElement.classList.contains('calm')&&JSON.parse(localStorage.getItem(KEY)).calm");c.close()
 c,t=page(b,reduced_motion='reduce');go(t);assert t.evaluate('calm()')
 # Typing with a keyboard on screen: the answer row stays in view.
 t.evaluate("""()=>{const c={...base[0],id:'T-1',questionType:'shortAnswer',acceptedAnswers:['1'],answer:'1'};cards.push(c);cardIndex.set(c.id,c);openSession({mixed:true,recallIds:[],mode:'short',queue:[{id:'T-1',retry:false}]})}""");t.locator('#short').focus();t.set_viewport_size({'width':390,'height':430});t.wait_for_timeout(80)
 k=t.locator('#short').bounding_box();assert k['y']+k['height']<=430 and t.evaluate('scrollY')==0
 # No old menus.
 t.evaluate("state.session=null;page='profile';render()");x=t.inner_text('#main');assert not [w for w in ['レベル','ショップ','ブースト','着せ替え','フリーズ','Lv'] if w in x] and t.locator('[data-act="nav:settings"]').is_visible()
 assert not t.err,t.err;c.close();print('PASS other: merge, effects failure, less motion, keyboard, removed features')

def why(b):
 # Every figure and every "another scene" question inside the real lesson frame: nothing cut, nothing to scroll, walked to the end.
 LOOK="""()=>{const h=document.querySelector('#kitHost,#kitCase,#lessonHost'),bad=[];if(!h)return null;const m=document.querySelector('.lesson-frame').getBoundingClientRect();
  for(const e of h.querySelectorAll('*')){if(e.closest('svg')&&e.tagName!=='svg')continue;const s=getComputedStyle(e);if(/auto|scroll/.test(s.overflowY)&&e.scrollHeight>e.clientHeight+1)bad.push('scroll '+e.className+' '+(e.scrollHeight-e.clientHeight));const r=e.getBoundingClientRect();if(!r.width||!r.height)continue;if(r.bottom>innerHeight+1||r.right>innerWidth+1||r.left<-1||r.top<m.top-1)bad.push('out '+e.tagName+' '+(e.className.baseVal??e.className)+' '+Math.round(r.bottom-innerHeight));if(e.tagName==='BUTTON'&&r.height<44)bad.push('small '+e.textContent)}
  return [...new Set(bad)].slice(0,4)}"""
 out=[]
 for w,h in [(375,667),(390,664),(390,844),(844,390),(1024,768)]:
  c,t=page(b,w,h);go(t);t.evaluate("state.calm=true;save()");units=t.evaluate('KIT.units');assert len(units)==27 and t.evaluate("KIT.cases.length")==27
  for kind in ['why','case']:
   for u in units:
    t.evaluate("([k,u])=>{whyRun=caseRun=null;state.mapSort={};k==='why'?openWhy(u,null):(caseRun={unit:u},page='mapCase');render()}",[kind,u])
    for step in range(30):
     bad=t.evaluate(LOOK)
     if bad is None:break
     if bad:out.append((w,h,kind,u,step,bad))
     moved=t.evaluate("""()=>{const h=document.querySelector('#kitHost,#kitCase');if(!h)return 0;const r=h.querySelector('input[type=range]'),foot=[...h.querySelectorAll('.wk-foot button:not(:disabled)')],opt=[...h.querySelectorAll('.wk-opt:not(:disabled)')];
      const show=h.querySelector('[data-wk="show"]');if(show)return show.click(),1;if(opt.length&&!h.querySelector('.wk-chosen'))return opt[0].click(),1;
      if(r&&foot.every(x=>x.dataset.wk!=='done')){for(let i=0;i<=20;i++){r.value=+r.min+(r.max-r.min)*i/20;r.dispatchEvent(new Event('input',{bubbles:true}))}}
      const go=[...h.querySelectorAll('.wk-foot button.wk-main:not(:disabled)')].at(-1);return go?(go.click(),1):0}""")
     if not moved:break
    if kind=='case':assert t.evaluate("u=>Number.isFinite(state.mapSort[u]?.at)",u),(kind,u,step)
    else:assert t.evaluate("whyRun?.step!=='why'"),(u,step,w,h)
  assert not t.err,t.err;c.close()
 for x in out[:int(os.getenv('SHOW','12'))]:print(x)
 # An unlearned unit's figure is not offered in the last days before the exam.
 c,t=page(b);go(t);assert t.evaluate("""()=>{const e=new Date(Date.now()+3*DAY);state.exam=e.toLocaleDateString('sv');const n=[...roadOf('science').nodes.values()].filter(n=>n.kind==='why');return n.length>0&&n.every(x=>nodeState(x).s==='locked')}""");c.close()
 print(('FAIL' if out else 'PASS')+f' why: 27 figures and 27 scenes in 5 sizes, {len(out)} places cut or scrolling');assert not out

def weather(b):
 # The weather lesson inside the real lesson frame: every scene, wrong answers too, fits and never scrolls; leaving and coming back keeps the step.
 M="""()=>{const R=document.querySelector('.wx'),b=R.getBoundingClientRect(),vis=[...R.querySelectorAll('*')].filter(e=>!e.closest('svg')&&e.getClientRects().length&&!e.closest('[hidden]')),bad=[];let far=0,fs=99,bh=999;
 for(const e of vis){const q=e.getBoundingClientRect();if(e.closest('.wx-hd')&&e.tagName==='I')continue;const o=Math.max(q.bottom-b.bottom,b.top-q.top,q.right-b.right,b.left-q.left);if(o>far){far=o;bad[0]=e.className||e.tagName}
  if([...e.childNodes].some(n=>n.nodeType===3&&n.data.trim()))fs=Math.min(fs,parseFloat(getComputedStyle(e).fontSize));if(e.tagName==='BUTTON'&&!e.closest('.wx-data')){bh=Math.min(bh,q.height);if(e.scrollWidth>e.clientWidth+1||e.scrollHeight>e.clientHeight+1)bad.push('字あふれ '+e.textContent)}}
 const P=R.querySelector('.wx-pic'),B=R.querySelector('.wx-body').getBoundingClientRect(),p=P.getBoundingClientRect();if(p.bottom>B.top+1&&p.right>B.left+1)bad.push('図と文が重なる');for(const s of P.querySelectorAll('.wx-stage,.wx-lane,table')){const q=s.getBoundingClientRect();if(q.height&&q.bottom>p.bottom+1){far=Math.max(far,q.bottom-p.bottom);bad.push('図の中 '+s.className)}}
 const st=[...P.querySelectorAll('canvas,.wx-data')].filter(e=>e.getClientRects().length).map(e=>Math.round(e.clientHeight));const u=R.querySelector('.wx-undo'),h=R.querySelector('.wx-h');if(u&&u.getBoundingClientRect().left<h.getBoundingClientRect().right)bad.push('もどすと見出し');
 const HB=[R.querySelector('.wx-head'),R.querySelector('.wx-body')].map(e=>Math.round(e.offsetHeight)),pos=[...P.querySelectorAll('canvas,.wx-data')].filter(e=>e.clientHeight).map(e=>Math.round(e.getBoundingClientRect().top-b.top)),ln=[...P.querySelectorAll('.wx-lane')].map(e=>e.offsetHeight);return {step:R.dataset.step,HB,pos,ln,over:Math.round(Math.max(far,R.scrollHeight-R.clientHeight,R.scrollWidth-R.clientWidth)),fs,cf:window.cf,bh:Math.round(bh),st,bad,t:h.textContent}}"""
 bad=0
 for w,h in [(375,667),(390,664),(390,844),(844,390),(1024,768)]:
  c,g=page(b,w,h);go(g);g.set_default_timeout(9000);g.evaluate("state.calm=true;save()");n=0
  def see(name):
   nonlocal bad,n
   g.wait_for_timeout(90);m=g.evaluate(M);o=g.evaluate("""()=>{const f=document.querySelector('.lesson-body'),r=document.querySelector('.wx').getBoundingClientRect();return Math.round(Math.max(f.scrollHeight-f.clientHeight,r.bottom-innerHeight,r.right-innerWidth,document.querySelector('.wx').classList.contains('wx-fit')?0:999))}""");n+=1
   if m['over']>1 or o>1 or m['bad'] or m['bh']<44:bad+=1;print((w,h),name,m['over'],o,m['bh'],m['bad'],m['st'])
   if os.getenv('SHOTS'):g.screenshot(path=f"{os.environ['SHOTS']}/wx-{w}x{h}-{n:02}.png")
  def mount(step=0,only=None):g.evaluate("([n,o])=>{state.mapLesson={'e-weather':n};openLesson('e-weather',o||undefined);render()}",[step,only])
  C=lambda t:g.locator('.wx button:not([disabled])',has_text=t).first.click()
  right=lambda:[C('おす ▶') for _ in range(6)];word=lambda ws:[C(x) for x in ws]
  GOOD=['急に','縦に高い','せまい所に','ゆるやかに','横に広い','広い所に']
  mount();see('1');C('ほとんど');see('1b');C('空気を動かして')
  see('2');C('寒気と、まざる');see('2b');right();see('2c');C('次は、暖気');see('2d');C('1人か2人');see('2e');right();see('2f');C('2つをならべて')
  assert g.evaluate("lessonStep('e-weather')")==2;g.reload();g.wait_for_function("document.querySelector('#launch').hidden");g.evaluate("openLesson('e-weather');render()")
  see('3');C('言ってみた');see('3b');C('急に');see('3c');word(GOOD[1:]);see('3d');[C('1つもどす') for _ in range(6)];word(['急に','横に広い','せまい所に','ゆるやかに','縦に高い','広い所に']);C('たしかめる');see('3 wrong')
  mount(2);C('言ってみた');word(['縦に高い','急に','せまい所に','ゆるやかに','横に広い','広い所に']);C('たしかめる');see('3 order');C('文を作り直す');word(GOOD[:3]);C('たしかめる')
  see('3 why');C('雲に、名前');see('3 cloud');C('らんそううん');see('3 cloud b');C('前線の名前は');see('3 front');C('はじめの夜の')
  see('4');hd=lambda i,k,m:(g.locator('.wx-hd').nth(i).focus(),[g.keyboard.press(k) for _ in range(m)])
  hd(0,'ArrowLeft',1);hd(1,'ArrowRight',1);C('この時こくで');see('4 order');hd(0,'ArrowLeft',11);hd(1,'ArrowRight',6)
  C('この時こくで');see('4 off');hd(1,'ArrowRight',1);C('この時こくで');see('4 off b');C('合う線を');see('4 won');C('言ってみた');see('4 warm');C('つぎの前線');see('4 cold');C('雨は、どう');see('4 rain');C('ちがう日の')
  def ans():return g.evaluate("()=>{const a=document.querySelector('.wx-data svg').getAttribute('aria-label').split('、').map(s=>s.match(/時 (-?\\d+)度 (\\S+)の風/)),T=a.map(x=>+x[1]),d=T.slice(1).map((x,i)=>x-T[i]),k=d.findIndex(x=>Math.abs(x)>=5);return [k,d[k]>0]}")
  def solve(w=True,off=0):
   k,up=ans();g.locator('.wx-data button').nth((k+off)%6).click();see('5 which');C('温暖前線' if up else '寒冷前線');see('5 why');C(('上がり、風が 南東' if up else '下がり、風が 南西') if w else '雨がふれば');see('5 say')
  see('5');solve(w=False);C('答え合わせ');see('5 reason');C('雨がふれば');C('答え合わせ');see('5 look');C('わけを、たし');see('5 look b');C('ちがう記録で');solve(off=1);C('答え合わせ');see('5 time');solve();C('答え合わせ');see('5 won');C('わけを、たし');see('5 won b')
  mount(5);see('6');g.evaluate("[...document.querySelectorAll('.wx td button')].forEach(b=>b.click())");see('6b');C('つぎへ');see('6 end');C('おわり');assert not g.locator('.wx').count()
  mount(0,'check');see('check');solve();C('答え合わせ');C('わけを、たし');see('check end');assert g.evaluate("state.mapSort['e-weather'].ok")is True
  assert not g.err,g.err;c.close()
 print(('FAIL' if bad else 'PASS')+f' weather: {n} scenes in 5 sizes, {bad} cut or scrolling');assert not bad

def rules(b):
 # Findings of the separate review, kept as checks.
 c,t=page(b,sw='block');go(t);t.evaluate(CLOCK);ev=t.evaluate
 ev("""()=>{window.wipe=()=>{Object.assign(state,{attempts:[],session:null,blindSession:null,blindAttempts:[],exposures:[],focus:[],shown:{},road:{},exam:'',lastPick:undefined});tab='science';page='home';save();render()};window.add=(id,h,rating=2,mode='flash')=>{const a={id:uid(),cardId:id,at:Date.now()-h*3600000,mode,rating,correct:rating===2,retry:false,answer:'x',seconds:1};state.attempts.push(a);schedule(a)};
  window.nodes=()=>[...roadOf('science').nodes.values()];window.near=()=>{state.exam=new Date(Date.now()+3*DAY).toLocaleDateString('sv')}}""")
 # Last days: nothing new, from any automatic button, and the road says what to do instead.
 ev("wipe();near()")
 for m in ['daily','flash','challenge']:assert ev("m=>{state.session=null;start(m);return state.session}",m) is None,m
 assert ev("blindPlan().length===0&&blindPlan(true).length===0&&nodes().every(n=>!['open'].includes(nodeState(n).s))")
 ev("page='home';render()");assert t.locator('.rest-card [data-act="nav:review"]').is_visible() and ev("nowNode('science')") is None
 ev("nodes().find(n=>n.kind==='learn').cards.forEach(c=>add(c.id,30))");assert ev("(()=>{const l=nodes();return ['why','use'].every(k=>nodeState(l.find(n=>n.kind===k)).s!=='open')})()")
 ev("state.session=null;start('daily')");assert ev("state.session.queue.length>0&&state.session.queue.every(q=>state.attempts.some(a=>a.cardId===q.id))")
 # One miss is something to do again, not a weakness.
 ev("wipe();add(base[0].id,1,0);state.blindAttempts=[{id:uid(),cardId:base[0].id,role:'why',confidence:2,rating:0,at:Date.now(),practice:false}];save()")
 for pg in ['review','analysis','blindList','locked']:ev("p=>{page=p;render()}",pg);assert not re.search('弱点|苦手',t.inner_text('#main')),pg
 # A mixed or final test needs enough rested cards from every unit it names.
 for kind in ['mix','final']:
  ev("k=>{wipe();window.n=nodes().find(n=>n.kind===k);n.cards.forEach((c,i)=>add(c.id,i<3?30:1))}",kind);assert ev("nodeState(n).s")=='wait',kind
  ev("shift+=12*3600000+60000");assert ev("nodeState(n).s")=='open';ev("roadStart(n.id)");assert ev("n.units.every(u=>state.session.queue.some(q=>u.cards.some(c=>c.id===q.id)))"),kind
  assert ev("(()=>{const r=roadFinish({road:n.id},n.cards.slice(0,3).map(c=>({retry:false,rating:2})));return r.test.ok})()") is False
 # Opened time runs while the page is open, and stops at midnight.
 ev("()=>{localStorage.removeItem(USE_KEY);useFrom=Date.now();shift+=20*60000}");ev("page='analysis';render()");assert '20分' in t.inner_text('#main')
 assert ev("""()=>{const m=offset(Date.now(),1);useFrom=m-600000;shift+=m+1800000-Date.now();const u=useAdd({});return [u[day(m-1)].sec,Math.round(u[day(m)].sec)]}""")==[600,1800]
 # A right choice shows as answered.
 ev("wipe();add(base[0].id,1,2,'quiz')");assert ev("shownLevel(base[0])")=='did'
 # The 12 hours on the road: free ones first, and a repeat is said openly.
 ev("wipe()");ev("window.n=nodes().find(n=>n.kind==='learn'&&n.cards.length>2);state.shown={[n.cards[0].id]:Date.now()};roadStart(n.id)");assert ev("!state.session.queue.some(q=>q.id===n.cards[0].id)")
 # A file with script or broken values in the road.
 ev("()=>{wipe();const x=JSON.parse(JSON.stringify(state));window.hit=0;const k=nodes().find(n=>n.kind==='test').id;x.road={since:'a',tests:{[k]:{at:1,good:'<img src=x onerror=\\'hit=1\\'>',n:5,ok:true},y:null},done:{z:'<b>'},open:7};x.lastPick={why:{[base[0].id]:'text'}};install(x)}".replace("\\\\","\\"))
 ev("page='analysis';render();page='home';render()");assert ev("JSON.stringify(state.road.tests)==='{}'&&Object.keys(state.road.done).length===0&&!hit")
 # Reset keeps the gems once, also after the other device's record comes back.
 ev("wipe();state.gemBase=0;state.vault=undefined;state.road={open:{a:1,b:2}};save();render()");n=ev('allGems()');other=ev("JSON.parse(JSON.stringify(state))");ev("page='settings';render()");click(t,'reset');assert ev('allGems()')==n;assert ev("o=>{state=mergeState(state,o).data;return allGems()}",other)==n
 # The way-back button never covers a popup.
 ev("wipe();document.querySelector('main').scrollTop=2400");t.wait_for_timeout(200);t.locator('[data-node].s-locked:visible').nth(6).click();assert t.locator('.pop').is_visible() and not t.locator('#goNow').is_visible()
 assert not t.err,t.err;c.close();print('PASS rules: last days, words, tests, time, 12 hours, files, reset')

PARTS={'rules':rules,'why':why,'weather':weather,'shell':shell,'road':road,'picks':picks,'fit':fit,'update':update,'other':other}
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=os.getenv('CHROME'))
 for k in sys.argv[1:] or PARTS:PARTS[k](b)
 b.close()
