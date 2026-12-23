
'use strict';
const $=q=>document.querySelector(q), $$=q=>[...document.querySelectorAll(q)];
const app=$('#app'),dialog=$('#dialog');
const shapes={
 home:'M3 11 12 3l9 8v10h-6v-7H9v7H3z',map:'m3 6 6-3 6 3 6-3v15l-6 3-6-3-6 3zM9 3v15m6-12v15',
 review:'M3 11a9 9 0 1 1 2 7M3 5v6h6m3-4v5l3 2',history:'M4 20h16M6 16v-5m6 5V4m6 12V8',
 clock:'M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0M12 7v5l3 2',
 arrow:'M4 12h15m-6-6 6 6-6 6',right:'m9 6 6 6-6 6',back:'m10 6-6 6 6 6M4 12h16',
 check:'m5 12 4 4L19 6',x:'M6 6l12 12M6 18 18 6',close:'M6 6l12 12M6 18 18 6',
 code:'m8 7-5 5 5 5m8-10 5 5-5 5m-3-13-2 16',quiz:'M4 4h16v16H4zM8 9h8m-8 5h4',
 flash:'M14 2 4 14h7l-1 8 10-13h-7z',play:'M6 4v16l13-8z',key:'M8 15c0-3-3-3-3-7a7 7 0 1 1 14 0c0 4-3 4-3 7H8zm2 4h4m-3 3h2',
 flag:'M5 21V4q4-3 8 0t7 0v10q-3 3-7 0t-8 0',cup:'M4 8h13v7a4 4 0 0 1-4 4H8a4 4 0 0 1-4-4zm13 2h2a3 3 0 0 1 0 6h-2M7 3v2m4-2v2',
 copy:'M8 8h12v13H8zM16 8V3H3v13h5',terminal:'m4 6 6 6-6 6m9 0h7',list:'M4 6h1M4 12h1M4 18h1M9 6h11M9 12h11M9 18h11'
};
const icon=(i,n=18)=>`<svg aria-hidden="true" width="${n}" height="${n}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="${shapes[i]}"/></svg>`;
const esc=v=>String(v??'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
const inline=v=>esc(v).replace(/`([^`]+)`/g,'<code>$1</code>').replace(/\*\*([^*]+)\*\*/g,'<b>$1</b>');
function md(raw){
 return String(raw||'').trim().split('```').map((part,i)=>{
  if(i%2)return `<pre>${esc(part.replace(/^(c|text|sh|bash)?\s*\n/,'').trimEnd())}</pre>`;
  return part.trim().split(/\n\s*\n/).filter(Boolean).map(p=>{
   if(/^## /.test(p))return `<h3>${inline(p.slice(3))}</h3>`;
   if(p.startsWith('- '))return '<ul>'+p.split(/\n- /).map(x=>'<li>'+inline(x.replace(/^- /,''))+'</li>').join('')+'</ul>';
   return '<p>'+inline(p).replace(/\n/g,'<br>')+'</p>';
  }).join('');
 }).join('');
}
const button=(action,label,cls='btn')=>`<button class="${cls}" data-action="${esc(action)}">${label}</button>`;
const link=(to,label,cls='btn')=>`<a class="${cls}" href="#${esc(to)}">${label}</a>`;
const num=i=>String(i).padStart(2,'0');
const group=text=>`<span class="eyebrow">${esc(text)}</span>`;
const ribbon=p=>`<div class="track"><i style="width:${p}%"></i></div>`;
const dayBy=n=>data.days[n-1];
const allTasks=()=>guidedTasks().concat(data.days.flatMap(d=>d.practice||[]));
const dayDone=d=>d.tasks.every(t=>!required(t));
const findTask=id=>allTasks().find(t=>t.id===id);
const dayTitle=n=>`Day ${num(n)} of 07`;
let data,ex,working,selection,report,loadNo=0,savedTimer,toastTimer,pendingSave=null;
let enteredAt,currentRoute,reviewBatch=[],currentCard;
const path=()=>location.hash.slice(1)||'today';
async function api(route,payload){
 const options=payload===undefined?{}:{method:'POST',headers:{'X-Mastery':'week','Content-Type':'application/json'},body:JSON.stringify(payload)};
 const response=await fetch('/api/'+route,options);
 const res=await response.json();
 if(!response.ok)throw Object.assign(new Error(res.message||'The local service could not respond.'),{status:response.status});
 return res;
}
function toast(message){
 clearTimeout(toastTimer);$('#toast').textContent=message;$('#toast').hidden=false;
 toastTimer=setTimeout(()=>{$('#toast').hidden=true},4300);
}
function show(title,body){
 dialog.innerHTML=`<div class="dlgHead"><h2 id="dtitle">${esc(title)}</h2><button class="round" aria-label="Close" data-action="dismiss">${icon('close')}</button></div><div class="dlgBody">${body}</div>`;
 if(!dialog.open)dialog.showModal();
 dialog.scrollTop=0;
}
function dismiss(){if(dialog.open)dialog.close()}
dialog.onclick=e=>{if(e.target===dialog){const b=dialog.getBoundingClientRect();if(e.clientX<b.left||e.clientX>b.right||e.clientY<b.top||e.clientY>b.bottom)dismiss()}};
function nav(active){
 const items=[['today','home','Today'],['map','map','Skill map'],['cpu','chip','CPU course'],['practice','code','Practice'],['review','review','Review']];
 // Occasional destinations share one menu. A phone lists them in the scrolling row.
 const more=[['interview','interview','Interview'],['evolution','evolution','Evolution']];
 active=({steps:"practice",lesson:"practice",recognition:"practice",connections:"practice",return:"review",discover:"map",history:"evolution",library:"map",lecture:"map",draft:"practice",studio:"practice",session:"interview"})[active]||active;
 const every=items.concat(more);
 const sel=every.some(([key])=>key===active)?active:'today';
 const entry=([k,id,title])=>`<a href="#${k}" ${k===sel?'aria-current="page"':''}>${icon(id)}${title}${k==='review'&&data.due?`<b>${data.due}</b>`:''}</a>`;
 const tucked=more.find(([k])=>k===sel);
 $('#navigation').innerHTML=items.map(entry).join('')+
  `<div class="navMore${tucked?' here':''}"><button type="button" aria-expanded="false" aria-controls="navMenu">${tucked?tucked[2]:'More'}</button>
  <div class="navMenu" id="navMenu">${more.map(entry).join('')}</div></div>`;
 const cpu=$('#navigation a[href="#cpu"]');
 cpu.setAttribute('aria-label','CPU course');
 cpu.innerHTML=icon('chip')+'<span>CPU<span class="wideLabel"> course</span></span>';
 document.title=every.find(([k])=>k===sel)[2]+' · Systems Mastery';
}
function moreMenu(open){
 const box=$('.navMore');
 if(!box)return;
 box.classList.toggle('open',open);
 box.firstElementChild.setAttribute('aria-expanded',open);
}
document.addEventListener('click',e=>moreMenu(!!e.target.closest('.navMore>button')&&!$('.navMore.open')));
document.addEventListener('keydown',e=>{
 if(e.key!=='Escape'||!$('.navMore.open'))return;
 moreMenu(false);
 $('.navMore>button').focus();
});
const blocks=[
 ['First programs','Whole groups only'],['Decisions by value','Boundaries and guard clauses'],
 ['Reading a stream','Count and report'],['A change of venue','Independent implementation'],
 ['Bytes and positions','A view of your machine'],['Field boundaries','Shared hardware'],['Linux affinity','The ferry challenge']
];
function courseList(n){
 const mix=[['C','C programming'],['H','Hardware'],['L','Linux'],['A','Algorithms']].map(([k,title])=>{
  const tasks=allTasks().filter(t=>t.skill[0]===k);
  return tasks.length?`<div class="mix"><i class="lane mark${k}"></i>${title}<span>${tasks.filter(t=>t.done).length} / ${tasks.length} passed</span></div>`:'';
 }).join('');
 return `<aside class="side"><div class="panel week"><div class="between"><h2>This week</h2><span class="sub">${data.days.filter(dayDone).length} / 7 days</span></div>
 <div class="segments">${data.days.map(d=>`<i class="${dayDone(d)?'complete':data.active===d.day?'now':''}"></i>`).join('')}</div>
 <div class="weeklist">${data.days.map(d=>`<a href="#day/${d.day}" class="dayrow ${n===d.day?'sel':''}">
 <span class="num ${dayDone(d)?'done':''}">${dayDone(d)?icon('check',16):num(d.day)}</span><div><strong>${esc(d.label)}</strong><span>${esc(d.title)}</span></div>
 ${d.day===data.active&&data.next?'<b class="tag">Current</b>':icon('right',15)}</a>`).join('')}</div></div>
 <div class="panel mini">${group('Week 01 · Practice by subject')}<div class="stack">${mix}</div>
 <p>The week puts C first. Later sessions pair it with hardware and Linux. Unfinished work stays open until you finish it.</p>
 <div class="actions">${link("recognition","Rapid recognition","subtle")} ${link("connections","Connections","subtle")} ${link("library","Browse lectures","subtle")} ${link("history","History & notes","subtle")}</div>
 ${button('plan','How scheduling works '+icon('right',15),'subtle')}</div></aside>`;
}
function taskLink(t,recommended=false){
 const status=t.done?'complete':t.ready&&!t.optional&&(!t.workshop||recommended===true)?'now':'later';
 return `<a class="item ${status}" href="#${t.ready?'learn':'preview'}/${t.id}">
  <span class="tile">${icon(t.done?'check':t.kind,20)}</span><span class="grow">${esc(t.title)}
  <small>${t.workshop?(recommended===true?'In your plan':'C workshop'):t.kind==='code'?'C exercise':'Knowledge check'}${t.assisted?' · Assisted':''}${t.done?' · Passed':t.optional?' · Optional after diagnostic':''}</small></span>
  <span class="time">${t.done&&t.seconds?Math.max(1,Math.round(t.seconds/60)):t.minutes} min</span>${icon('right',16)}</a>`;
}
// Today leads with one next step. Everything else waits in a short list below it.
function alsoToday(d){
 const passed=d.tasks.filter(t=>t.done).length,blind=data.plan.changed?.length||0;
 const count=(n,one)=>n?n+' '+one+(n>1?'s':''):'';
 const due=[count(data.due,'recall question')+(data.due?' due':''),count(blind,'blind challenge')+(blind?' ready':'')].filter(Boolean);
 const row=(to,symbol,title,detail,cls='')=>link(to,`<span class="tile">${icon(symbol,20)}</span>
  <span class="grow">${title}<small>${detail}</small></span>${icon('right',16)}`,'item '+cls);
 return `<section class="alsoToday"><h2>Also today</h2><div class="panel session">
  ${due.length?row('review','review','Review',due.join(' · '),'due'):''}
  ${row('day/'+d.day,'list','Week 01 · '+esc(d.title),dayTitle(d.day)+' · '+passed+' of '+d.tasks.length+' tasks passed · Warm-up, challenge and workshops')}
 </div></section>`;
}
function dashboard(n){
 const d=dayBy(n)||dayBy(data.active);
 // The week keeps its own page once the guided path leads.
 if(path()==='today'&&steps.primary())return `<div class="shell">${steps.hero()}${alsoToday(d)}</div>`;
 const done=dayDone(d),future=d.day>data.active,passed=d.tasks.filter(t=>t.done).length;
 const first=d.tasks.find(required);
 const optional=d.tasks.filter(t=>t.optional).length;
 const tryFirst=hasChallenge(d)&&!d.warm&&!passed;
 const reviewFirst=data.due&&!sessionStorage.getItem('review-'+data.today);
 const action=done?link('reflect/'+d.day,(d.pace?.suggested.length?'See workshops':'See recap')+' '+icon('arrow'),'cta'):future?link('today','Back to today '+icon('arrow'),'cta'):
  link(reviewFirst?'review':tryFirst?challengeRoute(d):d.warm||passed||d.placement?.finished?'learn/'+first.id:'warm/'+n,
  (reviewFirst?'Start review':tryFirst?(d.placement.draft?'Resume challenge':'Try a challenge'):d.warm||passed||d.placement?.finished?'Continue session':'Start session')+' '+icon('arrow'),'cta');
 return `<div class="shell">${path()==='today'?'':`<p class="backRow">${link('today',icon('back')+' Today','subtle')}</p>`}
 <section class="hero scene${d.day}"><div class="heroCopy">
 <div class="meta"><span>Week 01</span><i></i>${dayTitle(d.day)}${future?' · Preview':done?' · Complete':''}</div>
 <h1>${esc(d.title)}</h1><p>${esc(d.goal)}</p>
 <div class="heroRow">${action}<span>${icon('clock',17)} ${data.plan.budget===180?'3h target':data.plan.budget+'m target'}</span><span>${icon('list',17)} ${d.tasks.length} tasks${d.pace?' + '+d.practice.length+' labs':''}</span></div>
 </div></section>
 ${path()==='today'?steps.strip():''}
 ${coachBrief(d)}
 <div class="board"><section class="agenda"><div class="between"><h2>${n===data.active?"Today’s plan":'Session plan'}</h2><span class="sub">${passed} of ${d.tasks.length} passed${optional?' · '+optional+' optional':''}</span></div>
 ${d.day===data.active?dayPlan(data.plan):""}
 ${challengeCard(d)}
 ${resumeWorkshops(d)}
 ${done?workshopDeck(d):''}
 ${data.due&&d.day===data.active?link('review',icon('review')+' '+data.due+' recall questions due · Start with a short review '+icon('arrow'),'banner'):''}
 <a href="#warm/${d.day}" class="panel item warm"><span class="tile">${icon(d.warm?'check':'flash',21)}</span><span class="grow">Warm-up<small>${d.warm?'Completed · Revisit your predictions':'Make a prediction before you code'}</small></span><span class="time">${d.pace?10:20} min</span>${icon('right',16)}</a>
 ${[1,2].map(b=>`<div class="panel session"><div class="blockTitle"><div><span class="eyebrow">Block ${num(b)}</span><h3>${blocks[d.day-1][b-1]}</h3></div><span class="sub">${d.pace?d.tasks.filter(t=>t.block===b&&required(t)).reduce((s,t)=>s+t.minutes,0)+' min left':'75 min'}</span></div>${d.tasks.filter(t=>t.block===b).map(taskLink).join('')}</div>${b===1?`<div class="divider">${icon('cup')} ${d.pace?10:15} min break</div>`:''}`).join('')}
 ${done?'':workshopDeck(d)}
 <a href="#reflect/${d.day}" class="panel item warm"><span class="tile">${icon('flag',20)}</span><span class="grow">Debrief<small>Explain one decision in your own words</small></span><span class="time">10 min</span>${icon('right',16)}</a>
 </section>${courseList(d.day)}</div></div>`;
}
function warm(n) {
 const [title,context,q,reply,again]=warmups[n-1],d=dayBy(n);
 return `<section class="narrow">${link('day/'+n,icon('back')+' Session plan','subtle')}<div class="panel reader">
 ${group('Warm-up · Day '+num(n)+' · '+(d.pace?10:20)+' min')}<h1>${esc(title)}</h1><p>${esc(context)}</p>
 <div class="callout">${esc(q)}</div>
 <details><summary>Check my prediction</summary><p>${esc(reply)}</p></details>
 <h3>Try one change</h3><p>${esc(again)}</p>
 <p class="sub">Count due recall questions toward this warm-up. The time is a guide, so move on whenever your prediction is ready.</p>
 ${n<=data.active?button('warmed/'+n,'Continue '+icon('arrow'),'primary'):link('today','Return to today','primary')}</div></section>`;
}
function reflect(n){
 const d=dayBy(n),passed=d.tasks.filter(t=>t.done),solo=passed.filter(t=>t.independent);
 return `<section class="narrow">${link('day/'+n,icon('back')+' Session plan','subtle')}${dayDone(d)?workshopDeck(d):''}<div class="panel reader">${group('Debrief · 10 minutes')}
 <h1>${dayDone(d)?n===7?'Week one complete':'Day '+n+' complete':'Pause and reflect'}</h1>
 <p>${passed.length} of ${d.tasks.length} guided tasks passed. ${solo.length} solved without hints or the answer. ${d.tasks.some(t=>t.optional)?d.tasks.filter(t=>t.optional).length+' optional after your diagnostic.':''}</p>
 ${ribbon(100*(passed.length+d.tasks.filter(t=>t.optional).length)/d.tasks.length)}
 ${dayDone(d)&&n===7?`<div class="callout"><b>Across all seven days</b><p>${data.done} tasks passed. ${data.independent} solved without hints or the answer. ${data.reviews} recall attempts.</p>
 ${link('history','Review my attempts '+icon('arrow'),'subtle')}</div>`:''}
 <h3>Close your code first.</h3><p>${esc(warmups[n-1][5])}</p>
 <textarea class="notes" rows="6" id="note" maxlength="3000" placeholder="Write one rule to remember and one case to try again…">${esc(d.note)}</textarea>
 <div class="actions">${button('note/'+n,'Save note','primary')}${link('today',data.next?'Back to today':'Week overview','btn')}</div>
 ${dayDone(d)?`<div class="callout">Four review questions from this session join your recall queue the following day. ${n===7?'The skill map and your previous submissions remain available for independent practice.':'Your next session is ready whenever you are.'}</div>`:''}
 </div></section>`;
}


 // Each landmark ends at a concrete exercise, so the briefing follows actual progress.
 const briefings=[
  ['Can a scoreboard tell a perfectly convincing lie?',
   ['first-diagnostic','Print a value','Put an integer on the board, then use the first compiler message to find a broken statement.'],
   ['admit-one','Test a proposal','Keep the old count handy while you decide whether the entire group fits.'],
   ['free-rows','Count full rows','Use division and remainder to account for every spare seat, even the awkward last few.'],
   'If a group gets turned away, which numbers should change and which should stay put?'],
  ['If a function changes its copy, who changes the original?',
   ['copy-or-change','Pass a value','Draw one box for the caller’s number and another for the function’s copy. Predict which box changes.'],
   ['commit-count','Return a decision','Write a gatekeeper that can say yes or no. Give the caller the job of updating the guest list.'],
   ['two-parties','Handle edge cases','Keep division safe when every gate is closed, then process two groups in order.'],
   'Would your second group get the same answer if the first group had been refused?'],
  ['What does your counter remember between two trips around a loop?',
   ['stream-total','Read a stream','Tell a successful read of zero apart from the end of input. Make the empty stream work too.'],
   ['early-divergence','Trace each update','Print each decision and stop at the first disagreement. Two wrong decisions can hide behind one correct total.'],
   ['peak-report','Track a peak','Rescue a counter that keeps forgetting its past. Then report the busiest moment without saving the whole stream.'],
   'Which variables do you initialise once, and which get a fresh value on every lap?'],
  ['Could your stadium code run a bus route tomorrow?',
   ['retire-the-constant','Read the rules','Get capacity and starting count from the trip header. Hunt down any leftover assumption about a hundred seats.'],
   ['first-refusal','Find a bad stop','Report the first refusal even when several stops go wrong. Give a clean trip an unambiguous result.'],
   ['test-the-driver','Build and challenge','Start from a blank file, write the closing report and invent a trip that catches a plausible mistake.'],
   'If the bus starts full and nobody tries to board, how many stops have you actually seen?'],
  ['If the last box says 7, how many boxes are there?',
   ['safe-lookup','Check an index','Separate the message length from the storage capacity. Decide whether a byte belongs to the message before you read it.'],
   ['comma-scout','Scan bytes','Walk backwards over readings, then look for a separator without stepping past the last byte.'],
   ['count-the-rows','Count CPUs','Read a topology table. Count logical CPUs and distinct cores even when the labels skip numbers.'],
   'When is the largest label enough to work out how many items there are?'],
  ['What can you learn by drawing the gaps between letters?',
   ['field-trace','Mark boundaries','Mark the gaps in a record and describe a field with just a start and a length.'],
   ['field-boundaries','Split a record','Store field positions without copying the text. Account for the final field even when there is no trailing comma.'],
   ['pair-kind','Identify siblings','Inspect Linux’s sibling lists. Write a C function that can distinguish shared cores from missing evidence.'],
   'What other information do you need before two identical core numbers mean the same core?'],
  ['Your machine has plenty of CPUs. Which ones may this thread use?',
   ['sparse-mask','Find legal CPUs','Compare online CPUs with the thread’s allowed list and write C to find a legal placement.'],
   ['one-worker','Narrow a mask','Restrict one child with taskset. Check what the shell can still do afterwards.'],
   ['ferry','Write the ferry','Start with an empty file. Make one decision for passengers and bikes, then test a request that fits just one limit.'],
   'Pick one tiny experiment that would expose a half-applied change. What evidence would convince you?']
 ];
 function coachPortrait(){
  return `<span class="coachPortrait crashFace suspect" aria-hidden="true"></span>
   <svg class="coachPortrait" viewBox="0 0 84 76" fill="none" aria-hidden="true">
   <circle cx="39" cy="39" r="35" fill="#d5efe4"/>
   <path d="M5 17h8M9 13v8m55-8h8m-4-4v8" stroke="#cf7b42" stroke-width="2.3" stroke-linecap="round"/>
   <ellipse cx="40" cy="68" rx="29" ry="4" fill="#b8d9ce"/>
   <path d="M27 51v14m23-14v14" stroke="#123b3b" stroke-width="6"/>
   <path d="M20 66h10m18 0h10" stroke="#123b3b" stroke-width="6" stroke-linecap="round"/>
   <path d="M13 38Q2 42 7 53m55-11q6 10 12 2" stroke="#123b3b" stroke-width="5" stroke-linecap="round"/>
   <g transform="rotate(-5 38 35)">
    <rect x="12" y="14" width="52" height="43" rx="9" stroke="#123b3b" stroke-width="2.8" fill="#ffe6bd"/>
    <rect x="17" y="19" width="42" height="28" rx="6" fill="#123b3b"/>
    <path d="M28 29v5m20-5v5" stroke="#9df3c5" stroke-width="4" stroke-linecap="round"/>
    <path d="M34 36q4 5 8 0" stroke="#9df3c5" stroke-width="2.4" stroke-linecap="round"/>
    <circle cx="54" cy="52" r="2.2" fill="#ce6227"/><path d="M21 52h10" stroke="#123b3b" stroke-width="2.4" stroke-linecap="round"/>
   </g>
   <g transform="rotate(17 73 40)" stroke="#123b3b" stroke-width="2" stroke-linejoin="round">
    <path d="M69 28l4-9 4 9v26h-8z" fill="#ffae67"/><path d="M69 28h8l-4-9z" fill="#fff1d7"/>
    <path d="M69 48h8v6h-8z" fill="#fa8b7c"/>
   </g>
   <path d="M69 41h5" stroke="#123b3b" stroke-width="6" stroke-linecap="round"/>
  </svg>`;
 }
 function coachBrief(d){
  const [question,...plan]=briefings[d.day-1];
  const close=plan.pop();
  let start=0;
  const steps=plan.map(([end,title,description])=>{
   const through=d.tasks.findIndex(t=>t.id===end)+1;
   const tasks=d.tasks.slice(start,through);
   start=through;
   const next=tasks.find(required);
   return {title,description,next,task:next||tasks.at(-1)};
  });
  const stops=steps.map(({title,next},i)=>`<span class="coachStop ${!next?'finished':next.ready?'current':''}">
   <i>${next?i+1:icon('check',13)}</i>${esc(title)}</span>`);
  return `<details class="coach">
    <summary>${coachPortrait()}<span class="coachIntro">${group('Coach’s briefing')}<strong>${esc(question)}</strong></span>
     <span class="coachPath">${stops.join(icon('right',13))}</span><span class="coachChevron">${icon('right',18)}</span>
    </summary>
    <ol>${steps.map(({title,description,next,task},i)=>`<li>
     <strong>${num(i+1)} · ${esc(title)}</strong><p>${esc(description)}</p>
     ${task?link((task.ready?'learn/':'preview/')+task.id,(!next?'Revisit':task.ready?'Practise':'Preview')+' '+icon('arrow',15),'subtle'):''}
    </li>`).join('')}</ol>
    <p class="coachExit"><strong>Before you finish</strong> ${esc(close)}</p>
   </details>`;
 }


function guidedTasks(){
 return data.days.flatMap(d=>d.tasks);
}
function workshopDeck(d){
 const p=d.pace;
 if(!p)return '';
 const ready=dayDone(d),passed=d.practice.filter(t=>t.done).length;
 const next=p.suggested.map(findTask);
 const label=!ready?'After the guided tasks':next.length?'Your next build':passed===d.practice.length?'All passed':'Time to reflect';
 const lead=next[0];
 const upcoming=lead?`<h3>${esc(lead.title)}</h3>`:`<h3>${ready?'Your workshops':'Five independent C workshops'}</h3>`;
 let message;
 if(!ready)message=`Finish the guided tasks to unlock these builds. ${next.length?`Allow time for ${next.length} of ${d.practice.length} at this pace.`:'You can save them for another session.'}`;
 else if(lead)message=`${p.remaining} minutes of practice left in your plan. Try this one first. The next suggestion adapts after you submit.`;
 else if(passed===d.practice.length)message='For an extra challenge, write the shortest test that breaks a plausible but incorrect solution. Check your prediction using Try input.';
 else message='Your remaining practice budget is short. Save the other builds or open one whenever you want.';
 return `<section class="panel session workshops">
  <div class="workshopHead"><div class="between">${group(label)}<span class="sub">${passed} / ${d.practice.length} passed</span></div>
  ${upcoming}<p>${message}</p>
  ${ready&&lead?link('learn/'+lead.id,(lead.attempts?'Resume':'Start')+' workshop · ~'+lead.minutes+' min '+icon('arrow'),'primary'):''}
  <div class="between focusRow"><small>${p.adjusted?'Adjusted':p.timed?'Estimated':'Planned'} practice · ${p.spent} / 150 min</small>
  ${d.day<=data.active?button('pace/'+d.day,'Edit time','subtle'):''}</div>
  ${ribbon(100*Math.min(p.spent/150,1))}</div>
  <details class="labList"><summary>All five workshops</summary>${d.practice.map(t=>taskLink(t,p.suggested.includes(t.id))).join('')}</details>
 </section>`;
}
function timeDialog(n){
 const d=dayBy(n),p=d.pace;
 show('Practice time · Day '+n,`<p>The session has room for 150 minutes of focused work. Checks and submissions record an estimate. Paper work and external editing may be missing.</p>
 <label for="focusMinutes">How many minutes have you spent on this day’s guided tasks and workshops?</label>
 <input id="focusMinutes" type="number" min="0" max="1440" step="1" value="${p.spent}" required>
 <p>Leave out breaks, the warm-up and the debrief. Later attempts add to your corrected total. Your progress and review dates stay the same.</p>
 <div class="actions">${button('setTime/'+n,'Update plan','primary')}${button('autoTime/'+n,'Use recorded time')}</div>`);
 $('#focusMinutes').select();
}
async function adjustTime(n,automatic){
 const input=$('#focusMinutes');
 if(!automatic&&!input.reportValidity())return;
 await api('pace',{day:n,minutes:automatic?null:input.valueAsNumber});
 await refresh();
 const d=dayBy(n);
 dismiss();
 // Update only the workshop panel. The debrief may have an unsaved draft.
 $('.workshops').outerHTML=workshopDeck(d);
 toast('Practice plan updated.');
}
function resumeWorkshops(d){
 const previous=dayBy(d.day-1);
 if(d.day!==data.active||!previous?.pace||!previous.pace.suggested.length||dayDone(d))return '';
 const pending=previous.pace.suggested.map(findTask);
 if(d.tasks.some(t=>t.attempts)&&!pending.some(t=>t.attempts))return '';
 return link('reflect/'+previous.day,icon('code')+`Day ${previous.day} workshops · ${esc(pending[0].title)} `+icon('arrow'),'banner carry');
}

