'use strict';

// Course coverage and passed exercises are intentionally distinct.
const required=t=>!t.done&&!t.optional;
const hasChallenge=d=>d?.placement&&!d.placement.finished&&d.placement.replaces.length&&d.day===data.active&&data.next;
const placementNames=ids=>ids.map(k=>esc(findTask(k)?.title||k)).join(' · ');
function challengeRoute(d){
 return d.placement.draft?'draft/'+d.placement.draft:'challenge/'+d.day;
}
function challengeCard(d){
 const p=d.placement;
 if(!p)return '';
 if(p.finished){
  const saved=d.tasks.filter(t=>t.optional);
  return `<div class="pathStrip panel"><div>${group('Your diagnostic')}<strong>${esc(p.title)}</strong>
   <small>${saved.length?saved.length+' guided tasks are optional.':'Full route available.'} ${p.retained?'Passed a delayed blind challenge.':p.returned?'Return practised without hints.':p.due?'A fresh problem is ready.':'Changed problem on '+dateString(p.scheduled)+'.'}</small></div>
   ${p.due?link('return/'+d.day,'Try it','primary'):link('draft/'+p.draft,'See my code','subtle')}</div>`;
 }
 if(!hasChallenge(d))return '';
 return `<a class="pathStrip panel" href="#${challengeRoute(d)}"><span class="tile">${icon('flash',22)}</span>
 <div>${group('Challenge first · ~'+p.minutes+' min')}<strong>${p.draft?'Resume · ':''}${esc(p.title)}</strong>
 <small>An independent solve can make ${p.replaces.length} guided ${p.replaces.length===1?'task':'tasks'} optional.</small></div>${icon('arrow')}</a>`;
}
pageHandlers.challenge=async id=>{
 const d=dayBy(+id),p=d?.placement;
 if(!hasChallenge(d))return `<section class="narrow panel reader"><h2>Your current route</h2>${link('today','Back to today','primary')}</section>`;
 return `<section class="narrow">${link('today',icon('back')+' Today','subtle')}<article class="panel reader">
 ${group(dayTitle(d.day)+' · ~'+p.minutes+' min')}<h1>${esc(p.title)}</h1>
 <p>Try a single program before the lesson. Use Run, try your own inputs and debug freely. Only a successful independent submission changes your route.</p>
 <div class="courseSteps">${['Try','Theory','Predict','Explain','Build'].map((s,i)=>'<span class="'+(!i?'on':'')+'">'+s+'</span>').join('')}</div>
 <div class="callout"><b>What you can skip</b><p>${placementNames(p.replaces)}</p></div>
 <p>Need a hand? Take a short lesson, make a new prediction and check it. Guided tasks stay available. A week after you pass, try a different problem from scratch.</p>
 <div class="actions">${button('fresh/'+p.id,(p.draft?'Resume':'Open editor')+' '+icon('arrow'),'primary')}${link('warm/'+d.day,'Take the guided route','subtle')}</div></article></section>`;
};
pageHandlers.return=async id=>{
 const p=dayBy(+id)?.placement;
 return `<section class="narrow panel reader">${group('Delayed practice')}<h1>Can you still do it?</h1>
 <p>${p?.due?'Here’s the same idea in a different setting. Start without notes or the earlier solution.':p?.returned?'You have completed this return.':'This return isn’t due yet.'}</p>
 <div class="actions">${p?.due?button('fresh/'+p.review,'Open problem','primary'):''}${link('review','Review','subtle')}</div></section>`;
};
function placementHelp(t){
 const p=t.placement;
 const next=data.next&&findTask(data.next);
 if(t.done){
  const possible=t.outcome.optional||[];
  return `<div class="pathFinish"><h3>${possible.length?'Your shorter route':'Continue practising'}</h3>
  ${possible.length?`<p>Now optional · ${placementNames(possible)}</p><small>Open them any time. Only actual passes count in History.</small>`:'<p>The guided problems are still available.</p>'}
  ${t.outcome.scheduled?'<p>A new problem returns on '+dateString(t.outcome.scheduled)+'.</p>':''}
  <div class="actions">${next?link('learn/'+next.id,'Next · '+esc(next.title)+' '+icon('arrow'),'primary'):link('review','Review','primary')}${link('today','See plan','subtle')}</div>
  <details class="worked"><summary>Compare after solving</summary>${md(t.explain)}<pre>${esc(t.solution)}</pre></details></div>`;
 }
 const count=t.hints.length;
 return `<div class="ladder">
 ${!count?`<p>Use Run to experiment. Run checks or submit once to unlock the first explanation.</p>
 ${t.attempted?button('dhint','Teach me the idea '+icon('key'))+'<small>Opens the guided route. This copy will count as assisted.</small>':''}`:
 `<div class="hint">${group('01 · The idea')}${md(t.hints[0])}</div>
 ${group('02 · A new prediction')}<p>${esc(p.question)}</p>
 ${count===1?`<label for="pathPrediction">Your prediction</label>
 <input type="text" maxlength="100" id="pathPrediction" autocomplete="off">
 ${button('dhint','Compare my prediction','primary')}`:
 `<div class="hint">${group(p.matched?'You got it':'Trace the difference')}<p>You predicted <code>${esc(p.prediction)}</code>. The result is <code>${esc(p.answer)}</code>.</p>
 ${group('03 · Why it happens')}${md(t.hints[1])}</div><p>Now take it from the top. Test an example of your own before submitting.</p>
 ${t.solution?'<details class="worked"><summary>Read the solution</summary><pre>'+esc(t.solution)+'</pre></details>':button('dreveal','Request the worked answer','subtle')}`}`}
 <div class="actions">${link('warm/'+p.day,'Back to guided practice','subtle')}</div></div>`;
}

// The learner chooses when to expose an observation or ask for a smaller case.
function investigation(r){
 if(!r.investigate&&!r.reduced)return '';
 const sample=r.reduced;
 return `<details class="investigate"><summary>Help me investigate</summary>
 <p>${esc(r.investigate||'Can you find a shorter input that still fails? Predict its output before running it.')}</p>
 ${sample?`<details><summary>See a smaller failing input</summary>
 <pre>${esc(sample.input||'(empty)')}</pre><details><summary>Compare after tracing</summary>
 <small>Expected</small><pre>${esc(sample.expected||'(empty)')}</pre><small>Your output</small><pre>${esc(sample.actual||'(empty)')}</pre></details></details>`:''}</details>`;
}
function reviewExtras(){
 const due=data.days.filter(d=>d.placement?.due);
 const changed=data.plan.changed||[];
 return `${changed.length?`<div class="panel reader" id="changedProblems">${group('Transfer practice')}<h2>A different problem, one week later</h2>
 <p>Use what you remember. A hint or a worked answer records this attempt as assisted.</p>
 ${changed.map((t,i)=>link(t.route,(t.started?'Resume':'Try')+' blind challenge '+(i+1)+' · '+t.minutes+' min '+icon('arrow'),'item')).join('')}</div>`:''}
 ${due.length?`<div class="panel reader">${group('One week later')}<h2>Same idea, different problem</h2>${due.map(d=>link('return/'+d.day,'Day '+d.day+' · Try the new problem '+icon('arrow'),'item')).join('')}</div>`:''}
 ${data.patterns?.length?`<div class="panel reader">${group('Across attempts')}<h2>Patterns worth checking</h2><p>These outputs recurred on different days or tasks. Test the hypothesis yourself.</p>
 ${data.patterns.map(s=>`<details class="recap"><summary>${esc(s.title)} · ${s.count} encounters</summary><p>${esc(s.question)}</p><div class="actions">${link('studio/'+s.id,'Test it','primary')}${s.attempts.map(i=>button('record/'+i,'Attempt '+i,'subtle')).join('')}</div></details>`).join('')}</div>`:''}
 <div class="actions">${link('recognition',icon('flash')+' Rapid recognition')}${link('connections',icon('map')+' Connections')}</div>`;
}

function bridge(x,open=false){
 const past=x.attempt?`${button('record/'+x.attempt,'Your '+(x.guided?'guided ':'')+x.dimension+' · '+dateString(x.date),'subtle')}`:'';
 return `<details class="bridge" ${open?'open':''}><summary>
 <span>${group(x.from+' → '+x.to)}<strong>${esc(x.title)}</strong></span>${icon('right')}</summary>
 <div>${past}<p>${inline(x.link)}</p>
 <p class="think"><b>Your prediction</b><br>${inline(x.question)}</p>
 <details><summary>Where does the comparison break?</summary><p>${inline(x.answer)}</p><p>${inline(x.limit)}</p></details>
 <div class="actions">${link('map/'+x.from,esc(x.sourceName),'subtle')}${path()!==x.route?link(x.route,esc(x.targetName)+' '+icon('arrow',14),'subtle'):''}</div></div></details>`;
}
function bridgeIntro(items){
 if(!items?.length)return '';
 return `<div class="bridgeStack">${group(items[0].attempt?'From your previous work':'Connect the dots')}${bridge(items[0],!!items[0].attempt)}</div>`;
}
pageHandlers.connections=async()=>{
 const links=await api('bridges');
 return `<div class="narrow">${link('practice',icon('back')+' Practice','subtle')}
 <div class="panel reader"><div class="between">${group('Across the five subjects')}${icon('map',25)}</div>
 <h1>Connect the dots</h1><p>Borrow a familiar idea. Make a prediction. Then find the point where the analogy stops working.</p>
 ${links.some(x=>x.attempt)?'<h2>From your previous work</h2>'+links.filter(x=>x.attempt).map(x=>bridge(x)).join(''):''}
 <h2>More connections</h2>${links.filter(x=>!x.attempt).map(x=>bridge(x)).join('')}</div></div>`;
};

let round;
function recognitionResult(r){
 return `<div class="${r.ok?'good':'bad'}">${icon(r.ok?'check':'x')}${r.ok?'Right approach':'Revisit the choice'} · ${duration(r.elapsed)}${r.elapsed>90?' · past target':''}</div>
 <h3>Your reasoning</h3><p class="preserve">${esc(r.prediction)}</p>
 <p>Your choice · ${inline(r.choices[r.choice])}</p>
 <h3>${inline(r.choices[r.answer])}</h3><p>${inline(r.why)}</p>
 <div class="callout">${group('Compare your reasoning')}<p>${inline(r.example)}</p></div>
 <small>Only the choice was graded. ${r.ok?'Only a correct answer on or after the due date advances your review. Extra rounds are drills.':'This returns for practice tomorrow.'}</small>
 <div class="actions">${link('map/'+r.skill,esc(r.name)+' '+icon('arrow'),'subtle')}</div>`;
}
function recognitionContent(r){
 const done=r.elapsed!==undefined;
 return `<div class="between">${group(done?'Debrief':'90-second round')}${!done?'<strong id="timer"></strong>':''}</div>
 <h2>${inline(r.prompt)}</h2><p>${inline(r.follow)}</p>
 ${done?recognitionResult(r):!r.prediction?`
 <label for="reasoning">Your first idea</label>
 <textarea class="notes" id="reasoning" rows="5" maxlength="1200" placeholder="What would you try? What state do you need? How much time or space would it cost?"></textarea>
 <div class="actions">${button('predictRound','Lock in my idea '+icon('arrow'),'primary')}<small>Then you’ll see four choices.</small></div>`:
 `<p class="callout preserve">${esc(r.prediction)}</p>${group('Choose one approach')}
 <div class="answers">${r.choices.map((c,i)=>button('finishRound/'+i,`<span>${'ABCD'[i]}</span><div>${inline(c)}</div>`,'answer')).join('')}</div>`}
 ${done?`<div class="actions">${button('beginRound','Next round','primary')}${button('beginRound/mix','Mix all subjects')}${link('practice','Finish','subtle')}</div>`:''}`;
}
pageHandlers.recognition=async()=>{
 const info=await api('recognition');
 round=info.current;
 return `<section class="narrow recognition">${link('practice',icon('back')+' Practice','subtle')}
 <article class="panel reader" id="round">${round?recognitionContent(round):`
 ${group('Rapid recognition · 90 seconds')}<h1>What would you try first?</h1>
 <p>No code. Read a scenario, write down your approach and then choose a strategy. The clock starts when you open the problem and keeps running if you leave. Finish at your own pace.</p>
 <div class="roundStrip"><span>01 &nbsp; Reason</span>${icon('right')}<span>02 &nbsp; Decide</span>${icon('right')}<span>03 &nbsp; Compare</span></div>
 <div class="actions">${button('beginRound','Start a round '+icon('arrow'),'primary')}${button('beginRound/mix','Mix all subjects')}</div>
 <small>Start with topics you’ve encountered, or draw from all ${info.total} scenarios.</small>`}</article>
 ${!round&&info.history.length?`<section class="panel reader" id="roundHistory"><h2>Recent rounds</h2>${info.history.map(r=>`<details class="recap"><summary>${esc(r.name)} · ${duration(r.elapsed)} · ${r.ok?'Correct':'Review'}</summary><p>${inline(r.prompt)}</p><p>${inline(r.follow)}</p>${recognitionResult(r)}</details>`).join('')}</section>`:''}</section>`;
};
mounts.recognition=()=>{
 clearInterval(activeTimer);
 if(round&&round.elapsed===undefined)countdown((round.started+90)*1000);
 const box=$('#reasoning');
 if(box){
  const key='first-idea-'+round.id+'-'+round.started;
  box.value=sessionStorage.getItem(key)||'';
  box.oninput=()=>sessionStorage.setItem(key,box.value);
  box.focus({preventScroll:true});
 }
};
async function runRound(p){
 const old=round;
 round=await api('recognition',p);
 if(old?.id&&round.prediction)sessionStorage.removeItem('first-idea-'+old.id+'-'+old.started);
 $('#roundHistory')?.remove();
 $('#round').innerHTML=recognitionContent(round);
 if(p.op==='answer')window.crash?.react(round,$('#round'));
 mounts.recognition();
 scrollTo(0,0);
}
Object.assign(actionHandlers,{
 beginRound:k=>runRound({op:'start',mix:k==='mix'}),
 predictRound:()=>runRound({op:'predict',id:round.id,text:$('#reasoning').value}),
 finishRound:k=>runRound({op:'answer',id:round.id,choice:+k})
});

// The learner can always go straight to the chapter. Predictions are private
// scratch work. Only a graded program can create implementation evidence.
let discovery;
pageHandlers.discover=async k=>{
 const book=await api('lecture/'+k);
 discovery=book;
 const intro=book.intro;
 return `<section class="narrow"><div class="between">${link('library',icon('back')+' Lectures','subtle')}${link('lecture/'+k,'Read the chapter','subtle')}</div>
 <section class="panel reader"><div class="between">${group(k+' · Try before reading')}${icon('key',20)}</div>
 <h1>${esc(book.title)}</h1>
 ${intro.covered?`<p>You’ve passed checks without hints on ${intro.covered} practical ${intro.covered===1?'skill':'skills'} here. You can jump to the independent problem.</p>`:''}
 <div id="discovery"></div></section></section>`;
};
function displayDiscovery(index){
 const {topic,intro,bridges}=discovery;
 const step=intro.steps[Math.floor(index/2)];
 const footer=link('lecture/'+topic,'Read in depth','subtle');
 const key='think-'+topic+'-'+Math.floor(index/2);
 const next=(n,title)=>button('advanceIdea/'+n,title+' '+icon('arrow'),'primary');
 const stage=['Try','Theory','Predict','Explain','Build'];
 const stages=stage.map((name,i)=>'<span class="'+(i===index?'on':'')+'">'+name+'</span>').join('');
 let text='';
 if(index===4){
  text=`${group('Independent problem')}${md(intro.independent)}
  <div class="actions">${button('fresh/'+intro.project,'Record a self-check',intro.build?'btn':'primary')}${footer}</div>
  ${intro.build?`<div class="callout">${group('Graded exercise')}<h3>${esc(intro.buildTitle)}</h3><p>${intro.guided?'This guided exercise has a worked solution. A pass records practice.':'The grader checks this exercise.'} Your project above stays a self-check.</p>${button('fresh/'+intro.build,'Start graded exercise','primary')}</div>`:
  '<p>Saving your project opens follow-up practice. It earns no implementation credit.</p>'}`;
 }else if(index%2===0){
  text=`${index===2?`<details><summary>Recall the first question</summary>${md(intro.steps[0].question)}</details>`:''}
  ${group(index===2?'Change one assumption':'Try without notes')}${md(step.question)}
  <label for="thought">What do you expect? Where did you get stuck?</label>
  <textarea id="thought" rows="4" class="notes" maxlength="1500" placeholder="Sketch a trace, a counterexample or a plan…">${esc(sessionStorage.getItem(key)||'')}</textarea>
  <small>Scratch space for this tab · self-check</small>
  <div class="actions">${next(index+1,'Compare and learn')}${button('advanceIdea/4','Try the independent problem','subtle')}</div>`;
 }else{
  const response=sessionStorage.getItem(key);
  text=`${group(index===1?'The idea':'What changed?')}
  ${md(step.question)}
  ${response?'<p class="preserve">Your idea · '+esc(response)+'</p>':''}
  <div class="callout">${md(step.theory)}</div>
  ${index===1?bridgeIntro(bridges):''}
  <div class="actions">${next(index+1,index===1?'Try a change':'Build independently')}${footer}</div>`;
 }
 $('#discovery').innerHTML='<div class="courseSteps">'+stages+'</div>'+text+(index?button('advanceIdea/'+(index-1),icon('back')+' Previous step','subtle'):'');
 const box=$('#thought');
 if(box)box.oninput=()=>sessionStorage.setItem(key,box.value);
}
mounts.discover=()=>displayDiscovery(0);
actionHandlers.advanceIdea=i=>{displayDiscovery(+i);scrollTo(0,0)};
