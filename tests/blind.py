"""Offline diagnostic, per-card diagrams, upgrade & backup. Optional private pack paths remain local."""
import json,os,sys, tempfile, shutil, threading
from pathlib import Path
import http.server as http
from copy import deepcopy
from playwright.sync_api import sync_playwright
if len(sys.argv)==3:
    old,new=map(lambda f:json.loads(Path(f).read_text()),sys.argv[1:])
else:
    old=json.loads(Path('sample.json').read_text());old.update(sample=False,title='Synthetic')
    new=deepcopy(old);new['packVersion']+=1
    new['insights']=[dict(cardId=c['cardId'],cue='条件を見分ける',diagram='条件→処理＝結果',transferPrompt='新しい確認問題',transferAnswer='答え') for c in new['cards']]
assert new['cards']==old['cards']
assert len(new['insights'])==len(new['cards'])
tmp=tempfile.TemporaryDirectory(); root=Path(tmp.name)
for f in ['index.html','sw.js','manifest.webmanifest','icon-192.png','icon-512.png','apple-touch-icon.png','launch.jpg']: shutil.copyfile(f,root/f)
shutil.copytree('assets',root/'assets',dirs_exist_ok=True)
class Handler(http.SimpleHTTPRequestHandler):
    def __init__(self,*args,**kwargs):super().__init__(*args,directory=root,**kwargs)
    def log_message(self,*args):pass
server=http.ThreadingHTTPServer(('127.0.0.1',0),Handler);threading.Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}/'
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=os.getenv('CHROME'));ctx=b.new_context(viewport=dict(width=390,height=844),has_touch=True);errors=[]
    def opening():
        global t
        t=ctx.new_page();t.on('pageerror',lambda e:errors.append(str(e)));t.on('dialog',lambda d:d.accept())
        t.goto(url);t.wait_for_function('cacheReady');t.evaluate('hideLaunch()')
    def click(a):
        loc=t.locator('[data-act="'+a+'"]:visible')
        if a.startswith('nav:') and not loc.count():
            exit=t.locator('[data-act="pause"]:visible,[data-act="blind:pause"]:visible,[data-act="nav:home"]:visible')
            assert exit.count(), 'No visible exit from lesson'
            exit.first.click()
        loc.first.click()
    def upload(pack):
        click('nav:settings')
        with t.expect_file_chooser() as c: click('pack')
        c.value.set_files(dict(name='pack.txt',mimeType='text/plain',buffer=json.dumps(pack,ensure_ascii=False).encode()))
        t.wait_for_function('(n)=>state.packs[0]?.version===n',arg=pack['packVersion'])
    opening();upload(old);click('nav:home');click('start:daily')
    t.evaluate('state.session.mode="flash";save();render()');click('flip');click('rate:2');click('pause')
    before=t.evaluate('state')
    ctx.set_offline(True);upload(new)
    assert t.evaluate('state.attempts')==before['attempts'] and t.evaluate('state.session')==before['session']
    n=60+len(new['cards'])
    assert t.evaluate('cards.length')==n
    assert t.evaluate('cards.every(c=>!!insightFor(c))')
    assert json.loads(t.evaluate('portablePack(state.packs[0])'))['insights']==new['insights']
    for mutate in ['badID','duplicate','script','missing']:
        bad=deepcopy(new)
        if mutate=='badID':bad['insights'][0]['cardId']='orphan'
        elif mutate=='duplicate':bad['insights'].append(bad['insights'][0])
        elif mutate=='script':bad['insights'][0]['diagram']={'html':'<script>boom</script>'}
        else:del bad['insights'][0]['cue']
        assert t.evaluate('(x)=>{try{packPlan(x);return false}catch{return true}}',bad)
    # Every card is rendered into its own real DOM at mobile size; no answer before reveal.
    assert t.evaluate('''()=>{let p=document.createElement('div');p.style.cssText='width:330px;position:absolute;left:0;top:0';document.body.append(p);let good=0;for(const c of cards){p.innerHTML=insightPanel(c);p.querySelector('details').open=true;let d=p.querySelector('.relation-diagram');if(d?.textContent.trim()&&p.scrollWidth<=p.clientWidth+1)good++}p.remove();return good}''')==n
    click('nav:home');click('blind:start')
    assert t.evaluate('state.blindSession.queue.length')==5
    assert t.locator('.relation-diagram').count()==0 and t.locator('[data-act="blind:reveal"]').count()==0
    q=t.evaluate('state.blindSession.queue[0]')
    click('blind:conf:2');t.close();opening();click('blind:start')
    assert t.evaluate('state.blindSession.confidence')==2
    click('blind:reveal');assert t.locator('.relation-diagram').count()==1
    if os.getenv('SHOT'):t.screenshot(path=os.getenv('SHOT'))
    t.close();opening();click('blind:start');assert t.evaluate('state.blindSession.revealed')
    click('blind:rate:1');assert t.evaluate('state.blindAttempts.length')==1
    assert t.evaluate('(q)=>blindFlag(blindLast(q.id,q.role))',q)
    for _ in range(4): click('blind:conf:1');click('blind:reveal');click('blind:rate:2')
    assert t.evaluate('state.blindAttempts.length===5&&!state.blindSession')
    assert t.evaluate('state.attempts')==before['attempts']
    click('nav:analysis');click('nav:blindList');assert t.locator('main h1').inner_text()=='理解度一覧', (t.evaluate('page'),t.locator('main h1').all_inner_texts())
    assert t.evaluate('document.documentElement.scrollWidth<=innerWidth')
    t.locator('main [data-act^="blind:one:"]').first.click();assert t.evaluate('state.blindSession.queue.length===1');click('blind:conf:1');click('blind:reveal');click('blind:rate:2')
    assert t.evaluate('state.blindAttempts.length===6')
    # Backup is full, all imported data survives reload; restore and duplicate guard.
    snap=t.evaluate('state');t.close();opening();assert t.evaluate('state')==snap
    # Older app may have removed optional pack annotations; allow same-version restoration.
    t.evaluate('delete state.packs[0].insights;save()');upload(new);assert t.evaluate('state.blindAttempts')==snap['blindAttempts']
    assert t.evaluate('(x)=>validState(x)&&blindLinksOK()',snap)
    # v4.1.4: next day and 12 hours from display.
    t.evaluate('(()=>{const n=Date.now(),v=Math.max(offset(state.blindAttempts[0].at,1),n+LOCK)+60000;Date.now=()=>v})()')
    assert t.evaluate('(q)=>blindPlan().some(x=>x.id===q.id&&x.role===q.role)',q)
    click('nav:home');click('blind:start');click('blind:conf:2');click('blind:reveal');click('blind:rate:2')
    assert t.evaluate('(q)=>!blindFlag(blindLast(q.id,q.role))',q)
    assert not errors,errors
    print(f'PASS: {n}/{n} diagram DOM, offline upgrade, all original cards, confidence lock, interrupted resume, flag & next day, portable pack & corrupt pack rejection')
    b.close()
server.shutdown()
