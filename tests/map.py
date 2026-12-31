"""Science map (v4.2.0). Synthetic answers only; run in repo root."""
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
 click('map:go:e-quake');answer(2,2,2);assert ev('page')=='mapDone' and ev('mapRun.recovered')==[first[0]] and '前はつまずいた問題が' in t.inner_text('#main')
 assert ev("unitStat('e-quake').far")==2
 ev('shift+=DAY');click('nav:map');click('map:go:e-quake');answer(2);assert ev("unitNext('e-quake').kind")=='done' and '別の日にも、できた' in t.inner_text('#main')
 # A later miss lowers the colour again; the record is not decorated.
 ev('shift+=10*DAY');click('nav:map');click('map:go:e-quake');answer(0,2,2);assert ev("unitStat('e-quake').miss")==1 and ev('page')=='mapCompare'
 # Leaving in the middle: quit from the difference page, then from a question; both resume, also after a restart offline.
 click('map:quit');assert ev("unitNext('e-quake').kind")=='again'
 ev('wipe()');click('nav:map');ev("mapAction('map:go:b-insect')");answer(2);click('pause');assert 'つづきから' in t.inner_text('.here')
 ctx.set_offline(True);t.close();openapp();assert ev('state.session.map')=='b-insect' and ev('state.session.pos')==1 and ev('state.mapUnit')=='b-insect'
 ev("page='map';render()");click('resume');answer(2,2);assert ev('page')=='mapCompare';ctx.set_offline(False)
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
 for w,h in [(320,568),(390,844),(844,390),(768,1024)]:
  t.set_viewport_size({'width':w,'height':h})
  for pg in ['map','unit']:
   ev("p=>{mapUnit='e-moon';page=p;render()}",pg);assert ev('document.documentElement.scrollWidth<=innerWidth'),(w,pg)
   assert ev("[...document.querySelectorAll('#main button')].every(b=>b.offsetHeight>=44)"),(w,pg)
 assert not err,err
 b.close()
print('PASS')
