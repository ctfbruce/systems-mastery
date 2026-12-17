'use strict';
let panelMenu,session,writer,saveDelay,interviewEnd,dirtyInterview=false,interviewPending=false,flight=0,asking=false;
const people={Ada:'Ada · Theoretician',Lin:'Lin · Engineer'};
const providerName=id=>id==='codex'?'Codex CLI':id;
const providerLabel=i=>i.provider==='test'?'Deterministic test · No AI':providerName(i.provider)+' · '+(i.model||'live');
function setupPanel(old=null,mode='new'){
 const c=panelMenu.config;
 const codex=c.live==='codex';
 const recipient=codex?'OpenAI through your signed-in Codex CLI':c.live;
 const limits=codex?
  'One run is reserved for evaluation. A run can make multiple model requests. Your Codex usage limits and any charges apply.':
  'Each request is limited to '+c.maxOutput+' output tokens. One request is reserved for evaluation. Provider fees and data policies apply.';
 return `<div class="panel reader setup">
 ${old?'<p>'+esc(old.level+' · '+old.minutes+' minutes · '+old.scope)+'</p>':`<div class="setupGrid">
 ${picker('level','Difficulty',asMap(panelMenu.levels),'Technical')}
 <label class="field">Duration in minutes<input id="minutes" type="number" min="5" max="180" value="45" required></label>
 ${picker('scope','Question pool',{all:'Entire curriculum',studied:'Studied material'})}</div>`}
 <div class="setupGrid providerGrid">${picker('provider','Interviewers',c.live?{test:'Deterministic test', [c.live]:providerName(c.live)+' · '+c.model}:{test:'Deterministic test'})}
 <label class="field" id="budgetCalls" hidden>${codex?'Codex run limit':'Request limit'}<input type="number" id="requests" required min="2" max="${c.calls}" value="${c.calls}"></label></div>
 <p class="testNote">This local rehearsal uses scripted questions, follow-ups and clarifications with real code checks. It cannot assess your reasoning. ${!c.live?'Live interviews need a signed-in Codex CLI or configured API credentials. Preview mode always stays local.':''}</p>
 <div id="consentPanel" hidden><p>${mode==='retry'?'The questions and follow-ups repeat your original interview.':'The two opening problems are fixed. The panel challenges your reasoning from the first answer.'}
 The provider receives your interview questions, clarification exchanges, answers, relevant submitted code and test results. Each live follow-up, closing comment or clarification uses one ${codex?'Codex run':'request'}.</p>
 <p>The app sends up to ${c.maxBytes.toLocaleString('en-US')} bytes per ${codex?'run':'request'}. ${limits}</p>
 <label class="confirm"><input type="checkbox" id="consent">I agree to send this interview material to ${esc(recipient)}.</label></div>
 <div class="actions">${button('launch/'+mode,(mode==='new'?'Begin interview':mode==='retry'?'Retry questions':'Start rematch')+' '+icon('arrow'),'primary')}</div>
 </div>`;
}
pageHandlers.interview=async()=>{
 panelMenu=await api('interviews');
 return `<div class="shell panelHome"><div class="pageHead"><div>${group('Two interviewers · One conversation')}<h1>Interview</h1><p>Explain an idea, put it into code, then defend the trade-offs.</p></div></div>
 <div class="board"><section><div class="interviewers"><div><b>A</b><div><h3>Ada</h3><p>Theoretician · mechanisms, proofs and counterexamples</p></div></div>
 <div><b>L</b><div><h3>Lin</h3><p>Engineer · working code, tests and real constraints</p></div></div></div>
 ${setupPanel()}
 <details class="panel mini"><summary>What changes with difficulty?</summary><p><b>Technical</b> covers fundamentals with moderate follow-ups. <b>Advanced</b> adds constraints, diagnosis and limited help. <b>Elite</b> pursues deeper mechanisms with no unsolicited hints.</p><p>Opening benchmarks are fixed. Live follow-ups can grow harder. These exercises carry no prediction of hiring outcomes.</p></details></section>
 <aside class="panel mini"><h2>Past sessions</h2>${panelMenu.sessions.map(i=>link('session/'+i.id,`<span class="grow">${esc(i.level)} · ${i.minutes} min<small>${esc(i.started.slice(0,10)+' · '+i.provider+' · '+i.state)}</small></span>${icon('right')}`,'item')).join('')||'<p>Start a session to save a timestamped transcript, code and test results here.</p>'}</aside></div></div>`;
};
document.addEventListener('change',e=>{
 if(e.target.id==='provider'){
  const live=e.target.value!=='test';
  $('#consent').checked=false;
  $('#consentPanel').hidden=$('#budgetCalls').hidden=!live;$('.testNote').hidden=live;
 }
});
function talk(e){
 const mine=['answer','inquiry','pass'].includes(e.kind);
 const labels={inquiry:'You · Question',answer:'You',pass:'You',clarification:e.role+' · Clarification',
  followup:e.role+' · Follow-up '+e.round,feedback:e.role+' · Feedback'};
 const name=labels[e.kind]||people[e.role]||e.kind;
 return `<div class="turn ${mine?'yourTurn':''}"><small>${esc(name)} · ${duration(e.elapsed)}</small>
 ${md(e.text)}${e.hint?'<p class="hint">'+inline(e.hint)+'</p>':''}</div>`;
}
function sessionBar(s){
 return `<div class="studybar">
 ${link('interview',icon('back')+' Interviews','subtle')}${group(s.level+' · '+providerLabel(s))}
 <span class="line"></span>${s.provider!=='test'?'<small>'+s.calls+' / '+s.budget+(s.provider==='codex'?' Codex runs':' requests')+'</small>':''}
 ${s.state==='active'?'<strong id="timer"></strong>'+button('iv/pause','Pause')+button('iv/finish','Finish','primary'):group(s.state)}</div>`;
}
function composer(s,q){
 const defending=!!q.followups?.length;
 const reserved=s.provider!=='test'&&s.budget-s.calls<=1;
 const cost=s.provider==='test'?'Scripted reply':s.provider==='codex'?'1 Codex run':'1 request';
 return `<div class="reply">
 <div class="composeMode" role="group" aria-label="Message type">
 <button data-action="compose/answer" aria-controls="answerBox">Your answer</button>
 <button data-action="compose/ask" aria-controls="askBox">${icon('interview',16)} Ask ${esc(q.role)}</button>
 </div>
 <div id="answerBox">
 <textarea class="notes" rows="4" id="reply" aria-label="Your answer" placeholder="${defending?'Defend or revise your answer…':'Explain your reasoning…'}" spellcheck="false" maxlength="8000">${esc(s.draft)}</textarea>
 <div class="actions">${button('iv/answer','Send answer '+icon('arrow'),'primary')}
 ${defending?button('iv/move',s.draft.trim()?'Send and move on':'Move on','subtle'):
  (q.code&&!q.submission?button('iv/skip','Skip code','subtle'):'')+(q.code&&!q.hint?button('iv/hint','Request hint','subtle'):'')}</div></div>
 <div id="askBox" hidden>
 <textarea class="notes" rows="3" id="inquiry" aria-label="Question for ${esc(q.role)}" aria-describedby="askNote" placeholder="Ask about the wording, constraints or assumptions…" maxlength="1200">${esc(s.clarificationDraft)}</textarea>
 <small id="askNote">${reserved?'The last request is reserved for assessment. You can still send your answer.':cost+' · Stay on this question and keep your answer draft.'}</small>
 <div class="actions"><button class="primary" data-action="iv/clarify" ${reserved?'disabled':''}>Send question ${icon('arrow')}</button>
 ${button('compose/answer','Back to answer','subtle')}</div></div></div>`;
}
function sessionBody(s){
 if(s.state==='complete')return reportPage(s);
 if(s.state!=='active')return `<div class="narrow panel reader"><h2>${s.state==='waiting'?'Awaiting provider':'Interview paused'}</h2>
 <p>${esc(s.error||'Your transcript and code are saved.')}</p><p>${duration(s.spent)} used · ${s.questions.length} questions</p>
 <div class="actions">${s.state==='waiting'?button('iv/pause','Cancel pending turn'):button('iv/resume','Resume','primary')}
 ${button('iv/local','Finish locally')} ${s.provider!=='test'?button('iv/finish','Request evaluation'):''}</div></div>`;
 const q=s.questions.at(-1);
 const round=q.followups?.length||0;
 const ran=[...s.events].reverse().find(e=>['test','run','submit'].includes(e.kind)&&e.elapsed>=q.elapsed);
 return `<div class="split interviewRoom"><section>
 <div class="panel conversation"><div id="messages" role="log" aria-label="Interview conversation">${s.events.filter(e=>['question','followup','answer','pass','inquiry','clarification','hint','feedback'].includes(e.kind)).map(talk).join('')}</div>
 ${composer(s,q)}</div>
 <small>Ctrl + Enter sends your message. Alt + A returns to your answer. Alt + E focuses code.</small>
 </section>
 <section><div class="panel mini problem">${group('Question '+s.questions.length+' · '+(round?'Follow-up '+round:q.anchor?'Benchmark':'Depth '+q.depth))}
 ${q.contract?md(q.contract):round?md(q.text):'<p>Scratch program · C17. Use Run to explore an idea.</p>'}
 ${q.driver?'<details><summary>Test driver</summary><pre>'+esc(q.driver)+'</pre></details>':''}
 ${q.submission?'<small>Code submitted · '+q.submission.result.passed+' / '+q.submission.result.total+' checks'+(round?' · Your submission is fixed. You can still run tests.':'')+'</small>':''}</div>
 <div class="work panel code"><div class="editor"><div class="edtop"><span class="file">${icon('code')}main.c</span><small id="saved">Saved locally</small>${button('ivcopy','Save copy','edbutton')}</div>
 <div class="editing"><div id="gutter"><pre id="lines"></pre></div><div class="codearea"><pre id="hi" aria-hidden="true"></pre>
 <textarea id="code" autocomplete="off" aria-label="Interview C source" spellcheck="false" wrap="off"></textarea></div></div>
 <div class="runbar">${button('ivinput','Input','edbutton')}${button('iv/run','Run','btn runbtn')}
 ${q.code?button('iv/test','Test','btn darkbtn'):''}${q.code&&!round?button('iv/submit','Submit code','cta'):''}</div></div>
 <div class="feedback" id="output">${ran?(ran.kind==='run'?programOutput(ran.result):feedback(ran.result)):'Ctrl + Enter runs approved checks. Ctrl + Shift + Enter runs your input.'}</div></div></section></div>`;
}
let customInput='';
pageHandlers.session=async id=>{
 session=await api('interview/'+id);customInput='';
 asking=!!session.clarificationDraft;
 return `<div class="study" id="session">${sessionBar(session)}${sessionBody(session)}</div>`;
};
function ivDirty(){
 dirtyInterview=true;$('#saved').textContent='Unsaved';
 clearTimeout(saveDelay);
 saveDelay=setTimeout(()=>ivSave().catch(e=>toast(e.message)),550);
}
async function ivSave(){
 clearTimeout(saveDelay);
 if(writer)await writer;
 if(!dirtyInterview)return;
 const source=$('#code').value,draft=$('#reply').value,clarificationDraft=$('#inquiry').value;
 $('#saved').textContent='Saving…';
 writer=api('interview',{op:'save',id:session.id,rev:session.rev,source,draft,clarificationDraft});
 try{
  const r=await writer;
  Object.assign(session,{rev:r.rev,code:source,draft,clarificationDraft});
  dirtyInterview=$('#code').value!==source||$('#reply').value!==draft||$('#inquiry').value!==clarificationDraft;
  $('#saved').textContent=dirtyInterview?'Unsaved':'Saved locally';
 }catch(e){
  $('#saved').textContent='Conflict · save copy';
  throw e;
 }finally{writer=null}
 if(dirtyInterview)return ivSave();
}
window.addEventListener('beforeunload',e=>{if(dirtyInterview){e.preventDefault();e.returnValue=true}});
function compose(mode,preventScroll=false){
 asking=mode==='ask';
 $('#answerBox').hidden=asking;$('#askBox').hidden=!asking;
 $$('.composeMode button').forEach(b=>b.setAttribute('aria-pressed',b.dataset.action==='compose/'+mode));
 $(asking?'#inquiry':'#reply').focus({preventScroll});
}
document.addEventListener('keydown',e=>{
 if(!$('#session #reply')||dialog.open||interviewPending)return;
 if(e.altKey&&['a','e'].includes(e.key.toLowerCase())){
  e.preventDefault();
  if(e.key.toLowerCase()==='a')compose('answer');else $('#code').focus();
 }else if(e.key==='Escape'&&e.target.id==='inquiry'){
  e.preventDefault();compose('answer');
 }
});
mounts.session=()=>{
 dirtyInterview=false;
 if(session.state!=='active')return;
 interviewEnd=Date.now()+(session.minutes*60-session.spent)*1000;
 countdown(interviewEnd);
 leaveView=ivSave;
 const box=$('#code'),reply=$('#reply'),inquiry=$('#inquiry');
 box.value=session.code;paint();box.onscroll=syncScroll;
 box.oninput=()=>{paint();ivDirty()};inquiry.oninput=ivDirty;
 reply.oninput=()=>{
  const move=$('[data-action="iv/move"]');
  if(move)move.textContent=reply.value.trim()?'Send and move on':'Move on';
  ivDirty();
 };
 const shortcut=e=>{
  if(interviewPending||e.target.readOnly)return;
  if(e.key==='Enter'&&(e.ctrlKey||e.metaKey)){
   e.preventDefault();
   const name=e.target===inquiry?'clarify':e.target===reply?'answer':e.shiftKey||!session.questions.at(-1).code?'run':'test';
   $('[data-action="iv/'+name+'"]').click();
  }else if(e.target===box&&e.key==='Tab'&&!e.shiftKey&&!e.ctrlKey){
   e.preventDefault();box.setRangeText('    ',box.selectionStart,box.selectionEnd,'end');box.oninput();
  }
 };
 box.onkeydown=reply.onkeydown=inquiry.onkeydown=shortcut;
 $('#messages').scrollTop=$('#messages').scrollHeight;
 compose(asking?'ask':'answer',true);
};
function redrawSession(s){
 if(s.questions.length!==session.questions.length)asking=false;
 clearInterval(activeTimer);session=s;leaveView=null;
 $('#session').innerHTML=sessionBar(s)+sessionBody(s);
 mounts.session();
}
function waitForProvider(op){
 const cancel='<button class="btn" id="cancelTurn">Cancel and pause</button>';
 if(!['clarify','answer'].includes(op)){
  show('Interview in progress','<p>The provider is responding. Cancelling stops this turn. A request already sent may incur a charge.</p>'+cancel);
  return $('#dialog #cancelTurn');
 }
 clearInterval(activeTimer);
 const elapsed=session.minutes*60-Math.ceil((interviewEnd-Date.now())/1000);
 const message=op==='clarify'?{kind:'inquiry',text:session.clarificationDraft}:{kind:'answer',text:session.draft};
 $('#messages').insertAdjacentHTML('beforeend',talk({...message,elapsed}));
 $('#messages').scrollTop=$('#messages').scrollHeight;
 $('.conversation .reply').hidden=true;
 $('.conversation').insertAdjacentHTML('beforeend',`<div class="reply" id="pendingInquiry">
 <strong role="status">${esc(session.questions.at(-1).role)} is ${op==='clarify'?'replying':'considering your answer'}…</strong>
 <small>Clock paused. A sent request may still count toward usage.</small>
 <div class="actions"><button class="btn" id="cancelInquiry">Cancel and pause</button></div></div>`);
 $('#pendingInquiry').scrollIntoView({block:'nearest'});
 return $('#cancelInquiry');
}
function unlockInterview(){
 dismiss();interviewPending=false;
 // A transport error can leave the temporary message on screen.
 if($('#pendingInquiry')){
  session.spent=session.minutes*60-Math.ceil((interviewEnd-Date.now())/1000);
  redrawSession(session);
 }
 $$('#session textarea').forEach(t=>t.readOnly=false);
}
async function turn(op){
 if(interviewPending)return;
 if(op==='clarify'&&!$('#inquiry').value.trim()){
  $('#inquiry').focus();return toast('Type a question for the interviewer first.');
 }
 const ticket=++flight;
 const savedScroll=scrollY;
 interviewPending=true;
 try{
  await ivSave();
  const payload={op:op==='skip'?'answer':op,id:session.id,rev:session.rev,skip:op==='skip',stdin:customInput};
  if(['answer','skip','move','finish','resume','clarify'].includes(op)&&session.provider!=='test'){
   const cancel=waitForProvider(op);
   cancel.onclick=async()=>{
    cancel.disabled=true;
    ++flight;
    try{const paused=await api('interview',{id:session.id,op:'pause'});dismiss();redrawSession(paused)}
    catch(e){dismiss();toast(e.message)}
    finally{working=false;unlockInterview()}
   };
  }
  $$('#session textarea').forEach(t=>t.readOnly=true);
  const s=await api('interview',payload);
  if(ticket!==flight)return;
  dismiss();redrawSession(s);
  if(['run','test','submit'].includes(op)){
   scrollTo(0,savedScroll);$('#output').scrollIntoView({block:'nearest'});
  }else if(op==='clarify'&&s.state==='active'){
   $('#askBox').scrollIntoView({block:'nearest'});
  }else if(op==='answer'&&s.state==='active'&&s.questions.at(-1).followups?.length){
   $('#answerBox').scrollIntoView({block:'nearest'});
  }else scrollTo(0,0);
 }catch(e){
  if(ticket===flight)throw e;
 }finally{
  if(ticket===flight)unlockInterview();
 }
}
function replayEvent(e,n){
 return `<li><small>${num(n+1)} · ${esc(e.at)} · ${duration(e.elapsed)}</small>
 ${e.text?talk(e):'<h3>'+esc(e.kind)+'</h3>'}
 ${e.contract?md(e.contract):''}${e.draft?'<p>'+esc(e.draft)+'</p>':''}
 ${e.source!==undefined?'<details><summary>Code snapshot</summary><pre>'+esc(e.source)+'</pre></details>':''}
 ${e.result?'<details><summary>Evidence</summary>'+(e.kind==='tool'?'<pre>'+esc(JSON.stringify(e.result,null,2))+'</pre>':e.kind==='run'?programOutput(e.result):feedback(e.result))+'</details>':''}</li>`;
}
function reportPage(s){
 const r=s.report;
 return `<section class="narrow report"><div class="pageHead"><div>${group('Interview report · '+s.started.slice(0,10))}<h1>${esc(s.level)} · ${duration(s.spent)}</h1>
 <small>${s.questions.length} questions · ${s.questions.reduce((n,q)=>n+(q.followups?.length||0),0)} follow-ups · ${esc(providerLabel(s))}</small></div>
 <div class="actions">${button('replay','Replay','primary')}${button('again/retry','Retry')}${button('again/rematch','Rematch')}${button('ivexport','Export')}</div></div>
 <div class="panel reader"><h2>Technical assessment</h2>${md(r.assessment.technical)}
 <small>${esc(r.evidence)}</small>
 ${r.verifiedStrengths.map(x=>'<p class="good">'+esc(x)+'</p>').join('')}
 ${r.verifiedMistakes.map(x=>'<p class="bad">'+esc(x)+'</p>').join('')}
 ${r.unanswered.length?'<p>Open questions · '+r.unanswered.join(', ')+'</p>':''}
 ${r.openFollowups?.length?'<p>Open follow-ups · '+r.openFollowups.join(', ')+'</p>':''}
 ${Object.entries(r.assessment).filter(([k])=>k!=='technical').map(([k,v])=>`<details><summary>${esc(k[0].toUpperCase()+k.slice(1))}</summary>${s.rubric[k]?'<small>'+esc(s.rubric[k])+'</small>':''}${md(v)}</details>`).join('')}
 <div class="actions">${r.skills.map(k=>link('map/'+k,esc(k),'skillLink')).join('')}</div>
 <h3>Revisit</h3>${r.recommend.map(t=>link('studio/'+t.id,esc(t.title),'item')).join('')}</div>
 ${s.benchmark?`<div class="panel reader"><h2>Fixed benchmark · ${esc(s.benchmark.skill)}</h2>
 <p>${s.benchmark.ok?'Passed':'Unsuccessful'} · ${s.benchmark.assisted?'assisted':'unaided'} · ${duration(s.benchmark.seconds||0)}</p>
 <p>${s.benchmark.prior?s.benchmark.previousPasses+' passes from '+s.benchmark.prior+' earlier submissions under the same conditions. '+s.benchmark.previousHints+' used assistance.':'This submission sets the first reference point.'}</p>
 ${s.benchmark.priorMedian?'<p>Previous median for independent passes · '+duration(s.benchmark.priorMedian)+'</p>':''}
 ${s.benchmark.ids.map(n=>link('session/'+n,'Report '+n,'subtle')).join(' · ')}
 ${s.provider!=='test'&&s.frontier!==null?'<p>Deepest adaptive follow-up · '+s.frontier+'. This reflects interviewer escalation, independently of the fixed benchmark.</p>':''}</div>`:''}
 ${s.comparison?`<div class="panel reader"><h2>Previous encounter</h2><p>${esc(s.comparison.text)}</p>
 ${s.comparison.pairs.map(x=>`<p>${esc(x.skill)} · ${x.same?'Same contract':'Equivalent variation'} · ${x.old?'pass':'miss'} → ${x.now?'pass':'miss'} · ${x.oldHint?'assisted':'unaided'} → ${x.hint?'assisted':'unaided'} ${x.seconds?x.seconds.map(duration).join(' → '):''}</p>`).join('')||'<small>Too little comparable executable evidence.</small>'}
 <div>${link('session/'+s.comparison.prior,'Original report','subtle')}</div></div>`:''}
 <details class="panel reader" id="replay"><summary>Chronological replay · ${s.events.length} events</summary>
 <ol>${s.events.map(replayEvent).join('')}</ol></details>
 <div class="panel reader"><h2>Challenge the assessment</h2><p>Unresolved disputes suspend revision signals from this session. Your original report remains intact.</p>
 ${s.disputes.map(d=>'<p>Unresolved · '+esc(d.text)+'</p>').join('')}
 <textarea id="dispute" rows="3" maxlength="4000" class="notes" placeholder="Which result or claim needs review?"></textarea>${button('dispute','Record dispute')}</div></section>`;
}
Object.assign(actionHandlers,{
 launch:async mode=>{
  if(!$('#requests').reportValidity()||($('#minutes')&&!$('#minutes').reportValidity()))return;
  const p={op:'new',mode,provider:$('#provider').value,consent:$('#consent').checked,calls:+$('#requests').value};
  if(mode==='new')Object.assign(p,{minutes:+$('#minutes').value,scope:$('#scope').value,level:$('#level').value});
  else p.parent=session.id;
  if(p.provider!=='test'&&!p.consent){$('#consent').focus();return toast('Confirm the external transfer to begin.')}
  const s=await api('interview',p);dismiss();location.hash='session/'+s.id;
 },
 iv:turn,
 compose:mode=>compose(mode),
 ivinput:()=>show('Standard input',`<textarea class="notes" rows="5" id="ivstdin">${esc(customInput)}</textarea>${button('ivrun','Run example','primary')}`),
 ivrun:()=>{customInput=$('#ivstdin').value;dismiss();return turn('run')},
 ivcopy:()=>saveBlob('interview-draft.txt',[$('#reply').value,$('#inquiry').value,$('#code').value].filter(Boolean).join('\n\n')),
 replay:()=>{$('#replay').open=true;$('#replay').scrollIntoView()},
 again:async mode=>{panelMenu=await api('interviews');show(mode==='retry'?'Repeat the original questions':'New prompts, equivalent skills',setupPanel(session,mode))},
 dispute:async()=>{redrawSession(await api('interview',{op:'dispute',id:session.id,text:$('#dispute').value}));toast('Dispute saved.')},
 ivexport:()=>saveBlob('interview-'+session.id+'.json',JSON.stringify(session,null,2))
});

