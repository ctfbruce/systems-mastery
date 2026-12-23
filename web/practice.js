
function preview(t) {
 const d=data.days.find(day=>day.tasks.includes(t)||day.practice?.includes(t));
 return `<section class="narrow">${link('day/'+d.day,icon('back')+' Session plan','subtle')}<div class="reader panel">
 ${group('Preview · '+dayTitle(d.day))}<h1>${esc(t.title)}</h1><p>${esc(d.goal)}</p>
 <div class="callout">This ${t.minutes}-minute ${t.kind==='code'?'C exercise':'knowledge check'} follows earlier tasks in the week. Your next step is <b>${esc(findTask(data.next)?.title)}</b>.</div>
 <div class="actions">${link('learn/'+data.next,'Continue learning','primary')}${link('map/'+t.skill,'Find this skill','btn')}</div></div></section>`;
}
function readings(r){
 if(r.measurement)return `<p class="measurement">${esc(r.measurement)}</p>`;
 const m=r.metrics;
 if(!r.ok||!m||m.cases!==r.total)return '';
 const ms=n=>(n/1e6).toFixed(3)+' ms';
 const label=`${ms(m.elapsedNs)} across ${m.cases} cases${m.peakKiB?' · '+(m.peakKiB/1024).toFixed(1)+' MiB peak':''}`;
 return `<details class="runMetrics"><summary>${label}</summary>
  ${m.work!=null?`<p>Most work in one case · ${m.work.toLocaleString()} / ${m.limit.toLocaleString()} block visits</p>`:''}
  ${m.priorRuns?`<p>Your previous median · ${ms(m.priorNs)} over ${m.priorRuns} unaided passes on this version.</p>`:''}
  <p>Time includes the test driver and input handling. It excludes compilation and sandbox startup. Peak memory is the largest process reading, including launcher overhead. System load affects these local measurements.</p>
  ${m.work!=null?'<p>The work limit counts visits to instrumented code blocks. That count can affect the grade. Measured time and peak memory are for comparison.</p>':''}</details>`;
}
function feedback(r,predict=false){
 if(!r) return `<div class="idle">${icon('terminal')} Run to see your output, or run checks to test your answer.</div>`;
 if(r.error) return `<div class="bad">${icon('x')} ${esc(r.error)}</div>${readings(r)}${r.diagnostics?`<pre>${esc(r.diagnostics)}</pre>`:''}`;
 if(!r.results) return `<div class="${r.ok?'good':'bad'}">${icon(r.ok?'check':'x')}${r.ok?'Correct':'Try again. Trace the example, or reveal a hint.'}</div>`;
 const end=r.results.at(-1);
 // Checking stops at the first failure. Say so, or the count reads as a score.
 const stopped=!r.ok&&r.total>1&&r.results.length<r.total;
 let text=`<div class="${r.ok?'good':'bad'}">${icon(r.ok?'check':'x')}${stopped?`Check ${r.passed+1} of ${r.total} failed. The later checks did not run.`:
  `${r.passed} / ${r.total} ${r.total===1?'check':'checks'} passed`}</div>`;
 text+=readings(r);
 if(!r.ok&&end?.hidden)text+=`<strong>Private case · ${esc(end.label)}</strong><p>${esc(end.reason)}</p>`;
 else if(!r.ok&&end){
  const example=(label,raw)=>`<small>${label}</small><pre>${esc(raw||'(empty)')}</pre>`;
  const comparison=example('Expected',end.expected)+example('Your output',end.actual);
  text+=`<strong>${esc(end.label)}</strong><p>${esc(end.reason)}</p>`+example('Input',end.input);
  text+=predict?`<details><summary>Trace it, then compare outputs</summary>${comparison}</details>`:comparison;
 }
 if(!r.ok&&!end?.hidden)text+=investigation(r);
 if(r.diagnostics)text+=`<pre>${esc(r.diagnostics)}</pre>`;
 if(r.results.length) text+=`<details><summary>See ${r.results.length} tested ${r.results.length===1?'case':'cases'}</summary>${r.results.map(c=>c.hidden?`<div class="case">${icon(c.ok?'check':'x',14)} Private · ${esc(c.label)}</div>`:`<details class="case"><summary>${icon(c.ok?'check':'x',14)} ${esc(c.label)}</summary>
     <small>Input</small><pre>${esc(c.input||'(empty)')}</pre>
     <small>Expected</small><pre>${esc(c.expected||'(empty)')}</pre>
     <small>Your output</small><pre>${esc(c.actual||'(empty)')}</pre></details>`).join('')}</details>`;
 return text;
}
function syntax(s){
 const lexer=ex?.kind==='sv'
  ? /(\/\*[\s\S]*?\*\/|\/\/[^\n]*|\b(?:module|endmodule|input|output|inout|logic|bit|wire|reg|assign|parameter|localparam|generate|endgenerate|genvar|function|endfunction|automatic|always|always_comb|always_ff|posedge|negedge|initial|if|else|begin|end|for|case|endcase|default|assert|signed|unsigned|int|integer|typedef|enum|struct|packed|return)\b|\b\d+(?:'[sS]?[bodhBODH][\w?]+)?|'[01xz])/g
  : /(\/\*[\s\S]*?\*\/|\/\/[^\n]*|#[^\n]*|"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|\b(?:int|if|else|for|while|do|return|const|char|void|unsigned|static|sizeof|long|break|continue|switch|case|default|struct|typedef|bool|true|false|size_t|[0-9]+)\b)/g;
 return s.split(lexer).map((tok,i)=>{
  if(!(i%2))return esc(tok);
  const color=tok[0]==='/'?'comment':tok[0]==='#'?'include':/^["']/.test(tok)?'string':/^\d/.test(tok)?'number':'keyword';
  return '<span class="'+color+'">'+esc(tok)+'</span>';
 }).join('');
}
function paint(){
 const e=$('#code');if(!e)return;
 $('#hi').innerHTML=syntax(e.value)+'\n';
 $('#lines').textContent=e.value.split('\n').map((_,i)=>i+1).join('\n');
 syncScroll();
}
function syncScroll(){
 const e=$('#code');
 $('#hi').style.transform=`translate(${-e.scrollLeft}px,${-e.scrollTop}px)`;
 $('#lines').style.transform=`translateY(${-e.scrollTop}px)`;
}
function editor(step){
 return `<div class="editor">
  <div class="edtop"><span class="file">${icon('code')}${esc(step?.filename||(ex?.kind==='sv'?'dut.sv':'main.c'))}</span><small id="saved">Saved locally</small>${step?.menu??button('files','Files '+icon('terminal',15),'edbutton')}</div>
  <div class="editing"><div id="gutter"><pre id="lines"></pre></div>
   <div class="codearea"><pre id="hi" aria-hidden="true"></pre>
   <textarea id="code" spellcheck="false" autocomplete="off" autocapitalize="off" aria-label="${esc(step?.language||(ex?.kind==='sv'?'SystemVerilog':'C'))} source code" wrap="off" placeholder="Write your program here…"></textarea></div></div>
  <div class="runbar">${step?.actions??`<span class="compiler">C17 · GCC</span>${button('trial','Try input','edbutton')}${button('run',icon('play',16)+' Run','btn runbtn')}${button('check','Run checks','btn darkbtn')}${button('submit','Submit '+icon('arrow',17),'cta')}`}</div>
 </div><div class="feedback" id="output" role="status">${step?.feedback??feedback(report)}</div>`;
}
function answers(q,picked=null,correct=null){
 const order=q.order||q.choices.map((_,i)=>i);
 return `<div class="answers">${order.map((i,position)=>`<button class="answer ${picked===i?'picked':''} ${correct===i?'winner':''} ${correct!==null&&picked===i&&picked!==correct?'wrong':''}" data-answer="${i}" aria-pressed="${picked===i}" ${correct!==null?'disabled':''}><span>${'ABCDE'[position]||position+1}</span><div>${inline(q.choices[i])}</div></button>`).join('')}</div>`;
}
function quiz(){
 return `<div class="quizBox">${group('Knowledge check')}<h2>${inline(ex.question)}</h2>
 ${answers(ex,selection,ex.done?ex.answer:null)}
 <div id="output" role="status">${report?feedback(report):''}</div>
 ${ex.done?md(ex.explain):button('submit','Check answer '+icon('arrow'),'primary')}</div>`;
}
function helpArea(){
 const t=findTask(ex.id),fix=ex.repair||taskRepairs[ex.id];
 const needs=(t.failures||0)>=2&&!ex.done;
 return `<div class="supports">
 ${needs?`<details class="repair"><summary>Stuck? Take a smaller example</summary><b>${esc(fix[0])}</b><p>${esc(fix[1])}</p><details><summary>Check</summary>${esc(fix[2])}</details></details>`:''}
 ${ex.hints.map((h,i)=>`<div class="hint">${group('Hint '+(i+1))}${md(h)}</div>`).join('')}
 ${ex.explain?`<details class="worked"><summary>Worked solution and explanation</summary>${ex.solution?`<pre>${esc(ex.solution)}</pre>`:''}${ex.kind==='quiz'?`<p><b>${inline(ex.choices[ex.answer])}</b></p>`:''}${md(ex.explain)}</details>`:`<div class="actions">${ex.hints.length<ex.maxHints?button('hint',icon('key',16)+' Hint '+(ex.hints.length+1)+' of '+ex.maxHints):''}${button('answer','View solution','subtle')}</div><small>Hints and solutions mark this exercise as assisted.</small>`}
 </div>`;
}
function nextLink(){
 const d=dayBy(ex.day),i=d.tasks.findIndex(t=>t.id===ex.id);
 if(ex.workshop){
  const next=d.pace.suggested[0];
  return next?link('learn/'+next,'Next workshop '+icon('arrow'),'primary'):link('reflect/'+ex.day,'Debrief '+icon('arrow'),'primary');
 }
 const after=dayDone(d)?null:d.tasks.slice(i+1).find(required)||d.tasks.find(required);
 if(!after) return link('reflect/'+ex.day,(d.pace?.suggested.length?'Workshop plan':'Debrief')+' '+icon('arrow'),'primary');
 if(after.block!==ex.block)return button('break/'+after.id,'Take a break '+icon('cup'),'primary');
 return link('learn/'+after.id,'Next task '+icon('arrow'),'primary');
}
function lesson(){
 const d=dayBy(ex.day),list=ex.workshop?d.practice:d.tasks,idx=list.findIndex(t=>t.id===ex.id);
 return `<div class="study"><div class="studybar"><a href="#day/${ex.day}" class="subtle">${icon('back')} Day ${ex.day}</a>
 ${button('tasks',icon('list')+(ex.workshop?' Workshop ':' Task ')+(idx+1)+' / '+list.length,'subtle')}
 <span class="line"></span>${link('map/'+ex.skill,ex.skill,'skillLink')}<span class="sub">${findTask(ex.id).minutes} min</span><span id="advance">${ex.done?nextLink():''}</span></div>
 <div class="split">
 <article class="paper"><div class="intro">${group(ex.workshop?'Independent workshop':ex.kind==='code'?'C exercise':'Knowledge check')}<h1>${esc(ex.title)}</h1></div>
 <div id="passNote">${passNote()}</div>
 <div class="lessonJump">${button('lesson','Read the lesson ↓','subtle')}<span></span>${button('jump',ex.kind==='code'?'Go to editor ↓':'Go to question ↓','subtle jump')}</div>
 <div class="taskBrief">${group('Your task')}${md(ex.prompt)}</div>
 <div id="supports">${helpArea()}</div>
 <div class="lessonText">${md(ex.theory)}</div>
 ${ex.harness?`<details><summary>Test driver appended to your function</summary><pre>${esc(ex.harness)}</pre></details>`:''}
 </article>
 <section id="work" class="work panel ${ex.kind}">${ex.kind==='code'?editor():quiz()}</section></div></div>`;
}
function passNote(){
 return ex.done?`<div class="passnote">${icon('check')}Passed ${findTask(ex.id)?.assisted?'with support':'independently'} · Open the worked solution to compare.</div>`:'';
}
function selectAnswer(n){
 selection=n;
 $$('.answer').forEach(b=>{
  const selected=+b.dataset.answer===n;
  b.classList.toggle('picked',selected);
  b.setAttribute('aria-pressed',String(selected));
 });
 if(ex?.kind==='quiz'&&report&&!report.ok)$('#output').innerHTML='';
}
async function flush(){
 clearTimeout(savedTimer);
 const current=ex;
 if(!current||!$('#code'))return;
 if(pendingSave)await pendingSave;
 if(!current.dirty)return;
 if(current.conflict)throw new Error(current.draft?'Another tab changed this copy. Save your text before reloading.':'Your disk file changed. Use Files to copy your draft and reload.');
 const src=$('#code').value;
 $('#saved').textContent='Saving…';
 pendingSave=current.cpu?api('cpu',{op:'save',id:current.id,source:src,revision:current.revision}):
  current.draft?api('draft',{op:'save',draft:current.draft,source:src,revision:current.revision}):api('save',{id:current.id,source:src,revision:current.revision});
 try{
  const x=await pendingSave;
  current.revision=x.revision;
  current.source=src;
  current.dirty=$('#code').value!==src;
  $('#saved').textContent=current.dirty?'Unsaved':'Saved locally';
 }catch(e){
  if(e.status===409) current.conflict=true;
  $('#saved').textContent=current.conflict?'File conflict':'Not saved';
  throw e;
 }finally{pendingSave=null}
 if(current.dirty)await flush();
}
function setupEditor(){
 const e=$('#code');
 if(!e)return;
 e.value=ex.source; paint();
 e.onscroll=syncScroll;
 e.oninput=()=>{
  paint();ex.dirty=true;$('#saved').textContent='Unsaved';
  clearTimeout(savedTimer); savedTimer=setTimeout(()=>flush().catch(e=>toast(e.message)),500);
  if(report){report=null;$('#output').innerHTML=feedback(null);}
 };
 e.onkeydown=ev=>{
  if(e.readOnly)return;
  if(ev.key==='Tab'&&!ev.shiftKey&&!ev.ctrlKey){
   ev.preventDefault();e.setRangeText('    ',e.selectionStart,e.selectionEnd,'end');e.oninput();
  }else if(ev.key==='Enter'&&(ev.ctrlKey||ev.metaKey)){
   ev.preventDefault();
   const op=ex?.cpu?(ev.shiftKey?'cpuAll':'cpuCase'):ex?.unit?(ev.shiftKey?'stepTrial':'stepCheck'):(ev.shiftKey||ex?.clocked&&!ex.contest?'run':'check');
   ($('button[data-action="'+op+'"]')||op==='run'&&$('button[data-action="trial"],button[data-action="stepTrial"]'))?.click();
  }else if(ev.key==='Enter'&&e.selectionStart===e.selectionEnd){
   const prefix=e.value.slice(0,e.selectionStart).split('\n').pop();
   const spaces=prefix.match(/^[ \t]*/)[0]+(prefix.trimEnd().endsWith('{')?'    ':'');
   if(spaces){ev.preventDefault();e.setRangeText('\n'+spaces,e.selectionStart,e.selectionEnd,'end');e.oninput();}
  }
 };
}
async function tryTask(mode){
 const task=ex, isCode=task.kind==='code';
 if(!isCode&&selection===null){toast('Pick an answer first.');return;}
 const code=$('#code');
 if(code)code.readOnly=true;
 const controls=$$('.work button');
 controls.forEach(b=>b.disabled=true);
 try{
  await flush();
  if(mode==='run'){
   const output=$('#output');
   output.innerHTML='<div class="idle">Running…</div>';
   report=await runProgram();
   output.innerHTML=programOutput(report);
   output.scrollTop=0;
   if(innerWidth<900)output.scrollIntoView({block:'nearest'});
   return;
  }
  $('#output').innerHTML='<div class="idle">Checking your work…</div>';
  const r=await api('grade',{id:task.id,mode,revision:task.revision,answer:isCode?code.value:selection,seconds:focusSeconds()});
  report=r;beginFocus();
  await refresh();
  ex=await api('lesson/'+task.id);
  ex.stdin=task.stdin;
  if(isCode&&ex.source!==code.value){ex.conflict=true;ex.dirty=true;$('#saved').textContent='File changed';}
  $('#output').innerHTML=feedback(r)+(r.ok&&mode==='check'?'<p>Submit to record this pass.</p>':'');
  $('#output').scrollTop=0;
  $('#supports').innerHTML=helpArea();
  $('#passNote').innerHTML=passNote();
  if(!isCode&&ex.done){
   $('.work').innerHTML=quiz();
   $('.work').scrollTop=0;
  }
  if(ex.done) $('#advance').innerHTML=nextLink();
  window.crash?.react(r);
  if(r.ok&&mode==='submit'){
   $('#output').insertAdjacentHTML('beforeend',`<div class="actions">${nextLink()}${isCode?button('compare','Compare solution','subtle'):''}</div>`);
   await suggest($('#output'));
  }else if(!r.ok&&findTask(ex.id).failures>=2){
   $('#output').insertAdjacentHTML('beforeend',button('repair','Work a smaller example','subtle'));
  }
  if(innerWidth<900)$('#output').scrollIntoView({block:'nearest'});
 }catch(e){
  if(e.status===409)ex.conflict=true;
  $('#output').innerHTML='<div class="bad">'+esc(e.message)+'</div>';
  throw e;
 }finally{
  if(code)code.readOnly=false;
  controls.forEach(b=>b.disabled=false);
 }
}
async function assistance(solution=false){
 await flush();
 const current=ex;
 const res=await api('help',{id:ex.id,solution});
 if(ex!==current)return;
 Object.assign(ex,{hints:res.hints,explain:res.explain,solution:res.solution,answer:res.answer});
 await refresh();
 $('#supports').innerHTML=helpArea();
 if(solution)$('.worked').open=true;
 $('#supports').scrollIntoView({block:'nearest'});
}
function chooseTask(){
 const d=dayBy(ex.day);
 show('Session outline',d.tasks.map(taskLink).join('')+(d.practice?'<h3>Workshops</h3>'+d.practice.map(t=>taskLink(t,d.pace.suggested.includes(t.id))).join(''):''));
}
function files(){
 const note=ex.conflict?'Your file changed outside the browser. Copy any unsaved text before reloading.':'Edit this same file in your preferred editor. Reload after external changes.';
 show('Local workspace',`<p>${note}</p><pre>${esc(ex.path)}</pre>
 <p>In a terminal from the project directory</p><pre>./mastery start ${ex.id} --edit\n./mastery check ${ex.id}\n./mastery submit ${ex.id}</pre>
 <p>Ctrl + Shift + Enter runs your program. Ctrl + Enter runs checks. GCC compiles your C17 program with warnings treated as errors. The grader calls your copy solution.c and compares output line by line.</p>
 <div class="actions">${button('reload','Reload from disk','primary')}${button('download',icon('copy')+' Save draft copy')}</div>`);
}


function runProgram(){
 if(ex.draft)return api('draft',{op:'run',draft:ex.draft,revision:ex.revision,stdin:ex.stdin||''});
 return api('experiment',{id:ex.id,source:$('#code').value,revision:ex.revision,stdin:ex.stdin||''});
}
function programOutput(r){
 return `${r.error?`<div class="bad">${icon('x')} ${esc(r.error)}</div>`:''}
   ${r.output||!r.error?`<strong>Standard output</strong><pre>${esc(r.output||'(empty)')}</pre>`:''}
   ${r.diagnostics?`<strong>Diagnostics</strong><pre>${esc(r.diagnostics)}</pre>`:''}`;
}
function trial(){
 show('Try your own input',`<p>${ex.contract?'The driver reads this input and calls your function. Enter the input that the task describes.':'Leave the box empty if your program reads nothing.'} ${$('button[data-action="run"]')?'After you run the example, Run reuses this input until you leave the exercise.':'Your input stays here until you leave the exercise.'}</p>
 ${ex.harness?`<details><summary>See how input reaches your function</summary><pre>${esc(ex.harness)}</pre></details>`:''}
 <label for="stdin">Standard input</label>
 <textarea id="stdin" class="notes" spellcheck="false" maxlength="8192" rows="4"></textarea>
 <div class="actions">${button('experiment',icon('play',16)+' Run example','primary')}<small>No grade or progress change</small></div>
 <div id="trialResult" role="status"></div>`);
 $('#stdin').value=ex.stdin||'';
 $('#stdin').focus();
}
async function experiment(){
 const result=$('#trialResult'),input=$('#stdin');
 const run=$('[data-action="experiment"]');
 run.disabled=input.readOnly=true;
 ex.stdin=input.value;
 $('[data-action="trial"]').classList.toggle('hasInput',!!ex.stdin);
 result.innerHTML='<p>Running…</p>';
 try{
  await flush();
  result.innerHTML=programOutput(await runProgram());
 }catch(e){
  if(e.status===409)ex.conflict=true;
  result.innerHTML=`<p class="bad">${esc(e.message)}</p>`;
 }finally{
  run.disabled=input.readOnly=false;
  result.scrollIntoView({block:'nearest'});
 }
}


// Track time only while a task is visible. Long pauses stop contributing
// after three minutes. No background requests or record of individual events.
let focusMs=0;
function beginFocus(){
 focusMs=0;
 enteredAt=document.hidden?null:performance.now();
}
function tickFocus(){
 if(!ex)return;
 const now=performance.now();
 if(enteredAt!=null)focusMs+=Math.min(180000,now-enteredAt);
 enteredAt=document.hidden?null:now;
}
function focusSeconds(){
 tickFocus();
 return Math.round(focusMs/1000);
}
for(const type of ['keydown','pointerdown','scroll','input','visibilitychange']){
 document.addEventListener(type,tickFocus,{passive:true,capture:true});
}
