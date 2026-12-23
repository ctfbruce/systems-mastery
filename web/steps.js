'use strict';
// The course is a view over the same versioned, locally graded copies as Practice.
const steps=(()=>{
 let units,progress,simulator,all;
 const label={c:'C & kernel',sv:'SystemVerilog'};
 const track=u=>u.id[0]==='S'?'sv':'c';
 const passed=l=>!!progress[l.id]?.passed;
 const count=list=>list.filter(passed).length;
 const part=key=>units.filter(u=>track(u)===key)
  .sort((a,b)=>data.plan.path.numbers[a.id]-data.plan.path.numbers[b.id]);
 const latest=list=>list.reduce((last,l)=>(progress[l.id]?.copy||0)>(progress[last?.id]?.copy||0)?l:last,null);
 const activeKey=()=>latest(all)?.skill.startsWith('S')?'sv':'c';
 const findUnit=id=>units.find(u=>u.lessons.some(l=>l.id===id));
 const go=(l,text,cls='primary')=>link('steps/'+l.id,text,cls);
 const hintCount=()=>ex.hints.length;
 const sv=()=>ex.kind==='sv';
 const kernel=u=>u.id[0]==='K';
 const indexOf=(list,id)=>list.findIndex(l=>l.id===id);
 function load(response){
  ({units,progress,simulator}=response);
  all=units.flatMap(u=>u.lessons);
 }
 function nextAfter(list,l){
  const end=indexOf(list,l.id)+1;
  return list.slice(end).find(q=>!passed(q))||list.slice(0,end-1).find(q=>!passed(q));
 }
 function resume(list){
  const last=latest(list);
  return !last?list[0]:progress[last.id].open?last:nextAfter(list,last)||last;
 }
 function primary(){
  return latest(all)||(!data.done&&!data.optional&&!dayBy(data.active).warm&&!data.due);
 }
 function trackLinks(key){
  return `<div class="stepTracks" aria-label="Choose a path">${Object.keys(label).map(k=>
   `<a href="#steps/${k}" ${k===key?'aria-current="true"':''}>${icon(k==='c'?'terminal':'wave',17)}${label[k]}</a>`).join('')}
   <a href="#cpu">${icon('chip',17)}CPU course</a></div>`;
 }
 function hero(key=activeKey(),overview=false){
  const list=part(key).flatMap(u=>u.lessons),l=resume(list),unit=findUnit(l.id);
  const last=latest(all),path=data.plan.path,focus=path.next;
  // Honour an active editor or a track the learner has deliberately jumped to.
  // At a completed level on the main path, hand off to the next discipline.
  if(!overview&&focus&&last&&!progress[last.id].open&&path.numbers[findUnit(last.id).id]<focus.number&&
     focus.route!=='steps/'+l.id){
   return `<section class="hero scene5 courseHero"><div class="heroCopy">
    <div class="meta"><span>Next lesson · ${num(path.lessonNumbers[focus.route.split('/')[1]])}</span><i></i>${focus.id}</div>
    <h1>${esc(focus.lesson||focus.title)}</h1><p>${esc(focus.why)}</p>
    <div class="courseActions">${link(focus.route,'Continue '+icon('arrow'),'cta')}
    ${link('map','Skill map','subtle')}</div></div></section>
    <div class="courseSwitch">${trackLinks('')}${go(l,'Stay on '+label[key]+' '+icon('right',15),'subtle')}</div>`;
  }
  const started=!!latest(list),done=count(list),complete=done===list.length;
  const heading=complete?'Every project passed':l.title;
  const caption=complete?'Rebuild a project from a blank file or choose a new challenge in Practice.':
   l.stage==='Build'?'Build from the specification. Try it without hints, then check your work.':
   started?unit.intro:key==='sv'?'Connect one wire, try a switch and watch the signal change. Build up to a processor that runs your own instructions.':
   'Change one number in a working C program. See how the kernel counts tasks waiting for a turn on the CPU.';
  return `<section class="hero scene5 courseHero"><div class="heroCopy">
    <div class="meta"><span>${overview?label[key]:'Learn by doing'}</span><i></i>${overview?done+' / '+list.length+' steps':label[key]}</div>
    <h1>${esc(heading)}</h1><p>${inline(caption)}</p>
    <div class="courseActions">${complete?link('practice/'+unit.topic,'Choose practice '+icon('arrow'),'cta'):
      go(l,(started?'Continue':'Start coding')+' '+icon('arrow'),'cta')}
      ${!complete?`<span>${icon('clock',16)} ${l.minutes} min</span>`:''}</div>
   </div></section>
   ${!overview?`<div class="courseSwitch">${trackLinks(key)}</div>${place(key,unit,l)}`:''}`;
 }
 // Shows where the next step sits in its unit. The whole row opens the outline.
 function place(key,u,l){
  const done=count(u.lessons),n=data.plan.path.lessonNumbers;
  return `<a class="panel courseStrip unitPlace" href="#steps/${key}"><span class="tile">${icon(kernel(u)?'layers':key==='sv'?'wave':'terminal')}</span>
    <span class="grow">${esc(u.title)}<small>Lessons ${num(n[u.lessons[0].id])}–${num(n[u.lessons.at(-1).id])} · ${kernel(u)?'Kernel lab':u.id}</small></span>
    <span class="segments" role="img" aria-label="${done} of ${u.lessons.length} steps passed">${u.lessons.map(q=>`<i class="${passed(q)?'complete':q.id===l.id?'now':''}"></i>`).join('')}</span>
    <span class="unitCount">${done} / ${u.lessons.length}</span><span class="subtle">All steps ${icon('right',15)}</span></a>`;
 }
 function strip(){
  const key=activeKey(),l=resume(part(key).flatMap(u=>u.lessons));
  return `<div class="panel courseStrip"><span class="tile">${icon('code')}</span><div class="grow">${label[key]} · ${esc(l.title)}
    <small>${l.minutes} min · ${l.stage==='Build'?'Independent build':l.stage+' practice'}</small></div>${go(l,'Open step '+icon('arrow'))}${link('steps','All paths','subtle')}</div>`;
 }
 function lessonRows(u,current){
  return u.lessons.map((l,i)=>go(l,`<span class="tile">${passed(l)?icon('check'):l.project?icon('flag'):num(i+1)}</span>
    <span class="grow">${esc(l.title)}<small>${l.stage==='Build'?'Independent build':l.project?'Supported project':l.stage} · ${l.minutes} min${progress[l.id]?.open?' · In progress':passed(l)?' · Passed':''}</small></span>
    ${icon('right',15)}`,'item '+(current===l.id?'now':passed(l)?'complete':''))).join('');
 }
 function outline(key){
  const onlyKernel=key==='kernel';
  if(onlyKernel)key='c';
  const chapters=part(key).filter(u=>!onlyKernel||kernel(u));
  const list=chapters.flatMap(u=>u.lessons),current=resume(list);
  return `<div class="shell stepOutline">
   <div class="between pathTitle"><div>${group('Guided practice')}<h1>Learn by doing</h1></div>${trackLinks(onlyKernel?'':key)}</div>
   ${onlyKernel?'':hero(key,true)}
   <div class="rowHeading"><h2>${onlyKernel?'Kernel labs':key==='c'?'C programming & kernel labs':'SystemVerilog'}</h2>
    ${key==='c'?link('steps/'+(onlyKernel?'c':'kernel'),onlyKernel?'See the full C path':'Show only kernel labs','subtle'):''}</div>
   ${onlyKernel?`<p class="muted">Each lab models one kernel decision in ordinary C. Start after the suggested C unit, or jump straight in.</p>
    <div class="panel courseStrip"><span class="tile">${icon('layers')}</span>
     <div class="grow">Linux &amp; kernel internals<small>37 lectures · Trace real system calls, investigate scheduling delays and debug a guest kernel.</small></div>
     ${link('map/L','Full Linux track '+icon('arrow'),'primary')}${link('lecture/L101','First lecture','subtle')}</div>`:''}
   ${key==='sv'?setupNote()+link('cpu',icon('chip')+' Build a 64-bit RISC-V CPU · Open the CPU course '+icon('arrow'),'banner'):''}
   <div class="courseList">${chapters.map(u=>{
    const done=count(u.lessons),here=u.lessons.includes(current);
    return `<details class="panel courseUnit ${kernel(u)?'kernelUnit':''}" ${here?'open':''}>
      <summary><span class="unitIcon">${icon(done===u.lessons.length?'check':kernel(u)?'layers':key==='sv'?'wave':'terminal',21)}</span>
       <div class="grow"><small>Lessons ${num(data.plan.path.lessonNumbers[u.lessons[0].id])}–${num(data.plan.path.lessonNumbers[u.lessons.at(-1).id])} · ${kernel(u)?'Kernel lab · After '+u.after:u.id}</small>${esc(u.title)}</div>
       <span class="unitCount">${done} / ${u.lessons.length}${ribbon(100*done/u.lessons.length)}</span>${icon('right',16)}</summary>
      <div class="unitCopy">${inline(u.intro)} ${link('lecture/'+u.topic,'Read '+u.topic,'subtle')}</div>
      ${lessonRows(u,current.id)}</details>`;
   }).join('')}</div></div>`;
 }
 function setupNote(){
  return simulator?'':`<p class="callout"><strong>Simulator setup</strong> · You can read and edit here. To run a circuit, install Icarus Verilog. On Debian or Ubuntu, run <code>./tools/install-iverilog</code> in the project folder and reload.</p>`;
 }
 function support(){
  if(ex.done)return '';
  return `${ex.hints.map((h,i)=>`<div class="hint">${group('Hint '+(i+1))}${md(h)}</div>`).join('')}
   ${ex.scratch&&ex.starter?'<details><summary>Starting code</summary><pre>'+esc(ex.starter)+'</pre></details>':''}
   <div class="actions">${hintCount()<ex.maxHints?button('stepHint',icon('key',16)+' Hint '+(hintCount()+1)+' of '+ex.maxHints):''}
    ${ex.editLine>9&&ex.source===ex.starter?button('stepLocate','Find the edit','subtle'):''}
    ${ex.solution?button('stepCompare','See worked code','subtle'):ex.attempted?button('stepReveal','Show solution','subtle'):''}
    ${button('jump','Go to editor ↓','subtle jump')}</div>`;
 }
 function contract(){
  const pin=([name,w])=>`<code>${esc(name)}${w>1?'['+(w-1)+':0]':''}</code>`;
  const input=sv()?`<p>Use a module called <code>dut</code>. Inputs · ${ex.seq?'<code>clk</code> ':''}${ex.inputs.map(pin).join(' ')}<br>Outputs · ${ex.outputs.map(pin).join(' ')}</p>
    <p>${ex.seq?'Each row drives the inputs before a rising clock edge. Compare outputs just after the edge.'+(ex.hold?' Registered outputs must also hold between edges.':''):'Each row is sampled after the signals settle.'}</p>`:
    `${ex.examples.map(([name,input,expected])=>`<b>${esc(name)}</b>${input?'<pre>'+esc(input)+'</pre>':''}
      <small>Expected output</small><pre>${esc(expected)}</pre>`).join('')}`;
  const file=(name,body)=>body?`<details><summary>${esc(name)}</summary><pre>${esc(body)}</pre></details>`:'';
  return `${input?`<details ${ex.scratch?'open':''}><summary>${sv()?'Ports & timing':'Example check'}</summary>${input}</details>`:''}
    ${file('Provided interface',ex.prelude)}${Object.entries(ex.files||{}).map(([k,v])=>k==='main'?'':file(k,v)).join('')}
    ${file('Test driver',ex.harness)}`;
 }
 function lesson(){
  const u=findUnit(ex.id),n=indexOf(u.lessons,ex.id),key=track(u);
  const pips=u.lessons.map((l,i)=>`<a href="#steps/${l.id}" title="${esc(l.title)}" aria-label="${i+1}. ${esc(l.title)}${passed(l)?', passed':''}"
    class="${passed(l)?'cleared':''}" ${n===i?'aria-current="step"':''}>${passed(l)?icon('check',15):l.project?icon('flag',14):i+1}</a>`).join('');
  const stage=ex.build?'Independent build':ex.fromSpec?(sv()?'Design from ports':ex.type==='Capstone'?'Capstone · Write the full program':'Write from scratch'):
   ex.project?'Supported project':ex.supported?'Supported practice':'Guided practice';
  const actions=ex.done?`<span class="compiler">Saved copy</span>${button('stepTrial',sv()?'Try signals':'Try input','edbutton')}${button('stepAgain','Retry','edbutton')}${button('stepCompare','Compare solution','btn runbtn')}`:
   `<span class="compiler">${sv()?'SystemVerilog · Icarus':'C17 · GCC'}</span>${button('stepTrial',sv()?'Try signals':'Try input','edbutton')}
     ${button('stepCheck',icon('play',16)+' Run & check','cta')}`;
  document.title=ex.title+' · Systems Mastery';
  return `<div class="study stepsPage">
   <div class="stepTrail">
     ${link('map',icon('map',16)+' Skill map','subtle')}
     ${button('stepList',icon('list',16)+' '+esc(u.title),'subtle')}
     <div class="stepPips">${pips}</div>
   </div>
   <div class="split"><article class="paper">
    <section id="lessonTheory">
    ${group('Lesson '+num(data.plan.path.lessonNumbers[ex.id])+' · '+(kernel(u)?'Kernel lab':u.id)+' · '+stage+' · '+ex.minutes+' min')}
    <h1>${esc(ex.title)}</h1>
    ${ex.scratch?'<p class="muted">From scratch · The first hint also unlocks a read-only copy of the starting code.</p>':''}${md(ex.theory)}
    </section>
    <div class="taskBrief" id="lessonExercise">${group(ex.build?'Specification':'Your turn')}${md(ex.prompt)}${signatureButton()}</div>
    <div id="stepHelp">${support()}</div>
    <div class="stepExtras">${contract()}</div>
    <div class="actions stepLinks">
      ${link('steps/'+key,icon('list',16)+' '+label[key],'subtle')}
      ${link('lecture/'+u.topic,'Read '+u.topic,'subtle')}
      ${ex.id==='build-c123'?link('studio/'+u.check,'Practise the ledger alone','subtle'):''}
      ${link('map/'+ex.skill,'Map · '+ex.skill,'subtle')}
      ${ex.build||ex.fromSpec?'':!ex.scratch?button('stepBlank','Start from scratch','subtle'):button('stepAgain','Use starter code','subtle')}</div>
   </article>
   <div class="stepDesk">${sv()?setupNote():''}
    <section class="panel" id="work">${editor({menu:button('stepTools','Files '+icon('terminal',15),'edbutton'),
      ...ex.kind==='shell'?{filename:'build.sh',language:'Bash',actions:actions.replace('C17 · GCC','Bash · GCC')}:{actions},feedback:output()})}</section>
   </div></div></div>`;
 }
 function mount(){
  const u=findUnit(ex.id);
  osVisuals.attach($('#lessonTheory h1'),u.id,u.topic);
  setupEditor();
  const e=$('#code');e.readOnly=!!ex.done;
  const changed=e.oninput;
  e.oninput=()=>{
   changed();
   $('#stepHelp [data-action=stepLocate]')?.remove();
   if(ex.outcome){
    ex.outcome=null;
    $('#output').innerHTML=output();
   }
  };
  centerSignal();
 }
 function centerSignal(){
  const first=$('.signalFocus');
  if(!first)return;
  const scroller=first.closest('.waveScroll');
  scroller.scrollLeft=first.offsetLeft-scroller.offsetWidth/2;
 }
 pageHandlers.steps=async id=>{
  if(!id||['c','sv','kernel'].includes(id))return outline(id||activeKey());
  const unit=findUnit(id);
  if(!unit)throw Error('This step is unavailable.');
  const [copy]=await Promise.all([api('begin',{id,resume:true}),osVisuals.load(unit.id)]);
  const draft=await api('draft/'+copy.id);
  if(path()!=='steps/'+id)return '';
  ex=draft;beginFocus();
  return lesson();
 };
 mounts.steps=()=>{if(ex?.unit)mount()};

 // Render the actual and reference samples on the same time scale. A wrong
 // sample stays labelled, including a registered output changing too early.
 function waveform(trace){
  if(!trace?.rows?.length)return '';
  const rows=trace.rows,first=rows.findIndex(r=>r.ok===false);
  const signals=(pins,field,title)=>pins.map(([name,w],i)=>{
   const points=rows.map(r=>r[field][i]);
   const tag=title+' '+name;
   const cells=points.map((x,j)=>{
    const r=rows[j],bit=w===1&&typeof x==='number';
    const edge=bit&&j>0&&points[j-1]!==x;
    const wrong=field==='actual'&&r.expected.length>0&&r.expected[i]!==x;
    return `<td class="${wrong?'off ':''}${bit?'level level'+x:''}${edge?' transition':''}"
     title="${esc(tag+' · '+r.index+' = '+x)}">${esc(x)}</td>`;
   }).join('');
   return `<tr><th scope="row"><small>${title}</small>${esc(name)}</th>${cells}</tr>`;
  }).join('');
  return `<div class="wave"><div class="waveTitle">${icon('wave')} ${trace.seq?'Clock samples':'Signal trace'}
   <small>${trace.seq?'After each ↑ unless marked ↓ before':'One column per input'}</small></div>
   <div class="waveScroll" tabindex="0" role="region" aria-label="Simulated signals">
   <table><thead><tr><th scope="col">${trace.seq?'Cycle':'Input'}</th>${rows.map((r,i)=>
    `<th scope="col" class="${i===first?'signalFocus':''}">${r.index}${r.phase==='before'?' ↓':''}</th>`).join('')}</tr></thead>
   <tbody>${signals(trace.inputs,'inputs','In') }${signals(trace.outputs,'actual','Out')}
    ${rows[0].expected.length?signals(trace.outputs,'expected','Goal'):''}</tbody></table></div></div>`;
 }
 function output(){
  const r=ex.outcome;
  if(!r)return `<div class="idle">${icon('terminal')}${sv()?'Run to see the signals side by side.':ex.fromSpec?'Try input runs your code. Run & check records the result.':'Run your edit to see what it prints.'}</div>`;
  const last=r.results?.at(-1),u=findUnit(ex.id);
  const checks=r.total===1?'1 check passed':r.passed+' / '+r.total+(sv()?' samples':' checks')+' passed';
  const actions=next=>{
   if(next?.stage==='Build'&&findUnit(next.id)===u)
    return go(next,'Build independently '+icon('arrow'))+`<span class="nextTitle">${esc(next.title)}</span>`;
   const path=data.plan.path,focus=path.next;
   if((ex.project||ex.build||ex.bridge)&&focus&&path.numbers[u.id]<focus.number&&focus.route!=='steps/'+next?.id)
    return link(focus.route,'Next · '+esc(focus.id)+' '+icon('arrow'),'primary')+
     `<span class="nextTitle">${esc(focus.lesson)}</span>${next?go(next,'Stay on '+label[track(u)],'subtle'):''}`;
   if(!next)return link('steps/'+track(u),'See your finished path '+icon('arrow'),'primary');
   const v=findUnit(next.id);
   return go(next,(v===u?'Next step':kernel(v)?'Start kernel lab':'Next unit')+' '+icon('arrow'),'primary')+
      `<span class="nextTitle">${esc(v===u?next.title:v.title)}</span>`;
  };
  const result=(label,text)=>`<div><small>${label}</small><pre>${esc(text||'(empty)')}</pre></div>`;
  const details=sv()?waveform(r.trace):`<details><summary>See tested cases</summary>
    ${(r.results||[]).map(c=>`<div class="caseNote">${icon(c.ok?'check':'x',14)} ${esc(c.label)}
      ${c.input?result('Input',c.input):''}${result('Your output',c.actual)}</div>`).join('')}</details>`;
  if(r.ok){
   const next=nextAfter(part(track(u)).flatMap(v=>v.lessons),ex);
   const completed=u.lessons.every(passed);
   return `<div class="good">${icon('check')} ${completed?'Unit complete · ':''}${checks}</div>${readings(r)}
    ${ex.build?`<p>${r.assisted?'Passed with support.':'Passed without hints.'} ${ex.returnDue?'A different problem will be available for a blind attempt on '+esc(dateString(ex.returnDue))+'.':''}</p>`:''}
    ${last&&!sv()?result(r.results[0].label+' · Your output',r.results[0].actual):''}
    <div class="stepTakeaway">${md(ex.explain)}</div>
    <div class="actions nextAction">${actions(next)}</div>
    ${ex.project?`${u.advice?`<details><summary>Test your understanding</summary>${md(u.advice)}</details>`:''}
     <div class="actions">
     ${u.id[0]==='C'?link('studio/'+u.check,'Chapter check','subtle'):''}
     ${link('lecture/'+u.topic,'Go deeper in '+u.topic,'subtle')}${link('practice/'+u.topic,'Find a fresh problem','subtle')}</div>`:''}
    ${details}`;
  }
  if(r.error)return `<div class="bad">${icon('terminal')} ${esc(r.error)}</div>${readings(r)}
    ${r.diagnostics?'<pre>'+esc(r.diagnostics)+'</pre>':''}<p>Start with the first message. Change one thing and run again.</p>`;
  return `<div class="retryHead">${icon('terminal')} ${esc(last?.label||'Try again')}</div>
   <p>${esc(last?.reason)}</p>${readings(r)}${last?.input?(sv()?'<code>'+esc(last.input)+'</code>':result('Input',last.input)):''}
   <div class="stepCompare">${result('Expected',last?.expected)}${result('Your output',last?.actual)}</div>
   ${r.diagnostics?'<pre>'+esc(r.diagnostics)+'</pre>':''}${details}`;
 }
 async function apply(op){
  const e=$('#code');
  e.readOnly=true;
  try{
   await flush();
   if(op==='submit')$('#output').innerHTML=`<div class="idle">Checking ${sv()?'signals':'your code'}…</div>`;
   const result=await api('draft',{draft:ex.draft,revision:ex.revision,op,seconds:focusSeconds()});
   ex={...result,stdin:ex.stdin};
   if(op==='submit'){
    beginFocus();
    if(ex.done){
     progress[ex.id]={copy:ex.draft,passed:true};
     if((ex.project||ex.build||ex.bridge)&&data.plan.path.next?.id===ex.unit){
      const plan=await api('plan');
      data.plan=plan;
     }
     app.innerHTML=lesson();mount();
    }else{
     $('#output').innerHTML=output();
     $('#stepHelp').innerHTML=support();
    }
    window.crash?.react(ex.outcome);
    centerSignal();
    $('#output').scrollTop=0;
    $('#output').scrollIntoView({block:'nearest'});
   }else{
    $('#stepHelp').innerHTML=support();
    if(op==='reveal')compare();
    else $$('#stepHelp .hint').at(-1)?.scrollIntoView({block:'nearest'});
   }
  }catch(error){
   $('#output').innerHTML=`<div class="bad">${esc(error.message)}</div>`;
   if(ex.conflict||error.status===409)toolsMenu();
   else $('#output').scrollIntoView({block:'nearest'});
  }finally{e.readOnly=!!ex.done;}
 }
 function compare(){
  show('Worked solution',`${md(ex.explain)}<pre class="stepSolution">${syntax(ex.solution)}</pre>
    <p>Find the smallest change that explains the result. Try it in your own words before moving on.</p>${button('dismiss','Back to my code','primary')}`);
 }
 function toolsMenu(){
  show('Your code',`<p>${ex.conflict?'A newer copy is open in another tab. Download your edits to keep them before reloading.':
   'Edits save on this computer. Ctrl + Enter runs the checks. Ctrl + Shift + Enter lets you try your own input.'}</p>
   <div class="actions">${button('download',icon('copy')+' Download file') }${button('reload','Reload saved copy')}</div>
   ${!ex.conflict?`<h3>Fresh copy</h3><p>Your previous code stays in Practice. Earlier passes stay on your record.</p>
    <div class="actions">${button('stepAgain',ex.build||ex.fromSpec?'New attempt':'Use starter code','primary')}${ex.build||ex.fromSpec?'':button('stepBlank','Start from scratch')}</div>`:''}`);
 }
 async function fresh(blank){
  await flush();
  await startDraft(ex.id,blank);
 }
 function locate(){
  const e=$('#code'),lines=e.value.split('\n'),line=ex.editLine-1;
  if(e.value!==ex.starter||line>=lines.length)return;
  const start=lines.slice(0,line).join('\n').length+1;
  e.focus();
  e.setSelectionRange(start+lines[line].search(/\S|$/),start+lines[line].length);
  e.scrollTop=(line-3)*parseFloat(getComputedStyle(e).lineHeight);
 }
 function switches(){
  return sv()&&!ex.seq&&ex.inputs.length<=4&&[...ex.inputs,...ex.outputs].every(p=>p[1]===1);
 }
 async function testSignals(){
  const pins=$$('.pinSwitch');
  const node=$('#lampPanel');
  node.textContent='Running…';
  const r=await runProgramWithInput(pins.map(p=>p.getAttribute('aria-pressed')==='true'?1:0).join(' '));
  const sample=r.trace?.rows[0];
  node.innerHTML=sample?ex.outputs.map(([name],i)=>{
   const value=sample.actual[i];
   return `<span class="lamp"><i class="${value===1?'lit':''}"></i>${esc(name)} = ${esc(value)}</span>`;
  }).join(''):programOutput(r);
 }
 // Drive the learner's program with a sequence of wake-ups and sleeps.
 // Only draw a state the learner's own code actually returned.
 function burstPanel(){
  return `<p>Wake a task or send it to sleep. Your program will replay the changes in order. What happens if a pair arrives with one slot left?</p>
   <div class="pinPanel" id="burstPanel"><div class="burstButtons">
    ${button('burst/1','Wake one','edbutton')}${button('burst/2','Wake two','edbutton')}
    ${button('burst/-1','Sleep one','edbutton')}${button('burst/0','Reset','edbutton')}
   </div><div id="readySlots" role="status">Try a change to see your four slots.</div></div>`;
 }
 async function runBurst(change){
  const text=$('#stepInput');
  text.value=change==='0'?'':[text.value.trim(),change].filter(Boolean).join(' ');
  ex.stdin=text.value;
  const target=$('#readySlots');
  target.textContent='Running…';$('#trialResult').textContent='';
  const r=await runProgramWithInput(ex.stdin);
  const match=!r.error&&r.output?.trim().match(/^([0-4])\s+(\d+)$/);
  if(!match){target.innerHTML=programOutput(r);return}
  target.innerHTML=`<div class="readyBar">${[0,1,2,3].map(i=>`<i class="${i<+match[1]?'filled':''}"></i>`).join('')}</div>
   ${match[1]} ready · ${match[2]} refused`;
 }
 async function trialDialog(){
  const directions=sv()?`One ${ex.seq?'cycle':'test'} per line. Enter ${ex.inputs.map(p=>'<code>'+esc(p[0])+'</code>').join(', ')} in order, separated by spaces. Use decimal, 0x or 0b.${ex.seq?' Include reset to initialise your registers.':''}`:
   ex.environment==='event-stream'?'Enter bytes as pairs of hex digits, separated by spaces. The runner feeds the raw bytes into your program.':
   'Leave the box empty if your program takes no input.';
  const panel=switches()?`<p>Flip an input to run your circuit and watch the outputs.</p>
   <div class="pinPanel"><div class="pinInputs">${ex.inputs.map(([name],i)=>`<button class="pinSwitch" aria-pressed="false" data-action="pinSwitch/${i}">${esc(name)} <b>0</b></button>`).join('')}</div>
   ${icon('arrow')}<div id="lampPanel" role="status"></div></div>`:ex.id==='step-c101-6'?burstPanel():'';
  show(sv()?'Try your own signals':'Try your own input',`${panel}<p>${directions} These runs are ungraded.</p>
   <textarea id="stepInput" class="notes" aria-label="Test input" spellcheck="false" rows="5">${esc(ex.stdin??ex.sample??(panel?'':ex.examples[0]?.[1]))}</textarea>
   <div class="actions">${button('stepSim',icon('play')+' Run','primary')}${button('dismiss','Back to editor','subtle')}</div>
   <div id="trialResult" role="status"></div>`);
  if(switches())await testSignals();
  if($('#readySlots'))$('#stepInput').oninput=()=>$('#readySlots').textContent='Try a change to replay these events.';
 }
 async function runProgramWithInput(stdin){
  await flush();
  return api('draft',{op:'run',draft:ex.draft,revision:ex.revision,stdin});
 }
 Object.assign(actionHandlers,{
  burst:runBurst,
  stepLocate:locate,
  pinSwitch:async i=>{
   const pin=$$('.pinSwitch')[Number(i)],on=pin.getAttribute('aria-pressed')!=='true';
   pin.setAttribute('aria-pressed',String(on));
   pin.querySelector('b').textContent=on?'1':'0';
   await testSignals();
  },
  stepCheck:()=>apply('submit'),stepHint:()=>apply('hint'),stepReveal:()=>apply('reveal'),
  stepCompare:compare,stepAgain:()=>fresh(false),stepBlank:()=>fresh(true),stepTools:toolsMenu,
  stepList:()=>{
   const u=findUnit(ex.id);
   show(u.title,`<p>${inline(u.intro)}</p>${lessonRows(u,ex.id)}
     <div class="actions">${link('steps/'+track(u),'All units','subtle')}</div>`);
  },
  stepTrial:trialDialog,
  stepSim:async()=>{
   ex.stdin=$('#stepInput').value;
   const target=$('#trialResult');target.textContent='Running…';
   const r=await runProgramWithInput(ex.stdin);
   target.innerHTML=r.trace?waveform(r.trace):programOutput(r);
   target.scrollIntoView({block:'nearest'});
  }
 });
 return {load,primary,hero,strip,lesson,mount,waveform,centerSignal};
})();
Object.assign(shapes,{wave:'M2 16h5V6h8v10h7',layers:'m12 3 10 5-10 5L2 8z M2 12l10 5 10-5 M2 16l10 5 10-5'});
