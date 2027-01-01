"""Release-specific offline tests. All fixtures are synthetic. Run from project root."""
import functools, http.server, threading, os, json, time
from pathlib import Path
from playwright.sync_api import sync_playwright
from common import press
server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(http.server.SimpleHTTPRequestHandler,directory=os.getcwd()))
threading.Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}/'
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=os.getenv('CHROME'))
 ctx=b.new_context(viewport={'width':390,'height':844},has_touch=True,device_scale_factor=1)
 errors=[]
 def openapp():
  global t,ev
  t=ctx.new_page();t.on('pageerror',lambda e:errors.append(str(e)));t.on('dialog',lambda d:d.accept());t.goto(url);t.wait_for_function('cacheReady');t.evaluate('hideLaunch()');ev=t.evaluate
 def click(a): press(t,a)
 def reload():
  t.close();openapp()
 openapp()
 print('Launch & 10 cached assets',ev('RELEASE'))
 click('nav:profile');assert t.locator('nav [data-act]').evaluate_all('n=>n.map(b=>b.dataset.act)')==['nav:home','nav:review','nav:analysis','nav:profile']
 click('nav:home')
 if os.getenv('SHOT'):t.screenshot(path=os.getenv('SHOT')+'-home.png')
 assert ev('''()=>{const q=(prompt,answer,a)=>gradeShort({prompt,answer,subject:'math'},a).kind;return [
 q('長さは何cm？','12cm','12'),q('単位をつけて答える','12cm','12'),q('何cm？','12cm','0.12m'),q('長さを答える','12cm','0.12m'),
 q('値を答える','0.5','1/2'),q('比は？','1:2','2:4'),q('大きさを答える','12cm','12g'),q('値は？','12','13'),
 gradeShort({subject:'japanese',prompt:'漢字',answer:'土'},'士').kind]}''')==['correct','near','near','correct','correct','correct','near','wrong','wrong']
 print('Grade matrix PASS')
 click('start:daily');click('answer:0');pos=ev('state.session.pos');n=ev('state.attempts.length');click('rate:2')
 assert ev('state.session.pos')==pos+1 and ev('state.attempts.length')==n
 assert not ev('state.session.committed')
 click('pause')
 click('nav:home');click('blind:paired');click('blind:conf:2');click('blind:reveal');click('blind:knowledge:2');click('blind:rate:1')
 assert ev('state.blindAttempts.at(-1).knowledgeRating===2 && blindFlag(state.blindAttempts.at(-1))')
 print('Direct transition and paired diagnosis PASS')
 # Use real save/mission/chest actions but insert only synthetic attempts.
 ev('''()=>{state.session=null;state.blindSession=null;for(const c of cards.slice(0,15))state.attempts.push({id:uid(),cardId:c.id,at:Date.now(),mode:'flash',rating:2,correct:true,retry:false,answer:'fixture',seconds:1});save();page='home';render()}''')
 click('vault:earn')
 assert ev('vaultItems().length')==1
 ctx.set_offline(True)
 ev('Math.random=()=>0.1');click('vault:tap')
 assert ev('vaultItems()[0].rank')==1
 snap=ev('state');reload();assert ev('state')==snap
 click('nav:home');id=ev('vaultItems()[0].id');click('vault:open:'+id)
 ev('Math.random=()=>0.1');click('vault:tap');t.wait_for_function('!chestBusy');click('vault:tap');t.wait_for_function('!chestBusy')
 assert ev('vaultItems()[0].rank===3&&vaultItems()[0].rolls.length===3&&gems()===110')
 assert t.locator('.vault-touch').is_disabled()
 if os.getenv('SHOT'):t.screenshot(path=os.getenv('SHOT')+'-vault.png')
 snap=ev('state');reload();assert ev('state')==snap
 ev('earnMissions();save()');assert ev('state')==snap
 assert ev('(s)=>validVault(s)',snap)
 assert not ev('(s)=>{s.vault.chests.push(s.vault.chests[0]);return validVault(s)}',snap)
 print('Offline vault, persisted rolls and exact-once reward PASS')
 # Synthetic scale tests: full schema-valid packs; load plan, save, search/index, selection, restore.
 ctx.close()
 for size in [1000,5000,10000]:
  ctx=b.new_context(viewport={'width':390,'height':844});openapp();start=time.monotonic()
  result=ev('''n=>{const template={cardId:'test0',subject:'math',category:'公式',prompt:'Test',answer:'1',explanation:'Synthetic test',questionType:'shortAnswer',acceptedAnswers:['1'],priority:3,knowledgeKey:'test0',verificationStatus:'verified',sourceReference:'Synthetic fixture'};const pack={schemaVersion:3,packId:'scale',packVersion:1,title:'Scale',createdAt:'2026-12-29T00:00:00Z',sample:false,focusIds:[],cards:Array.from({length:n},(_,i)=>({...template,cardId:'test'+i,knowledgeKey:'test'+i,prompt:'Synthetic distinct '+i}))};const t=performance.now();let plan;try{plan=packPlan(pack)}catch(e){return {error:e.message}};const planMs=performance.now()-t,bytes=JSON.stringify(plan.data).length;const before=localStorage.getItem(KEY);try{install(plan.data)}catch(e){return {planMs,bytes,saved:false,retained:localStorage.getItem(KEY)===before,error:e.message}};return {planMs,bytes,saved:true,cards:cards.length,lookup:!!lookup('test'+(n-1)),valid:validState(state),query:cards.filter(c=>c.prompt.includes('Synthetic distinct')).length,selection:blindPlan().length}}''',size)
  print('Scale',size,result,'wall',round(time.monotonic()-start,2))
  assert not result.get('error') or (not result.get('saved') and result.get('retained')),result
  if result.get('saved'):
   assert result['cards']==size+260 and result['lookup'] and result['valid'] and result['query']==size
   snap=ev('localStorage.getItem(KEY)');ctx.set_offline(True);reload();assert ev('localStorage.getItem(KEY)')==snap and ev('cards.length')==size+260
  ctx.close()
 assert not errors,errors
 b.close()
server.shutdown()
