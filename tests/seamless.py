"""Viewport and physical-control acceptance. Synthetic data only; run in repo root."""
import functools,http.server,threading,os
from playwright.sync_api import sync_playwright
from common import press
server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(http.server.SimpleHTTPRequestHandler,directory=os.getcwd()))
threading.Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}/'
def click(a): press(t,a)
def geometry():
 return t.evaluate("""()=>{const b=document.querySelector('.lesson-body'),f=document.querySelector('.lesson-actions'),h=document.querySelector('.lesson-head'),fr=f.getBoundingClientRect();return {height:innerHeight,documentScroll:document.documentElement.scrollHeight,scrollY:scrollY,head:h.getBoundingClientRect().top,bodyTop:b.getBoundingClientRect().top,bodyBottom:b.getBoundingClientRect().bottom,footerTop:fr.top,footerBottom:fr.bottom,bodyHeight:b.clientHeight,bodyScroll:b.scrollHeight,side:fr.left>=b.getBoundingClientRect().right-1,horizontal:b.scrollWidth-b.clientWidth,footerScroll:f.scrollHeight-f.clientHeight}}""")
def check(footer=True):
 g=geometry()
 assert g['scrollY']==0 and g['documentScroll']<=g['height']+1,g
 assert g['bodyHeight']>0 and g['horizontal']<=1,g
 if footer: assert g['footerBottom']<=g['height']+1 and (g['side'] or g['footerTop']>=g['bodyBottom']-1) and g['footerScroll']<=1,g
 return g
def prepare(mode='quiz'):
 t.evaluate("""mode=>{state.session=null;state.blindSession=null;save();start('daily');let c=cards.find(c=>c.options.length===4&&c.prompt.length<32&&c.options.every(o=>o.length<16));state.session.queue=[{id:c.id,retry:false}, {id:c.id,retry:false}];state.session.mode=mode;state.session.mixed=false;state.session.order=c.options.slice();state.session.selected=null;state.session.committed=null;state.session.revealed=false;save();render()}""",mode)
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=os.getenv('CHROME'))
 for w,h in [(320,568),(375,667),(390,844),(844,390),(768,1024)]:
  ctx=b.new_context(viewport={'width':w,'height':h},has_touch=True,device_scale_factor=1);t=ctx.new_page();err=[];t.on('pageerror',lambda e:err.append(str(e)));t.on('dialog',lambda d:d.accept())
  t.goto(url);t.wait_for_function('cacheReady');t.evaluate('hideLaunch()')
  prepare();g=check(False)
  if h>=568:
   assert g['bodyScroll']<=g['bodyHeight']+1,g
   assert t.locator('.option').count()==4
   for o in t.locator('.option').all():assert o.bounding_box()['y']+o.bounding_box()['height']<=g['bodyBottom']+1
  # Actual held press: geometry constant, face descends while depth disappears.
  o=t.locator('[data-act="answer:0"]');r=o.bounding_box();css="e=>{const s=getComputedStyle(e);return [parseFloat(s.borderTopWidth),parseFloat(s.borderBottomWidth)]}";top,low=o.evaluate(css)
  t.mouse.move(r['x']+r['width']/2,r['y']+r['height']/2);t.mouse.down()
  assert o.evaluate("e=>e.classList.contains('is-pressed')&&getComputedStyle(e).boxShadow==='none'") and o.evaluate(css)==[low,top] and low-top>=4,(top,low,o.evaluate(css))
  assert o.bounding_box()==r,(r,o.bounding_box())
  t.mouse.up();t.locator('[data-act="rate:2"]').wait_for()
  # v5.0: the choices stay where they were and the sheet comes from below.
  assert t.locator('.sheet').count()==1 and t.locator('.option').count()==4 and o.bounding_box()['y']==r['y']
  check();before=t.evaluate('state.attempts.length');pos=t.evaluate('state.session.pos')
  if w==390 and os.getenv('SHOT'):t.screenshot(path=os.getenv('SHOT')+'-answer.png')
  click('rate:2');assert t.evaluate('state.session.pos')==pos+1 and t.evaluate('state.attempts.length')==before
  assert t.locator('.sheet').count()==0;click('pause');assert not t.evaluate("document.documentElement.classList.contains('lesson-mode')")
  prepare('flash');check();click('flip');check();assert t.locator('.flash.revealed').count()==1;click('rate:2');assert t.evaluate('state.session.pos')==1
  prepare('short');check();t.locator('#short').fill('1');t.locator('#short').press('Enter');check();assert t.locator('.sheet').count()==1;click('next')
  # Long content must remain accessible; the fixed actions must never follow the scroll.
  prepare();t.evaluate("""()=>{let c=lookup(state.session.queue[0].id);c.prompt='長い条件を確認して考えよう。'.repeat(35);c.explanation='理由を確認するための長い解説。'.repeat(65);render()}""")
  g=check(False);assert w>700 or g['bodyScroll']>g['bodyHeight'],g # the tablet now shows even this without scrolling
  t.locator('[data-act="answer:0"]').scroll_into_view_if_needed();click('answer:0');g=check();assert w>700 or g['bodyScroll']>g['bodyHeight'],g
  t.locator('.lesson-body').evaluate('e=>e.scrollTop=e.scrollHeight');assert abs(geometry()['footerBottom']-g['footerBottom'])<1
  assert t.locator('[data-act="rate:2"]').is_visible();click('rate:2');assert t.evaluate('state.session.pos')==1
  # Diagnostic stays in-frame including all paired controls.
  click('pause');click('blind:paired');check();click('blind:conf:2');check();click('blind:reveal');check()
  if t.locator('[data-act="blind:knowledge:2"]').count():click('blind:knowledge:2');check()
  click('blind:rate:2');check()
  click('blind:pause')
  # Offline reload, cache and saved history.
  snap=t.evaluate('localStorage.getItem(KEY)');ctx.set_offline(True);t.close();t=ctx.new_page();t.goto(url);t.wait_for_function('cacheReady');t.evaluate('hideLaunch()');assert t.evaluate('localStorage.getItem(KEY)')==snap
  assert not err,err
  print(f'PASS {w}x{h}: fixed shell, accessible choices, press depth/hitbox, direct advance, flash, short Enter, long scroll, diagnostic, offline',flush=True)
  ctx.close()
 # Small visual viewport models an on-screen keyboard, not actual iOS IME.
 ctx=b.new_context(viewport={'width':390,'height':844},has_touch=True);t=ctx.new_page();t.goto(url);t.wait_for_function('cacheReady');t.evaluate('hideLaunch()');prepare('short');t.locator('#short').focus();t.set_viewport_size({'width':390,'height':320});t.wait_for_function("document.documentElement.style.getPropertyValue('--lesson-height')==='320px'");check();t.locator('#short').fill('12');t.locator('#short').press('Enter');check();assert t.locator('.sheet').count()==1
 # Touch cancellation and keyboard release restore depth without activation.
 prepare();o=t.locator('[data-act="answer:0"]');o.dispatch_event('pointerdown',{'pointerId':1,'pointerType':'touch','isPrimary':True,'button':0});assert o.evaluate("e=>e.classList.contains('is-pressed')");o.dispatch_event('pointercancel',{'pointerId':1,'pointerType':'touch','isPrimary':True});assert not o.evaluate("e=>e.classList.contains('is-pressed')") and t.evaluate('state.session.selected') is None
 o.focus();t.keyboard.down(' ');assert o.evaluate("e=>e.classList.contains('is-pressed')");t.keyboard.up(' ');assert t.locator('.sheet').count()==1
 print('PASS compressed viewport, touch cancellation, keyboard press',flush=True)
 b.close()
server.shutdown()
