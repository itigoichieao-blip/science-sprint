"""Run in repo root. Optional local-only pack path, then optional previous build directory."""
import http.server as http
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import threading
from playwright.sync_api import sync_playwright
from common import deploy as copy_build,press

pack = json.loads(Path(sys.argv[1] if len(sys.argv)>1 else 'sample.json').read_text())
if len(sys.argv)==1:
    pack.update(sample=False, title='Test fixture')
raw = json.dumps(pack, ensure_ascii=False)
tmp = tempfile.TemporaryDirectory()
root = Path(tmp.name)

def deploy(folder):
    copy_build(folder,root)

class Handler(http.SimpleHTTPRequestHandler):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,directory=root,**kwargs)
    def log_message(self,*args):
        pass
    def send_head(self):
        # Two builds deployed within one second share an HTTP date; a 304 would hide the update.
        del self.headers['If-Modified-Since']
        return super().send_head()

server = http.ThreadingHTTPServer(('127.0.0.1',0),Handler)
threading.Thread(target=server.serve_forever,daemon=True).start()
url = f'http://127.0.0.1:{server.server_port}/'
errors = []
accept = True

def open_page(ctx):
    t = ctx.new_page()
    t.on('pageerror',lambda e:errors.append(str(e)))
    t.on('dialog',lambda d:d.accept() if accept else d.dismiss())
    t.goto(url)
    t.wait_for_function('cacheReady')
    t.evaluate('hideLaunch()')
    return t

def click(action):
    press(t,action)

def import_file():
    with t.expect_file_chooser() as chooser:
        click('pack')
    chooser.value.set_files(dict(name='test.txt',mimeType='text/plain',buffer=raw.encode()))
    t.wait_for_function('state.custom.length>0')

def context(width):
    ctx = b.new_context(viewport=dict(width=width,height=820),has_touch=True)
    ctx.set_default_timeout(8000)
    return ctx

def check_count():
    assert t.evaluate('cards.length')==60+len(pack['cards'])
    assert t.evaluate('state.custom.map(c=>c.id)')==[c['cardId'] for c in pack['cards']]
    assert t.evaluate('document.documentElement.scrollWidth<=innerWidth')

def change_build(folder,release):
    deploy(folder)
    t.evaluate('async()=>{await swRegistration.update()}')
    # v5.0 takes over as soon as it is stored; older versions wait until every page is closed.
    t.wait_for_function("!swRegistration.installing&&(swRegistration.waiting||performance.now()>3000)")
    t.close();n=open_page(old)
    for _ in range(4):
        if n.evaluate('RELEASE')==release:break
        n.close();threading.Event().wait(.7);n=open_page(old)
    assert n.evaluate('RELEASE')==release,(n.evaluate('RELEASE'),release)
    return n

with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.getenv('CHROME'))
    if len(sys.argv)>2:
        deploy(sys.argv[2])
        old=context(768)
        t=open_page(old)
        click('start:daily')
        click('answer:0')
        click('pause')
        click('nav:settings')
        import_file()
        before=t.evaluate('state')
        t=change_build('.','5.1.0')
        assert t.evaluate('state')==before
        assert len(json.loads(t.evaluate('portablePack(state.packs[0])'))['cards'])==len(pack['cards'])
        click('nav:settings')
        import_file()
        assert t.evaluate('state.attempts')==before['attempts']
        t=change_build(sys.argv[2],'4.3.0')
        check_count()
        assert t.evaluate('state.attempts')==before['attempts']
        old.close()
        print('Previous build upgrade and rollback OK')
    deploy('.')
    src = context(375)
    t = open_page(src)
    click('tab:japanese')
    t.locator('main [data-act="nav:settings"]').first.click()
    assert t.locator('#file').get_attribute('accept') is None
    src.set_offline(True)
    import_file()
    check_count()
    t.evaluate("Object.defineProperty(navigator,'clipboard',{value:{writeText:async()=>{throw Error()}}})")
    click('copyPack:0')
    t.wait_for_function("document.querySelector('#packText').value.length>0")
    data=t.locator('#packText').input_value()
    obj=json.loads(data)
    assert not {'attempts','session','custom','exam','exposures','focus'}.intersection(obj)
    assert obj['cards']==pack['cards']
    t.evaluate("Object.defineProperty(navigator.clipboard,'writeText',{value:async s=>window.copy=s})")
    click('copyPack:0')
    assert t.evaluate('window.copy')==data
    src.close()
    dest=context(320)
    dest.add_init_script('Object.defineProperty(navigator,"standalone",{value:true})')
    t=open_page(dest)
    assert t.evaluate('cards.length')==60
    click('start:daily')
    click('answer:0')
    click('rate:0')
    click('pause')
    click('nav:settings')
    assert 'ホーム画面版' in t.locator('.library').inner_text()
    before=t.evaluate('state')
    t.locator('#pastePanel summary').click()
    def paste(text):
        t.locator('#packText').fill(text)
        click('pastePack')
    for bad in ['no json',json.dumps(before),json.dumps(dict(obj,sample=True))]:
        paste(bad)
        assert t.evaluate('state')==before
    accept=False
    paste(data)
    assert t.evaluate('state')==before
    accept=True
    dest.set_offline(True)
    t.wait_for_timeout(250)
    assert t.locator('#packText').input_value()==data
    click('pastePack')
    check_count()
    assert t.evaluate('state.attempts')==before['attempts']
    assert t.evaluate('state.session')==before['session']
    assert t.evaluate('state.focus')==pack['focusIds']
    print('Transferred, offline counts:', t.locator('.counts').inner_text().split())
    if os.getenv('SNAPSHOT'):
        t.screenshot(path=os.environ['SNAPSHOT'])
    t.close()
    t=open_page(dest)
    check_count()
    click('nav:review')
    click('start:quick')
    assert t.evaluate('state.session.mode')=='flash'
    assert t.locator('.option').count()==0
    click('flip')
    click('rate:1')
    # v4.1.4: a miss ends the lesson; the learner chooses to repeat it.
    click('retry')
    click('flip')
    click('rate:2')
    assert t.evaluate('weak().length===1&&due().length===0&&state.attempts.at(-1).stage===0')
    click('nav:settings')
    click('start:focus')
    assert t.evaluate('state.session.queue.length')==min(5,len(pack['focusIds']))
    click('pause')
    click('nav:settings')
    t.evaluate('state.focus.shift();save()')
    before=t.evaluate('state')
    t.locator('#pastePanel summary').click()
    paste(data)
    assert t.evaluate('state')==before
    t.close()
    t=open_page(dest)
    assert t.evaluate('state')==before
    assert not errors, errors
    print('File, both copy paths, paste, rejection, replay, resume, recall and offline restart OK')
    b.close()
server.shutdown()
