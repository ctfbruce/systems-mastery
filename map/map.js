const $ = q=>document.querySelector(q);
const app=$('#app'), modal=$('#modal'), tip=$('#tip');
const ids=Object.keys(nodes), codes=Object.keys(lanes);
const count=list=>list.reduce((n,id)=>n+nodes[id].skills.length,0);
const total=count(ids);
const suits={C:'M7 5L2 12l5 7m10-14 5 7-5 7m-3-16-4 18',L:'M3 5h18v14H3zM7 9l3 3-3 3m6 0h4',H:'M5 5h14v14H5zM9 9h6v6H9zM9 2v3m6-3v3m-6 14v3m6-3v3M2 9h3m-3 6h3m14-6h3m-3 6h3',A:'M10 2h4v5h-4zM2 17h5v5H2zm15 0h5v5h-5zM12 7v5H4.5v5m7.5-5h7.5v5',S:'M2 17h4V7h6v10h6V7h4'};
const icon=k=>'<span class="badge"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="'+suits[k]+'"/></svg></span>';
const esc=v=>String(v).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
function rich(text){
 return esc(text).replace(/\[([^\]]+)\]\((https:\/\/[^\s)]+)\)/g,'<a href="$2" target="_blank" rel="noopener noreferrer">$1</a>').replace(/`([^`]+)`/g,'<code>$1</code>');
}
const key='systems-mastery-map-v1', intervals=[1,3,7,21,60];
const day=()=>{const d=new Date();return Date.UTC(d.getFullYear(),d.getMonth(),d.getDate())/86400000;};
let saved={}, local=true;
try{saved=JSON.parse(localStorage.getItem(key)||'{}')||{};}catch{local=false;}
const hosted=location.protocol==='http:' && window.parent!==window;
const paths=hosted?[...codes,'P']:codes;
let cpu;
function cpuCards(){
 const levels=cpu?.levels||[],passed=new Set(cpu?.passed);
 const status=levels.length?levels.filter(l=>passed.has(l.id)).length+' of '+levels.length+' levels passed':
  cpu?'Course files unavailable':'64-bit RISC-V';
 let html='<a class="card cap" target="_parent" href="/#cpu">'+icon('P')+'<span><strong>CPU course</strong><small>'+status+'</small></span><span class="chev">›</span></a>';
 if(!levels.length)return html;
 html+='<div class="stem"></div><div class="card stack"><a class="groupname" target="_parent" href="/#cpu"><h3>64-bit RISC-V</h3><small>↗</small></a>';
 const signal=window.parent.cpuMap?.signal;
 if(signal)html+='<div class="cpuKey">'+['ready','prep','later','passed'].map(s=>signal(s)).join('')+'</div>';
 for(const group of new Set(levels.map(l=>l.group))){
  const list=levels.filter(l=>l.group===group);
  const href=l=>' target="_parent" href="/#cpu/'+esc(l.first.target)+'"';
  html+='<div class="miniline"><a class="titlebtn"'+href(list.find(l=>!passed.has(l.id))||list[0])+'>'+esc(group)+'</a><div class="mini">';
  for(const l of list){
   const cue=window.parent.cpuReadiness?.(l,cpu.passed);
   const state=passed.has(l.id)?'done':cue?.state||'available';
   const title='Level '+l.id+' · '+l.title;
   const reason=cue?cue.label+' · '+cue.note:'';
   const mark=cue&&signal?signal(cue.state,l.id):esc(l.id);
   html+='<a class="dot '+state+'"'+href(l)+' data-cpu="'+esc(l.id)+'" data-tip="'+esc(title+'\n'+reason)+'" aria-label="'+esc(title+'. '+reason)+'">'+mark+'</a>';
  }
  html+='</div></div>';
 }
 return html+'</div>';
}
if(hosted){
 suits.P='M3 6h18v12H3zM7 10h4v4H7zM15 10h2m-2 4h2M7 3v3m5-3v3m5-3v3M7 18v3m5-3v3m5-3v3';
 // CPU levels use the course's quick checks, separate from skill self-assessments.
 fetch('/api/cpu').then(r=>r.json()).then(index=>{
  cpu=index;
  const column=$('#cpuPath');
  if(column)column.innerHTML=cpuCards();
 }).catch(()=>{}); // The course link still works if the optional outline is offline.
 document.body.classList.add('hosted');
 $('.brand').outerHTML='<a class="brand" href="/#library" target="_parent">Lecture shelf</a>';
 document.querySelector('#backup').hidden=true;
 saved=window.parent.mapEvidence || {};
 // Touch has no hover. Show the same explanation and links as the editor.
 app.addEventListener('click',e=>{
  const el=e.target.closest('[data-cpu]');
  if(!el||!window.parent.cpuMap||!(e.pointerType==='touch'||e.sourceCapabilities?.firesTouchEvents))return;
  e.preventDefault();
  tip.hidden=true;
  window.parent.cpuMap.preview(cpu.levels.find(l=>l.id===el.dataset.cpu),cpu);
 });
}
const practice=hosted?window.parent.courseTasks||[]:[];
// A lesson can revisit a practised skill. The course plan chooses the star,
// while the learner's own marks continue to drive review.
const recommendation=hosted?window.parent.nextLesson:null;
const star='<svg class="nextStar" width="22" height="22" viewBox="0 0 24 24" aria-hidden="true"><path d="m12 2 3.02 6.22L22 9.23l-5 4.92 1.2 6.85-6.2-3.26L5.8 21 7 14.15 2 9.23l6.98-1.01Z"/></svg>';
document.querySelector('#export').onclick=()=>{
 const a=document.createElement('a');
 a.href=URL.createObjectURL(new Blob([JSON.stringify(saved)],{type:'application/json'}));
 a.download='systems-mastery-marks.json';
 a.click();
 setTimeout(()=>URL.revokeObjectURL(a.href),500);
};
const flat=ids.flatMap(id=>nodes[id].skills.map((s,i)=>({id,n:i+1,title:s[0],key:id+'.'+(i+1),text:s.join(' ')})));
const itemByKey=Object.fromEntries(flat.map(s=>[s.key,s]));
// In the app a bubble fills in when its lesson passes. The offline file keeps self-assessment and review.
const course=hosted&&window.parent.courseProgress||{};
const covered=new Set(course.covered), lessons=new Set(course.skills);
// Only a skill with its own passed lesson is ticked. A covered topic shows a tick beside its title.
const practised=k=>saved[k]?.level>0||lessons.has(k);
const completed=id=>covered.has(id)||nodes[id].skills.every((_,i)=>practised(id+'.'+(i+1)));
const available=id=>nodes[id].requires.every(completed);
const due=k=>!hosted && Number.isInteger(saved[k]?.when) && saved[k].when<=day();
const pending=()=>flat.filter(s=>due(s.key)).sort((a,b)=>saved[a.key].when-saved[b.key].when);
const progress=list=>list.reduce((n,id)=>n+nodes[id].skills.filter((s,i)=>practised(id+'.'+(i+1))).length,0);
const shortNames={C:'C',L:'Linux',H:'Hardware'};
const names={overview:'Overview',...Object.fromEntries(codes.map(k=>[k,shortNames[k]||lanes[k].title]))};
let active='', dest='', lastFocus='', chosen='', next='';
function dot(id,n,clickable=false) {
 const k=id+'.'+n, state=due(k)?'wait':practised(k)?'done':available(id)?'available':'';
 const recommended=k===next;
 const label=(recommended?'Recommended next · ':'')+itemByKey[k].title+(state==='done'?' · practised':state==='wait'?' · review due':'');
 const mark=state==='done'?'✓':state==='wait'?'↻':'';
 const sign=recommended?star+(mark?'<b>'+mark+'</b>':''):mark||(clickable?'':n);
 const cls='dot '+state+(recommended?' next':'');
 return clickable?'<button class="'+cls+'" aria-label="'+esc(label)+'" data-tip="'+esc(label)+'" data-nav="'+k+'">'+sign+'</button>':'<span class="'+cls+'" aria-hidden="true">'+sign+'</span>';
}
function skillRow(key){
 return key===next?'class="skill recommended" aria-current="step"':'class="skill"';
}
function chip(id,compact=false){
 const title=esc(nodes[id].title);
 return '<button class="chip" data-l="'+id[0]+'" data-nav="'+id+'" title="'+title+'">'+(completed(id)?'✓ ':'')+id+(compact?'':' · '+title)+'</button>';
}
function overview(){
 const done=progress(ids);
 const action=recommendation?'<a class="primary" target="_parent" href="/#'+esc(recommendation.route)+'">Next lesson →</a>':
  next?'<button class="primary" data-nav="'+next+'">Next skill →</button>':'<button class="primary" data-nav="review">Review</button>';
 let html='<div class="card hub"><div class="between wrap"><div><div class="kicker">Learning map</div><h1>'+ids.length+' topics, '+paths.length+' paths</h1></div>'+action+'</div>';
 const name=next&&star+esc(next+' · '+(recommendation?.lesson||itemByKey[next].title));
 html+=recommendation&&next?'<a class="nextName" data-nav="'+next+'" target="_parent" href="/#'+esc(recommendation.route)+'">'+name+'</a>':
  next?'<button class="nextName" data-nav="'+next+'" title="Show the recommended skill">'+name+'</button>':'<p>Pick a path to see its topics. Open any '+(hosted?'bubble to read its lecture.':'skill to try it.')+'</p>';
 html+='<div class="between"><small>'+done+' of '+total+' skills practised</small><small>'+ids.filter(completed).length+' topics covered</small></div><div class="barline"><div style="width:'+done/total*100+'%"></div></div><div class="legend"><span><i class="dot available"></i> Ready</span><span><i class="dot"></i> Needs prep</span><span><i class="dot done">✓</i> Practised</span>'+(hosted?'':'<span><i class="dot wait">↻</i> Review</span>')+'</div></div>';
 const arrows=paths.map((_,i)=>{
  const x=1000*(i+.5)/paths.length;
  return '<path d="M500 0 C500 24 '+x+' 12 '+x+' 44"/><polygon points="'+(x-4)+',41 '+(x+4)+',41 '+x+',50" fill="#94a9c2"/>';
 });
 html+='<svg class="fan" viewBox="0 0 1000 50" preserveAspectRatio="none" aria-hidden="true">'+arrows.join('')+'</svg><div class="paths" style="--path-count:'+paths.length+'">';
 for(const k of codes) {
  const lane=lanes[k], list=lane.groups.flatMap(g=>g.ids);
  html+='<article data-l="'+k+'"><button class="card cap" data-nav="'+k+'">'+icon(k)+'<span><strong>'+esc(lane.title)+'</strong><small>'+list.length+' topics · '+count(list)+' skills</small></span><span class="chev">›</span></button>';
  for(const group of lane.groups){
   html+='<div class="stem"></div><div class="card stack"><button class="groupname" data-nav="'+k+'-'+group.ids[0]+'"><h3>'+esc(group.title)+'</h3><small>↗</small></button>';
   for(const id of group.ids){
    html+='<div class="miniline"><button class="titlebtn" data-nav="'+id+'"'+(completed(id)?' aria-label="'+esc(nodes[id].title)+', covered"':'')+'>'+(completed(id)?'<span class="coveredTick">✓</span> ':'')+esc(nodes[id].title)+'</button><div class="mini">'+nodes[id].skills.map((_,i)=>dot(id,i+1,true)).join('')+'</div></div>';
   }
   html+='</div>';
  }
  html+='</article>';
 }
 if(hosted)html+='<article id="cpuPath" data-l="P">'+cpuCards()+'</article>';
 return html+'</div>';
}
function laneView(k){
 const l=lanes[k], list=l.groups.flatMap(g=>g.ids);
 let html='<div data-l="'+k+'"><div class="lanehead flex">'+icon(k)+'<div><span class="mono">'+list.length+' topics · '+progress(list)+' / '+count(list)+' skills</span><h1>'+esc(l.title)+'</h1><p>'+esc(l.blurb)+'. '+(hosted?'Select a topic or skill to open its lecture.':'Select a skill for practice or a topic for prerequisites.')+'</p></div></div>';
 const track=hosted&&({C:'c',S:'sv'})[k];
 if(track) html+='<div class="courseJump"><a class="primary" href="/#steps/'+track+'" target="_parent">Open guided steps →</a><small>Start a short exercise or resume your last one.</small></div>';
 if(k==='A') html+='<div class="flex" style="margin-bottom:18px"><button class="primary" data-draw>Draw a blind problem ↗</button><small>Eight sample rounds · topic hidden until you ask</small></div>';
 html+='<div class="jump">'+l.groups.map(g=>'<a href="#'+k+'-'+g.ids[0]+'">'+esc(g.title)+'</a>').join('')+'</div>';
 for (const g of l.groups){
  html+='<section id="group-'+g.ids[0]+'" class="segment"><div class="sectionbar"><h2>'+esc(g.title)+'</h2><small>'+count(g.ids)+' skills</small></div><div class="topicgrid">';
  for(const id of g.ids){
   const t=nodes[id];
   html+='<div class="card topic"><button data-nav="'+id+'"><div class="between"><span class="mono">'+id+'</span><small>'+(completed(id)?'✓ Covered · ':'')+progress([id])+' / '+t.skills.length+' &nbsp; ↗</small></div><h3>'+esc(t.title)+'</h3><p>'+rich(t.goal)+'</p></button>';
   html+=t.skills.map((s,i)=>'<button '+skillRow(id+'.'+(i+1))+' data-nav="'+id+'.'+(i+1)+'">'+dot(id,i+1)+esc(s[0])+'<span class="chev">›</span></button>').join('');
   html+='<div class="chips"><small>'+(t.requires.length?'Needs':'Start here')+'</small>'+t.requires.map(x=>chip(x,true)).join('')+'</div></div>';
  }
  html+='</div></section>';
 }
 return html+'</div>';
}
function result(k,title,sub){
 return '<button class="result" data-l="'+k[0]+'" data-nav="'+k+'"><small>'+esc(sub)+'</small>'+esc(title)+'</button>';
}
function review(){
 const todo=pending(), practiced=flat.filter(s=>saved[s.key]).length;
 let text='<div class="lanehead"><div class="kicker">Spaced practice</div><h1>Review queue</h1><p>Recall the solution before opening the check. Practise again after 1, 3, 7, 21 and 60 days. Later reviews repeat every 60 days.</p></div><div class="card empty">';
 if(todo.length){
  text+='<h2>'+todo.length+' due</h2><p>Start with the oldest. Stop after 20 minutes and keep the rest here.</p>';
  text+=todo.map(s=>result(s.key,s.title,s.id+' · '+nodes[s.id].title)).join('');
 } else {
  text+='<h2>'+(!practiced?'Your first review starts with practice':'Nothing due today')+'</h2><p style="margin:10px 0 18px">'+(practiced?'Your next reviews will appear here.':'Open a skill, attempt its task, then record how it went. Reviews are self-assessed and saved in this browser.')+'</p><button class="primary" data-nav="'+(next||'overview')+'">'+(next?'Open next skill':'Back to map')+' →</button>';
 }
 return text+'</div>';
}
function render(page,keepPosition=false){
 const top=scrollY, target=page.split('-')[0];
 active=Object.hasOwn(lanes,target) || target==='review'&&!hosted?target:'overview';
 dest=page;
 next=hosted?(recommendation?.skill||''):flat.find(s=>available(s.id)&&!saved[s.key])?.key||flat.find(s=>!saved[s.key])?.key||'';
 $('#nav').innerHTML=Object.entries(names).map(([k,n])=>'<button aria-current="'+(k===active)+'" data-nav="'+k+'">'+esc(n)+'</button>').join('');
 if(hosted)$('#nav').insertAdjacentHTML('beforeend','<a class="cpuNav" href="/#cpu" target="_parent">CPU course</a>');
 const n=pending().length;
 $('#due').hidden=hosted;
 $('#due').textContent='Review'+(n?' · '+n:'');
 $('#due').toggleAttribute('data-count',!!n);
 app.innerHTML=active==='overview'?overview():active==='review'?review():laneView(active);
 $('#foot').textContent=hosted?'Bubbles fill in as you pass lessons. Explore every topic freely. Arrows suggest an order. A lecture warns you when it builds on one you have not finished.':
  (local?'Self-assessment is saved in this browser.':'Storage unavailable. Marks last only until this page closes.')+' Explore every topic freely. Arrows suggest an order. Open a topic to see its exact prerequisites.';
 if(keepPosition) window.scrollTo(0,top);
 else if(page.includes('-') && document.getElementById('group-'+page.split('-')[1])) document.getElementById('group-'+page.split('-')[1]).scrollIntoView();
 else window.scrollTo(0,0);
}
function heading(title,eyebrow=''){
 return '<div class="mhead"><div class="between"><div><div class="mono">'+esc(eyebrow)+'</div><h2>'+esc(title)+'</h2></div><button class="close" aria-label="Close" data-close>×</button></div></div>';
}
function show(html,k){
 if(!modal.open) lastFocus=document.activeElement?.dataset?.nav||'';
 modal.dataset.l=k;
 modal.innerHTML=html;
 if(!modal.open) modal.showModal();
 modal.scrollTop=0;
}
function action(k){
 const old=saved[k], overdue=due(k);
 if(old?.course) return '<small class="notice">Practised '+(old.assisted?'with help':'independently')+' in the first week. The course schedules recall separately.</small>';
 const buttons=(!old||overdue)?'<button class="primary" data-mark="yes" data-key="'+k+'">'+(old?'Recalled unaided':'Solved unaided')+'</button><button class="smallbtn" data-mark="retry" data-key="'+k+'">Needed help</button>':'';
 const status=old?((overdue?'Due for review.':(old.level?'Practised independently.':'Assisted attempt.')+' Review '+new Date(old.when*86400000).toLocaleDateString(undefined,{timeZone:'UTC',month:'short',day:'numeric'})+'.')):'Try the task first. Record your own assessment.';
 return '<div class="actions">'+buttons+(old?'<button class="smallbtn" data-mark="clear" data-key="'+k+'">Clear mark</button>':'')+'</div><small class="notice">'+status+'</small>';
}
function topic(id,num=0,retain=false){
 const t=nodes[id], k=id[0], center=Number(num), group=lanes[k].groups.find(g=>g.ids.includes(id));
 const previous=modal.scrollTop;
 chosen=id+(center?'.'+center:'');
 let html=heading(t.title,id+' / '+lanes[k].title+' / '+group.title)+'<div class="mcontent"><p>'+rich(t.goal)+'</p>';
 const lecture=hosted&&window.parent.lectureIndex?.[id];
 if(lecture){
  const here=recommendation&&next.split('.')[0]===id?recommendation:null;
  const paired=lecture.paired?'lesson/'+lecture.paired:null;
  html+='<div class="courseList topicLinks">'+
   (here&&chosen!==next?'<a class="nextLesson" href="/#'+esc(here.route)+'" target="_parent">'+esc(here.lesson)+' <small>Next lesson →</small></a>':'')+
   (paired&&paired!==here?.route?'<a href="/#'+paired+'" target="_parent">Theory and exercise <small>Open lesson →</small></a>':'')+
   (lecture.guided&&'steps/'+lecture.guided!==here?.route?'<a href="/#steps/'+esc(lecture.guided)+'" target="_parent">Learn by doing <small>Guided steps →</small></a>':'')+
   '<a href="/#discover/'+id+'" target="_parent">Try first <small>Two puzzles →</small></a>'+
   '<a href="/#lecture/'+id+'" target="_parent">Read the lecture <small>Open →</small></a>'+
   '<a href="/#practice/'+id+'" target="_parent">Browse exercises <small>'+id+' →</small></a></div>';
 }else if(!hosted&&location.protocol==='file:'){
  html+='<small class="notice">Standalone map · With the local app running, <a href="http://127.0.0.1:8731/#map/'+chosen+'" target="_blank" rel="noopener noreferrer">open this topic with lectures and exercises ↗</a>.</small>';
 }
 if(k==='L') html+='<small class="notice">Linux 6.12 reference · Use a disposable guest and scratch images for privileged, kernel and pressure labs.</small>';
 html+='<div class="dep"><div class="kicker">'+(t.requires.length?'Prerequisites':'No prerequisites')+'</div><div class="chips">'+t.requires.map(x=>chip(x)).join('')+'</div></div>';
 const contents=[...t.skills,['Integration challenge',t.challenge],['Return problem',t.return]];
 contents.forEach(([title,task,check],i)=>{
  const n=i+1, open=center===n, item=id+'.'+n;
  html+='<div class="block'+(open?' open':'')+'"><button '+skillRow(item)+' data-toggle="'+(open?id:item)+'" aria-expanded="'+open+'">'+(check?dot(id,n):'<span class="dot">'+(i===t.skills.length?'★':'↻')+'</span>')+esc(title)+'<span class="chev">'+(open?'−':'+')+'</span></button>';
  if(open){
   html+='<div class="ex"><p>'+rich(task)+'</p>';
   const lessons=practice.filter(t=>t.skill===item);
   if(lessons.length){
    html+='<div class="courseList"><div class="kicker">Week 01 · Guided practice</div>'+lessons.map(t=>{
     const state=t.done?(t.assisted?'With help':'Passed'):t.ready?'Continue':'Preview';
     return '<a href="/#'+(t.ready?'learn':'preview')+'/'+esc(t.id)+'" target="_parent">'+esc(t.title)+'<small>'+state+' →</small></a>';
    }).join('')+'</div>';
   }
   if(check&&hosted){
    const step=lecture?.guidedSkills?.[item];
    const lesson=item===next&&recommendation;
    html+='<div class="courseList">'+
     (lesson?'<a class="nextLesson" href="/#'+esc(lesson.route)+'" target="_parent">Next lesson · '+esc(lesson.lesson)+' →</a>':
      step?'<a href="/#steps/'+esc(step)+'" target="_parent">Try this guided step →</a>':'')+
     '<a href="/#practice/'+item+'" target="_parent">Practise this skill →</a></div>';
   }
   if(check) html+='<details><summary>Check your work</summary><p>'+rich(check)+'</p></details>'+action(item);
   if(n<contents.length) html+='<div class="actions"><button class="smallbtn" data-toggle="'+id+'.'+(n+1)+'">Next · '+esc(contents[n][0])+' →</button></div>';
   html+='</div>';
  }
  html+='</div>';
 });
 const later=ids.filter(x=>nodes[x].requires.includes(id));
 if(later.length) html+='<div class="dep"><div class="kicker">Used next in</div><div class="chips">'+later.map(x=>chip(x)).join('')+'</div></div>';
 html+='<button class="smallbtn" data-nav="'+k+'-'+group.ids[0]+'">See '+esc(group.title)+' in the map ↗</button></div>';
 show(html,k);
 const section=modal.querySelector('.open');
 if(retain) modal.scrollTop=previous;
 else if(section && section.offsetTop+section.offsetHeight>modal.clientHeight-10) modal.scrollTop=section.offsetTop-modal.querySelector('.mhead').offsetHeight-12;
 (section?.querySelector('.skill')||modal.querySelector('.close')).focus({preventScroll:true});
}
function search(){
 show(heading('Find a skill','All '+codes.length+' paths')+'<div class="mcontent"><input id="query" class="searchbox" aria-label="Search by skill or topic" placeholder="Try adder, SLUB or C108…" autocomplete="off"><div id="matches"></div></div>','');
 const field=$('#query');
 field.focus();
 function update(){
  const terms=field.value.trim().toLowerCase().split(/\s+/);
  const score=(...fields)=>{
   const texts=fields.map(f=>f.toLowerCase());
   return terms.reduce((a,term)=>{ const idx=texts.findIndex(x=>x.includes(term)); return idx<0?Infinity:a+idx;},0);
  };
  let rows=[];
  for(const id of ids){
   const t=nodes[id];
   const group=lanes[id[0]].groups.find(g=>g.ids.includes(id));
   const lane=lanes[id[0]].title;
   rows.push([score(id+' '+t.title,t.goal,t.challenge+' '+t.return,group.title,lane), id, t.title, id+' · '+lane]);
   t.skills.forEach(([name,body,verify],i)=>{
    const key=id+'.'+(i+1);
    rows.push([score(name,body,verify,key+' '+t.title,lane)+.1,key,name,id+' · '+t.title]);
   });
  }
  rows=rows.filter(r=>Number.isFinite(r[0])).sort((a,b)=>a[0]-b[0]);
  if(!field.value.trim()) rows=['C108','L103','L121','H107','H125','A119','A128','S101','S111'].map(id=>[0,id,nodes[id].title,id+' · '+lanes[id[0]].title]);
  $('#matches').innerHTML=rows.map(([,k,n,d])=>result(k,n,d)).join('')||'<p style="margin-top:22px">No match. Try a shorter name or a topic ID.</p>';
  modal.scrollTop=0;
 }
 field.addEventListener('input',update);
 field.addEventListener('keydown',e=>{if(e.key==='Enter') modal.querySelector('.result')?.click();});
 update();
}
function hide(){
 if(modal.open) modal.close();
 const opener=lastFocus&&document.querySelector('button[data-nav="'+lastFocus+'"]');
 if(opener) opener.focus({preventScroll:true});
}
// The app has a lecture for every topic, so a bubble opens it directly.
// Unfinished prerequisites get one notice that the learner can pass.
const hasLecture=id=>hosted&&window.parent.lectureIndex?.[id];
function ignored(id){
 try{return sessionStorage.getItem('map-open-'+id)==='1';}catch{return false;}
}
function visit(id,anyway=false){
 const missing=nodes[id].requires.filter(x=>!completed(x));
 if(missing.length&&!anyway&&!ignored(id)){
  const many=missing.length>1;
  show(heading(nodes[id].title,id+' / Builds on earlier work')+'<div class="mcontent"><p>This lecture builds on '+(many?missing.length+' lectures':'a lecture')+' you have not finished. Open '+(many?'one':'it')+' first, or carry on.</p>'+
   '<div class="chips before">'+missing.map(x=>chip(x)).join('')+'</div>'+
   '<div class="actions"><button class="primary" data-open="'+id+'">Open anyway →</button><button class="smallbtn" data-close>Stay on the map</button></div></div>',id[0]);
  return modal.querySelector('[data-open]').focus();
 }
 if(anyway)try{sessionStorage.setItem('map-open-'+id,'1');}catch{}
 window.parent.location.hash='lecture/'+id;
}
// A link from a lesson or lecture shows where its topic sits.
function locate(id,n){
 render('overview');
 let row=app.querySelector('.titlebtn[data-nav="'+id+'"]')?.closest('.miniline');
 if(!row?.offsetParent){
  // A narrow window lists the topics under each path.
  render(id[0]);
  row=app.querySelector('.topic>button[data-nav="'+id+'"]')?.parentElement;
 }
 if(!row)return;
 row.classList.add('here');
 (n&&row.querySelector('[data-nav="'+id+'.'+n+'"]')||row.querySelector('[data-nav="'+id+'"]')).focus({preventScroll:true});
 row.scrollIntoView({block:'center'});
}
function navigate(hash){
 tip.hidden=true;
 const [id,n]=hash.split('.');
 if(Object.hasOwn(nodes,id)){
  const skill=Number.isInteger(+n)&&+n>=1&&+n<=nodes[id].skills.length+2?+n:0;
  if(hasLecture(id)){
   if(modal.open) hide();
   return locate(id,skill<=nodes[id].skills.length?skill:0);
  }
  if(!active) render('overview');
  topic(id,skill);
 } else {
  if(modal.open) hide();
  render(hash);
 }
}
function go(hash){
 if(location.hash==='#'+hash) navigate(hash);
 else location.hash=hash;
}
function dismiss(){
 hide();
 if(Object.hasOwn(nodes,location.hash.slice(1).split('.')[0])) history.replaceState(null,'','#'+dest);
}
document.addEventListener('click',e=>{
 const b=e.target.closest('button');
 if(!b) return;
 if(b.hasAttribute('data-close')) dismiss();
 else if(b.hasAttribute('data-draw')) draw();
 else if(b.dataset.open) visit(b.dataset.open,true);
 else if(hasLecture(b.dataset.nav?.split('.')[0])) visit(b.dataset.nav.split('.')[0]);
 else if(b.dataset.nav) go(b.dataset.nav);
 else if(b.dataset.toggle){
  const [id,n]=b.dataset.toggle.split('.');
  const pos=modal.scrollTop, was=chosen;
  history.replaceState(null,'','#'+b.dataset.toggle);
  topic(id,n);
  if(!n){modal.scrollTop=pos;modal.querySelector('[data-toggle="'+was+'"]')?.focus({preventScroll:true});}
 } else if(b.dataset.mark){
  const k=b.dataset.key;
  const old=saved[k]?.level||0;
  const level=b.dataset.mark==='retry'?0:Math.min(intervals.length,old+1);
  if(b.dataset.mark==='clear') delete saved[k];
  else saved[k]={level,when:day()+intervals[Math.max(0,level-1)]};
  if(hosted){
   window.parent.recordMark(k,saved[k]||null);
  }else try{localStorage.setItem(key,JSON.stringify(saved));}catch{local=false;}
  render(dest,true);
  const [id,n]=k.split('.');
  topic(id,n,true);
 }
});
$('#search').onclick=search;
modal.addEventListener('cancel',e=>{e.preventDefault();dismiss();});
modal.addEventListener('click',e=>{
 const r=modal.getBoundingClientRect();
 if(e.target===modal && (e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)) dismiss();
});
document.addEventListener('keydown',e=>{
 if(e.key==='Escape')tip.hidden=true;
 if(e.key==='/'&&!e.metaKey&&!e.ctrlKey&&!modal.open){ e.preventDefault();search(); }
});
function tooltip(e){
 if(!e.target.dataset?.tip ||modal.open) return;
 const r=e.target.getBoundingClientRect();
 const text=e.target.dataset.tip;
 if(e.target.dataset.cpu){
  const [title,reason]=text.split('\n');
  const name=document.createElement('strong');
  name.textContent=title;
  tip.replaceChildren(name,reason);
 }else tip.textContent=text;
 tip.hidden=false;
 const above=r.top-tip.offsetHeight-7;
 tip.style.top=(above<document.querySelector('header').offsetHeight?r.bottom+7:above)+'px';
 tip.style.left=Math.max(6,Math.min(innerWidth-tip.offsetWidth-6, r.left+r.width/2-tip.offsetWidth/2))+'px';
}
['mouseover','focusin'].forEach(ev=>app.addEventListener(ev,tooltip));
['mouseout','focusout','scroll','resize'].forEach(ev=>window.addEventListener(ev,()=>tip.hidden=true));
window.addEventListener('hashchange',()=>navigate(location.hash.slice(1)));
navigate(location.hash.slice(1)||'overview');

// Optional blind examples live outside the progress totals.
const rounds=sampleDeck;
let deck=[];
function draw(){
 if(!deck.length){
  deck=rounds.slice();
  for(let i=deck.length-1;i>0;--i){
   const j=Math.floor(Math.random()*(i+1));
   [deck[i],deck[j]]=[deck[j],deck[i]];
  }
 }
 const c=deck.pop();
 const hint=(label,content)=>'<details><summary>'+label+'</summary><p>'+esc(content)+'</p></details>';
 let html=heading(c.title,'Blind round · '+(rounds.length-deck.length)+' of '+rounds.length)+'<div class="mcontent"><p style="color:var(--ink);font-size:16px">'+esc(c.prompt)+'</p><p style="margin:14px 0">'+esc(c.example)+'</p>';
 html+=hint('A hint if you need one',c.hint)+hint('Check your answer',c.check)+hint('One more constraint',c.change);
 html+='<details><summary>Reveal the topic</summary><div class="actions">'+chip(c.topic)+'</div></details><div class="actions"><button class="primary" data-draw>'+(deck.length?'Draw next prompt':'Shuffle again')+' →</button><button class="smallbtn" data-close>Back to the path</button></div></div>';
 show(html,'A');
}
