"""Science map (v4.2.0, v4.3.0). Synthetic answers only; run in repo root."""
import functools,http.server,threading,os
from playwright.sync_api import sync_playwright
class Quiet(http.server.SimpleHTTPRequestHandler):
 def log_message(self,*a): pass
server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=os.getcwd()))
threading.Thread(target=server.serve_forever,daemon=True).start()
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=os.getenv('CHROME'));ctx=b.new_context(viewport={'width':390,'height':844},has_touch=True);err=[]
 def openapp():
  global t
  t=ctx.new_page();t.on('pageerror',lambda e:err.append(str(e)));t.on('dialog',lambda d:d.accept())
  t.goto(f'http://127.0.0.1:{server.server_port}/');t.wait_for_function('cacheReady')
  t.evaluate("""()=>{hideLaunch();const R=Date;window.shift=0;window.Date=class extends R{constructor(...a){a.length?super(...a):super(R.now()+shift)}static now(){return R.now()+shift}};
   window.add=(id,d,r)=>{shift-=d*DAY;const a={id:uid(),cardId:id,at:Date.now(),mode:'flash',rating:r,correct:r===2,retry:false,answer:'x',seconds:1};state.attempts.push(a);schedule(a);shift+=d*DAY};
   window.wipe=()=>{Object.assign(state,{attempts:[],session:null,blindSession:null,blindAttempts:[],exposures:[],shown:{},exam:'',mapUnit:undefined});mapField='';mapRun=null;page='home';save();render()}}""")
 ev=lambda *a:t.evaluate(*a)
 click=lambda a:t.locator('[data-act="'+a+'"]:visible').first.click()
 answer=lambda *rs:[(click('flip'),click(f'rate:{r}')) for r in rs]
 sort=lambda right:[click(f"sort:{i}:{x['side'] if right else 3-x['side']}") for i,x in enumerate(ev('sortRun.items'))]+[click('sort:check')]
 openapp()
 # Every built-in science card has a named unit, every unit can explain itself, and no unit is empty.
 assert ev("base.every(c=>unitIndex.has(unitOf(c)))") and ev("new Set(UNITS.map(u=>u.id)).size===UNITS.length&&UNITS.every(u=>u.why&&u.ask&&u.tell&&u.rows.length>=2&&u.rows.every(r=>r.length===3))")
 assert ev("unitOf({category:'化学',topic:'化学',prompt:'架空',answer:'架空',explanation:'架空'})")=='x-化学'
 # First visit: nothing is called weak, the learner chooses.
 ev('wipe()');assert ev('suggestUnit()') is None and '自分で1つ選ぼう' in t.inner_text('.here')
 # New unit: three recalls, one missed, difference, say it, same-day repeat.
 click('nav:map');click('map:field:地学');click('map:unit:e-quake');assert '見ないで思い出す（3問）' in t.inner_text('#main')
 click('map:go:e-quake');assert ev('state.session.queue.length')==3;first=ev('state.session.queue.map(q=>q.id)');answer(0,2,2)
 assert ev('page')=='mapCompare' and ev("cardLevel(state.attempts[0].cardId)")==-1 and '初期微動' in t.inner_text('#main')
 click('map:say');assert 'きょりに比例' not in t.inner_text('#main');click('map:tell');assert 'きょりに比例' in t.inner_text('#main');click('map:retry')
 assert ev('state.session.queue')==[{'id':first[0],'retry':True,'of':ev('state.attempts[0].id')}];answer(2)
 assert ev('page')=='mapDone' and ev('xp()')==20 and ev("unitStat('e-quake')")=={'total':3,'far':0,'near':2,'miss':1,'none':0}
 assert ev("troubled('e-quake')")==0 and ev("unitNext('e-quake').kind")=='wait'
 # Next day: the missed card is recalled and named; another day turns the unit full.
 ev('shift+=DAY');click('nav:map');assert ev("unitNext('e-quake').kind")=='back'
 click('map:go:e-quake');answer(2,2,2)
 # Another way of asking: a wrong sort shows the table and stays open for another day; the app grades it.
 assert ev('page')=='mapSort' and t.locator('[data-act="sort:check"]').is_disabled();colour=ev("unitStat('e-quake')");sort(False)
 assert '答えは「' in t.inner_text('#main') and 'なぜ' in t.inner_text('#main') and ev("sorted('e-quake')") is False and ev("sortReady('e-quake')") is False and ev("unitStat('e-quake')")==colour;click('sort:next')
 assert ev('page')=='mapDone' and ev('mapRun.recovered')==[first[0]] and '前はつまずいた問題が' in t.inner_text('#main')
 assert ev("unitStat('e-quake').far")==2
 ev('shift+=DAY');click('nav:map');click('map:go:e-quake');answer(2);assert ev('page')=='mapSort' and 'hx-check' not in ev("hexMark('e-quake')");sort(True);click('sort:next');assert 'hx-check' in ev("hexMark('e-quake')");assert ev("unitNext('e-quake').kind")=='done' and '別の日にも、できた' in t.inner_text('#main')
 # A later miss lowers the colour again; the record is not decorated.
 ev('shift+=10*DAY');click('nav:map');click('map:go:e-quake');answer(0,2,2);assert ev("unitStat('e-quake').miss")==1 and ev('page')=='mapCompare'
 # Leaving in the middle: quit from the difference page, then from a question; both resume, also after a restart offline.
 click('map:quit');assert ev("unitNext('e-quake').kind")=='again'
 ev('wipe()');click('nav:map');ev("mapAction('map:go:b-insect')");answer(2);click('pause');assert 'つづきから' in t.inner_text('.here')
 ctx.set_offline(True);t.close();openapp();assert ev('state.session.map')=='b-insect' and ev('state.session.pos')==1 and ev('state.mapUnit')=='b-insect'
 ev("page='map';render()");click('resume');answer(2,2);assert ev('page')=='mapCompare';ctx.set_offline(False)
 # Units chosen first: at most eight, own tab, suggested only when nothing is due or missed.
 ev("()=>{wipe();state.mapFirst=undefined;page='map';render()}");t.locator('#firstPick summary').click()
 ids=ev("UNITS.filter(u=>inUnit(u.id).length).slice(0,9).map(u=>u.id)");[t.locator(f'[data-first="{i}"]').check() for i in ids[:8]];assert t.locator(f'[data-first="{ids[8]}"]').is_disabled() and ev('state.mapFirst')==ids[:8]
 click('map:field:先に');assert t.locator('.stop').count()==8 and '先にやる単元です' in t.inner_text('.here');ev("state.mapFirst=[];save()")
 # Moving pictures: guess before the picture, every step draws, answers and labels exist.
 assert ev("Object.entries(WHY).every(([id,w])=>unitInfo(id)&&w.opts[w.ans]&&w.why&&w.say&&w.see.every(i=>w.steps[i])&&[false,true].every(done=>w.steps.every((s,i)=>{whyReset(id);whyNow.v=i;whyNow.stage=done?'done':'move';return !/undefined|NaN/.test(whyBody(id))})))")
 # Guess, move to the key steps, say it, and only then the reason and the table.
 ev("()=>{mapUnit='p-buoy';whyReset('');page='unit';render()}");assert t.locator('#whyStep').count()==0;click('why:pick:0');assert t.locator('.why svg').count()==1 and t.locator('[data-act="why:say"]').is_disabled() and ev("!document.querySelector('.why').innerText.includes(WHY['p-buoy'].why)")
 click('why:step:1');t.wait_for_function("whyNow.v===1");assert ev("document.querySelector('.why-note span').textContent===whyText(WHY['p-buoy'])")
 for i in ev("WHY['p-buoy'].see"):ev("i=>whyGo(i)",i);t.wait_for_function("i=>whyNow.v===i",arg=i)
 click('why:say');assert ev("document.querySelector('.why-say').innerText.includes(WHY['p-buoy'].say)&&!document.querySelector('.why').innerText.includes(WHY['p-buoy'].why)");click('why:done');assert ev("document.querySelector('.why-say').innerText.includes(WHY['p-buoy'].why)")
 # Another situation: every generated question is whole; a wrong first try stays open for another day, a right one settles the unit.
 assert ev("Object.entries(CASES).every(([id,f])=>unitInfo(id)&&Array.from({length:200},f).every(c=>c.story&&c.look&&c.why&&c.parts.length===2&&c.parts.every(p=>p.opts.length===4&&new Set(p.opts).size===4&&p.opts[p.ans]!==undefined)&&!/undefined|NaN/.test(JSON.stringify(c))))") and ev("Object.keys(CASES).length")==7
 ev("state.mapSort={};openSort('p-buoy','unit');render()");assert ev('page')=='mapCase' and t.locator('[data-act="case:check"]').is_disabled()
 pick=lambda right:[click(f"case:{i}:{a if right else (a+1)%4}") for i,a in enumerate(ev("caseRun.c.parts.map(p=>p.ans)"))]+[click('case:check')]
 pick(False);assert ev("sortOf('p-buoy').ok") is False and ev("caseRun.c.look") in t.inner_text('#main') and ev("!document.querySelector('#main').innerText.includes(caseRun.c.why)");pick(True);assert ev("sortOf('p-buoy').ok") is False and ev("document.querySelector('#main').innerText.includes(caseRun.c.why)");click('case:next');assert ev('page')=='unit'
 ev("openSort('p-buoy','unit');render()");pick(True);assert ev("sortOf('p-buoy').ok") is True;click('case:next')
 ev("()=>{whyReset('');mapRun={unit:'p-buoy',ids:[],missed:[],before:unitStat('p-buoy'),recovered:[]};page='mapCompare';render()}");assert t.locator('table').count()==0;ev("whyNow.stage='done';render()");assert t.locator('table').count()==1
 # The weather lesson opens from its card, keeps its step, and stops when the page changes. Its last question alone settles the unit.
 ev("()=>{mapUnit='e-weather';mapRun=null;page='unit';render()}");click('why:lesson:e-weather');assert t.locator('#lessonHost .wx').count()==1
 ev("()=>{const old=LESSONS['e-weather'].mount;window.opts=null;window.off=0;LESSONS['e-weather'].mount=(h,o)=>{window.opts=o;const f=old(h,o);return ()=>{window.off++;f()}};render()}")
 ev("opts.onStep(3)");assert ev("state.mapLesson['e-weather']")==3;ev("opts.onCheck(true,1)");assert ev("sortOf('e-weather')") is None;click('why:close');assert ev('off')>=1 and ev('page')=='unit' and 'つづきから' in t.inner_text('.lesson-card')
 ev("openSort('e-weather','unit');render()");assert ev("opts.only")=='check';ev("opts.onCheck(false,2)");ev("opts.onCheck(true,1)");assert ev("sortOf('e-weather').ok") is False;ev("opts.onEnd()");assert ev('page')=='unit' and ev("state.mapLesson['e-weather']")==3
 assert ev("(()=>{const e=state.exam,l=state.mapLesson;state.exam=new Date(Date.now()+3*DAY).toLocaleDateString('sv');state.mapLesson={};const a=lessonCard('e-weather');state.mapLesson={'e-weather':0};const b=lessonCard('e-weather');state.exam=e;state.mapLesson=l;return a===''&&b!==''})()")
 # Weak needs two cards or two days. One miss is not enough.
 ev('wipe()');ev("add('SPR-BIO-03',3,0)");assert ev("troubled('b-insect')")==0;ev("add('SPR-BIO-03',2,0)");assert ev("troubled('b-insect')")==1 and ev("suggestUnit().u.id")=='b-insect'
 # Last five days: seen cards only.
 ev("state.exam=[new Date(Date.now()+5*DAY)].map(d=>d.getFullYear()+'-'+String(d.getMonth()+1).padStart(2,'0')+'-'+String(d.getDate()).padStart(2,'0'))[0]")
 assert ev("unitNext('e-quake').ids")==[] and ev("unitNext('b-insect').kind")=='back' and ev("unitNext('b-insect').ids")==['SPR-BIO-03']
 ev("state.exam=''");assert ev("unitNext('e-quake').kind")=='first'
 # Challenge: one chosen question, returns to the unit, does not colour the map.
 before=ev("unitStat('b-insect')");ev("mapUnit='b-insect';page='unit';render()");click('map:challenge:b-insect');click('blind:conf:1');click('blind:reveal');click('blind:rate:2')
 assert '応用に挑戦、完了' in t.inner_text('#main') and ev("unitStat('b-insect')")==before;click('map:unit:b-insect');assert ev('page')=='unit'
 # An ordinary lesson still ends on the ordinary result, and a backup round trip keeps the map place.
 ev("wipe()");ev("start('daily')");answer(2) if ev("state.session.mode")=='flash' else ev("state.session=null")
 ev("state.session=null;state.mapUnit='e-moon';save()");assert ev("()=>{const s=JSON.parse(JSON.stringify(state));install({...fresh(),...s,version:3});return state.mapUnit}")=='e-moon'
 for w,h in [(320,568),(390,844),(844,390),(768,1024),(1024,768)]:
  t.set_viewport_size({'width':w,'height':h})
  for pg in ['map','unit']:
   ev("p=>{mapUnit='b-animal';page=p;render();if(p==='unit'){whyNow.pick=0;document.querySelector('[data-act=\"why:pick:0\"]').click()}}",pg);assert ev('document.documentElement.scrollWidth<=innerWidth'),(w,pg)
   assert ev("[...document.querySelectorAll('#main button')].every(b=>b.offsetHeight>=44)"),(w,pg)
 assert not err,err
 b.close()
print('PASS')
