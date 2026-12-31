"""v5.2 「テストのなぜ」. The sample below is made up for this test. Run in repo root.
FILE=path checks every screen of a private file instead (never commit it or its pictures); SHOT=folder saves pictures, ONLY=番号,番号 limits it."""
import functools,http.server,threading,os,json,copy
from playwright.sync_api import sync_playwright
class Quiet(http.server.SimpleHTTPRequestHandler):
 def log_message(self,*a):pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=os.getcwd()));threading.Thread(target=srv.serve_forever,daemon=True).start()
URL=f'http://127.0.0.1:{srv.server_port}/';EVIL='<img src=x onerror="window.hacked=1">'
more={'story':'リボンが10mある。3mずつ切る。','parts':[{'q':'何本とれる？','opts':['3本','4本','10本'],'ans':0},{'q':'あまりは？','opts':['1m','2m'],'ans':0}],'look':'10の中に、3がいくつ入るか。','why':'3×3＝9で、残りは1m。'}
def Q(no,fig,**k):return {'no':no,'q':'長さ12の棒を、2本に分ける。長い方が4長い時、短い方は？','opts':['4','6','8'],'ans':0,'fig':fig,'steps':[{'t':'はじめ','n':'全体は12。'},{'t':'4をのける','n':'残りは8。'},{'t':'半分','n':'8を2つに分ける。'}],'say':'なぜ、先に4をのけるのか言おう。','why':'差をのけると、同じ長さが2本になる。だから半分にできる。','tip':'のけた4は、長い方にもどす。','sum':{'first':'2本の差','eq':['12－4＝8','8÷2＝4'],'ans':'4'},'more':more,**k}
draw={'type':'draw','w':360,'h':200,'marks':[{'k':'rect','x':20,'y':60,'w':[300,200,100],'h':30,'c':'blue','fill':True},{'k':'line','x1':20,'y1':120,'x2':[320,220,120],'y2':120,'dash':True},{'k':'text','x':170,'y':150,'v':[12,8,4],'post':'cm','bold':True},{'k':'arrow','x1':20,'y1':170,'x2':[20,120,120],'y2':170,'c':'red','on':[0,1,1]},{'k':'dot','x':[20,220,120],'y':75,'r':6,'c':'orange'},{'k':'arc','x':320,'y':40,'r':20,'a0':0,'a1':[90,180,270],'c':'green'},{'k':'poly','pts':[[20,20],[[60,80,100],20],[40,40]],'c':'purple','fill':True,'after':True},{'k':'text','x':200,'y':30,'s':['','半分','ここ'],'c':'red'}]}
table={'type':'table','rows':[['回','1','2'],['個数',['？','2','2'],['？','？','4']]],'hl':[[],[[1,1]],[[1,2]]]}
text={'type':'text','parts':[{'s':'空は暗かった。'},{'s':EVIL,'on':[0,1,1]},{'s':'それでも歩いた。','on':[0,0,1],'c':'blue'}]}
draw1={'type':'draw','w':360,'h':200,'marks':[{'k':'poly','pts':[[20,20],[340,20],[180,180]]},{'k':'text','x':180,'y':80,'s':'A'}]}
LATER=[{'id':'L'+str(i),'from':f,'title':'ちがう場面'+str(i),'q':'長さのちがうリボンが2本あります。'+EVIL+'\n'+'差は何cmですか。'*n,'ans':'8cm','look':'そろえた所','steps':['12－4＝8（cm）']*k,'slip':'たさない。','say':'差は、はみ出した所。',**g} for i,f,n,k,g in [(1,['1(1)','2'],3,2,{'fig':draw1}),(2,['1(2)'],26,5,{}),(3,['2'],3,3,{'fig':{'type':'table','rows':[['A','B'],['12','4']]}}),(4,['3'],1,1,{})]]
SAMPLE={'format':'sprint-testwhy','v':1,'tests':[{'id':'sample-1','rev':1,'title':'ためしのテスト '+EVIL[:20],'subject':'math','questions':[Q('1(1)',draw),Q('1(2)',table),Q('2',text,q=EVIL),Q('3',draw,sum={'first':'2本の差','eq':['12－4＝8'],'ans':'例　'+'長い答えも、とちゅうで切らずに見る。'*8})],'later':LATER},{'id':'later','rev':1,'title':'まだ開かないテスト','subject':'science','from':'2099-01-02T12:00:00+09:00','questions':[Q('1',draw)]}]}
SIZES=[(390,760),(390,664),(820,1106),(1106,820),(744,1059)]
FIT="""()=>{const b=document.querySelector('.wk-body,.lesson-body'),out=[];const over=e=>e.scrollHeight>e.clientHeight+1||e.scrollWidth>e.clientWidth+1;
 for(const e of [b,...document.querySelectorAll('.lesson-body,.tw-fig')])if(over(e))out.push('はみ出し '+e.className+' '+e.scrollHeight+'>'+e.clientHeight+' '+e.scrollWidth+'>'+e.clientWidth);
 const svg=document.querySelector('.wk-pic svg');if(svg){const S=svg.getBoundingClientRect(),v=svg.viewBox.baseVal,m0=svg.getScreenCTM(),x0=m0.e+v.x*m0.a,y0=m0.f+v.y*m0.d,x1=x0+v.width*m0.a,y1=y0+v.height*m0.d,T=[...svg.querySelectorAll('text')].map(t=>[t,t.getBoundingClientRect()]);
  for(const [t,r] of T){const s=parseFloat(t.getAttribute('font-size'))*m0.a;if(s<12.9)out.push('小さい字 '+t.textContent+' '+s.toFixed(1));if(r.left<x0-2||r.right>x1+2||r.top<y0-3||r.bottom>y1+3)out.push('図の外 '+t.textContent)}
  for(let i=0;i<T.length;i++)for(let j=i+1;j<T.length;j++){const a=T[i][1],b=T[j][1],w=Math.min(a.right,b.right)-Math.max(a.left,b.left),h=Math.min(a.bottom,b.bottom)-Math.max(a.top,b.top);if(w>2&&h>a.height*.3)out.push('字が重なる '+T[i][0].textContent+' / '+T[j][0].textContent)}}
 return out}"""
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=os.getenv('CHROME'));err=[]
 def device(w=390,h=760,dark=False):
  c=b.new_context(viewport={'width':w,'height':h},has_touch=True,service_workers='block',timezone_id='Asia/Tokyo',reduced_motion='reduce',color_scheme='dark' if dark else 'light',device_scale_factor=1);t=c.new_page()
  t.on('pageerror',lambda e:err.append(str(e)));t.said=[];t.on('dialog',lambda d:(t.said.append(d.message),d.accept()));t.goto(URL);t.wait_for_function("document.querySelector('#launch').hidden&&!!window.TestWhy");return t
 click=lambda t,a:t.locator(f'[data-act="{a}"]:visible').first.click()
 wk=lambda t,a:t.locator(f'[data-wk="{a}"]').click()
 give=lambda t,x:t.evaluate("x=>{try{readData(x,'pack');return ''}catch(e){return e.message}}",json.dumps(x))
 def walk(t,q,see,right=True):
  """One question, through the real buttons. see(name) looks at each screen."""
  see('予想');t.locator('.wk-guess .wk-opt',has_text=q['opts'][q['ans']]).first.click() if right else t.locator('.wk-guess .wk-opt').last.click()
  see('図1');n=len(q['steps'])
  for i in range(1,n):wk(t,'step:1');see('図'+str(i+1))
  wk(t,'say');see('言う');wk(t,'done');see('理由')
  if t.locator('[data-wk="tip"]').count():wk(t,'tip');see('注意')
  wk(t,'end');see('まとめ');click(t,'tw:more')
  if 'more' not in q:return
  m=q['more']
  if t.locator('[data-wk="ask"]').count():see('似た問い文');wk(t,'ask')
  for i,x in enumerate(m['parts']):
   see('似た問い'+str(i+1));o=t.locator('.wk-case .wk-opt');texts=o.all_inner_texts();k=texts.index(x['opts'][x['ans']]);o.nth(k if right else (k+1)%len(texts)).click()
   wk(t,'next' if i+1<len(m['parts']) else 'check')
  if not right:see('ヒント');wk(t,'again');[t.locator('.wk-case .wk-opt').first.click() or wk(t,'next' if i+1<len(m['parts']) else 'check') for i in range(len(m['parts']))];(t.locator('[data-wk="show"]').count() and wk(t,'show'))
  see('似た理由');wk(t,'end')
 def other(t,see,ok=True):assert 'undefined' not in t.locator('.lesson-frame,#main').first.inner_text();see('ちがう場面');click(t,'tw:check');see('答え合わせ');click(t,'tw:judge');see('理由の言葉');click(t,'tw:won' if ok else 'tw:notyet')
 if os.getenv('FILE'):
  data=json.load(open(os.environ['FILE']));only=[x for x in os.getenv('ONLY','').split(',') if x];shot=os.getenv('SHOT');bad=0;screens=0
  sizes=[tuple(map(int,s.split('x'))) for s in os.environ['SIZE'].split(',')] if os.getenv('SIZE') else SIZES
  for tst in data['tests']:tst.pop('from',None)
  for w,h in sizes:
   t=device(w,h,bool(os.getenv('DARK')));e=give(t,data);assert not e,e
   for tst in data['tests']:
    def see(name):
     global bad,screens
     t.wait_for_timeout(20);screens+=1;r=t.evaluate(FIT)
     if r:bad+=1;print(w,h,tst['id'],q['no'],name,r)
     if shot:k[0]+=1;t.screenshot(path=f"{shot}/{tst['id']}_{i+1:02d}_{k[0]:02d}_{w}.png")
    for i,q in enumerate(tst['questions']):
     if only and q['no'] not in only:continue
     t.evaluate("([id,no])=>{state.whyMarks={[id+'|'+no]:{at:1,pick:true}};save();TestWhy.act('tw:open:'+id);TestWhy.act('tw:go')}",[tst['id'],q['no']]);k=[0]
     walk(t,q,see)
     t.evaluate("k=>{state.whyMarks[k].log[0][0]-=2*864e5;save();TestWhy.act('tw:open:'+k.split('|')[0]);TestWhy.act('tw:redo')}",tst['id']+'|'+q['no']);see('解き直し');click(t,'tw:check');see('答え合わせ');click(t,'tw:won')
    for i,l in enumerate(tst.get('later',[]),len(tst['questions'])):
     if only and l['id'] not in only:continue
     q={'no':l['id']};k=[0];t.evaluate("([id,no])=>{state.whyMarks={[id+'|'+no]:{at:1,pick:true,log:[[Date.now()-2*864e5,0]]}};save()}",[tst['id'],l['from'][0]])
     while True:
      t.evaluate("id=>{TestWhy.act('tw:open:'+id);TestWhy.act('tw:later')}",tst['id'])
      if t.locator('.lesson-count').first.inner_text()==l['title']:break
      # Another one that belongs to the same question comes first: put it away.
      t.evaluate("([id,l])=>{state.whyMarks[id+'|+'+l]={at:1,pick:true,log:[[1,1]]};save()}",[tst['id'],next(x['id'] for x in tst['later'] if t.locator('.lesson-count').first.inner_text()==x['title'])])
     other(t,see)
   t.context.close()
  assert not err,err;print('画面',screens,'直す画面',bad);b.close();raise SystemExit(bad>0)
 t=device()
 assert t.evaluate("page='review';render();!document.querySelector('[data-act=\"tw:list\"]')")
 # A wrong file is refused as a whole, and the message does not repeat its content.
 def broken(f):
  x=copy.deepcopy(SAMPLE);f(x['tests'][0]['questions'][0],x);m=give(t,x);assert m and '長さ12' not in m,m;assert t.evaluate('!state.whyTests')
 for f in [lambda q,x:q.update(ans=3),lambda q,x:q.update(opts=['4','4','8']),lambda q,x:q['fig']['marks'][0].update(k='constructor'),lambda q,x:q['fig']['marks'][0].update(x='1" onload="x'),lambda q,x:q['fig']['marks'][0].update(w=[1,2]),lambda q,x:q['fig']['marks'][0].update(c='x"y'),lambda q,x:q['fig']['marks'][0].update(lw='9'),
  lambda q,x:q.update(why=''),lambda q,x:q.pop('sum'),lambda q,x:x.update(v=2),lambda q,x:x['tests'][1].update(id='sample-1'),lambda q,x:x['tests'][0].update({'from':'いつか'}),lambda q,x:q.update(no='1(2)'),lambda q,x:q['more']['parts'][0].update(ans=-1),lambda q,x:x['tests'][0]['later'][0].update({'from':['9']}),lambda q,x:x['tests'][0]['later'][0].update(fig={'type':'draw'}),lambda q,x:x['tests'][0]['later'][1].update(id='L1')]:broken(f)
 assert give(t,SAMPLE)=='' and '答えが入っています' in t.said[-1]
 # The test that is not over stays shut, also for a direct call.
 assert t.locator('[data-act="tw:open:later"]').is_disabled() and '1月2日 12:00' in t.locator('[data-act="tw:open:later"]').inner_text()
 t.evaluate("TestWhy.act('tw:open:later')");assert t.locator('.tw-nos').count()==0
 click(t,'tw:open:sample-1');assert t.locator('[data-act="tw:look"]').is_disabled()
 for i in (0,1,2,3,3):click(t,f'tw:pick:{i}')
 assert '3問' in t.locator('[data-act="tw:go"]').inner_text();click(t,'tw:go');seen=[]
 def see(name):
  r=t.evaluate(FIT);assert not r,(name,r);seen.append(name)
 for i,ok in enumerate([True,False,True]):walk(t,SAMPLE['tests'][0]['questions'][i],see,ok)
 end=t.locator('.tw-end').inner_text();assert '3問' in end and '2 / 3問' in end and '1(2)' in end and '苦手' not in end,end
 assert t.evaluate("!window.hacked&&!document.querySelector('#main img[src=x]')")
 m=t.evaluate('state.whyMarks');assert m['sample-1|1(1)']['ok'] is True and m['sample-1|1(2)']['ok'] is False and m['sample-1|3']['pick'] is False
 assert t.evaluate('state.attempts.length')==0
 click(t,'tw:retry');assert '1(2)' in t.locator('.lesson-count').first.inner_text();click(t,'tw:close');assert t.locator('[data-act="tw:look"]').is_enabled() and not t.locator('[data-act="tw:redo"],[data-act="tw:go"]').count()
 # Kept after opening again; the same file twice changes nothing; a newer version takes over and the marks stay.
 t.reload();t.wait_for_function("document.querySelector('#launch').hidden");assert t.evaluate("state.whyMarks['sample-1|2'].log.length===1");give(t,SAMPLE);assert t.evaluate("state.whyTests['sample-1'].rev")==1
 new=copy.deepcopy(SAMPLE);new['tests'][0]['rev']=2;give(t,new);assert t.evaluate("state.whyTests['sample-1'].rev===2&&state.whyMarks['sample-1|2'].log.length===1")
 # Two devices: files and marks arrive, the later mark stays, joining twice changes nothing.
 u=device();rec=t.evaluate('JSON.stringify(state)')
 u.evaluate("r=>install(mergeState(state,cleanRoad(JSON.parse(r))).data)",rec);assert u.evaluate('state.whyMarks')==t.evaluate('state.whyMarks') and u.evaluate("mergeState(state,cleanRoad(JSON.parse(JSON.stringify(state)))).summary.same")
 u.evaluate("now=>{state.whyMarks['sample-1|3']={at:Date.now()+5,pick:true};save()}",0);r2=u.evaluate('JSON.stringify(state)');assert t.evaluate("r=>{const d=mergeState(state,cleanRoad(JSON.parse(r))).data;return d.whyMarks['sample-1|3'].pick&&d.whyMarks['sample-1|1(1)'].ok}",r2)
 bad=json.loads(rec);bad['whyTests']['sample-1']['questions'][0]['fig']['marks'][0]['x']='"><script>';bad['whyTests']['sample-1']['rev']=9;assert t.evaluate("r=>mergeState(state,cleanRoad(JSON.parse(r))).data.whyTests['sample-1'].rev",json.dumps(bad))==2
 # The record made for the other device holds them; an older app drops nothing it cannot read.
 assert "'whyTests','whyMarks'" in open('sync.js').read()
 # The next day the question is solved alone. Solved = 克服, not yet = the reason again and once more tomorrow. Then after 3 and 7 days.
 past=lambda d:t.evaluate("d=>{for(const m of Object.values(state.whyMarks))for(const e of m.log||[])e[0]-=d*864e5;save();page='review';render()}",d)
 st=lambda no:t.evaluate("no=>{TestWhy.act('tw:open:sample-1');return [...document.querySelectorAll('.tw-nos button')].find(b=>b.querySelector('b').textContent===no).querySelector('small')?.textContent}",no)
 assert [st(x) for x in ('1(1)','1(2)','2','3')]==['また明日']*3+[None];past(1);assert t.locator('[data-act="tw:list"] .count').inner_text()=='3'
 assert st('2')=='解き直し';click(t,'tw:redo');see('解き直し');assert '1(1)' in t.locator('.tw-task').inner_text() and t.locator('.tw-ans').count()==0
 click(t,'tw:check');see('答え合わせ');click(t,'tw:won');click(t,'tw:check');click(t,'tw:again');walk(t,SAMPLE['tests'][0]['questions'][1],see);click(t,'tw:check');click(t,'tw:won')
 end=t.locator('.tw-end').inner_text();assert '2問が、1人で解けた' in end and '1(1)、2' in end and 'また明日' in end,end;see('おわり');click(t,'tw:close')
 assert [st(x) for x in ('1(1)','1(2)','2')]==['克服','また明日','克服'] and '克服 2 / 3問' in t.locator('#main h2').first.inner_text()
 click(t,'tw:look');walk(t,SAMPLE['tests'][0]['questions'][0],see,False);click(t,'tw:close');assert st('1(1)')=='克服'
 t.evaluate("page='analysis';render()");assert '2 / 3問' in t.locator('#main').inner_text().replace('\n',' ')
 past(1);assert [st('1(1)'),st('1(2)')]==['克服','解き直し'];past(2);assert st('1(1)')=='解き直し'
 # Results of one day from two devices are both kept.
 v=device();v.evaluate("r=>install(mergeState(state,cleanRoad(JSON.parse(r))).data)",t.evaluate('JSON.stringify(state)'));act="(e)=>{const m=state.whyMarks['sample-1|2'];m.log.push(e);m.at=Date.now();save();return JSON.stringify(state)}"
 r3=v.evaluate(act,[1,1]);t.evaluate(act,[2,0]);assert t.evaluate("r=>{const d=mergeState(state,cleanRoad(JSON.parse(r))).data,l=d.whyMarks['sample-1|2'].log.map(e=>e[0]);return l.includes(1)&&l.includes(2)&&l.every((x,i)=>!i||x>l[i-1])}",r3)
 # The same idea in another scene: 2 days after the reason, only for a picked question, two a day, once solved never again.
 w=device();give(w,SAMPLE);L=lambda:[x.inner_text() for x in w.locator('[data-act="tw:later"]').all()]
 def see3(name):
  r=w.evaluate(FIT);assert not r,(name,r)
 def day(d):w.evaluate("d=>{for(const m of Object.values(state.whyMarks))for(const e of m.log||[])e[0]-=d*864e5;save();TestWhy.act('tw:open:sample-1')}",d)
 w.evaluate("TestWhy.act('tw:open:sample-1')")
 for i in (0,1,2):click(w,f'tw:pick:{i}')
 w.evaluate("()=>{for(const m of Object.values(state.whyMarks))m.log=[[Date.now(),0]];save();TestWhy.act('tw:open:sample-1')}");assert not L();day(1);assert not L();day(1);assert L()==['場面のちがう問い（2問）'],L()
 click(w,'tw:later');assert w.locator('.tw-ans').count()==0;other(w,see3);other(w,see3,False);e=w.locator('.tw-end').inner_text();assert 'ちがう場面1' in e and 'また明日' in e and 'ちがう場面2' not in e,e;see3('おわり');click(w,'tw:close');assert not L()
 assert w.evaluate("!window.hacked&&state.attempts.length===0&&state.whyMarks['sample-1|+L1'].log[0][1]===1")
 day(1);assert L()==['場面のちがう問い（2問）'];click(w,'tw:later');other(w,see3);other(w,see3);assert 'ちがう場面2、ちがう場面3' in w.locator('.tw-end').inner_text();click(w,'tw:close');day(5);assert not L()
 w.evaluate("()=>{delete state.whyMarks['sample-1|+L1'];save();TestWhy.act('tw:open:sample-1')}");assert len(L())==1
 q=w.evaluate('state.whyTests["sample-1"]');w.evaluate("()=>{const d=new Date(),k=d.getFullYear()+'-'+String(d.getMonth()+1).padStart(2,'0')+'-'+String(d.getDate()).padStart(2,'0');state.whyTests['sample-1']={...state.whyTests['sample-1'],rest:[k]};TestWhy.act('tw:open:sample-1')}");assert not L();w.evaluate("q=>{state.whyTests['sample-1']=q;TestWhy.act('tw:open:sample-1')}",q);assert len(L())==1
 w.evaluate("()=>{const d=new Date(Date.now()+5*864e5);state.exam=d.getFullYear()+'-'+String(d.getMonth()+1).padStart(2,'0')+'-'+String(d.getDate()).padStart(2,'0');save();TestWhy.act('tw:open:sample-1')}");assert not L()
 # Close to the exam: the reason can be seen, the new similar question is not asked.
 t.evaluate("()=>{const d=new Date(Date.now()+2*864e5);state.exam=d.getFullYear()+'-'+String(d.getMonth()+1).padStart(2,'0')+'-'+String(d.getDate()).padStart(2,'0');save();TestWhy.act('tw:open:sample-1');TestWhy.act('tw:pick:3')}")
 assert t.locator('[data-act="tw:go"]').count()==0 and t.locator('[data-act="tw:redo"]').count()==1;click(t,'tw:redo');click(t,'tw:check');click(t,'tw:again')
 q=dict(SAMPLE['tests'][0]['questions'][0]);q.pop('more');walk(t,q,see);click(t,'tw:close')
 # Reset clears the marks and keeps the file, as with other material.
 t.evaluate("()=>{const b=document.createElement('button');b.dataset.act='reset';document.body.append(b);b.click();b.remove()}");assert t.evaluate("Object.keys(state.whyMarks).length===0&&state.whyTests['sample-1'].rev===2")
 for w,h in SIZES[1:]:
  s=device(w,h);give(s,SAMPLE);s.evaluate("TestWhy.act('tw:open:sample-1')");click(s,'tw:pick:0');click(s,'tw:pick:1');click(s,'tw:go')
  def see2(name):
   r=s.evaluate(FIT);assert not r,(w,h,name,r)
  for i in (0,1):walk(s,SAMPLE['tests'][0]['questions'][i],see2)
 assert not err,err;b.close()
print('PASS テストのなぜ: refused files, no code from a file, shut before its time, only the picked ones, one screen each at 5 sizes, another scene two a day, two devices, last days, solved alone on another day, reset')
