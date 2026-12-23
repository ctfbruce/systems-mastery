'use strict';
Object.assign(shapes,{interview:'M4 4h16v12H9l-5 4z M8 9h8 M8 12h5',evolution:'M3 3v18h18M6 16l5-6 4 3 6-8m-5 0h5v5'});
const actionHandlers={};
const pageHandlers={};
const mounts={};
let leaveView,activeTimer,offerCache,shelf,subset=[],pageSize=24;
const duration=s=>s>=3600?Math.floor(s/3600)+'h '+Math.floor(s%3600/60)+'m':s>=60?Math.floor(s/60)+'m '+Math.floor(s%60)+'s':Math.floor(s)+'s';
const options=(map,selected)=>Object.entries(map).map(([k,v])=>`<option value="${esc(k)}" ${String(selected)===k?'selected':''}>${esc(v)}</option>`).join('');
const asMap=names=>Object.fromEntries(names.map(n=>[n,n]));
const picker=(key,label,map,selected)=>`<label>${esc(label)}<select id="${key}">${options(map,selected)}</select></label>`;
function saveBlob(file,body){
 const a=document.createElement('a');
 a.href=URL.createObjectURL(new Blob([body],{type:'text/plain;charset=utf-8'}));a.download=file;a.click();setTimeout(()=>URL.revokeObjectURL(a.href),500);
}
function countdown(end){
 clearInterval(activeTimer);
 const draw=()=>{
  const n=Math.ceil((end-Date.now())/1000),target=$('#timer');
  if(!target)return clearInterval(activeTimer);
  target.textContent=n>0?duration(n)+' left':'Time reached · '+duration(-n)+' over';
  target.classList.toggle('late',n<=0);
  const change=$('[data-action="changeRule"]');
  if(change&&ex.timer-n>=ex.changeMinute*60)change.textContent='Save baseline & see change';
 };
 draw();activeTimer=setInterval(draw,500);
}
const modes=['All exercises','Five-minute warm-up','Coding sprint','Debugging round','Algorithmic interview','Linux investigation','Hardware experiment','Mixed challenge','Weakest skills','Personal best','Skill checks','Direct checks','Partial checks','Timed coding rounds'];
const rules=[()=>true,t=>t.minutes<=5,t=>t.kind==='code',t=>t.type==='Debugging',t=>t.skill[0]==='A'&&(t.kind==='code'||t.origin==='round'),t=>t.skill[0]==='L',t=>t.skill[0]==='H',t=>t.skills.length>1||t.type==='Project',t=>t.rusty||t.failed||t.assisted||t.needed,t=>t.independent,t=>t.origin==='skill',t=>t.scope==='D',t=>t.scope==='P',t=>t.origin==='contest'];
const filterKeys=['mode','subject','topic','skill','level','format','duration','status','query'];
let filterValues={};
function timedRounds(){
 const rounds=shelf.tasks.filter(t=>t.origin==='contest').sort((a,b)=>a.id.localeCompare(b.id));
 return `<section class="narrow timedRounds">
  <div class="between">${link('practice',icon('back')+' Practice','subtle')}${link('lecture/A130','Review the format','subtle')}</div>
  <h1>Timed coding rounds</h1>
  <p>Write C from scratch, test your approach and explain the time and space it needs. Try one fresh problem a day.</p>
  <div class="panel session" id="matches">${rounds.map(t=>{
   const drafts=shelf.drafts.filter(d=>d.exercise===t.id);
   const open=drafts.find(d=>!d.closed);
   const status=open?'In progress':t.independent?'Passed without hints':t.assisted?'Passed with help':'New';
   const brief=t.minutes===70?'Rule change at minute 35':t.minutes===60?'Storage and failure cases':'Implementation and tests';
   return `<button class="item" data-action="choose/${t.id}">
    <span class="tile">${icon(open?'clock':t.independent?'check':'code')}</span>
    <span class="grow">${esc(t.title)}<small>${brief} · ${status}</small></span>
    <span class="time">${t.minutes} min</span>${icon('right',16)}</button>`;
  }).join('')}</div></section>`;
}
pageHandlers.practice=async id=>{
 shelf=await api('practice');
 if(id==='skills')filterValues={mode:modes.indexOf('Skill checks')};
 else if(id==='rounds')return timedRounds();
 else if(id)filterValues=id.includes('.')?{skill:id,topic:id.slice(0,4),subject:id[0]}:id==='due'?{status:'Due'}:{topic:id,subject:id[0]};
 const f=filterValues;
 const choices=(id,label,list)=>picker(id,label,{'':'Any',...asMap(list)},f[id]);
 const open=shelf.drafts.filter(d=>!d.closed);
 return `<div class="shell"><div class="pageHead"><div>${group('Independent training')}<h1>Practice</h1><p>Try a clean copy. Your course files stay where you left them.</p></div>
 <div class="actions">${link('steps',icon('code')+' Guided steps')}${button('surprise',icon('flash')+' Surprise me')}</div></div>
 <div class="pathStrip panel"><div>${group('Fast practice')}<strong>Choose a strategy before you write code</strong></div>
 ${link('recognition',icon('flash')+' Rapid recognition')}${link('connections',icon('map')+' Connections')}${link('practice/rounds',icon('clock')+' Timed coding rounds')}</div>
 ${open.length?`<details class="panel mini"><summary>Continue a draft · ${open.length} open</summary>${open.map(d=>link('draft/'+d.id,esc(d.blind?'Blind challenge':shelf.tasks.find(t=>t.id===d.exercise)?.title||d.exercise)+' · '+esc(new Date(d.born).toLocaleString()),'item')).join('')}</details>`:''}
 <div class="panel filters" id="filters">
 ${picker('mode','Practice mode',modes,f.mode)}
 ${picker('subject','Subject',{'':'All subjects',...shelf.subjects},f.subject)}
 ${picker('topic','Topic',{'':'All topics'})}${picker('skill','Skill',{'':'All skills'})}
 ${choices('level','Difficulty',['Foundation','Intermediate','Advanced'])}
 ${choices('format','Type',[...new Set(shelf.tasks.map(t=>t.type))].sort())}
 ${picker('duration','Time available',{'':'Any length',5:'Up to 5 min',15:'Up to 15 min',30:'Up to 30 min',60:'Up to 60 min'},f.duration||'')}
 ${choices('status','Previous work',['Failed','Assisted','Unseen','Rusty','Due','Without hints','Ready'])}
 <div class="between full"><input id="query" type="search" aria-label="Search practice" placeholder="Find a task or skill" value="${esc(f.query)}">
 ${button('clearFilter','Clear filters','subtle')}<span class="line"></span>${button('shuffle','Pick at random')}${button('blind','Blind challenge '+icon('arrow'),'primary')}</div></div>
 <div class="between rowHeading"><h2 id="count"></h2><small>Closest matches first</small></div>
 <section id="matches" class="panel session"></section></div>`;
};
function filterMenu(reset=true){
 const f=filterValues;
 const topics=Object.entries(shelf.topics).filter(([k])=>!f.subject||k.startsWith(f.subject));
 $('#topic').innerHTML=options({'':'All topics',...Object.fromEntries(topics.map(([k,v])=>[k,k+' · '+v]))},f.topic);
 f.topic=$('#topic').value;
 const skills=Object.entries(shelf.skills).filter(([k])=>k.startsWith(f.topic||f.subject||''));
 $('#skill').innerHTML=options({'':'All skills',...Object.fromEntries(skills.map(([k,v])=>[k,k+' · '+v]))},f.skill);
 f.skill=$('#skill').value;
 subset=shelf.tasks.filter(t=>{
  if(t.origin==='round')return false; // Earlier journals remain available through History.
  const flags={Failed:t.failed,Assisted:t.assisted,Unseen:!t.seen,Rusty:t.rusty,Due:t.due||t.cold||t.resume,'Without hints':t.independent,Ready:t.ready};
  return rules[+f.mode||0](t)&&t.skills.some(s=>s.startsWith(f.skill||f.topic||f.subject||'')&&(!f.skill||s===f.skill))
    &&(!f.status||flags[f.status])&&(!f.duration||t.minutes<=+f.duration)&&(!f.level||f.level===t.difficulty)
    &&(!f.format||t.type===f.format)&&[t.title,t.id,t.skill,shelf.skills[t.skill]].join(' ').toLowerCase().includes((f.query||'').toLowerCase());
 });
 if(reset)pageSize=24;
 $('#count').textContent=subset.length+' exercises';
 $('#matches').innerHTML=subset.slice(0,pageSize).map(t=>`<button class="item" data-action="choose/${t.id}">
 <span class="tile">${icon(t.kind==='code'?'code':t.kind==='quiz'?'quiz':'list')}</span>
 <span class="grow">${t.reserved?'Blind challenge':esc(t.title)}<small>${t.reserved?(t.resume?'Resume':t.cold?'Due':'Saved for later'):esc(t.skill)+' · '+esc(t.type)+' · '+esc(t.difficulty)}${t.scope==='P'?' · Partial check':t.scope==='D'?' · Direct check':''}${t.kind==='journal'?' · Self-check':''}${t.reserved?'':t.rusty?' · Rusty':t.due?' · Due':t.guided?' · Guided':t.independent?' · Passed without hints':t.assisted?' · Assisted':!t.seen?' · New':''}</small></span>
 <span class="time">${t.minutes} min</span>${icon('right',16)}</button>`).join('')+
 (subset.length>pageSize?button('moreTasks','Show more','item subtle'):'')+
 (!subset.length?'<div class="reader"><h3>No matches yet</h3><p>Try a different time limit or clear your filters to see every exercise.</p></div>':'');
}
mounts.practice=()=>{
 if(!$('#filters'))return;
 filterMenu();
 $('#filters').oninput=e=>{
  if(!filterKeys.includes(e.target.id))return;
  filterValues=Object.fromEntries(filterKeys.map(k=>[k,$('#'+k).value]));
  if(e.target.id==='subject')filterValues.topic='';
  if(['subject','topic'].includes(e.target.id))filterValues.skill='';
  filterMenu();
 };
};
function timedGroup(t){
 // Reuse the previous clock where possible. Times must stay comparable
 // even after the daily duration estimate changes.
 const latest=shelf.drafts.find(d=>d.exercise===t.id&&d.timer);
 const previous={45:'Quick draw',300:'Speed round',720:'Investigation',1500:'Wildcard'}[latest?.timer];
 return previous||(t.kind==='quiz'?'Quick draw':t.minutes<=5?'Speed round':t.minutes<=15?'Investigation':'Wildcard');
}
function chooseExercise(id,blind=false){
 const t=shelf.tasks.find(t=>t.id===id);
 if(t.origin==='lab'){location.hash='lesson/'+id;return}
 if(t.origin==='contest'){location.hash='studio/'+id;return}
 if(t.resume){location.hash='draft/'+t.resume;return}
 if(t.cold){location.hash='blind/'+id;return}
 if(['steps','build'].includes(t.origin)){location.hash='steps/'+id;return}
 const drafts=shelf.drafts.filter(d=>d.exercise===id);
 show(blind?'Blind challenge':t.title,`<p>${blind?'The title and topic stay hidden until you finish.':esc(shelf.skills[t.skill])+' · '+esc(t.type)} · ~${t.minutes} min</p>
 ${t.reserved?'<p>This problem is reserved for a delayed challenge. Opening it now makes it practice. You can wait for Today to offer it blind.</p>':''}
 ${!t.ready&&!blind?'<p>Outside your current plan. You can practise independently here.</p>':''}
 ${!blind&&t.requires.length?'<p>Prerequisites · '+t.requires.map(k=>link((shelf.topics[k]?'map/':'studio/')+k,esc(k),'subtle')).join(' · ')+'</p>':''}
 <div class="actions">${button((blind?'mystery':'fresh')+'/'+id,'Start clean','primary')}${['code','shell','guest'].includes(t.kind)?button((blind?'mblank':'blank')+'/'+id,'Blank file'):''}
 ${!blind&&t.independent&&['quiz','response','code','shell','guest'].includes(t.kind)?button('personal/'+id,'Start timed attempt') : ''}
 ${!blind?link('map/'+t.skill,'Skill map','subtle'):''}</div>
 ${!blind&&t.independent?'<small>Timing starts when you choose a timed attempt. A median appears after two earlier passes without hints with the same exercise version and clock.</small>':''}
 ${!blind&&drafts.length?'<h3>Earlier copies</h3>'+drafts.map(d=>link('draft/'+d.id,(d.closed?'Review':'Resume')+' · '+esc(new Date(d.born).toLocaleString()),'item')).join(''):''}`);
}
async function startDraft(id,blank=false,blind=false,group){
 const copy=await api('begin',{id,blank,blind,group});
 dismiss();location.hash='draft/'+copy.id;
}
pageHandlers.studio=async id=>{
 shelf=await api('practice');
 const task=shelf.tasks.find(t=>t.id===id);
 if(!task)throw Error('Exercise unavailable.');
 if(['steps','build'].includes(task.origin))return `<section class="narrow panel reader">${group(task.type)}<h1>${esc(task.title)}</h1>${link('steps/'+id,'Open exercise '+icon('arrow'),'primary')}</section>`;
 if(task.origin==='lab')return `<section class="narrow panel reader">${group(task.type)}<h1>${esc(task.title)}</h1>${link('lesson/'+id,'Start lab '+icon('arrow'),'primary')}</section>`;
 if(task.origin==='contest'){
  const drafts=shelf.drafts.filter(d=>d.exercise===id);
  return `<section class="narrow panel reader">${group('Timed coding round · '+task.minutes+' min')}<h1>${esc(task.title)}</h1>
   <p>Start with an empty C file. Run your own examples, then submit to the private tests. Include your complexity bounds and a correctness argument for review.</p>
   <p>The clock starts when you open the problem. It keeps running if you leave. You can finish after time is up.${task.minutes===70?' At minute 35, save a snapshot and adapt to a new requirement.':''}</p>
   <div class="actions">${button('fresh/'+id,'Start round '+icon('arrow'),'primary')}${link('practice/rounds','All rounds')}</div>
   ${drafts.map(d=>link('draft/'+d.id,(d.closed?'Review':'Resume')+' · '+esc(new Date(d.born).toLocaleString()),'item')).join('')}</section>`;
 }
 const latest=task.scope&&shelf.drafts.find(d=>d.exercise===id&&(d.closed||!d.blind));
 return `<section class="narrow panel reader">${group('Independent practice')}<h1>${esc(task.title)}</h1><p>${id.startsWith('round-')?'The clock starts when you open this round. Save your code and reasoning as comments before comparing with the examiner’s notes.':'Open a fresh copy. You can always return to earlier attempts in Practice and History.'}</p><div class="actions">
 ${latest?link('draft/'+latest.id,latest.closed?'Review last pass':'Resume latest draft'):''}
 ${button('fresh/'+id,'Start clean '+icon('arrow'),'primary')}${link('practice','All exercises')}</div></section>`;
};
function drillFeedback(t){
 const r=t.outcome;
 if(!r)return '';
 if(t.lesson&&t.done){
  const list=t.lesson.activities,following=list.slice(1+list.findIndex(a=>a.id===t.lessonKey)).find(a=>!a.passed);
  const route=following?'lesson/'+following.id:data.plan.path.next?.route;
  return feedback(r)+`${t.returnDue?'<p>A different problem will be ready on '+esc(dateString(t.returnDue))+'.</p>':''}
   <div class="actions">${route&&route!=='lesson/'+t.lessonKey?link(route,'Next lesson '+icon('arrow'),'primary'):''}
   ${t.lesson.topic==='A130'?link('practice/rounds','Try a timed round'):''}
   ${link('map','Skill map','subtle')}${button('retryLesson','Try again','subtle')}</div>`;
 }
 if(r.baseline)return feedback(r)+'<p>Baseline only. Save a snapshot and reveal the second requirement before your final submission.</p>'+button('gotoChange','Go to rule change','subtle');
 if(t.scope&&!r.ok&&!r.results&&!r.error){
  const help=t.kind==='response'?'Check the values and their order.':'Reconsider the alternatives.';
  return '<div class="bad">'+icon('x')+'Try again. '+help+'</div>';
 }
 if(t.placement||t.returnDay){
  const hint=!t.done&&!r.ok&&t.placement?button('guide','Explore the idea','subtle'):'';
  const next=t.done?link('today','See my plan '+icon('arrow'),'primary'):'';
  return feedback(r,true)+(hint||next?'<div class="actions">'+hint+next+'</div>':'');
 }
 // Run checks records nothing. Point to the button that does.
 const record=!t.done&&r.ok&&r.results&&$('button[data-action="submit"]')?'<p class="recordHint">All checks pass. Choose <strong>Submit</strong> to record it.</p>':'';
 return `${r.unverified?'<strong>Recorded for human review</strong>':feedback(r)}${record}${r.trace?steps.waveform(r.trace):''}
 ${r.method?md(r.method):''}
 ${r.elapsed?`<p>${duration(r.elapsed)} · ${r.elapsed<=r.limit?'Inside the target':'Past the target'}${r.median?' · Prior median '+duration(r.median)+' across '+r.samples+' passes without hints':''}</p>`:''}
 ${t.done?`<div class="actions">${t.contest?link('practice/rounds','All rounds','primary')+link('studio/'+t.id,'Retry'):button('fresh/'+t.id,'Try again')}${link('map','Skill map','subtle')}${link('practice','Back to practice','subtle')}</div>`:''}`;
}
function drillHelp(){
 if(ex.placement)return placementHelp(ex);
 if(ex.contest&&!ex.done&&!ex.explain)return ex.outcome&&!ex.outcome.baseline?
  `<div class="actions">${button('dreveal','Show worked answer','subtle')}<small>Opening the answer marks this attempt as assisted.</small></div>`:'';
 if(ex.returnDay&&ex.done)return `<details class="worked"><summary>Compare after solving</summary>${md(ex.explain)}<pre>${esc(ex.solution)}</pre></details>`;
 return `${ex.hints.map((h,i)=>'<div class="hint">'+group('Hint '+(i+1))+md(h)+'</div>').join('')}
 ${ex.blankLab&&!ex.done&&ex.starter?'<details><summary>Starting code</summary><pre>'+esc(ex.starter)+'</pre>'+button('useStarter','Insert into empty editor','subtle')+'</details>':''}
 ${ex.done||ex.explain?`<div class="worked"><h3>${ex.kind==='journal'?'Self-check':'Compare your reasoning'}</h3>${ex.kind==='quiz'?'<p><strong>'+esc(ex.choices[ex.answer])+'</strong></p>':''}${ex.clocked&&!ex.contest?lectureBody(ex.explain):md(ex.explain)}${ex.examiner?lectureBody(ex.examiner):''}${ex.solution?'<pre>'+esc(ex.solution)+'</pre>':''}${(ex.mistakes||[]).map(md).join('')}</div>`:
 `<div class="actions">${ex.hints.length<ex.maxHints?button('dhint','Next hint'):''}${ex.outcome?button('dreveal','Worked answer','subtle'):''}</div>
 <small>${ex.kind==='journal'?'Self-checks stay separate from verified results.':'Hints and worked answers mark this copy as assisted.'}</small>`}
 ${(ex.variants||[]).map(k=>link('studio/'+k,'Changed problem '+icon('arrow'),'subtle')).join('')}
 ${(ex.remedial||[]).map(k=>link('studio/'+k,'Smaller problem','subtle')).join('')}
 ${ex.repair?'<details><summary>Smaller example</summary>'+ex.repair.map(md).join('')+'</details>':''}`;
}
function studioEditor(){
 let html=editor().replace('data-action="files"','data-action="draftInfo"');
 // A lesson keeps one filled button. Try input covers a plain run.
 if(ex.lesson)html=html.replace(/<button [^>]*data-action="run".*?<\/button>/,'').replace('class="btn darkbtn"','class="edbutton"');
 else html=html.replace('Files ','Copy ');
 if(ex.kind==='sv')html=html.replace('C17 · GCC','SystemVerilog · Icarus').replace('data-action="trial"','data-action="stepTrial"').replace('Try input','Try signals');
 if(['shell','guest'].includes(ex.kind))html=html.replace('main.c','task.sh').replace('C17 · GCC',ex.kind==='guest'?'QEMU · BusyBox':ex.lesson?'Bash':'Bash · private files').replace('C source code','Shell script');
 // A function exercise is one file beside the course's driver, which the compiler calls solution.c.
 if(ex.contract&&ex.kind==='code')html=html.replace('main.c','solution.c').replace('Write your program here…','Write the function here. The driver supplies main.');
 if(ex.clocked&&!ex.contest)html=html.replace(/<button [^>]*data-action="check".*?<\/button>/,'').replace('Submit ','Save & compare ');
 if(ex.done)html=html.replace(/<div class="runbar">.*?<\/div>/s,'');
 return html;
}
function lessonTopic(key){
 const match=key.match(/^bridge-([hla]\d{3})-[a-z0-9-]+$/);
 if(match)return match[1].toUpperCase();
 if(/^[HLA]\d{3}$/.test(key))return key;
 throw Error('Choose a lesson from the skill map.');
}
async function lessonBook(key){
 const topic=lessonTopic(key);
 const [shelf,book]=await Promise.all([api('library'),api('lecture/'+topic),osVisuals.load(topic)]);
 if(!book.activities.some(a=>a.id===key))throw Error('Choose a lesson from the skill map.');
 library=shelf;
 return book;
}
function lessonOpening(book){
 const k=ex.lessonKey;
 const links=book.activities.length<2?'':`<nav class="labSequence" aria-label="Lessons in this topic">${book.activities.map((a,i)=>
   `<a href="#lesson/${a.id}" ${a.id===k?'aria-current="step"':''} title="${esc(a.title)}">${a.passed||ex.done&&a.id===k?icon('check',15):i+1} ${esc(a.title)}</a>`).join('')}</nav>`;
 return `<div id="lessonHead">${group('Lesson '+num(data.plan.path.lessonNumbers[k])+' · '+book.topic)}
  <h1>${esc(ex.title)}</h1>${links}</div>`;
}
// The task leads the page. Reading and the optional animation follow it.
function lessonReading(book){
 const main=ex.lessonKey===book.topic,p=book.prediction;
 return `<section id="lessonTheory">${group('Theory')}
  ${md(main?book.lessonTheory:ex.theory)}
  ${main?`<details class="lessonPrediction"><summary>Predict the outcome</summary>
    <p>${inline(p.question)}</p><div>${p.choices.map(([answer],i)=>button('predictLab/'+i,inline(answer))).join('')}</div>
    <p role="status"></p></details>`:''}
  <details class="lessonChapter"><summary>Full chapter · ${esc(book.title)}</summary><div class="chapter"></div></details>
  </section>`;
}
actionHandlers.predictLab=index=>{
 const p=ex.lesson.prediction,ok=p.answer===+index;
 $$('.lessonPrediction button').forEach((b,i)=>b.setAttribute('aria-pressed',String(i===+index)));
 $('.lessonPrediction [role=status]').innerHTML=`<strong>${ok?'Correct.':'Try again.'}</strong> ${inline(p.choices[index][1])}`;
};
pageHandlers.lesson=async k=>{
 const book=await lessonBook(k);
 if(path()!=='lesson/'+k)return '';
 const id=book.activities.find(a=>a.id===k).exercise;
 const draft=await api('begin',{id,lesson:k});
 const item=await api('draft/'+draft.id);
 if(path()!=='lesson/'+k)return '';
 ex={...item,lesson:book,lessonKey:k};
 beginFocus();
 document.title=ex.title+' · Systems Mastery';
 return renderDraft();
};
mounts.lesson=()=>mounts.draft();
actionHandlers.retryLesson=async()=>{
 if(!ex?.lesson||!ex.done)return;
 const copy=await api('begin',{id:ex.id,lesson:ex.lessonKey,retry:true});
 if(path().startsWith('draft/')){location.hash='draft/'+copy.id;return}
 const fresh=await api('draft/'+copy.id);
 ex={...fresh,lesson:ex.lesson};
 beginFocus();app.innerHTML=renderDraft();mounts.lesson();
};
function changePanel(){
 if(!ex.changeMinute)return '';
 return `<section class="roundChange">${group('Rule change · minute '+ex.changeMinute)}
  ${ex.change?md(ex.change)+`<details><summary>Saved baseline${ex.early?' · opened early':''}</summary><pre>${esc(ex.baseline||'(empty)')}</pre></details>`:
  `<p>Save your current approach before opening the second requirement. The clock keeps running.</p>
   ${button('changeRule','Save baseline & reveal change early')}`}</section>`;
}
function publicSignature(){
 if(ex.kind!=='code'||ex.done)return '';
 if(ex.contract)return ex.contract;
 const block=[...ex.prompt.matchAll(/\x60{3}c\n([\s\S]*?)\n\x60{3}/g)].at(-1)?.[1];
 return block?.trimEnd().endsWith(');')?block:'';
}
function signatureButton(){
 return publicSignature()&&!ex.source?button('insertContract',icon('code',15)+' Insert declarations','subtle'):'';
}
function insertIntoBlank(text){
 const code=$('#code');
 if(!code||code.readOnly||!text)return;
 if(code.value){toast('The editor already contains code. Your work is unchanged.');return}
 code.setRangeText(text,0,0,'end');code.focus();code.dispatchEvent(new Event('input'));
}
actionHandlers.insertContract=()=>insertIntoBlank(publicSignature());
actionHandlers.useStarter=()=>insertIntoBlank(ex.starter);
actionHandlers.gotoChange=()=>$('.roundChange').scrollIntoView({block:'center'});
actionHandlers.changeRule=()=>drillAction('change');
function renderDraft(){
 const journal=['journal','experiment'].includes(ex.kind)&&!ex.clocked;
 const trace=ex.kind==='response';
 const coded=!journal&&!trace&&ex.kind!=='quiz';
 const content=coded?studioEditor():`<div class="quizBox">${ex.kind==='quiz'?answers(ex,selection,ex.done?ex.answer:null):
 `<label for="code">${trace?'Your answer':journal&&ex.rubric?'Experiment record':'Your explanation'}</label>${ex.kind==="experiment"&&!ex.done?button("measure","Run local probe","btn"):""}<div id="samples"></div>
 ${trace?'<small>Enter just the requested values in order, separated by spaces or commas. '+(ex.literal?'Match case exactly.':'Case is ignored.')+'</small>':''}
 <textarea class="notes" id="code" rows="${trace?3:13}" maxlength="32768" ${ex.done?'readonly':''}>${esc(ex.source)}</textarea><small id="saved" class="light">Saved locally</small>`}
 ${ex.done?'':button('dsubmit',journal?'Save & compare':'Check answer','primary')}<div id="output" role="status"></div></div>`;
 return `<div class="study ${ex.lesson?'pairedLesson':''}"><div class="studybar">${ex.lesson?link('map',icon('map',16)+' Skill map','subtle'):ex.contest?link('practice/rounds',icon('back')+' All rounds','subtle'):link('practice',icon('back')+' Practice','subtle')}
 ${ex.lesson?link('lecture/'+ex.lesson.topic,'Chapter & notes','subtle'):ex.lecture?link('lecture/'+ex.lecture,'Return to lecture','subtle'):''}<span class="line"></span>
 ${ex.skill?link('map/'+ex.skill,ex.skill,'skillLink'):''}
 ${ex.timer&&!ex.done?'<strong id="timer"></strong>':group(ex.done?'Saved copy':'~'+ex.minutes+' min')}</div>
 <div class="split"><article class="paper">${ex.lesson?lessonOpening(ex.lesson):group(ex.type+' · v'+ex.version)+'<h1>'+esc(ex.title)+'</h1>'}
 ${ex.scope?`<p class="callout">${ex.scope==='P'?'Partial check · The full task also requires independent review.':'Direct check · This scores the result for the stated task.'}
 Evidence · ${['code','shell'].includes(ex.kind)?'Implementation':trace?'Tracing':'Understanding'}.</p>`:''}
 ${ex.done?`<div class="passnote">${ex.outcome.unverified?'Self-check saved':ex.guided?'Guided build passed':ex.outcome.assisted?'Passed with support':ex.outcome.transfer?'Independent transfer':'Passed without hints'}</div>`:''}
 ${ex.guided?'<p class="callout">Guided build · The lecture contains a worked implementation. This check records practice and opens the next topic. Independent credit requires a different problem.</p>':''}
 ${ex.contest?'<small>Private tests · The clock is advisory. Submit when you’re ready.</small>':ex.clocked?'<small>Self-assessed round · The clock is advisory. Save your own final version before comparing. There are no private tests for this round.</small>':''}
 <div class="taskBrief" ${ex.lesson?'id="lessonExercise"':''}>${ex.lesson?group(ex.blankLab?'Your task · From scratch':'Your task'):''}${ex.clocked&&!ex.contest?lectureBody(ex.prompt):md(ex.prompt)}
 ${ex.contract?'<p>Implement this interface. The driver supplies <code>main</code>.</p><pre>'+esc(ex.contract)+'</pre>':''}${signatureButton()}${changePanel()}${(ex.examples||[]).map(([label,i,o])=>`<p class="exampleName">Example · <strong>${esc(label)}</strong> <small>input → expected output</small></p><pre>${esc(i)} → ${esc(o)}</pre>`).join('')}${ex.rubric?md(ex.rubric.join('\n\n')):''}</div>
 ${Object.entries(ex.files||{}).filter(([k])=>k!=='main').map(([k,v])=>'<details><summary>'+esc(k)+'</summary><pre>'+esc(v)+'</pre></details>').join('')}
 <div id="supports">${drillHelp()}</div>${ex.theory&&!ex.lesson?'<details><summary>Read the lesson</summary>'+md(ex.theory)+'</details>':''}
 ${ex.fullTask?'<h3>Still to demonstrate</h3>'+lectureBody(ex.fullTask):''}
 ${ex.notebook&&ex.done?link('studio/'+ex.notebook,'Try the full syllabus task '+icon('arrow')):''}
 ${ex.prelude?'<details open><summary>Provided interface</summary><pre>'+esc(ex.prelude)+'</pre></details>':''}
 ${ex.harness?'<details><summary>Test driver</summary><pre>'+esc(ex.harness)+'</pre></details>':''}
 ${ex.lesson?lessonReading(ex.lesson):''}</article>
 <section class="work panel ${coded?'code':''}" id="work">${content}</section></div></div>`;
}
pageHandlers.draft=async id=>{
 const result=await api('draft/'+id);
 if(result.lessonKey)result.lesson=await lessonBook(result.lessonKey);
 if(result.contest)library=await api('library');
 if(path()!=='draft/'+id)return '';
 ex=result;beginFocus();selection=ex.outcome?.selection??null;
 if(ex.unit)return steps.lesson();
 return renderDraft();
};
mounts.draft=()=>{
 if(ex.unit)return steps.mount();
 if(ex.lesson){
  const book=ex.lesson,details=$('.lessonChapter'),box=details.querySelector('.chapter');
  osVisuals.attach(details,book.topic,undefined,{closed:true,label:'Background animation'});
  details.ontoggle=()=>{
   if(!details.open||box.childElementCount)return;
   box.innerHTML=lectureBody(book.body);
   typesetLecture(box);
  };
 }
 if(ex.timer&&!ex.done)countdown(Date.parse(ex.born)+ex.timer*1000);
 if($('#code')){
  if($('#hi'))setupEditor();
  else $('#code').oninput=sourceChanged;
  $('#code').readOnly=ex.done;
 }
 $('#output').innerHTML=drillFeedback(ex);
 if(ex.kind==='sv')steps.centerSignal();
};
function sourceChanged(){
 ex.dirty=true;$('#saved').textContent='Unsaved';
 clearTimeout(savedTimer);savedTimer=setTimeout(()=>flush().catch(e=>toast(e.message)),450);
}
async function drillAction(op){
 const box=$('#code');
 if(box)box.readOnly=true;
 try{
  await flush();
  if(op==='run'){
   const r=await runProgram();
   $('#output').innerHTML=r.trace?steps.waveform(r.trace):programOutput(r);return;
  }
  if(['check','submit'].includes(op))$('#output').innerHTML='<div class="idle">Checking…</div>';
  const next=await api('draft',{op,draft:ex.draft,revision:ex.revision,choice:selection,seconds:focusSeconds(),prediction:$('#pathPrediction')?.value});
  ex={...next,stdin:ex.stdin,lesson:ex.lesson,lessonKey:ex.lessonKey};
  if(ex.done&&ex.lesson){
   ex.lesson.activities.find(a=>a.id===ex.lessonKey).passed=true;
   data.plan=await api('plan');
  }
  if(['hint','reveal'].includes(op)){
   $('#supports').innerHTML=drillHelp();
   if(ex.placement)$('#supports').scrollIntoView({block:'nearest'});
   return;
  }
  beginFocus();clearInterval(activeTimer);
  if(ex.done&&(ex.placement||ex.returnDay))await refresh();
  app.innerHTML=renderDraft();mounts.draft();
  window.crash?.react(ex.outcome);
  if(ex.done&&ex.placement){$('.pathFinish').scrollIntoView({block:'nearest'});return}
  if(op==='change'){$('.roundChange').scrollIntoView({block:'center'});return}
  if(ex.done&&!ex.returnDay&&!ex.lesson&&!ex.contest)await suggest($('#output'));
  $('#output').scrollIntoView({block:'nearest'});
 }catch(e){$('#output').innerHTML='<div class="bad">'+esc(e.message)+'</div>'}
 finally{if(box)box.readOnly=ex.done;}
}
function asideOffer(o){
 return `<div class="quick"><div class="between">${coachPortrait()}<div>${group(o.group+' · '+duration(o.timer))}<h3>Up for a surprise?</h3></div></div>
 <p>${o.last?'You last tried this on '+esc(dateString(o.last))+'. ':''}The clock starts when you accept.</p>
 <div class="actions">${button('accept','Accept','primary')}${button('defer','Another time','subtle')}</div></div>`;
}
async function suggest(el,manual=false){
 if(!manual&&sessionStorage.getItem('skip-'+data.today))return;
 const o=await api('offer',{manual});
 if(!o.id)return manual?toast('No eligible short challenges yet.'):null;
 offerCache=o;
 if(manual)show('Coach’s invitation',asideOffer(o));
 else if(el?.isConnected&&!$('#timer'))el.insertAdjacentHTML('beforeend',asideOffer(o));
}
function dayPlan(p){
 return `<details class="panel dayPlan" ${!data.next||p.changed?.length?'open':''}><summary>${icon('clock')}<span>Adaptive programme<small>${p.spent} min recorded today · ${p.budget} min target</small></span></summary>
 ${p.changed?.length?link('review',p.changed.length+' blind challenge'+(p.changed.length>1?'s':'')+' ready in Review '+icon('arrow'),'subtle'):''}
 ${p.picks.map(x=>`<div class="between">${x.route?link(x.route,esc(x.title),'subtle'):esc(x.title)}<small>${x.reason} · ${x.minutes} min</small></div>`).join('')||'<p>You’ve reached today’s target. Keep going whenever you like.</p>'}
 ${p.free>0?'<small>'+p.free+' min free for a stretch problem or notes.</small>':''}
 <div class="actions">${link('practice','More practice','subtle')}${button('settings','Adjust plan','subtle')}</div></details>`;
}
function preferences(){
 const f=data.plan.settings;
 return `<div class="filters">${picker('frequency','Surprises',asMap(['Off','Rare','Occasional','Often']),f.frequency)}
 ${picker('priority','Current priority',{C:'C programming',H:'Hardware',L:'Linux',A:'Algorithms',S:'SystemVerilog',Balanced:'Balanced'},f.priority)}
 <label>Daily minutes<input id="budget" type="number" min="5" max="480" value="${f.budget}" required></label>
 ${button('prefs','Update plan','primary')}</div>${link('history','Submission history & notes','subtle')}`;
}
Object.assign(actionHandlers,{
 measure:async()=>{
  const probe=await api('measure',{});
  if(probe.error)throw Error(probe.error);
  $('#samples').innerHTML='<p>'+esc(probe.units)+' · checksum '+probe.checksum+'</p><pre>'+esc('Rows '+probe.baseline.join(' ')+'\nColumns '+probe.variant.join(' '))+'</pre><details><summary>Probe source</summary><pre>'+esc(probe.source)+'</pre></details>';
  const box=$('#code');
  for(const name of ['baseline','variant','units']){
   box.value=box.value.replace(new RegExp('^'+name+':[ \t]*$','im'),s=>s.trim()+' '+(name==='units'?probe.units:probe[name].join(' ')));
  }
  sourceChanged();
 },
 choose:id=>chooseExercise(id),fresh:id=>startDraft(id),blank:id=>startDraft(id,true),
 personal:id=>startDraft(id,false,false,timedGroup(shelf.tasks.find(t=>t.id===id))),
 mystery:id=>startDraft(id,false,true),mblank:id=>startDraft(id,true,true),
 moreTasks:()=>{pageSize+=24;filterMenu(false)},
 clearFilter:()=>{
  filterValues={};
  for(const k of filterKeys)$('#'+k).value=k==='mode'?'0':'';
  if(path()!=='practice'){
   history.replaceState(null,'','#practice');
   currentRoute='practice';
  }
  filterMenu();
 },
 shuffle:()=>subset.length?chooseExercise(subset[Math.floor(Math.random()*subset.length)].id):toast('No matching exercises.'),
 blind:()=>{
  const choices=subset.filter(t=>!['steps','build','lab'].includes(t.origin));
  return choices.length?chooseExercise(choices[Math.floor(Math.random()*choices.length)].id,true):toast('Choose an independent exercise for a blind challenge.');
 },
 guide:()=>$('#supports').scrollIntoView({block:'center'}),
 dhint:()=>drillAction('hint'),dreveal:()=>drillAction('reveal'),dsubmit:()=>drillAction('submit'),
 surprise:()=>suggest(null,true),accept:()=>startDraft(offerCache.id,false,true,offerCache.group),
 defer:()=>{dismiss();$('.quick')?.remove();sessionStorage.setItem('skip-'+data.today,1);toast('Deferred. No progress change.')},
 draftInfo:()=>show('Practice copy',`<p>Each copy has its own history. Your original file stays intact.</p><div class="actions">${button('download','Save draft copy')}${button('reload','Reload saved copy')}</div>`),
 prefs:async()=>{
  if(!$('#budget').reportValidity())return;
  await api('prefs',{frequency:$('#frequency').value,priority:$('#priority').value,budget:+$('#budget').value});
  await refresh();dismiss();
  if($('.dayPlan'))$('.dayPlan').outerHTML=dayPlan(data.plan);
  toast('Your schedule is updated.');
 }
});


pageHandlers.blind=async id=>{
 if(!/^[a-z0-9-]+$/.test(id))throw Error('Unknown challenge.');
 return `<section class="narrow panel reader">${group('Cold challenge')}<h1>Which technique fits?</h1><p>Start from the problem statement. The subject and skill will be revealed after you solve it.</p>${button('mystery/'+id,'Open challenge','primary')}</section>`;
};
pageHandlers.debrief=async()=>{
 const old=(await api('reflections')).find(x=>x.day===data.today);
 return `<section class="narrow panel reader">${group('Reflection · '+data.today)}<h1>What shifted today?</h1><p>Record a prediction you got wrong, the smallest case that exposed it and the rule you’ll try next time.</p>
 <textarea id="dailyNote" rows="8" maxlength="5000" class="notes" data-rev="${old?.revision||0}">${esc(old?.body)}</textarea>
 <div class="actions">${button('reflectToday','Save reflection','primary')}${link('history','History & notes')}</div></section>`;
};
actionHandlers.reflectToday=async()=>{
 const el=$('#dailyNote');
 const r=await api('reflect',{body:el.value,day:data.today,revision:+el.dataset.rev});
 el.dataset.rev=r.revision;toast('Reflection saved.');
};
function continuingDay(){
 const p=data.plan;
 const start=p.picks.find(x=>x.route);
 return `<div class="shell">
 <section class="hero scene5"><div class="heroCopy"><div class="meta">${dateString(data.today)} · ${p.budget} min target</div>
 <h1>${start?'Ready for another round?':'A good place to pause'}</h1>
 <p>${start?'Start with '+esc(start.title)+'. I’ll adjust the rest of the day as you go.':'Save a reflection or choose a fresh problem whenever you like.'}</p>
 <div class="heroRow">${link(start?.route||'debrief',start?'Start session '+icon('arrow'):'Reflect','cta')}<span>${icon('clock')} ${p.spent} min recorded</span></div></div></section>
 ${steps.strip()}
 <div class="board"><section><div class="rowHeading"><h2>Today’s plan</h2>${link('debrief','Write a reflection','subtle')}</div>
 ${dayPlan(p)}
 <div class="panel reader"><h2>Keep exploring</h2><p>Revisit an unfinished workshop, open a lecture or choose a challenge with the subject hidden.</p>
 <div class="actions">${link('recognition','Rapid recognition')}${link('connections','Connections')}${link('library','Lectures')}${link('practice','Practice')}${link('evolution','See progress','subtle')}</div></div></section>${courseList(0)}</div></div>`;
}
