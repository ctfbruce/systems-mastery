
'use strict';
const dateString=s=>new Date(s+'T12:00').toLocaleDateString(undefined,{weekday:'short',month:'short',day:'numeric'});
async function refresh(){
 data=await api('state');data.plan=await api('plan');nav(path().split('/')[0]);
 window.mapEvidence=data.marks;
 window.courseTasks=allTasks();
 window.nextLesson=data.plan.path.next;
}
window.recordMark=async(k,mark)=>{
 try{await api('marks',{marks:{[k]:mark}});}catch(e){toast(e.message)}
};
function historyPage(offset=0){
 const effort=allTasks().filter(t=>t.done&&(t.assisted||t.failures>=2));
 return `<section class="narrow">${group('Week 01')}<h1>Your history</h1>
 <div class="metrics">${[[data.done+' / '+data.total,'Tasks passed'],[data.independent,'Without hints'],[data.reviews,'Recall attempts']].map(([v,l])=>`<div class="panel"><strong>${v}</strong><small>${l}</small></div>`).join('')}</div>
 ${data.labsTotal?`<p class="sub labTotal">Independent workshops · ${data.labsDone} of ${data.labsTotal} passed</p>`:''}
 ${effort.length?`<div class="panel attempts"><h2>Worth another try</h2><p>These tasks took help or several attempts. Try to describe the rule and a case that breaks it before reopening your source.</p>${effort.map(taskLink).join('')}</div>`:''}
 <div class="actions">${offset?link('history/'+Math.max(0,offset-120),'Newer attempts'):''}${data.attempts>offset+120?link('history/'+(offset+120),'Older attempts'):''}</div>
 <div class="panel attempts"><h2>${offset?'Earlier':'Recent'} attempts</h2>
 ${data.history.length?data.history.map(r=>`<button class="item" data-action="record/${r.id}"><span class="tile ${r.verified?(r.ok?'yes':'no'):''}">${icon(r.verified?(r.ok?'check':'x'):'list')}</span><span class="grow">${esc(r.title)}<small>${r.verified?r.mode:'Ungraded record'} · ${new Date(r.at).toLocaleString()}${r.assisted?' · Assisted':''}</small></span>${icon('right',16)}</button>`).join(''):`<p>Your first check will appear here. Every attempt keeps its code and results.</p>${link('today','Open Today','primary')}`}</div>
 ${(data.reflections||[]).map(d=>`<div class="panel reader">${group(d.day+' · Reflection')}<p class="preserve">${esc(d.body)}</p></div>`).join('')}
 ${data.days.filter(d=>d.note).map(d=>`<div class="panel reader">${group('Day '+d.day+' · Debrief')}<p class="preserve">${esc(d.note)}</p>${link('reflect/'+d.day,'Open note','subtle')}</div>`).join('')}</section>`;
}
async function inspectAttempt(n){
 const r=await api('attempt/'+n);
 const t=findTask(r.exercise);
 show(r.title||t?.title||'Recall question',`<p>${new Date(r.at).toLocaleString()} · ${r.mode}${r.assisted?' · Assisted':''}</p>
 ${md(r.result.prompt||r.prompt)}<small>Version ${r.version} · ${r.legacy?'Original record':r.verified?'Graded attempt':'Practice record'}</small>
 ${r.result.question?`<p><b>${inline(r.result.question)}</b></p>`:''}
 ${r.mode==='review'?`<p class="${r.ok?'good':'bad'}">${r.ok?'Correct':'Missed'}</p>`:r.result.unverified?'Self-check':feedback(r.result)}
 ${typeof r.answer==='string'?`<h3>${r.verified?'Saved source':'Saved work'}</h3><pre>${esc(r.answer)}</pre>`:`<p>Your choice · ${inline((r.result.choices||r.result.options||[])[r.answer]??Number(r.answer)+1)}</p>`}
 ${r.result.explain?md(r.result.explain):''}
 ${r.run?.startsWith('draft:')?link('draft/'+r.run.split(':')[1],'Open saved copy','primary'):t?link('learn/'+t.id,'Open exercise','primary'):''}`);
}
function reviewPage(){
 const q=data.queue;
 return `<section class="narrow">${group('Spaced practice')}<h1>Review</h1>
 <div class="panel reader"><div class="tile">${icon('review',24)}</div>
 <h2>${data.due?data.due+' due for recall':data.upcoming?'Caught up for today':'Your first review'}</h2>
 <p>${data.due?`Take ${q.length} questions in this round. A missed answer returns tomorrow. Count these toward the ten-minute warm-up. Extra cards can wait.`:data.upcoming?'Next review on '+dateString(data.upcoming)+'. Continue with the next session when you’re ready.':'Complete a day to unlock four short questions the following morning. Try answering without opening the lesson.'}</p>
 <div class="actions">${q.length?button('recall','Start review '+icon('arrow'),'primary'):''}${link(q.length&&data.next?(dayBy(data.active).warm?'learn/'+data.next:'warm/'+data.active):'today',q.length&&data.next?'Practise first':'Go to today',q.length?'btn':'primary')}</div></div>
 ${reviewExtras()}
 <div class="panel reader"><h3>Cold practice</h3><p>Trace an example, diagnose a failure or build from scratch. A quiz can’t refresh an implementation.</p>${link("practice/due","See due exercises","primary")} ${link("practice","All variations","subtle")}</div>
 <div class="panel reader"><h3>How the intervals grow</h3><p>After one day, a correct answer moves your next review out by three days. Clean streaks grow to 7, 21 and 60 days. After a miss, estimated recall stability can shorten these gaps. Practical reviews depend on your separate implementation record.</p><p>Skill map self-ratings have a separate review queue. They never substitute for passing an exercise.</p>${link('map/review','Map review '+icon('arrow'),'subtle')}</div></section>`;
}
async function recall(){
 if(!reviewBatch.length){
  sessionStorage.setItem('review-'+data.today,'done');
  await refresh();
  app.innerHTML=`<div class="narrow"><section class="panel reader">${group('Spaced practice')}<h1>Review complete</h1><p>Try to name one mistake you can avoid tomorrow. ${data.due?'There are more cards available when you want them.':'Your next review is scheduled.'}</p>${link('today','Continue session '+icon('arrow'),'primary')}</section></div>`;
  return;
 }
 currentCard=await api('review/'+reviewBatch[0]);selection=null;
 // Keep the same order when giving feedback. Store the original choice ID.
 const order=currentCard.choices.map((_,i)=>i);
 for(let i=order.length-1;i>0;i--){
  const j=Math.floor(Math.random()*(i+1));
  [order[i],order[j]]=[order[j],order[i]];
 }
 currentCard.order=order;
 app.innerHTML=`<section class="narrow">${link('today',icon('back')+' Today','subtle')}<div class="panel reader">${group('Day '+currentCard.day+' recall · '+reviewBatch.length+' left')}<h2>${inline(currentCard.question)}</h2>${answers(currentCard)}<div id="reviewAnswer">${button('rate','Check answer','primary')}</div></div></section>`;
}
async function rate(){
 if(selection===null)return toast('Choose an answer first.');
 const r=await api('review',{id:reviewBatch[0],answer:selection});
 reviewBatch.shift();
 await refresh();
 $('.answers').outerHTML=answers(currentCard,selection,r.answer);
 $('#reviewAnswer').innerHTML=`<div class="${r.ok?'good':'bad'}">${r.ok?'Correct':'Try it again tomorrow'}</div>${md(r.explain)}<p>Next review · ${dateString(r.due)}</p>${button('more',reviewBatch.length?'Next question':'Finish review','primary')}`;
 window.crash?.react(r,$('#reviewAnswer'));
 currentCard=null;
}
function settings(){
 show('Local profile',`${preferences()}${window.crash?.settings()||''}<p>One learner on this machine. Your source files and progress stay in your local data folder.</p>
 <pre>${esc(data.home)}/</pre>
 <p>Set <code>MASTERY_HOME</code> before launch to use another profile. Copy the whole folder with the app stopped to make a backup.</p>
 <h3>Bring over your offline skill map</h3><p>Use “Export self-assessments” at the bottom of the updated standalone map in its original browser. Import the saved JSON below. Matching self-ratings will be updated. Graded attempts stay separate.</p>
 <input type="file" id="import" accept=".json"><div class="actions">${button('import','Import marks')}</div>`);
}
function plan(){
 show('How your week works',`<p>Course days follow what you finish. Reviews and return problems follow the calendar. Return after a break and you will find the same unfinished task waiting.</p>
 <h3>Three hours at your pace</h3><p>Reserve 10 minutes each for the warm-up, a break and notes. Spend the other 150 on guided tasks and independent C workshops. The estimates adapt to completed work, with separate figures for the two kinds of practice. You can edit your time after paper work or interruptions.</p>
 <p>Five workshops unlock together when you finish the required tasks. Pick any, or take the next suggestion. Stop when you need to. Each workshop keeps its own source, checks and history.</p>
 <h3>What comes next?</h3><p>Try a diagnostic first. Passing it independently makes the listed drills optional. Guided tasks remain available. One week later you’ll tackle a changed problem. Two failed attempts offer a smaller example. Hints and revealed solutions stay visible as assistance. Use the bus and ferry tasks to test transfer.</p>
 <p>Explore all five disciplines in the map. Try a few guided steps in C or SystemVerilog, then open the matching lecture for deeper reading.</p>`);
}
async function render(){
 let r=path();
 if(r==='path'||r.startsWith('path/')){
  // Old bookmarks still open the corresponding topic in the skill map.
  const key=r.split('/')[1]?.replace(/^to-/,'')||'';
  const topic=key.match(/^(?:step-)?([chals]\d{3})(?:-\d+)?$/i)?.[1];
  r=topic?'map/'+topic.toUpperCase():/^P\d{3}$/.test(key)?'cpu':'map';
  history.replaceState(null,'','#'+r);
 }
 const [page,id]=r.split('/'),token=++loadNo;
 if(working){history.replaceState(null,'','#'+currentRoute);return toast('Finish this check before leaving.');}
 try{await flush();if(leaveView)await leaveView();leaveView=null;clearInterval(activeTimer)}catch(e){history.replaceState(null,'','#'+currentRoute);toast(e.message);return}
 dismiss();$('#toast').hidden=true;
 ex=null;report=null;selection=null;currentCard=null;
 currentRoute=r;
 try{
  await refresh();if(token!==loadNo)return;
  if(page==='today'||page==='steps'||page==='draft'){
   const course=await api('steps');if(token!==loadNo)return;
   steps.load(course);
  }
  let html='';
  const day=dayBy(+id);
  if(Object.hasOwn(pageHandlers,page))html=await pageHandlers[page](id);
  else if(page==='learn'||page==='preview'){
   const t=findTask(id);if(!t)throw new Error('Unknown exercise.');
   if(!t.ready)html=preview(t);
   else{
    const lessonData=await api('lesson/'+id);if(token!==loadNo)return;
    ex=lessonData;beginFocus();
    report=ex.same?ex.previous:null;selection=report?.selection??null;
    html=lesson();
   }
  }else if(page==='map'){
   window.lectureIndex=(await api('library')).items;
   const target=/^(?:review|overview|[CHLAS](?:\d{3}(?:\.\d+)?)?)$/.test(id)?id:'overview';
   html=`<iframe class="mapFrame" title="Skill map" src="/skill-map.html#${target}"></iframe>`;
  }else if(page==='review')html=reviewPage();
  else if(page==='history'){
   data.reflections=await api('reflections');
   const offset=Number(id)||0;
   if(offset)data.history=await api('archive/'+offset);
   html=historyPage(offset);
  }
  else if(page==='reflect'&&day)html=reflect(+id);
  else if(page==='warm'&&day)html=warm(+id);
  else if(page==='today'&&!data.next)html=continuingDay();
  else html=dashboard(page==='day'&&day?+id:data.active);
  if(token!==loadNo)return;
  app.innerHTML=html;
  scrollTo(0,0);
  if(Object.hasOwn(mounts,page))mounts[page](id);else if(ex?.kind==='code')setupEditor();
  window.crash?.mount(page,id);
 }catch(e){
  app.innerHTML=`<section class="narrow panel reader"><h1>Couldn’t open this page</h1><p>${esc(e.message)}</p>${link('today','Go to today','primary')}</section>`;
 }
}
async function act(action){
 const [a,id]=action.split('/');
 if(Object.hasOwn(actionHandlers,a))return actionHandlers[a](id,action);
 if(ex?.draft&&['run','submit','check'].includes(a))return drillAction(a);
 switch(a){
  case 'dismiss':return dismiss();
  case 'settings':return settings();
  case 'plan':return plan();
  case 'lesson':$('.lessonText').scrollIntoView({block:'start'});return;
  case 'jump':$('#work').scrollIntoView({block:'start'});return;
  case 'tasks':return chooseTask();
  case 'pace':return timeDialog(+id);
  case 'setTime':case 'autoTime':return adjustTime(+id,a==='autoTime');
  case 'run':case 'check':case 'submit':return tryTask(a);
  case 'hint':return assistance();
  case 'answer':
    return show('Reveal the solution?',`<p>Try the task once first. Viewing the solution records an assisted attempt. You still need to submit your own answer.</p><div class="actions">${button('reveal','Show solution','primary')}${button('dismiss','Keep trying')}</div>`);
  case 'reveal':dismiss();return assistance(true);
  case 'compare':case 'repair':{
    const detail=$(a==='repair'?'.repair':'.worked');
    if(detail){detail.open=true;detail.scrollIntoView({block:'center'});}
    return;
  }
  case 'files':return files();
  case 'trial':return trial();
  case 'experiment':return experiment();
  case 'download':{
   return saveBlob(ex.id+(ex.kind==='sv'?'.sv':ex.kind==='shell'?'.sh':'.c'),$('#code').value);
  }
  case 'reload':
   clearTimeout(savedTimer);ex.dirty=false;ex.conflict=false;dismiss();working=false;return render();
  case 'warmed':
    await api('warmup',{day:+id});location.hash='#learn/'+(dayBy(+id).tasks.find(required)||dayBy(+id).tasks[0]).id;return;
  case 'break':
    return show('Time for a break',`<p>You’ve cleared the first block. Take ten minutes away from the screen whenever you need a break. Your work is saved.</p>`+link('learn/'+id,'Begin block 02 '+icon('arrow'),'primary'));
  case 'note':await api('note',{day:+id,body:$('#note').value});return toast('Debrief saved.');
  case 'record':return inspectAttempt(id);
  case 'recall':reviewBatch=data.queue.slice();sessionStorage.setItem('review-'+data.today,'started');return recall();
  case 'rate':return rate();
  case 'more':return recall();
  case 'import':{
   const file=$('#import').files[0];
   if(!file||file.size>150000)throw new Error('Choose a small map JSON file.');
   const marks=JSON.parse(await file.text());
   await api('marks',{marks});dismiss();toast('Self-assessments imported.');working=false;return render();
  }
 }
}
document.addEventListener('click',async e=>{
 const a=e.target.closest('a');
 if(a&&a.hash){if(working){e.preventDefault();return}if(a.hash===location.hash){e.preventDefault();await render()}else dismiss();return;}
 const b=e.target.closest('button');
 if(!b||working)return;
 if(b.dataset.answer!==undefined){selectAnswer(+b.dataset.answer);return}
 if(!b.dataset.action)return;
 working=true;
 try{await act(b.dataset.action)}
 catch(e){toast(e.message)}
 finally{working=false;}
});
window.addEventListener('hashchange',render);
window.addEventListener('beforeunload',e=>{if(ex?.dirty){e.preventDefault();e.returnValue=true;}});
window.addEventListener('focus',async()=>{
 if(!ex||ex.cpu||ex.draft||ex.interview||working||ex.kind!=='code'||ex.dirty||pendingSave||dialog.open)return;
 const old=ex;
 try{
  const fresh=await api('lesson/'+ex.id);
  if(old===ex&&!ex.dirty&&!working&&(fresh.revision!==ex.revision||fresh.done!==ex.done)){
   await render();toast('Loaded your external changes.');
  }
 }catch(e){toast(e.message)}
});
render();

