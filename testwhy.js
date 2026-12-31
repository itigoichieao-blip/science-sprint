'use strict';
/* v5.2 — 「テストのなぜ」. The app holds only the frame: no question, answer or explanation is in this file.
   A family reads one file into the device after a test. The learner picks the numbers that went wrong and sees, one screen at a time:
   guess -> moving figure -> say it -> reason -> summary -> a similar question.
   From the next day on, the question itself is solved again without help. Solved on another day = 「克服」, checked again 3 and 7 days later.
   The file is data only. Figures are lists of numbers and short text; nothing in the file is ever run as code or used as HTML.
   A test may also hold questions in another scene (later). One appears 2 days after the reason of a picked question was seen, at most 2 a day, until it is solved once.
   Kept in state.whyTests (files) and state.whyMarks (picked, seen). */
window.TestWhy=(()=>{
const FORMAT='sprint-testwhy',SUBJECT=['japanese','math','science'],ID=/^[A-Za-z0-9_-]{1,40}$/,COLOR=['ink','sub','blue','orange','red','green','purple','yellow'];
const own=(o,k)=>Object.prototype.hasOwnProperty.call(o,k);
const html=s=>String(s??'').replace(/[&<>"']/g,c=>'&#'+c.charCodeAt()+';');
// ---- checking a file. Every message says where it is wrong, never what is written there.
function check(file){
 let at='ファイル';const bad=why=>{throw Error('「テストのなぜ」のファイルが正しくありません（'+at+'：'+why+'）')};
 const obj=(v,n)=>v&&typeof v==='object'&&!Array.isArray(v)?v:bad(n),str=(v,max,n,need=true)=>v==null&&!need?'':typeof v==='string'&&(v.trim()||!need)&&[...v].length<=max?v:bad(n+'（'+max+'字まで）');
 const list=(v,lo,hi,n)=>Array.isArray(v)&&v.length>=lo&&v.length<=hi?v:bad(n+'（'+lo+'〜'+hi+'こ）'),num=(v,n)=>Number.isFinite(v)&&Math.abs(v)<=1e5?v:bad(n);
 const choice=(p,n)=>{obj(p,n);str(p.q,130,n+'の問い');const o=list(p.opts,2,4,n+'の選択肢');o.forEach(x=>str(x,44,n+'の選択肢'));if(new Set(o).size!==o.length)bad(n+'に同じ選択肢');if(!Number.isInteger(p.ans)||p.ans<0||p.ans>=o.length)bad(n+'の答えの番号')};
 function figure(f,steps,n){
  obj(f,n);const each=(v,one)=>Array.isArray(v)?list(v,steps,steps,n+'の場面の数').forEach(one):one(v);
  if(f.type==='draw'){
   if(!(f.w>=100&&f.w<=800&&f.h>=60&&f.h<=800))bad(n+'の大きさ');
   list(f.marks,1,140,n+'の部品').forEach((m,i)=>{
    const w=n+'の部品'+(i+1);obj(m,w);if(!own(MARKS,m.k))bad(w+'の種類');if(m.c!==undefined&&!COLOR.includes(m.c))bad(w+'の色');
    for(const k of MARKS[m.k][0].concat(['on','lw','size','digits','open'].filter(k=>m[k]!==undefined)))each(m[k],v=>num(v,w+'の'+k));
    if(m.k==='poly')list(m.pts,2,80,w+'の点').forEach(p=>list(p,2,2,w+'の点').forEach(v=>each(v,x=>num(x,w+'の点'))));
     if(m.k==='frac'){each(m.n,x=>str(x,8,w,false));each(m.d,x=>str(x,8,w,false))}
   if(m.k==='text')m.v===undefined?each(m.s,s=>str(s,44,w+'の字',false)):(each(m.v,x=>num(x,w+'の数')),str(m.pre,20,w,false),str(m.post,20,w,false));
   });
  }else if(f.type==='table'){
   const c=list(f.rows,1,14,n+'の行')[0]?.length;f.rows.forEach(r=>{list(r,1,10,n+'の列');if(r.length!==c)bad(n+'の列の数');r.forEach(v=>each(v,s=>str(String(s),60,n+'のます',false)))});
   if(f.hl!==undefined)list(f.hl,steps,steps,n+'の色の場面').forEach(s=>list(s,0,140,n+'の色').forEach(p=>{if(!Array.isArray(p)||!f.rows[p[0]]||f.rows[p[0]][p[1]]===undefined)bad(n+'の色の場所')}));
  }else if(f.type==='text')list(f.parts,1,40,n+'の文').forEach(p=>{obj(p,n);str(p.s,320,n+'の文');if(p.c!==undefined&&!COLOR.includes(p.c))bad(n+'の色');if(p.on!==undefined)each(p.on,v=>num(v,n+'の線'))});
  else bad(n+'の種類');
 }
 obj(file,'中身');if(file.format!==FORMAT)bad('種類');if(file.v!==1)bad('この版では読めません。アプリを新しくしてください');
 const ids=new Set();
 list(file.tests,1,12,'テスト').forEach((t,i)=>{
  at='テスト'+(i+1);obj(t,'中身');if(!ID.test(t.id)||ids.has(t.id))bad('番号');ids.add(t.id);if(!Number.isInteger(t.rev)||t.rev<1)bad('版');str(t.title,40,'題名');if(!SUBJECT.includes(t.subject))bad('教科');
  if(t.from!==undefined&&!Number.isFinite(Date.parse(t.from)))bad('開く日時');const nos=new Set();
  list(t.questions,1,60,'問い').forEach((q,j)=>{
   at='テスト'+(i+1)+'の'+(j+1)+'問目';obj(q,'中身');str(q.no,12,'問題番号');if(nos.has(q.no))bad('同じ問題番号');nos.add(q.no);
   if(q.task!==undefined)str(q.task,520,'解き直しの問題文');choice(q,'予想');const n=list(q.steps,2,9,'場面').length;q.steps.forEach(s=>{obj(s,'場面');str(s.t,24,'場面の題');str(s.n,130,'場面の説明')});if(q.at!==undefined&&!(Number.isInteger(q.at)&&q.at>=0&&q.at<n))bad('理由の時の場面');
   figure(q.fig,n,'図');str(q.say,150,'言ってみる');str(q.why,300,'理由');str(q.tip,150,'注意',false);
   obj(q.sum,'まとめ');str(q.sum.first,110,'最初に見る所');list(q.sum.eq,1,6,'式').forEach(s=>str(s,80,'式'));str(q.sum.ans,220,'答え');
   if(q.more!==undefined){const m=obj(q.more,'似た問い');str(m.story,330,'似た問いの文');list(m.parts,1,3,'似た問い').forEach(p=>choice(p,'似た問い'));if(m.fig!==undefined)figure(m.fig,1,'似た問いの図');str(m.look,150,'似た問いのヒント');str(m.why,300,'似た問いの理由')}
  });
  if(t.rest!==undefined)list(t.rest,1,40,'休む日').forEach(d=>/^\d{4}-\d\d-\d\d$/.test(d)||bad('休む日'));
  if(t.later!==undefined){const seen=new Set();list(t.later,1,30,'場面のちがう問い').forEach((l,j)=>{
   at='テスト'+(i+1)+'の場面のちがう問い'+(j+1);obj(l,'中身');if(!ID.test(l.id)||seen.has(l.id))bad('番号');seen.add(l.id);list(l.from,1,8,'元の問題').forEach(n=>{if(!nos.has(n))bad('元の問題の番号')});
   str(l.title,24,'題名');str(l.q,340,'問題文');if(l.fig!==undefined)figure(l.fig,1,'図');str(l.ans,120,'答え');str(l.look,80,'最初に見る所');list(l.steps,1,6,'考える順').forEach(x=>str(x,110,'考える順'));str(l.slip,90,'注意');str(l.say,60,'理由の言葉')})}
 });
 return file;
}
// ---- figures
const A=v=>Array.isArray(v)?v:null,val=(x,v)=>{const a=A(x);if(!a)return x;const i=Math.min(a.length-1,Math.floor(v)),t=v-i;return t&&i+1<a.length?a[i]+(a[i+1]-a[i])*t:a[i]},pick=(x,v)=>A(x)?x[Math.round(v)]:x;
const r2=x=>Math.round(x*100)/100,paint=m=>'class="'+(m.fill?'tf-':'ts-')+(m.c||'ink')+'"'+(m.fill?'':' stroke-width="'+r2(m.lw||3)+'"')+(m.dash?' stroke-dasharray="6 5"':'')+(m.soft?' fill-opacity=".35"':'');
const MARKS={
 line:[['x1','y1','x2','y2'],(m,g)=>'<path d="M'+g('x1')+' '+g('y1')+'L'+g('x2')+' '+g('y2')+'" '+paint(m)+'/>'],
 arrow:[['x1','y1','x2','y2'],(m,g)=>{const a=g('x1'),b=g('y1'),c=g('x2'),d=g('y2');if(Math.hypot(c-a,d-b)<4)return '';const q=Math.atan2(d-b,c-a),h=s=>r2(c-12*Math.cos(q+s))+' '+r2(d-12*Math.sin(q+s));return '<path d="M'+a+' '+b+'L'+c+' '+d+'M'+h(.5)+'L'+c+' '+d+'L'+h(-.5)+'" '+paint(m)+'/>'}],
 rect:[['x','y','w','h'],(m,g)=>'<rect x="'+g('x')+'" y="'+g('y')+'" width="'+Math.max(0,g('w'))+'" height="'+Math.max(0,g('h'))+'" '+paint(m)+'/>'],
 dot:[['x','y','r'],(m,g)=>'<circle cx="'+g('x')+'" cy="'+g('y')+'" r="'+Math.max(0,g('r'))+'" '+paint(m)+'/>'],
 // Angles in degrees: 0 is right, 90 is up.
 arc:[['x','y','r','a0','a1'],(m,g)=>{const x=g('x'),y=g('y'),r=Math.max(0,g('r')),a=g('a0'),b=g('a1'),n=Math.max(2,Math.ceil(Math.abs(b-a)/6)),p=[];for(let i=0;i<=n;i++){const t=(a+(b-a)*i/n)*Math.PI/180;p.push(r2(x+r*Math.cos(t))+' '+r2(y-r*Math.sin(t)))}return '<path d="M'+(m.fill||m.pie?x+' '+y+'L':'')+p.join('L')+(m.fill||m.pie?'Z':'')+'" '+paint(m)+'/>'}],
 poly:[[],(m,g,v)=>'<path d="M'+m.pts.map(p=>r2(val(p[0],v))+' '+r2(val(p[1],v))).join('L')+(m.open?'':'Z')+'" '+paint(m)+'/>'],
 // A fraction written the way it is in school: n over d. y is the height of the bar.
 frac:[['x','y'],(m,g,v)=>{const n=pick(m.n,v),d=pick(m.d,v),z=m.size||17,x=g('x'),y=g('y'),w=Math.max(...[n,d].map(s=>[...s].length))*z*.62+6,t=(s,k)=>'<text x="'+x+'" y="'+r2(y+k)+'" font-size="'+z+'" text-anchor="middle"'+(m.bold?' font-weight="700"':'')+' class="tt-'+(m.c||'ink')+'">'+html(s)+'</text>';return n?t(n,-z*.3)+'<path d="M'+r2(x-w/2)+' '+y+'H'+r2(x+w/2)+'" class="ts-'+(m.c||'ink')+'" stroke-width="1.8"/>'+t(d,z*1.02):''}],
 text:[['x','y'],(m,g,v)=>{const s=m.v===undefined?pick(m.s,v):(m.pre||'')+val(m.v,v).toFixed(m.digits||0)+(m.post||'');return s?'<text x="'+g('x')+'" y="'+g('y')+'" font-size="'+(m.size||17)+'" text-anchor="'+(m.align==='left'?'start':m.align==='right'?'end':'middle')+'"'+(m.bold?' font-weight="700"':'')+' class="tt-'+(m.c||'ink')+'">'+html(s)+'</text>':''}]
};
// on: 0 or 1 in each scene (fades between). after: only with the reason, after the learner has said it.
function marks(f,v,done){return f.marks.map(m=>{if(m.after&&!done)return '';const on=m.on===undefined?1:val(m.on,v);if(on<.02)return '';const s=MARKS[m.k][1](m,k=>r2(val(m[k],v)),v);return on<1?'<g opacity="'+r2(on)+'">'+s+'</g>':s}).join('')}
function table(f,v){const i=Math.round(v),hot=new Set((f.hl?.[i]||[]).map(p=>p.join()));return '<div class="tw-fig"><table>'+f.rows.map((r,y)=>'<tr>'+r.map((c,x)=>{const t=y&&x||f.plain?'td':'th';return '<'+t+(hot.has(y+','+x)?' class="tw-hot"':'')+'>'+html(pick(c,i))+'</'+t+'>'}).join('')+'</tr>').join('')+'</table></div>'}
function text(f,v){const i=Math.round(v);return '<div class="tw-fig tw-read">'+f.parts.map(p=>p.on!==undefined&&pick(p.on,i)?'<mark class="tm-'+(p.c||'orange')+'">'+html(p.s)+'</mark>':html(p.s)).join('')+'</div>'}
const still=f=>f.type==='draw'?'<svg viewBox="0 0 '+f.w+' '+f.h+'" role="img" aria-label="図">'+marks(f,0,false)+'</svg>':(f.type==='table'?table:text)(f,0);
// ---- the same shape as the built-in units of WhyKit
function mixed(p){const o=p.opts.map((s,i)=>[s,i]);for(let i=o.length-1;i>0;i--){const j=Math.random()*(i+1)|0;[o[i],o[j]]=[o[j],o[i]]}return {q:p.q,opts:o.map(x=>x[0]),ans:o.findIndex(x=>x[1]===p.ans)}}
function unit(q){
 const f=q.fig,g=mixed(q),u={...g,cont:f.type==='draw',steps:q.steps.map(s=>s.t),note:q.steps.map(s=>s.n),see:q.steps.map((_,i)=>i),say:q.say,why:q.why,tip:q.tip||''};
 if(q.at!==undefined)u.at=q.at;
 if(f.type==='draw')Object.assign(u,{x:0,w:f.w,h:f.h,draw:(v,done)=>marks(f,v,done)});else u.html=v=>(f.type==='table'?table:text)(f,v);
 return u;
}
const again=m=>({story:m.story,parts:m.parts.map(mixed),look:m.look,why:m.why,...(m.fig?{pic:still(m.fig)}:{})});

// ---- records
const good=new Map();
const valid=t=>{let k=good.get(t);if(k===undefined){try{check({format:FORMAT,v:1,tests:[t]});k=true}catch{k=false}good.set(t,k)}return k};
const box=v=>v&&typeof v==='object'&&!Array.isArray(v)?v:{};
const tests=()=>Object.values(box(state.whyTests)).filter(valid).sort((a,b)=>a.title<b.title?-1:1),markOf=(t,no)=>box(box(state.whyMarks)[t.id+'|'+no]);
const shut=t=>t.from!==undefined&&Date.parse(t.from)>Date.now();
// log: [time, 1 solved alone | 0 looked at the reason, or not yet]. Everything shown is counted from it.
const REST=[1,3,7],logOf=(t,no)=>{const l=markOf(t,no).log;return Array.isArray(l)?l:[]};
const solved=l=>{let n=0;for(let i=l.length-1;i>=0&&l[i][1]===1;i--)n++;return n};
function stateOf(t,no){const m=markOf(t,no),l=logOf(t,no),n=solved(l);if(!m.pick)return '';if(!l.length)return 'new';const next=n>=REST.length?Infinity:offset(l.at(-1)[0],REST[n]);return next<=Date.now()?'due':n?'won':'wait'}
// The questions in another scene that can be solved now: two a day over all tests, none close to the exam, none on a day the file names as a rest.
const LATER=2,today=l=>l.length>0&&l.at(-1)[0]>=midnight(Date.now()),seenOn=(t,no)=>markOf(t,no).pick&&logOf(t,no).length?offset(logOf(t,no)[0][0],2):Infinity;
const laterUsed=()=>tests().reduce((s,t)=>s+(t.later||[]).filter(l=>today(logOf(t,'+'+l.id))).length,0);
const resting=t=>(t.rest||[]).some(d=>Date.parse(d+'T00:00:00')===midnight(Date.now())),laterOf=t=>lastDays()||resting(t)?[]:(t.later||[]).filter(l=>{const g=logOf(t,'+'+l.id);return !solved(g)&&!today(g)&&l.from.some(no=>seenOn(t,no)<=Date.now())}).slice(0,Math.max(0,LATER-laterUsed()));
const won=(t,no)=>markOf(t,no).pick===true&&solved(logOf(t,no))>0;
function put(t,no,change,event){const old=state.whyMarks,now=Date.now(),l=logOf(t,no);state.whyMarks={...box(old),[t.id+'|'+no]:{...markOf(t,no),...change,at:now,...(event===undefined?{}:{log:[...l,[now,event]].slice(-40)})}};if(save())return true;state.whyMarks=old;return false}
// Two devices: the newer version of a file, the later mark of each question, and every day's result from both.
const logs=m=>(Array.isArray(m?.log)?m.log:[]).filter(e=>Array.isArray(e)&&Number.isFinite(e[0])&&(e[1]===0||e[1]===1));
function merge(mine,other,out){
 const A=box(mine.whyTests),B=box(other.whyTests),T={...A};for(const [id,t] of Object.entries(B))if(valid(t)&&t.id===id&&!(own(A,id)&&A[id]?.rev>=t.rev))T[id]=t;if(Object.keys(T).length)out.whyTests=T;
 const M={...box(mine.whyMarks)};for(const [k,m] of Object.entries(box(other.whyMarks))){if(k.length>60||!Number.isFinite(m?.at))continue;const a=own(M,k)?M[k]:null,b=a?.at>=m.at?a:m,all=[...logs(a)];for(const e of logs(m))if(!all.some(x=>x[0]===e[0]))all.push([e[0],e[1]]);all.sort((x,y)=>x[0]-y[0]);M[k]={at:b.at,pick:b.pick===true,...(typeof b.ok==='boolean'?{ok:b.ok}:{}),...(all.length?{log:all.slice(-40)}:{})};if(a&&JSON.stringify(Object.entries(a).sort())===JSON.stringify(Object.entries(M[k]).sort()))M[k]=a}
 if(Object.keys(M).length)out.whyMarks=M;
}
function read(file){
 check(file);const old=state.whyTests,have=box(old),T={...have},add=file.tests.filter(t=>!(own(have,t.id)&&have[t.id].rev>=t.rev));
 if(!add.length)return toast('もう読みこんであります');
 if(!confirm('「テストのなぜ」を読みこみます。\n'+add.map(t=>t.title+'（'+t.questions.length+'問）').join('\n')+'\nテストが終わってから読みこんでください。答えが入っています。'))return;
 for(const t of add)T[t.id]=t;state.whyTests=T;if(!save()){state.whyTests=old;return}
 page='whyTests';render();toast('読みこみました');
}

// ---- pages
let now=null,run=null,off=null;
const opened=()=>now&&tests().find(t=>t.id===now&&!shut(t)),picked=t=>t.questions.filter(q=>markOf(t,q.no).pick),of=(t,k)=>t.questions.filter(q=>stateOf(t,q.no)===k);
// Close to the exam nothing is started for the first time. What was seen before is only checked.
const left=t=>lastDays()?[]:of(t,'new'),wins=t=>picked(t).filter(q=>won(t,q.no)).length,todo=()=>tests().filter(t=>!shut(t)).reduce((s,t)=>s+left(t).length+of(t,'due').length,0)+Math.min(LATER,tests().filter(t=>!shut(t)).reduce((s,t)=>s+laterOf(t).length,0));
const tile=()=>tests().length?'<button class="tile" data-act="tw:list"><span class="symbol">'+icon('review')+'</span><span><b>テストのなぜ</b><small>まちがえた問題を、解ける問題にする</small></span><span class="count">'+(todo()||'')+'</span></button>':'';
// For the analysis page: what could not be solved in the test and was solved alone on a later day.
function report(){const ts=tests().filter(t=>picked(t).length);if(!ts.length)return '';const n=ts.reduce((s,t)=>s+picked(t).length,0),w=ts.reduce((s,t)=>s+wins(t),0);
 return '<section class="panel stack"><h2>解けなかった問題が、解けた</h2><p class="tw-big"><b>'+w+'</b> / '+n+'問</p>'+bar(100*w/n)+ts.map(t=>'<p><b>'+html(t.title)+'</b>　'+(picked(t).filter(q=>won(t,q.no)).map(q=>html(q.no)).join('、')||'これから')+'</p>').join('')+'<small>「なぜ」を見た後、別の日に1人で解けた問題を数えています。</small></section>'}
function listPage(){
 return back('nav:review','テストのなぜ')+(tests().map(t=>{const p=picked(t).length,l=left(t).length,u=of(t,'due').length,x=laterOf(t).length,s=shut(t),d=new Date(t.from);
  return '<button class="tile line" data-act="tw:open:'+html(t.id)+'"'+(s?' disabled':'')+'><span><b>'+html(t.title)+'</b><small>'+(s?'テストの後に開きます（'+(d.getMonth()+1)+'月'+d.getDate()+'日 '+d.getHours()+':'+String(d.getMinutes()).padStart(2,'0')+'から）':!p?'まちがえた問題をえらぶ':'克服 '+wins(t)+' / '+p+'問'+(l?'・「なぜ」を見る '+l+'問':'')+(u?'・今日の解き直し '+u+'問':'')+(x?'・場面のちがう問い '+x+'問':''))+'</small></span><span class="arrow">›</span></button>'}).join('')||'<p>まだ、テストが読みこまれていません。</p>');
}
const SHOW={new:'なぜ？',due:'解き直し',wait:'また明日',won:'克服'};
function pickPage(){
 const t=opened();if(!t)return listPage();const p=picked(t),l=left(t),u=of(t,'due'),x=laterOf(t);
 return back('tw:list',t.title)+'<section class="panel stack"><h2>'+(p.length?'克服 '+wins(t)+' / '+p.length+'問':'まちがえた問題は？')+'</h2>'+(p.length?bar(100*wins(t)/p.length):'')+'<div class="tw-nos">'+t.questions.map((q,i)=>{const s=stateOf(t,q.no);return '<button data-act="tw:pick:'+i+'" class="'+(won(t,q.no)?'tw-won':'')+'" aria-pressed="'+Boolean(s)+'"><b>'+html(q.no)+'</b>'+(s?'<small>'+(s==='new'&&lastDays()?'':SHOW[s])+'</small>':'')+'</button>'}).join('')+'</div><small>番号をおすと、えらんだり、はずしたりできます。</small>'+
  (u.length?btn('今日の解き直し（'+u.length+'問）','tw:redo'):'')+(l.length?btn('「なぜ」を見る（'+l.length+'問）','tw:go',u.length?'secondary':'primary'):'')+
  (x.length?btn('場面のちがう問い（'+x.length+'問）','tw:later',u.length||l.length?'secondary':'primary'):'')+
  (!u.length&&!l.length?btn(!p.length?'問題の番号をおす':'「なぜ」を、もう一度見る','tw:look','secondary',!p.some(q=>logOf(t,q.no).length)):'')+'</section>';
}
function go(kind){const t=opened();if(!t)return;if(kind==='later'){const q=laterOf(t).map(l=>l.id);if(!q.length)return;run={t,q,i:0,later:true,step:'ask',res:[]};page='whyRun';return render()}const q=(kind==='redo'?of(t,'due'):kind==='go'?left(t):picked(t).filter(q=>logOf(t,q.no).length)).map(q=>q.no);if(!q.length)return;run={t,q,i:0,redo:kind==='redo',step:kind==='redo'?'ask':'why',res:[]};page='whyRun';render()}
const cur=()=>run.later?run.t.later.find(l=>l.id===run.q[run.i]):run.t.questions.find(q=>q.no===run.q[run.i]);
const sumPanel=(s=cur().sum)=>{return '<section class="panel tw-sum'+(run.later?' tw-dense':'')+(run.later&&s.eq.join('').length+s.ans.length>170?' tw-tight':'')+'"><small>最初に見る所</small><p><b>'+html(s.first)+'</b></p><small>考える順</small><ol>'+s.eq.map(x=>'<li>'+html(x)+'</li>').join('')+'</ol><small>答え</small><p class="tw-ans'+([...s.ans].length>70?' tw-long tw-xl':[...s.ans].length>26?' tw-long':'')+'"><b>'+html(s.ans)+'</b></p></section>'};
function runPage(){
 const head='<div class="lesson-top">'+btn('✕','tw:close','plain x')+'<span class="lesson-count grow">'+(run.step==='end'?html(run.t.title):run.later?html(cur().title):html(cur().no)+'　'+({ask:'解き直し',check:'答え合わせ',why:'なぜ？',sum:'まとめ',more:'似た問い'})[run.step])+'</span>'+(run.step==='end'?'':'<span class="lesson-count">'+(run.i+1)+' / '+run.q.length+'</span>')+'</div>';
 if(run.later&&run.step!=='end'){const l=cur();
  if(run.step==='ask')return lessonFrame(head,'<section class="panel tw-sum tw-other'+(l.q.length>170||l.fig?' tw-dense':'')+(l.q.length>280?' tw-tight':'')+'"><p class="tw-task">'+html(l.q)+'</p>'+(l.fig?still(l.fig):'')+'</section>',btn('紙で解いた。答えを見る','tw:check'));
  if(run.step==='check')return lessonFrame(head,sumPanel({first:l.look,eq:l.steps,ans:l.ans}),btn('理由を、声に出して言った','tw:judge'));
  return lessonFrame(head,'<section class="panel tw-sum"><small>理由の言葉（れい）</small><p><b>'+html(l.say)+'</b></p><small>まちがえやすい所</small><p>'+html(l.slip)+'</p><small>答えが合い、理由も言えたら「できた」です。</small></section>',btn('まだ、あやしい','tw:notyet','secondary')+btn('答えも理由も、できた','tw:won'))}
 if(run.step==='ask')return lessonFrame(head,'<section class="panel tw-sum"><small>1人で、もう一度</small><p class="tw-task'+((cur().task||'').length>170?' tw-long':'')+'">'+html(cur().task||'問題用紙の '+cur().no+' を、もう一度解こう。')+'</p></section>',btn('紙で解いた。答えを見る','tw:check'));
 if(run.step==='check')return lessonFrame(head,sumPanel(),btn('まだ、あやしい','tw:again','secondary')+btn('1人で解けた','tw:won'));
 if(run.step==='sum'){return lessonFrame(head,sumPanel(),btn(hasMore()?'似た問いで、たしかめる':'つぎへ','tw:more'))}
 if(run.step==='end'){const tried=run.res.filter(r=>r.ok!==undefined),miss=tried.filter(r=>!r.ok),w=run.res.filter(r=>r.won).map(r=>html(r.no));
  if(run.later)return lessonFrame(head,'<section class="panel tw-end"><h2>'+(w.length?'場面がちがっても、解けた':'ちがう場面で、たしかめた')+'</h2>'+(w.length?'<p class="tw-big"><b>'+w.join('、')+'</b></p>':'')+(run.q.length>w.length?'<p>あやしい所は、また明日。</p>':'')+'</section>',btn('おわる','tw:close'));
  return lessonFrame(head,'<section class="panel tw-end">'+(run.redo?(w.length?'<h2>解けなかった '+w.length+'問が、1人で解けた</h2><p class="tw-big"><b>'+w.join('、')+'</b></p>':'<h2>「なぜ」を、もう一度たしかめた</h2>')+(run.q.length>w.length?'<p>あやしい所は、また明日。</p>':''):'<h2>'+run.q.length+'問の「なぜ」を、たしかめた</h2>'+(tried.length?'<p>似た問いを、1回目で <b>'+tried.filter(r=>r.ok).length+' / '+tried.length+'問</b></p>':'')+(miss.length?'<p>もう一度見る所：<b>'+miss.map(r=>html(r.no)).join('、')+'</b></p>':'')+'<p>明日から、1人で解き直せます。別の日に解けたら「克服」です。</p>')+'</section>',(!run.redo&&miss.length?btn('もう一度見る','tw:retry','secondary'):'')+btn('おわる','tw:close'))}
 return lessonFrame(head,'<div id="twHost"></div>','','has-kit');
}
// Close to the exam nothing new is asked; the explanation of a test already taken can still be opened.
const hasMore=()=>Boolean(cur().more)&&!lastDays();
function step(s){run.step=s;render()}
function forth(){if(run.i+1<run.q.length){run.i++;run.step=run.redo||run.later?'ask':'why'}else run.step='end';render()}
// Looking again at a question that is already won changes nothing.
function done(ok){const no=cur().no;won(run.t,no)&&!run.back?0:put(run.t,no,{pick:true,...(ok===undefined?{}:{ok})},0);run.back=false;run.res.push({no,ok});forth()}
function win(){const l=run.later&&cur(),no=l?'+'+l.id:cur().no;if(!put(run.t,no,{pick:true},1))return render();run.res.push({no:l?l.title:no,won:true});FX('burst',{x:innerWidth/2,y:innerHeight*.4,combo:3,calm:calm()});forth()}
function mount(){off?.();off=null;const h=document.querySelector('#twHost');if(!h||!run)return;
 off=run.step==='more'?KIT.case(h,{id:'test',data:again(cur().more),onDone:r=>done(r.ok)}):KIT.why(h,{id:'test',spec:unit(cur()),onDone:()=>step('sum')});
}
function act(a){
 const [,what,arg]=a.split(':');
 if(what==='list'){page='whyTests'}
 else if(what==='open'){now=arg;page='whyPick'}
 else if(what==='pick'){const t=opened(),q=t?.questions[Number(arg)];if(!q)return;const m=markOf(t,q.no);put(t,q.no,{pick:!m.pick})}
 else if(['go','redo','look','later'].includes(what))return go(what);
 else if(what==='check'&&run)return step('check');
 else if(what==='judge'&&run?.later)return step('judge');
 else if(what==='notyet'&&run?.step==='judge'){put(run.t,'+'+cur().id,{pick:true},0);run.res.push({no:cur().title});return forth()}
 else if(what==='won'&&run&&run.step===(run.later?'judge':'check'))return win();
 else if(what==='again'&&run?.step==='check'){run.back=true;return step('why')}
 else if(what==='more')return hasMore()?step('more'):done();
 else if(what==='retry'){run={t:run.t,redo:false,q:run.res.filter(r=>r.ok===false).map(r=>r.no),i:0,step:'why',res:[]}}
 else if(what==='close'){run=null;page='whyPick'}
 const y=main.scrollTop;render();if(what==='pick'){main.scrollTop=y;main.querySelector('[data-act="'+a+'"]')?.focus({preventScroll:true})}
}
return {FORMAT,check,read,merge,tile,report,act,mount,drop(){off?.();off=null},running:()=>Boolean(run),pages:{whyTests:listPage,whyPick:pickPage,whyRun:runPage},unit,again};
})();
