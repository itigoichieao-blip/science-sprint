"""Shared helpers. v5.0 replaced the old home and lists with the road, so several lessons no longer have a button of their own.
press() uses the real button when it is on screen. Otherwise it sends the same action through the app's own click handling:
these older tests check records, judging, locks and storage. Real buttons and layout are checked in v5.py."""
import re,shutil,json
from pathlib import Path
def files(folder='.'):
    s=(Path(folder)/'sw.js').read_text()
    return ['sw.js']+[f[2:] for f in json.loads(re.search(r'const CORE = (\[.*?\])',s,re.S).group(1).replace("'",'"'))]
def deploy(folder,root):
    for f in files(folder):
        d=Path(root)/f;d.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(Path(folder)/f,d)
def press(t,a):
    real=t.locator('[data-act="'+a+'"]:visible')
    if real.count():return real.first.click()
    out=t.locator('[data-act="pause"]:visible,[data-act="blind:pause"]:visible')
    if a.startswith('nav:') and out.count():
        out.first.click()
        if real.count():return real.first.click()
    t.evaluate("a=>{const b=document.createElement('button');b.dataset.act=a;b.hidden=true;document.body.append(b);b.click();b.remove()}",a)
