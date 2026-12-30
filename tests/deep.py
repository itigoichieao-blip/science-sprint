"""Run with private pack and previous pack paths. Never commit those packs."""
import sys
from pathlib import Path
import json
import threading
import tempfile
import shutil
import http.server as http
import os
from playwright.sync_api import sync_playwright

if len(sys.argv)==3:
    new,old=map(lambda f:json.loads(Path(f).read_text()),sys.argv[1:3])
else:
    from copy import deepcopy
    old=json.loads(Path('sample.json').read_text())
    old.update(sample=False,title='Synthetic anchors')
    template=old['cards'][0]
    old['cards']=[dict(template,cardId=f'anchor{i}',knowledgeKey=f'anchor{i}',prompt=f'Test anchor {i}') for i in range(5)]
    old['focusIds']=['anchor0']
    new=deepcopy(old)
    new['packVersion']+=1
    for i,visual in enumerate(['count','train','salt','honorific','moon']):
        for role in ['why','approach','transfer']:
            cid=f'anchor{i}-{role}'
            new['cards'].append(dict(template,cardId=cid,knowledgeKey=cid,relatedCardIds=[f'anchor{i}'],learningRole=role,visual=visual,prompt=f'Test {cid}'))
assert new['cards'][:len(old['cards'])]==old['cards']
assert len(new['cards'])-len(old['cards'])==15
tmp=tempfile.TemporaryDirectory()
root=Path(tmp.name)
for f in ['index.html','sw.js','manifest.webmanifest','icon-192.png','icon-512.png','apple-touch-icon.png','launch.jpg']:
    shutil.copyfile(f,root/f)
shutil.copytree('assets',root/'assets',dirs_exist_ok=True)
class Handler(http.SimpleHTTPRequestHandler):
    def __init__(self,*args,**kwargs):super().__init__(*args,directory=root,**kwargs)
    def log_message(self,*args):pass
server=http.ThreadingHTTPServer(('127.0.0.1',0),Handler)
threading.Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}/'
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=os.getenv('CHROME'))
    ctx=b.new_context(viewport=dict(width=390,height=844),has_touch=True)
    errors=[]
    def openapp():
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
        with t.expect_file_chooser() as c:click('pack')
        c.value.set_files(dict(name='pack.txt',mimeType='text/plain',buffer=json.dumps(pack,ensure_ascii=False).encode()))
        t.wait_for_function('(n)=>state.custom.length===n',arg=len(pack['cards']))
    openapp();upload(old)
    click('nav:home');click('start:focus');click('flip');click('rate:2');click('nav:home')
    before=t.evaluate('state')
    ctx.set_offline(True)
    upload(new)
    assert t.evaluate('state.attempts')==before['attempts']
    assert t.evaluate('state.session')==before['session']
    assert t.evaluate('cards.length')==60+len(new['cards'])
    assert t.evaluate('deepCards().length')==15
    assert json.loads(t.evaluate('portablePack(state.packs[0])'))['cards']==new['cards']
    for key in ['learningRole','visual']:
        bad=json.loads(json.dumps(new));bad['cards'][-1][key]='<img onerror=alert(1)>'
        assert t.evaluate('(x)=>{try{packPlan(x);return false}catch{return true}}',bad)
    click('nav:home');click('start:deep')
    assert len(set(t.evaluate('state.session.queue.map(q=>parentId(lookup(q.id)))')))==5
    assert t.locator('#deepVisual').count()==0
    # Each new card is shown via ordinary persisted sessions, then all diagram stages.
    for card in new['cards'][len(old['cards']):]:
        cid=card['cardId']
        t.evaluate('(id)=>{state.session=null;state.focus=[id];save();page="home";render()}',cid)
        click('start:focus')
        assert t.locator('#deepVisual').count()==0
        click('flip');assert t.locator('#deepVisual').count()==1
        t.locator('#deepVisual summary').click()
        steps=4 if card['visual']=='moon' else 3 if card['visual']=='train' else 2
        for i in range(1,steps):
            click('visual:next')
            assert t.locator('#visualStep').inner_text()==f'{i+1} / {steps}'
        assert t.locator('[data-act="visual:next"]').is_disabled()
        click('visual:prev')
        assert t.locator('#visualStep').inner_text()==f'{steps-1} / {steps}'
        if card['visual']=='train' and card['learningRole']=='why' and os.getenv('SHOT'):(t.wait_for_timeout(650),t.screenshot(path=os.getenv('SHOT')))
        assert t.evaluate('document.documentElement.scrollWidth<=innerWidth')
        click('rate:2')
    assert t.evaluate('deepCards().every(c=>attempts(c.id).length===1)')
    assert t.evaluate('deepCards().filter(c=>attempts(c.id).at(-1).independent).length')<=5
    t.close();openapp()
    assert t.evaluate('(n)=>cards.length===n&&deepCards().every(c=>attempts(c.id).length===1)',arg=60+len(new['cards']))
    click('nav:analysis'); assert t.get_by_text('知識・理解・応用の記録').count()==1
    t.locator('.deep details summary').click();assert t.locator('.concept').count()==5
    # v4.1.4: automatic lessons wait 12 hours from display, so midnight alone is not enough.
    assert t.evaluate('deepPlan().length')==0
    t.evaluate('(()=>{const n=Date.now(),v=Math.max(offset(state.attempts[0].at,1),n+LOCK)+60000;Date.now=()=>v})()')
    click('nav:home')
    q=t.evaluate('deepPlan().map(c=>c.id)')
    assert q and len(q)<=5
    click('start:deep')
    click('flip');click('rate:2')
    assert t.evaluate('state.attempts.at(-1).independent')
    assert not errors,errors
    print('Original cards unchanged; offline upgrade, 15 cards, 5 diagrams, role evidence, next day and reload PASS')
    b.close()
server.shutdown()
