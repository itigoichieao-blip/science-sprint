"""Run from repository root. CHROME can point to a Chromium executable."""
import http.server as h
import threading, os, json, subprocess, tempfile, shutil
from pathlib import Path
from playwright.sync_api import sync_playwright
import jsonschema

BASE='9f2cbe150afcebeeda7ca5555375699720184454'
def original(f):
    return (Path(os.environ['SPRINT_BASE_DIR'])/f).read_bytes() if os.getenv('SPRINT_BASE_DIR') else subprocess.check_output(['git','show',BASE+':'+f])

sample=json.loads(Path('sample.json').read_text())
jsonschema.validate(sample,json.loads(Path('pack.schema.json').read_text()))
assert original('cards.json')==Path('cards.json').read_bytes()
assets=['index.html','sw.js','manifest.webmanifest','icon-192.png','icon-512.png','launch.jpg','apple-touch-icon.png']
for f in assets[2:]:
    assert original(f)==Path(f).read_bytes()
tmp=tempfile.TemporaryDirectory()
root=Path(tmp.name)
for f in assets:
    (root/f).write_bytes(original(f))

shutil.copytree('assets',root/'assets',dirs_exist_ok=True)
class Handler(h.SimpleHTTPRequestHandler):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,directory=root,**kwargs)
    def log_message(self,*args):
        pass
    def do_GET(self):
        if self.path=='/launch.jpg' and broken=='cut':
            self.connection.close()
            return
        super().do_GET()

broken=None
server=h.ThreadingHTTPServer(('127.0.0.1',0),Handler)
threading.Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}/'
p=sync_playwright().start()
browser=p.chromium.launch(executable_path=os.getenv('CHROME'))
ctx=browser.new_context()
ctx.set_default_timeout(6000)
errors=[]
dialogs=[]
def openapp():
    global t,ev
    t=ctx.new_page()
    ev=t.evaluate
    t.on('pageerror',lambda e: errors.append(str(e)))
    t.on('dialog',lambda d:(dialogs.append(d.message),d.accept()))
    t.goto(url)
    t.wait_for_function('cacheReady')
    ev('hideLaunch()')
    assert ev('base')==json.loads(Path('cards.json').read_text())
def click(a):

    loc=t.locator('[data-act="'+a+'"]:visible')
    if a.startswith('nav:') and not loc.count():
        exit=t.locator('[data-act="pause"]:visible,[data-act="blind:pause"]:visible,[data-act="nav:home"]:visible')
        assert exit.count(), 'No visible exit from lesson'
        exit.first.click()
    loc.first.click()
def put(obj,action='pack'):
    ev("document.querySelector('#toast').classList.remove('show')")
    click('nav:settings')
    with t.expect_file_chooser() as fc:
        click(action)
    fc.value.set_files(dict(name='fixture.json',mimeType='application/json',buffer=json.dumps(obj).encode()))
    t.wait_for_function("document.querySelector('#toast').classList.contains('show')")
    return t.locator('#toast').inner_text()
def reopen():
    t.close()
    openapp()

openapp()
assert ev('RELEASE')=='2.0.0'
ev("state.goal=15;state.exam='2030-01-02';save()")
click('start:daily')
click('answer:0')
old=ev('state')
assert len(old['attempts'])==1
oldraw=ev('localStorage.getItem(KEY)')
print('Baseline OK')
for f in assets[:2]:
    shutil.copy(f,root/f)
(root/'launch.jpg').unlink()
for broken in ['missing','cut','corrupt']:
    if broken=='corrupt':
        (root/'launch.jpg').write_bytes(b'invalid')
    ev("""async()=>{const r=await navigator.serviceWorker.ready; await r.update();
     const w=r.installing;if(w&&w.state!=='redundant')await new Promise(done=>w.onstatechange=()=>{if(w.state==='redundant')done()})}""")
    assert ev('!(swRegistration.waiting||swRegistration.installing)')
    ctx.set_offline(True)
    reopen()
    assert ev('RELEASE')=='2.0.0' and ev('state')==old
    ctx.set_offline(False)
    print('Old version retained',broken)
broken=None
shutil.copy('launch.jpg',root/'launch.jpg')
ev("swRegistration.update().then(()=>true)")
t.wait_for_function('!!swRegistration.waiting')
reopen()
assert ev('RELEASE')=='4.3.0'
assert ev('state')==dict(old,version=3)
assert ev('localStorage.getItem(OLD)')==oldraw
ctx.set_offline(True)
reopen()
click('resume')
click('rate:2')
assert ev('state.attempts.length')==1
click('pause')
assert '復元' in put(old,'import')
assert ev('state')==dict(old,version=3)
assert ev('dueAt(state.attempts[0].cardId)===state.attempts[0].at+DAY')
print('Migration, pending answer, offline reboot and old restore OK')
assert 'サンプル' in put(sample)
assert ev('cards.length')==60
sample.update(sample=False)
sample['cards'][0]['prompt']='<img src=x onerror=alert(1)>'
assert '登録' in put(sample)
assert '追加 4' in dialogs[-1]
assert '登録' in put(sample)
assert ev('cards.length')==64
before=ev('state')
for bad in [dict(sample,cards=sample['cards']*2),dict(sample,cards=[{}]),dict(sample,cards=[dict(sample['cards'][0],verificationStatus='draft')]),dict(sample,packVersion=2,cards=[dict(sample['cards'][0],answer='B')])]:
    assert '登録しました' not in put(bad)
    assert ev('state')==before
assert '登録' in put(dict(sample,packVersion=2))
legacy=dict(ev('base[0]'),id='legacy',prompt='Synthetic distinct legacy prompt')
assert '登録' not in put([dict(ev('base[0]'),id='duplicate')])
assert '登録' in put([legacy])
assert '登録' in put(dict(title='legacy',cards=[legacy]))
assert ev('cards.length')==65
print('Pack compatibility, replay, invalid content, revision OK')
click('nav:home')
click('start:daily')
assert ev('state.session.queue.slice(0,4).every(q=>q.id.startsWith("demo"))')
click('pause')
click('start:focus')
assert ev('state.session.queue.map(q=>q.id)')==sample['focusIds']
assert t.locator('.question img').count()==0
assert not ev('state.session.revealed')
click('flip')
click('rate:1')
assert ev('state.attempts.at(-1).status')=='あいまい'
assert ev("state.session.mode==='writing'&&!state.session.revealed")
click('flip')
click('rate:2')
t.fill('#short','a')
reopen()
click('resume')
assert t.input_value('#short')=='a'
click('submit')
assert ev("state.attempts.at(-1).correct")
click('next')
ev("""()=>{const button=document.querySelectorAll('.option')[state.session.order.indexOf('A')];button.click();button.click()}""")
reopen()
assert ev('state.attempts.length')==5
click('resume')
click('rate:2')
# v4.1.4: a miss is repeated only when the learner chooses it on the result screen.
assert ev("page==='result'&&state.attempts.length===5")
click('retry')
click('flip')
click('rate:2')
assert ev('state.attempts.at(-1).stage')==0
t.locator('main [data-act="nav:home"]').click()
click('nav:analysis')
click('nav:settings')
with t.expect_download() as dl:
    click('export')
data=json.loads(dl.value.path().read_text())
assert data==ev('state')
click('reset')
assert not ev('state.attempts.length')
assert '復元' in put(data,'import')
assert ev('state')==data
print('All modes, double click, resume, offline backup and restore OK')
# v4.1.4: one-card fixtures were just shown; move that history 13 hours back so automatic lessons may use them.
ev("()=>{state.shown={};state.attempts.forEach(a=>a.at-=13*3600000);save()}")
click('nav:home')
for k,cat in [('science','化学'),('japanese','漢字の書き'),('math','単位換算')]:
    click('tab:'+k)
    click('cat:'+cat)
    click('start:catmixed')
    assert ev("state.session.queue.every(q=>subject(lookup(q.id))===tab)")
    if k=='math':
        t.fill('#short','異')
        click('submit')
        assert not ev('state.attempts.at(-1).correct')
    click('pause')
for w,hgt in [(390,844),(844,390),(768,1024),(1024,768)]:
    t.set_viewport_size(dict(width=w,height=hgt))
    for section in ['review','analysis','settings','home']:
        click('nav:'+section)
        assert ev('document.documentElement.scrollWidth<=innerWidth'),(w,section)
print('Subject isolation and responsive views OK')
assert ev("""()=>{
 let result=[];
 for(let n of [0,0,1,4,11]){
 const a={cardId:'fixture',mode:'short',at:offset(Date.now(),n),rating:2,retry:false};
 state.attempts.push(a);schedule(a);result.push([a.stage,a.due===offset(a.at,[1,1,3,7][a.stage])])
 }
 state.attempts.splice(-5);return result
}""")==[[1,True],[1,True],[2,True],[3,True],[3,True]]
click('nav:settings')
click('launch')
t.click('#skip')
t.select_option('#goal','5')
t.fill('#exam','2031-05-01')
assert ev('goal()===5&&state.exam==="2031-05-01"')
click('nav:home')
click('nav:pick')
for pin in sample['focusIds']:
    sub=ev('id=>lookup(id).subject',pin)
    click('tab:'+sub)
    t.fill('#listSearch',pin);click('list:search')
    t.locator('[data-pin="'+pin+'"]').uncheck()
assert ev('pinned().length')==0
assert t.locator('[data-act="start:focus"]').is_disabled()
click('tab:science')
t.locator('[data-pin="SPR-PHY-01"]').check()
click('start:focus')
assert ev("state.session.queue.length===1&&state.session.queue[0].id==='SPR-PHY-01'")
assert ev("state.session.mode==='flash'")
click('flip')
click('pause')
click('start:focus')
click('flip')
click('rate:2')
assert ev("state.attempts.at(-1).priorReveal&&!state.attempts.at(-1).independent")
if t.locator('[data-act="speak"]').count():
    click('speak')
    print('Speech action invoked. Voice output not asserted')
click('nav:home')
for mode in ['flash','challenge']:
    click('start:'+mode)
    assert ev('state.session.mode')==mode
    click('pause')
for cat in ['化学','物理','生物','地学']:
    for mode in ['catflash','catquiz']:
        click('cat:'+cat)
        click('start:'+mode)
        assert ev("state.session.queue.every(q=>lookup(q.id).category===category)")
        click('pause')
for option in range(4):
    click('cat:物理')
    click('start:catquiz')
    click('answer:'+str(option))
    assert ev('state.session.selected===state.session.order['+str(option)+']')
    click('rate:'+str(option%3))
    click('pause')
click('tab:japanese')
click('cat:ことわざ')
assert '未収録' in t.inner_text('#main')
click('nav:home')
for mode in ['due','weak','allflash']:
    click('nav:review')
    click('start:'+mode)
    click('pause')
print('Settings, launch, single focus, review, legacy modes OK')
assert ev("""()=>{
 const c={...cards.find(c=>c.id==='demo2'),acceptedAnswers:['土'],answer:'土'};
 return validNew(c)&&!c.acceptedAnswers.includes('士')&&offset(new Date(2030,11,31,23,59),1)===+new Date(2031,0,1);
}""")
assert ev("""()=>{
 const a={cardId:'clock',mode:'flash',at:offset(Date.now(),2),rating:0,retry:false};
 state.attempts.push(a);schedule(a);
 const ok=dueAt(a.cardId)===0&&a.tomorrow===offset(a.at,1);state.attempts.pop();return ok
}""")
ev("()=>{Storage.prototype.setItem=()=>{throw Error('full')}}")
click('start:daily')
assert '保存に失敗' in t.inner_text('[role=alert]')
assert not ev('storageOK')
assert ev('localStorage.getItem(OLD)')==oldraw
assert not errors,errors
print('Schedule, quota and retained v2 snapshot OK')
saved=ev('localStorage.getItem(KEY)')
ctx.set_offline(False)
for f in assets[:2]:
    (root/f).write_bytes(original(f))
ev("swRegistration.update().then(()=>true)")
t.wait_for_function("navigator.serviceWorker.controller && !swRegistration.installing && !swRegistration.waiting")
reopen()
assert ev('RELEASE')=='2.0.0'
assert ev('state')==old
assert ev("localStorage.getItem('science-sprint-web-v3')")==saved
ctx.close()
for f in assets[:2]:
    shutil.copy(f,root/f)
ctx=browser.new_context(viewport=dict(width=390,height=844),has_touch=True,reduced_motion='reduce')
ctx.set_default_timeout(6000)
openapp()
ctx.set_offline(True)
reopen()
click('nav:review')
assert '復習予定はありません' in t.inner_text('#main')
click('nav:home')
click('tab:math')
click('cat:公式')
assert '未収録' in t.inner_text('#main')
click('nav:home')
click('tab:science')
click('start:flash')
assert t.locator('.flash').is_visible()
click('flip')
click('rate:0')
assert ev("state.attempts.at(-1).status==='思い出せなかった'")
reopen()
assert ev('state.attempts.length===1')
assert not errors,errors
# Confirm the actual input route distinguishes visually similar characters.
jp=dict(sample['cards'][2],cardId='glyph',subject='japanese',category='語彙',
        knowledgeKey='glyph',prompt='Synthetic glyph distinction',answer='土',acceptedAnswers=['土'])
fixture=dict(sample,packId='glyph',cards=[jp],focusIds=['glyph'])
assert '登録' in put(fixture)
click('nav:home')
click('start:focus')
t.fill('#short','士')
click('submit')
assert ev("!state.attempts.at(-1).correct && state.attempts.at(-1).answer==='士'")
click('next')
click('retry')
t.fill('#short','土')
click('submit')
assert ev("state.attempts.at(-1).correct && !state.attempts.at(-1).independent")
click('next')
t.locator('main [data-act="nav:review"]').click()
assert ev("page==='review'")
click('nav:home')
# Check force-free failed imports, due date clipping, and broken backup rejection.
before=ev('state')
assert '復元しました' not in put(dict(before,attempts=before['attempts']*2),'import')
assert ev('state')==before
assert ev("""()=>{
 const a={cardId:'calendar',mode:'flash',at:Date.now(),rating:2,retry:false};
 state.attempts.push(a);schedule(a);
 const b={...a,at:offset(a.at,1)};
 state.attempts.push(b);
 const exam=offset(a.at,2);
 state.exam=day(exam).split('-').map(v=>v.padStart(2,'0')).join('-');
 schedule(b);
 const ok=b.due===exam&&b.status==='別日に再現できた';
 const c={...b,at:offset(b.at,1),rating:0};
 state.attempts.push(c);schedule(c);
 const relapse=c.stage===0&&c.due===midnight(c.at)&&c.tomorrow===offset(c.at,1);
 state.exam='';state.attempts.splice(-3);return ok&&relapse
}""")
assert ev('''()=>{
 const xs=cards.slice(0,7);
 state.focus=xs.map(c=>c.id).concat('missing');
 start('focus');
 return state.session.queue.length===5&&state.session.queue.every(q=>xs.some(c=>c.id===q.id))
}''')
print('Glyph contrast, exam boundary, relapse and backup rejection OK')
print('Actual rollback, clean install, mobile offline restart OK')
browser.close()
p.stop()
server.shutdown()
