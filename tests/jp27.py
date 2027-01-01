"""v5.2.2: 200 Japanese questions ship with the app. Checks the data, the road, and that an existing record does not move.
PACK=a private pack file (never stored here) repeats the record check with real teaching material; otherwise sample.json is used."""
import http.server,json,os,re,subprocess,tempfile,threading,shutil
from playwright.sync_api import sync_playwright
OLD='de845a2';PACK=open(os.getenv('PACK') or 'sample.json').read()
if not os.getenv('PACK'):PACK=json.dumps({**json.loads(PACK),'sample':False})
class H(http.server.SimpleHTTPRequestHandler):
 root=os.getcwd()
 def __init__(s,*a,**k):super().__init__(*a,directory=H.root,**k)
 def log_message(s,*a):pass
 def send_head(s):
  del s.headers['If-Modified-Since'];return super().send_head()
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),H);threading.Thread(target=srv.serve_forever,daemon=True).start();URL=f'http://127.0.0.1:{srv.server_port}/'
def tab(c):
 t=c.new_page();t.err=[];t.on('pageerror',lambda e:t.err.append(str(e)));t.on('dialog',lambda d:d.accept());t.goto(URL);t.wait_for_function("base.length>0&&document.querySelector('#launch').hidden");return t
def data():
 C=json.load(open('cards.json'));J=C[60:];K=[c for c in J if c['questionType']=='writing'];V=[c for c in J if c['questionType']=='multipleChoice']
 assert len(C)==260 and len(K)==len(V)==100 and all(c['id'].startswith('SPR-') for c in C[:60])
 for k in ['cardId','knowledgeKey','prompt','answer']:assert len({c[k] for c in J})==200,k
 for c in K:
  n=len(c['answer']);assert re.fullmatch('[一-鿿]{%d}'%n,c['answer']) and c['prompt'].endswith(f'漢字{n}字で書こう。') and len(re.findall('「[ァ-ヶー]+」',c['prompt']))==1,c
 for c in V:assert len(set(c['choices']))==4 and c['choices'].count(c['answer'])==1 and '】の意味は？' in c['prompt'] and c['prompt'].count('【')==2,c
 assert all(c['subject']=='japanese' and c['priority'] in (1,2) and c['origin']=='original' and c['explanation'] for c in J)
 print('PASS data: 100 + 100, one answer each, nothing twice')
SNAP="""()=>({state:JSON.stringify(state),due:due().map(c=>c.id),weak:weak().map(c=>c.id),fading:fading().map(c=>c.id),xp:xp(),gems:allGems(),at:['science','math','japanese'].map(s=>nowNode(s)?.id),
 road:['science','math','japanese'].map(s=>{const r=roadOf(s);return r.units.filter(u=>!u.id.startsWith('jx-')).map(u=>[u.id,u.cards.map(c=>c.id),u.nodes.map(n=>[n.id,nodeState(n).s])])}),
 extra:['science','math','japanese'].map(s=>[...roadOf(s).nodes.values()].filter(n=>['mix','final'].includes(n.kind)&&!n.unit.id.startsWith('jx-')).map(n=>[n.id,n.cards.map(c=>c.id),nodeState(n).s]))})"""
def keep(b):
 new=os.getcwd();old=tempfile.mkdtemp();subprocess.run(f'git archive {OLD}|tar -x -C {old}',shell=True,check=True)
 try:
  H.root=old;c=b.new_context(viewport=dict(width=390,height=664));t=tab(c);t.wait_for_function('cacheReady')
  t.evaluate("""x=>{const p=packPlan(JSON.parse(x));install(p.data);
   for(let d=6;d>=1;d--)cards.filter((c,i)=>plain(c)&&i%7===d).slice(0,24).forEach((c,i)=>{const R=Date.now;Date.now=()=>R()-d*DAY;const a={id:uid(),cardId:c.id,at:Date.now(),mode:c.questionType==='writing'?'writing':'quiz',rating:i%4?2:0,correct:i%4>0,retry:false,answer:c.answer,seconds:9};state.attempts.push(a);schedule(a);Date.now=R});
   const t=roadOf('japanese').units[0];if(t)state.road={...state.road,tests:{[t.id+'.test']:{at:1,good:5,n:5,ok:true}},open:{[t.id+'.box']:1}};state.exam='2027-01-16';save()}""",PACK)
  a=t.evaluate(SNAP);H.root=new;t.evaluate('swRegistration.update()');t.wait_for_timeout(2500);t.close();t=tab(c);t.wait_for_function("RELEASE==='5.2.2'&&cacheReady");z=t.evaluate(SNAP)
  # Where the old Japanese road is finished, the new sections come next.
  a['at'][2]=z['at'][2] if (z['at'][2] or '').startswith('jx-') else a['at'][2]
  for k in a:assert a[k]==z[k],('changed',k)
  assert t.evaluate("storageOK&&base.length===260&&cards.length===260+state.custom.length")
  # The same pack again is no conflict, and the record stays.
  assert t.evaluate("x=>{const p=packPlan(JSON.parse(x));return [p.summary.conflict||0,p.data.attempts.length===state.attempts.length]}",PACK)==[0,True]
  # おまかせ復習 never brings a question from the 200 that was not started.
  assert t.evaluate("""()=>{for(let i=0;i<40;i++){state.session=null;start('daily');if(state.session.queue.some(q=>/^JP27-/.test(q.id)))return false}state.session=null;page='home';save();return true}""")
  # Offline: one writing lesson and one choice lesson, the answers are kept and come back for review.
  c.set_offline(True);t.close();t=tab(c);n0=t.evaluate("state.attempts.length+roadNode('jx-k1-1.1').cards.length+roadNode('jx-v1-1.1').cards.length-1")
  for u in ['jx-k1-1.1','jx-v1-1.1']:
   assert t.evaluate("id=>nodeState(roadNode(id)).s",u)=='open';t.evaluate("id=>{tab='japanese';roadStart(id)}",u);first=True
   while t.evaluate("page==='study'"):
    m=t.evaluate('state.session.mode')
    if m=='quiz':
     j=t.evaluate("i=>{const s=state.session,a=lookup(s.queue[s.pos].id).answer;return s.order.findIndex(o=>(o===a)!==i)}",first);t.locator(f'[data-act="answer:{j}"]:visible').click()
     t.locator('[data-act^="rate:"]:visible').last.click()
    else:
     assert m=='writing',m;t.locator('[data-act="flip"]:visible').first.click();t.locator('[data-act="rate:%d"]:visible'%(0 if first else 2)).first.click()
    first=False
   assert t.evaluate('page')=='result'
  assert t.evaluate('state.attempts.length')>n0;t.close();t=tab(c)
  assert t.evaluate("n=>state.attempts.length>n&&nodeDone(roadNode('jx-k1-1.1'))&&nodeDone(roadNode('jx-v1-1.1'))&&weak().filter(c=>/^JP27-/.test(c.id)).length===2",n0),t.evaluate("weak().map(c=>c.id)")
  # The older version still opens this record.
  s=t.evaluate('localStorage.getItem(KEY)');assert not t.err,t.err;c.close();H.root=old;c=b.new_context(service_workers='block');c.add_init_script('localStorage.setItem("science-sprint-web-v3",'+json.dumps(s)+')');t=tab(c);assert t.evaluate("storageOK&&RELEASE==='5.2.1'") and not t.err;c.close()
 finally:H.root=new;shutil.rmtree(old)
 print('PASS keep: v5.2.1 record, reviews, old units and tests unchanged; offline lessons; way back')
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=os.getenv('CHROME'));data();keep(b);b.close()
