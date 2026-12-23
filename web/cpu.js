'use strict';
// The CPU course has its own grader, files, handouts and progress. Only an
// explicit check sends a program to the isolated runner.
shapes.chip='M5 5h14v14H5zM9 9h6v6H9zM8 2v3m4-3v3m4-3v3M8 19v3m4-3v3m4-3v3M2 8h3m-3 4h3m-3 4h3M19 8h3m-3 4h3m-3 4h3';
shapes.cpuBook='M12 6C8 4 5 4 2 5v14c3-1 6-1 10 1 4-2 7-2 10-1V5c-3-1-6-1-10 1v14';
shapes.cpuSearch='M17 10a7 7 0 1 1-14 0 7 7 0 1 1 14 0zm-2 5 6 6';
shapes.cpuZoom='M3 9V3h6m6 0h6v6M3 15v6h6m6 0h6v-6';
(()=>{
 let course,view,running=null;
 const positions=new Map();
 const savedEdits=new Map();
 const route=id=>'cpu/'+id;
 const quick=f=>f.cases.filter(c=>!c.full);
 const name=f=>f.path.split('/').at(-1);
 const part=f=>f.id.split('.')[1]||'Main';
 const done=id=>course.passed.includes(id);
 const completed=list=>list.filter(l=>done(l.id)).length;
 const current=()=>ex?.cpu&&view?.file.id===ex.id;
 const pdf=(id,label,cls='subtle')=>`<a class="${cls}" href="/api/cpu/pdf/${esc(id)}" target="_blank" rel="noopener">${icon('cpuBook',16)} ${label}</a>`;
 const control=(action,content,tip,cls='subtle',disabled=false)=>
  `<button data-action="${esc(action)}" class="${cls}" title="${esc(tip)}" aria-label="${esc(tip)}" ${disabled?'disabled':''}>${content}</button>`;
 const tools=()=>Object.entries(course.tools).map(([k,ready])=>
  `<span class="cpuTool ${ready?'':'missing'}">${icon(ready?'check':'x',15)} ${esc(k)}${ready?'':' unavailable'}</span>`).join('');
 const missing=()=>Object.values(course.tools).some(t=>!t);
 const book=()=>pdf('book','Theory book');
 const groups=()=>[...new Set(course.levels.map(l=>l.group))].map(title=>({title,list:course.levels.filter(l=>l.group===title)}));

 // A cutaway of the package, pins and four repeated banks on the die.
 function diagram(){
  const repeat=(n,draw)=>Array.from({length:n},(_,i)=>draw(i)).join('');
  return `<svg class="cpuDie" viewBox="0 0 536 284" aria-hidden="true" focusable="false">
   <defs>
    <linearGradient id="pcb" x2="1" y2="1"><stop stop-color="#0c484a"/><stop offset="1" stop-color="#122932"/></linearGradient>
    <linearGradient id="silicon" x2="1" y2=".6"><stop stop-color="#85ebc5"/><stop offset=".55" stop-color="#47b6aa"/><stop offset="1" stop-color="#39928d"/></linearGradient>
    <pattern id="cells" width="5" height="5" patternUnits="userSpaceOnUse"><path d="M0 1h4v3H0z" fill="#8ce9c7"/></pattern>
    <pattern id="lines" width="4" height="4" patternUnits="userSpaceOnUse"><path d="M0 2h4" stroke="#12494c" stroke-width="2"/></pattern>
    <g id="coreBank">
     <rect width="62" height="61" fill="#155253" stroke="#92ebce" stroke-width="1.4"/>
     <rect x="4" y="4" width="35" height="33" fill="url(#silicon)"/>
     <rect x="7" y="7" width="14" height="26" fill="url(#lines)"/>
     <path fill="#145757" d="M24 7h12v8H24zM24 18h12v15H24z"/>
     <rect x="43" y="4" width="15" height="33" fill="url(#cells)"/>
     <rect x="4" y="41" width="54" height="16" fill="#5cb8a4"/>
     <rect x="5" y="42" width="51" height="14" fill="url(#lines)"/>
    </g>
    <g id="wires">${repeat(12,i=>{
     const x=17+i*13,y=-(23+(i%4)*12),bend=i<6?-24:24,stop=y-25-(i%5)*17;
     return `<g transform="translate(${x} 0)" stroke="${i===2||i===10?'#f9ae70':'#5aafa0'}" opacity="${(i===2||i===10) ? .96 : .52}">
      <path d="M0 0V${y}l${bend} -24V${stop}" stroke-width="1.2" fill="none"/>
      <circle cx="${bend}" cy="${stop}" r="2.2" fill="#103c3e"/></g>`;
    })}</g>
    <g id="contacts">${repeat(21,i=>`<rect x="${7+i*8.25}" y="-5" width="4" height="11" rx="1" fill="${i%5===0?'#ffd19d':'#bb916b'}"/>`)}</g>
   </defs>
   <g transform="matrix(1 .51 -1 .51 264 79)">${repeat(4,i=>`<use href="#wires" transform="rotate(${i*90} 90 90)"/>`)}</g>
   <path d="M75 148 264 245 453 148v13L264 259 75 162Z" fill="#092123" stroke="#376866"/>
   <path d="M75 146 264 243 453 146v9L264 253 75 155Z" fill="#175853" stroke="#60aea2"/>
   <g transform="matrix(1 .51 -1 .51 264 55)">
    <rect x="-5" y="-5" width="190" height="190" rx="5" fill="url(#pcb)" stroke="#92dfc8" stroke-width="1.6"/>
    ${repeat(4,i=>`<use href="#contacts" transform="rotate(${i*90} 90 90)"/>`)}
    <rect x="11" y="11" width="158" height="158" rx="4" fill="none" stroke="#6ba79e" stroke-dasharray="2 4"/>
   </g>
   <path d="M107 125 264 205 421 125v14L264 219 107 139Z" fill="#107064" stroke="#59b3a3"/>
   <g transform="matrix(1 .51 -1 .51 264 45)">
    <rect x="11" y="11" width="158" height="158" rx="3" fill="#10363e" stroke="#baefd3" stroke-width="1.8"/>
    <rect x="16" y="16" width="148" height="148" fill="none" stroke="#3b7d76"/>
    ${repeat(4,i=>`<use href="#coreBank" transform="rotate(${i*90} 90 90) translate(21 21)"/>`)}
    ${repeat(4,i=>`<g transform="rotate(${i*90} 90 90)"><path d="M86 19v52l4 4v7m4-63v46m-4-46v26" stroke="#e4a775" fill="none" stroke-width="1.5"/><circle cx="94" cy="65" r="2" fill="#f4bf8d"/></g>`)}
    <rect x="77" y="77" width="26" height="26" fill="#fcaf6e" stroke="#ffe3c3" stroke-width="1.5"/>
    <path d="M82 82h16v16H82z" fill="#ffbe87" stroke="#ce7740"/>
   </g>
  </svg>`;
 }
 const chapters=[
  ['M2 8h4m-4 8h4M6 5h5a7 7 0 0 1 0 14H6zm12 7h4', 'Build gates, registers and memory, then move data between clocked components.'],
  [shapes.chip, 'Fetch and execute RV64I instructions, then pipeline the core and handle hazards.'],
  ['m3 7 9-4 9 4-9 4zM3 12l9 4 9-4M3 17l9 4 9-4', 'Add traps, address translation and caches on the way to booting Linux.'],
  ['M3 5h9m4 0h5m-3-3 3 3-3 3M3 12h18m-3-3 3 3-3 3M3 19h5m5 0h8m-3-3 3 3-3 3', 'Rename registers, issue ready operations and retire their results in order.'],
  ['M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z', 'Connect cores through coherent caches and measure memory-system behavior.'],
  ['M12 2 3 6v5q0 7 9 11 9-4 9-11V6zM8 12l3 3 5-6', 'Run guest systems, isolate an enclave and test the complete design.']
 ];
 let selectedChapter;
 const chapterIcon=i=>`<svg width="21" height="21" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.65" stroke-linejoin="round" stroke-linecap="round"><path d="${chapters[i]?.[0]||shapes.chip}"/></svg>`;
 // A running server from before the readiness update only reports its first
 // unfinished unit. Keep the same topic links until that server restarts.
 function legacyPrep(id,path){
  const units=[[4,'S102'],[8,'S108'],[13,'S109'],[18,'S111'],[21,'H110 L108'],
   [27,'L120'],[32,'H109 H117'],[37,'H107'],[42,'H108 H117'],[47,'H116 H117 H118'],
   [50,'L136'],[52,'C105 L135'],[54,'C104 C120']].find(([end])=>+id<=end)[1];
  const more={32:' C116 L113 L117 L120',42:' H104',49:' L117',50:' C118 H117'};
  return (units+(more[id]||'')).split(' ').map(key=>{
   const focus=path.next?.id===key?path.next:null,lesson=window.lectureIndex?.[key];
   return {key,title:focus?.title||lesson?.topic,covered:!path.next||path.numbers[key]<path.next.number,
    started:!!focus,route:focus?.route||(lesson?.paired?'lesson/'+lesson.paired:lesson?.guided?'steps/'+lesson.guided:'lesson/'+key)};
  });
 }
 const signals={
  ready:['Ready','M3 12a9 9 0 1 0 18 0 9 9 0 1 0-18 0m5 0 3 3 5-6'],
  prep:['Prep first','M6 3h12M6 21h12M7 3v4l5 5-5 5v4m10 0v-4l-5-5 5-5V3'],
  later:['Later','M3 12a9 9 0 1 0 18 0 9 9 0 1 0-18 0m9-5v5l3 2'],
  passed:['Passed','M4 12l5 5L20 6']
 };
 function readiness(level,passed){
  const path=data.plan.path;
  const topics=path.cpuPrep?.[level.id]?.map(key=>({key,...path.cpuTopics[key]}))??legacyPrep(level.id,path);
  const pending=topics.filter(t=>!t.covered);
  const focus=pending.find(t=>t.started)||pending[0]||topics[0];
  const missing=level.deps.map(String).filter(id=>!passed.includes(id));
  const covered=!pending.length;
  const started=topics.some(t=>t.started||t.covered);
  const state=passed.includes(level.id)?'passed':covered&&!missing.length?'ready':started?'prep':'later';
  const label=signals[state][0],unit=focus.key,subject=unit+(focus.title?' · '+focus.title:'');
  const note=state==='passed'?'Whole level passed with your own prerequisites.':
   state==='ready'?'You’ve covered '+subject+(topics.length>1?' and the other suggested lessons':'')+'.':
   [covered?'':(focus.started?'Finish ':'Suggested after ')+subject+'.',
    missing.length?'Build CPU level '+num(missing[0])+' first.':''].filter(Boolean).join(' ');
  return {state,label,note,unit,topics,covered,missing};
 }
 // The hosted skill map uses the same signal as the outline and editor.
 window.cpuReadiness=readiness;
 function signal(state,caption=signals[state][0]){
  return `<span class="cpuSignal ${state}"><svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round" stroke-linecap="round" aria-hidden="true"><path d="${signals[state][1]}"/></svg>${esc(caption)}</span>`;
 }
 function prepLink(level){
  const r=readiness(level,course.passed);
  return `<button class="cpuPrepButton" data-action="cpuPrep" title="${esc(r.note)}" aria-label="${esc(r.label+'. '+r.note+' See preparation')}">${signal(r.state)}</button>`;
 }
 function showPrep(level,index,fromMap=false){
  const r=readiness(level,index.passed);
  const earlier=index.levels.filter(l=>r.missing.includes(l.id));
  show('CPU level '+num(level.id)+' · '+(fromMap?level.title:'Preparation'),`
   <div class="cpuPrepInfo">${signal(r.state)}<p>${esc(r.note)}</p>
   ${fromMap?link(route(level.first.target),'Open level '+num(level.id)+icon('right',15),'primary'):''}
   <h3>Suggested lessons</h3>
   ${r.topics.map(t=>link(t.route,icon(t.covered?'check':'cpuBook',17)+esc(t.key+(t.title?' · '+t.title:''))+icon('right',15),'item')).join('')}
   ${earlier.length?`<h3>Earlier CPU work · ${earlier.length} left</h3>
   ${earlier.map(l=>link(route(l.first.target),num(l.id)+' · '+esc(l.title)+icon('right',15),'item')).join('')}`:''}
   <p class="sub">You can open any level at any time.</p></div>`);
 }
 window.cpuMap={signal,preview:(level,index)=>showPrep(level,index,true)};
 function levelRow(level,currentLevel){
  const r=readiness(level,course.passed);
  const passed=done(level.id),active=level===currentLevel&&!passed;
  const checks=level.files.reduce((n,f)=>n+quick(f).length,0);
  const target=active?course.resume:level.first.target;
  return `<a class="cpuLevel ${passed?'complete':active?'now':''}" data-level="${esc(level.id)}" title="${esc(r.note)}" href="#cpu/${esc(target)}">
   <span class="cpuNumber">${passed?icon('check'):num(level.id)}</span>
   <span class="grow">${esc(level.title)}<small>${level.files.length} file${level.files.length===1?'':'s'} · ${checks} quick check${checks===1?'':'s'}</small></span>
   <span class="cpuCue">${signal(r.state)}${passed?'':'<span>'+(r.covered&&r.missing.length?'CPU '+num(r.missing[0])+' first':(r.covered?'From ':'See ')+esc(r.unit))+'</span>'}</span>
   ${icon(active?'arrow':'right',17)}</a>`;
 }
 function branchTrace(){
  return `<details class="cpuWarmup">
   <summary>Before level 09 · Trace a branch</summary>
   <p>RV64I has 32 registers of 64 bits each. Here, every instruction takes four bytes.
    A taken branch adds a signed byte offset to the address of the branch itself.</p>
   <p>At <code>0x1008</code>, the instruction <code>bne x3, x0, −8</code> branches if its registers differ.
    With <code>x3 = 1</code> and <code>x0 = 0</code>, which address comes next?</p>
   <div class="actions">${['0x1000','0x1004','0x100C'].map((pc,i)=>button('cpuTrace/'+i,pc)).join('')}</div>
   <p id="cpuTraceFeedback" role="status">Optional practice · No effect on level progress.</p>
  </details>`;
 }
 function outline(){
  const l=course.levels.find(l=>l.files.some(f=>f.id===course.resume))||course.levels[0];
  const total=course.levels.length,n=completed(course.levels),parts=groups();
  const start=course.resume===course.levels[0].first.target&&!course.passed.length;
  if(!parts[selectedChapter])selectedChapter=parts.findIndex(g=>g.title===l.group);
  return `<div class="shell cpuOutline">
   <section class="cpuIntro">
    <div class="cpuLead"><div class="meta">${icon('chip',19)}CPU course<i></i>${parts.length} chapters<i></i>${total} levels</div>
    <h1>Build a <span>64-bit RISC-V</span> CPU</h1>
    <p>Build from NAND gates to a multicore processor. Read handouts, edit designs and run quick checks here. Linux boots and some advanced checks run outside the app.</p>
    <div class="actions"><a id="cpuStart" class="cta" href="#cpu/${esc(course.resume)}">${n===total?'Revisit':start?'Start':'Resume'} level ${num(l.id)} ${icon('arrow')}</a>${book()}</div></div>
    ${diagram()}
   </section>
   <div class="cpuFind"><div class="cpuOutlineTitle"><h2>Course outline</h2><span>${n} of ${total} levels passed</span></div>
    <label>${icon('cpuSearch')}<input id="cpuSearch" type="search" autocomplete="off" aria-label="Search CPU levels" placeholder="Search levels, files or cases"></label></div>
   <div class="cpuContents">
    <aside><div class="cpuJump" role="group" aria-label="Course chapters">
     ${parts.map(({title,list},i)=>`<button class="cpuJumpTo" aria-pressed="${i===selectedChapter}" aria-controls="cpuGroup${i}" data-action="cpuGroup/${i}">
       <span class="cpuSymbol">${chapterIcon(i)}</span><span class="grow">${esc(title)}<small>Levels ${num(list[0].id)}–${num(list.at(-1).id)}</small></span>
       <span class="cpuTally">${completed(list)}/${list.length}</span></button>`).join('')}
    </div>
    <details class="cpuTools" ${missing()?'open':''}><summary>${icon('terminal',16)} Local tools ${missing()?'· Setup needed':''}</summary>${tools()}
     <p>Run the quick checks with your own dependencies to pass a level. Full suites and long boots run separately.</p>
    </details></aside>
    <div class="cpuChapters"><div class="cpuKey">${signal('ready')}${signal('prep')}${signal('later')}<span>Guidance only · All levels are open</span></div><p id="cpuEmpty" role="status" hidden>No matching levels. Try a level number, filename or instruction.</p>
    ${parts.map(({title,list},i)=>`<section class="cpuGroup panel" id="cpuGroup${i}" ${i===selectedChapter?'':'hidden'}>
     <div class="cpuHeading"><div class="eyebrow">Chapter ${num(i+1)}</div><h3>${esc(title)}</h3><p>${esc(chapters[i]?.[1])}</p>
      <div class="cpuSegments" aria-label="${completed(list)} of ${list.length} levels passed">${list.map(x=>`<i class="${done(x.id)?'passed':l===x?'active':''}"></i>`).join('')}</div></div>
     ${i===1?branchTrace():''}
     ${list.map(level=>levelRow(level,l)).join('')}
     ${i+1<parts.length?button('cpuGroup/'+(i+1),'Next chapter · '+esc(parts[i+1].title)+' '+icon('arrow'),'cpuContinue subtle'):''}
    </section>`).join('')}</div>
   </div></div>`;
 }
 // A case can occur in both a helper and the combined design. Keep the
 // normal level link unless the search names a single destination.
 function searchTarget(level,words){
  const exact=value=>words.includes(value.toLowerCase());
  const files=level.files.filter(f=>(f.id!==level.id&&exact(f.id))||exact(name(f)));
  const hits=(files.length?files:level.files).flatMap(f=>
   f.cases.filter(c=>exact(c.id)).map(c=>({f,c})));
  if(hits.length===1){
   const {f,c}=hits[0];
   return {href:'#'+route(f.id)+(c.full?'':'/'+c.id),
           label:f.id+' · '+c.id+(c.full?' · Full check outside the app':' · Quick case')};
  }
  if(files.length===1){
   const f=files[0];
   return {href:'#'+route(f.id),label:f.id+' · '+name(f)};
  }
 }
 function mountOutline(){
  const search=$('#cpuSearch');
  const rows=$$('.cpuLevel').map((a,i)=>{
   const level=course.levels[i],detail=a.querySelector('small');
   const cue=readiness(level,course.passed);
   const terms=[level.id,num(level.id),'level',level.group,level.title,cue.label,
     ...cue.topics.flatMap(t=>[t.key,t.title]),
     ...level.files.flatMap(f=>[f.id,f.title,name(f),...f.cases.map(c=>c.id)])].join(' ').toLowerCase();
   return {a,detail,level,terms,href:a.getAttribute('href'),label:detail.textContent};
  });
  search.oninput=()=>{
   const query=search.value.trim().toLowerCase();
   const words=query.split(/\s+/);
   for(const row of rows){
    row.a.hidden=!words.every(word=>row.terms.includes(word));
    const hit=query&&!row.a.hidden&&searchTarget(row.level,words);
    row.a.setAttribute('href',hit?hit.href:row.href);
    row.detail.textContent=hit?hit.label:row.label;
   }
   $$('.cpuGroup').forEach((g,i)=>g.hidden=query?!g.querySelector('.cpuLevel:not([hidden])'):i!==selectedChapter);
   $$('.cpuJumpTo').forEach((b,i)=>b.setAttribute('aria-pressed',String(!query&&i===selectedChapter)));
   $$('.cpuContinue,.cpuWarmup').forEach(b=>b.hidden=!!query);
   $('#cpuEmpty').hidden=!!$('.cpuLevel:not([hidden])');
  };
  const b=$('.cpuJumpTo[aria-pressed=true]');
  if(b)b.parentElement.scrollLeft=b.offsetLeft-b.parentElement.offsetLeft;
 }
 // The queue's main design grows between helper modules. Follow the order
 // in the level guide instead of requiring all five helpers up front.
 function queueOrder(level){
  if(level.id!=='40')return [];
  const before={'admit':['slots','oldest'],'hold-retire':['issue'],'forward-bytes':['merge'],'miss-refill':['probe']};
  const order=[];
  for(const c of quick(level.files[0])){
   for(const slug of before[c.id]||[]){
    const file=level.files.find(f=>f.id==='40.'+slug);
    if(file)order.push({id:file.id,label:slug,text:file.title});
   }
   order.push({id:level.id,case:c.id,label:c.id,text:c.hint});
  }
  return order;
 }
 const stepRoute=s=>route(s.id)+(s.case?'/'+s.case:'');
 function buildOrder(){
  return `<div class="cpuOrder"><h2>Build the queue in stages</h2>
   <p>Check each helper when you reach it. Between helpers, extend the same main file and run the named case. Recheck earlier cases as you go.</p>
   ${view.order.map(s=>`<a href="#${esc(stepRoute(s))}" class="item">
    <span class="cpuStage ${s.case?'':'helper'}">${s.case?'Main':'Helper'}</span>
    <span class="grow"><b>${esc(s.label)}</b>${done(s.id)?' '+icon('check',15):''}<small>${esc(s.text)}</small></span>${icon('right',16)}</a>`).join('')}</div>`;
 }
 function renderText(text,source){
  // Reuse the reader's HTML-disabled Markdown parser. Resolve only files in
  // this level. Course-local paths must never become generic download URLs.
  const box=document.createElement('div');
  box.innerHTML=markdown.render(text.replace(/<!-- page -->/g,'\n\n---\n\n'));
  for(const el of box.querySelectorAll('a, :not(pre):not(a) > code')){
   if(!box.contains(el)||el.closest('pre'))continue;
   const anchor=el.tagName==='A';
   const path=(anchor?el.getAttribute('href'):el.textContent).split('#')[0];
   let replacement;
   if(!path.startsWith('/')&&/^[\w./-]+\.[a-zA-Z]+$/.test(path)){
    // A level can have several parts named "code.sv". Resolve the whole
    // relative path, then match only known tabs and allowed companions.
    const relative=new URL(path,'https://course.invalid/'+source).pathname.slice(1);
    const matches=p=>[relative,path,'reference/'+path].includes(p);
    const f=view.level.files.find(f=>matches(f.path)||matches(f.sheet));
    const i=view.companions.findIndex(c=>matches(c.path));
    if(i>=0||f?.id===view.file.id){
     replacement=document.createElement('button');
     replacement.dataset.action='cpuRead/'+(i>=0?i:'');
    }else if(f){
     replacement=document.createElement('a');
     replacement.href='#'+route(f.id);
    }
   }
   if(replacement){
    replacement.textContent=el.textContent;
    replacement.className='cpuCrossLink';
    el.replaceWith(replacement);
   }else if(anchor)el.replaceWith(document.createTextNode(el.textContent));
  }
  return box.innerHTML;
 }
 function companionBar(){
  const {companions,reading,order}=view;
  if(!companions.length&&!order.length)return '';
  return `<div class="cpuCompanionBar">
    <label for="cpuCompanion">${reading?'Read only':'Companions'}</label>
    <select id="cpuCompanion" aria-label="Companion files">
     <option value="">${reading?'Back to theory':'Choose a file'}</option>
     ${order.length?`<option value="order" ${reading==='order'?'selected':''}>Build order</option>`:''}
     ${companions.map((c,i)=>`<option value="${i}" ${reading===String(i)?'selected':''}>${esc(c.label+' · '+name(c))}</option>`).join('')}
    </select>
    ${reading?button('cpuRead/',icon('back',15)+' Theory','cpuMini'):
      order.length?button('cpuRead/order','Build order','cpuMini'):''}
   </div>`;
 }
 function readCompanion(id){
  if(!current()||(id&&id!=='order'&&!view.companions[id]))return;
  const panel=$('#cpuPaper');
  view.offsets.set(view.reading,[panel.scrollLeft,panel.scrollTop]);
  view.reading=id;
  dismiss();
  refreshSheet();
  const next=$('#cpuPaper');
  next.scrollTo(...(view.offsets.get(id)||[0,0]));
  if($('#cpuSheet').getBoundingClientRect().bottom<120)$('#cpuSheet').scrollIntoView({block:'start'});
  next.focus({preventScroll:true});
 }
 function sheet(){
  const {file,level,sheetId,keyText,zoom}=view;
  if(view.reading){
   const c=view.companions[view.reading];
   const content=c?`<div class="cpuFilePath">${esc(c.path)}</div>`+
    (c.path.endsWith('.md')?`<article class="cpuText">${renderText(c.text,c.path)}</article>`:
    `<pre id="cpuSource">${esc(c.text)}</pre>`):buildOrder();
   return companionBar()+`<div id="cpuPaper" class="cpuPaper cpuReadOnly" tabindex="0" role="region" aria-label="Read-only companion">${content}</div>`;
  }
  const t=view.sheets.get(sheetId),p=positions.get(sheetId)||1;
  const text=keyText||!t.renderable;
  const partSheet=file.pdf!==level.id;
  const tab=(label,id,action)=>`<button class="cpuSheetTab" data-action="${action}" aria-pressed="${sheetId===id}">${label}</button>`;
  return companionBar()+`<div class="cpuSheetBar">
   ${partSheet?`<div class="cpuSheets">${tab('Level',level.id,'cpuMainSheet')}${tab('Part',file.pdf,'cpuPartSheet')}</div>`:'<strong>Theory</strong>'}
   ${text?'':`<div class="cpuPager">${control('cpuPrev',icon('right',16),'Previous page','cpuMini',p<=1)}
   <span aria-live="polite">${p} / ${t.pages}</span>${control('cpuNext',icon('right',16),'Next page','cpuMini',p>=t.pages)}</div>`}
   <div class="cpuViews">${t.renderable?button('cpuText',text?'Page view':'Text','cpuMini'):''}
   ${!text?control('cpuZoom',zoom?'Fit':icon('cpuZoom',16),zoom?'Fit to width':'Zoom in','cpuMini'):''}
   ${t.pdf?pdf(t.pdf,'PDF','cpuMini'):''}</div></div>
   <div id="cpuPaper" class="cpuPaper ${zoom?'zoomed':''}" tabindex="0" role="region" aria-label="Course handout">
   ${text?`<article id="cpuText" class="cpuText">${t.error?`<p class="callout">${esc(t.error)}</p>`:''}${renderText(t.text,level.files.find(f=>f.id===sheetId).sheet)}</article>`:
      `<div class="cpuLoading" role="status"><i class="cpuSpinner"></i>Loading page ${p} of ${t.pages}…</div>
       <img id="cpuPage" src="/api/cpu/page/${esc(t.pdf)}/${p}" alt="${esc(file.title)}, page ${p} of ${t.pages}. Use Text for a readable transcript.">`}
   </div>`;
 }
 function bindPage(){
  const picker=$('#cpuCompanion');
  if(picker)picker.onchange=()=>readCompanion(picker.value);
  const img=$('#cpuPage');
  if(!img)return;
  img.onload=()=>img.parentElement?.querySelector('.cpuLoading')?.remove();
  img.onerror=()=>{
   if(img!==$('#cpuPage'))return;
   view.keyText=true;
   refreshSheet();
   toast('Page preview unavailable. Showing the text instead.');
  };
  if(img.complete)img.naturalWidth?img.onload():img.onerror();
 }
 function refreshSheet(){
  $('#cpuSheet').innerHTML=sheet();
  bindPage();
 }
 async function selectSheet(id){
  const active=view;
  if(!active.sheets.has(id))active.sheets.set(id,await api('cpu/theory/'+id));
  if(current()&&view===active){active.sheetId=id;refreshSheet()}
 }
 function turn(delta){
  const id=view.sheetId,p=(positions.get(id)||1)+delta;
  if(p>0&&p<=view.sheets.get(id).pages){positions.set(id,p);refreshSheet()}
 }
 function showGuide(){
  const {level,file}=view;
  const deps=[...file.depends,...(file.unit_deps.length?file.unit_deps:level.deps).map(String)];
  show('Using the handout',`<p>Read the handout as text or PDF and run quick checks with local tools. Some advanced checks need external software or boot images. Edits stay in this profile. Use <b>Files → Download file</b> to take each edit to an external build.</p>
   <div class="cpuGuide">
    <code>--setup</code><div>The server finds the local tools.${tools()}</div>
    <code>${esc(file.id)} --case …</code><div>Pick a quick case and select <b>Run case</b> (Ctrl+Enter).</div>
    ${file.id!==level.id?`<code>${esc(file.id)}</code><div><b>Check part</b> runs all quick cases for this part.</div>`:''}
    <code>${esc(level.id)}</code><div><b>Check level</b> (Ctrl+Shift+Enter) checks the whole level with your saved files.</div>
    <code>--reference-deps</code><div>Substitute worked prerequisites to isolate a failure. These runs carry no completion credit.</div>
    <code>--full</code><div>Full checks and long boots run outside this trainer.</div>
   </div>
   ${deps.length?`<h3>Prerequisites</h3><div class="actions">${deps.map(id=>link(route(id),esc(id))).join('')}</div>`:''}
   <div class="actions">${book()}</div>`);
 }
 function cases(){
  const {file,level}=view;
  const pick=view.requested||(level.first.target===file.id?level.first.case:quick(file)[0].id);
  return `<div class="cpuRun">
    <label for="cpuCases">Quick case</label><select id="cpuCases">${quick(file).map(c=>`<option value="${esc(c.id)}" ${c.id===pick?'selected':''}>${esc(c.id)}</option>`).join('')}</select>
    ${button('cpuHint',icon('key',16)+' Hint','edbutton')}
    ${control('cpuCase',icon('play',16)+' Run case','Run case (Ctrl+Enter)','cta')}
    </div>
    <div class="cpuRun">
     <label class="cpuRef" title="--reference-deps uses worked earlier levels to diagnose a failure. No completion credit.">
      <input id="cpuReference" type="checkbox">Reference prerequisites <span>· no credit</span></label>
     ${level.id!==file.id?control('cpuPartAll','Check part','Check all quick cases for this part','btn darkbtn'):''}
     ${control('cpuAll','Check level','Check all quick cases for the whole level (Ctrl+Shift+Enter)','btn runbtn')}
    </div>`;
 }
 function workspace(){
  const {file,level,history}=view;
  const lang={sv:'SystemVerilog',S:'RISC-V assembly',py:'Python',c:'C',h:'C header'}[file.path.split('.').at(-1)];
  const tabs=level.files.length>1?`<div class="cpuTabs" aria-label="Level files">
   ${level.files.map(f=>`<a href="#cpu/${esc(f.id)}" ${f.id===file.id?'aria-current="page"':''} title="${esc(f.title+' · '+name(f))}">${done(f.id)?icon('check',14):''}${esc(part(f))}</a>`).join('')}</div>`:'';
  const prev=course.levels[course.levels.findIndex(l=>l.id===level.id)-1];
  const next=after(level.id);
  const jump=(l,dir)=>l?`<a class="cpuMini" href="#cpu/${esc(l.first.target)}" aria-label="${dir} level" title="${esc(l.title)}">${icon(dir==='Previous'?'back':'arrow',17)}</a>`:'';
  const menu=button('cpuInspect','Testbench','edbutton')+button('cpuFiles','Files','edbutton');
  const feedback=history[0]&&(!view.requested||history[0].selected===view.requested)?outcome(history[0]):idle();
  return `<div class="cpuWorkspace" data-file="${esc(file.id)}">
   <div class="cpuBread"><div>${link('cpu',icon('back')+' CPU course','subtle')}<span>${esc(level.group)}</span></div>
    <div>${book()}${button('cpuGuide','How to run','subtle')}${button('cpuHistory',icon('history',16)+' History','subtle')}</div></div>
   <div class="cpuTitle"><span>${num(level.id)}</span><h1>${esc(level.title)}</h1>
    <div>${prepLink(level)}${jump(prev,'Previous')}${jump(next,'Next')}</div></div>
   <div class="cpuHintBar">${icon('terminal',16)}<span>Use <b>Run case</b> for <code>--case</code> in the handout. <b>Check level</b> runs the quick suite. Some advanced checks need external tools.</span>
     ${button('jump','Editor ↓','subtle cpuJumpEditor')}</div>
   <div class="cpuSplit">
    <section id="cpuSheet" class="panel" aria-label="Theory">${sheet()}</section>
    <section class="cpuDesk panel" id="work" aria-label="CPU editor">
     ${tabs}${editor({filename:name(file),language:lang,menu,actions:cases(),feedback})}
    </section>
   </div>
   <div class="cpuFoot"><span>${esc(lang)} · ${esc({iverilog:'Icarus Verilog',verilator:'Verilator',python:'Python'}[file.engine])} · ${quick(file).length} quick case${quick(file).length===1?'':'s'}${file.id===level.id?'':' · '+esc(file.title)}</span>
    ${button('cpuTop','Back to theory ↑','subtle cpuJumpEditor')}<span>Full tests and long boots run outside the trainer.</span></div>
  </div>`;
 }

 function after(id){
  const i=course.levels.findIndex(l=>l.id===id);
  return course.levels[i+1];
 }
 function idle(){
  const {file,level}=view;
  const text=view.requested?'Use Run case to test this step, then recheck earlier cases.':
   file.id===level.id&&level.first.target!==level.id&&!done(level.first.target)?
   `Start with ${link(route(level.first.target),esc(level.first.target),'subtle')} before checking the combined design.`:
   'Predict the result. Run the selected case and inspect the grader output here.';
  return `<div class="idle">${icon('terminal')}<span>${text}</span></div>`;
 }
 function scope(r){
  return r.selected?r.target+' · '+r.selected:r.target.includes('.')?'Part '+r.target:'Level '+r.target;
 }
 function outcome(r){
  const {file,level}=view;
  const ok=r.status==='passed',partRun=r.target!==level.id;
  const label=ok?'Passed':r.status==='blocked'?'Check unavailable':'Check failed';
  const warn=(!r.current?'Earlier file version. Check the current files again. ' :'')+
   (r.reference?'Reference prerequisites used. This run carries no credit.':'');
  let action='';
  if(ok&&r.current&&!r.reference){
   if(r.selected){
    const tests=quick(file);
    const next=tests[tests.findIndex(c=>c.id===r.selected)+1];
    action=next?button('cpuNextCase/'+next.id,'Select '+esc(next.id)+' '+icon('arrow',15),'subtle'):
     `<span>Check the ${partRun?'part':'level'} to record a pass.</span>`;
   }else if(partRun){
    const next=level.files[level.files.findIndex(f=>f.id===r.target)+1];
    action=next?link(route(next.id),'Next part · '+esc(part(next))+' '+icon('arrow',15),'subtle'):
     link(route(level.id),'Open the combined design '+icon('arrow',15),'subtle');
   }else{
    const next=after(level.id);
    action=next?link(route(next.first.target),'Next level · '+esc(next.title)+' '+icon('arrow',15),'subtle'):
     link('cpu','View course progress','subtle');
   }
   const index=view.order.findIndex(s=>s.id===r.target&&(s.case||null)===(r.selected||null));
   if(index>=0&&index+1<view.order.length){
    const next=view.order[index+1];
    action=link(stepRoute(next),esc((next.case?'Main · ':'Next helper · ')+next.label)+' '+icon('arrow',15),'subtle');
   }
  }
  if(!ok&&r.current)action=button('cpuRetry','Retry '+icon('review',15),'subtle');
  return `<div id="cpuResult" data-status="${esc(r.status)}">
    <div class="cpuResultHead"><span class="${ok?'good':'bad'}">${icon(ok?'check':'x')}${label} · ${esc(scope(r))}</span>${action}</div>
    ${warn?`<small>${esc(warn)}</small>`:''}<pre>${esc(r.log)}</pre>
   </div>`;
 }
 function lockButtons(){
  for(const key of ['cpuCase','cpuPartAll','cpuAll','cpuRetry']){
   const el=$('.cpuWorkspace [data-action="'+key+'"]');
   if(el)el.disabled=!!running;
  }
 }
 function run(which,previous=null){
  if(running||!current())return;
  const owner=ex,active=view;
  const payload={op:'grade',id:owner.id,reference:previous?previous.reference:$('#cpuReference').checked};
  if(which==='case')payload.case=previous?.selected||$('#cpuCases').value;
  if(which==='all')payload.whole=true;
  const output=$('#output');
  running=owner;
  lockButtons();
  output.innerHTML=`<div class="idle"><span class="cpuSpinner"></span>Checking ${esc(payload.case|| (payload.whole?'level '+active.level.id:'part '+owner.id))}… You can keep reading. Large builds can take up to four minutes.</div>`;
  output.scrollTop=0;
  // Let the shared click handler release its short action lock while the
  // compiler runs. Never insert a result into a different editor.
  async function grade(){
   try{
    await flush();
    if(owner!==ex)return;
    payload.revision=owner.revision;
    const r=await api('cpu',payload);
    if(owner!==ex){
     toast('CPU check finished · '+scope(r)+' · '+r.status+'. Open History to review.');
     return;
    }
    if(owner.dirty||owner.revision!==payload.revision)r.current=false;
    active.history=[r,...active.history.slice(0,7)];
    output.innerHTML=outcome(r);
    if(r.current&&!r.reference)window.crash?.react(r,output);
    output.scrollTop=0;
    if(r.status==='passed'&&r.current&&!r.selected&&!r.reference){
     if(r.target===active.level.id){
      if(!done(r.target))course.passed.push(r.target);
      $('.cpuPrepButton').outerHTML=prepLink(active.level);
     }
     const tab=$('.cpuTabs a[href="#cpu/'+r.target+'"]');
     if(tab&&!tab.querySelector('svg'))tab.insertAdjacentHTML('afterbegin',icon('check',14));
    }
   }catch(e){
    if(owner!==ex)return;
    if(e.status===409)owner.conflict=true;
    output.innerHTML=`<div class="bad">${esc(e.message)}</div>`;
    if(owner.conflict)files();
   }finally{
    running=null;
    if(current())lockButtons();
   }
  }
  void grade();
 }
 async function showHistory(){
  const active=view;
  await flush();
  if(view!==active||!current())return;
  const targets=[...new Set([active.file.id,active.level.id])];
  const entries=await Promise.all(targets.map(id=>api('cpu/file/'+id)));
  if(view!==active||!current())return;
  show('Check history',`<div id="cpuHistory">${entries.map(({history,file})=>`<h3>${esc(file.title)}</h3>${history.map(r=>
    `<details><summary>${esc(scope(r))} · ${esc(r.status)} ${r.reference?'· Reference':''}
    <small>${esc(new Date(r.checked).toLocaleString())} · ${r.current?'Current files':'Earlier version'}</small></summary>
    <pre>${esc(r.log)}</pre></details>`).join('')||'<p>No checks yet.</p>'}`).join('')}</div>`);
 }
 function files(){
  const ours=savedEdits.has(ex.id);
  show(name(view.file),`<p><code>${esc(view.file.path)}</code></p>
   <p>${ex.conflict?'A different tab changed this file. Reloading keeps your current editor text available under Files in this tab. Download a copy before closing the tab.':'Your edits save locally. The original course files remain unchanged.'}</p>
   <div class="actions">${button('cpuDownload','Download file','primary') }
   ${button('cpuReload','Reload saved copy')}
   ${ours?button('cpuRecover','Download earlier edits'):''}</div>
   <div class="actions">${button('cpuOriginal','View original file','subtle')}${button('cpuInspect','View testbench','subtle')}</div>
   ${view.companions.length?`<h3>Read alongside your code</h3><div class="cpuFileList">
    ${view.companions.map((c,i)=>button('cpuRead/'+i,esc(c.label+' · '+name(c)),'subtle')).join('')}</div>`:''}`);
 }
 async function inspect(test){
  const {file}=view;
  const data=await api('cpu/inspect/'+file.id);
  if(!current()||file!==view.file)return;
  const src=test?data.test:data.source;
  show((test?'Testbench':'Original file')+' · '+file.id,
   `<p>Read only · <code>${esc(test?file.test:name(file))}</code></p>`+
   (src?`<pre id="${test?'cpuTestbench':'cpuOriginal'}">${esc(src)}</pre>`:'<p>This file has no separate testbench.</p>'));
 }
 function hint(){
  const c=quick(view.file).find(c=>c.id===$('#cpuCases').value);
  show('Hint · '+c.id,`<p>${inline(c.hint||'Inspect the testbench to find the expected result for this case.')}</p>
   <div class="actions">${button('cpuInspect','Read testbench') }${button('dismiss','Back to editor','primary')}</div>`);
 }
 pageHandlers.cpu=async id=>{
  const expected=path();
  const index=await api('cpu');
  if(!data.plan.path.cpuPrep&&!window.lectureIndex)window.lectureIndex=(await api('library')).items;
  if(path()!==expected)return '';
  course=index;
  document.title='CPU course · Systems Mastery';
  if(!index.available)return `<div class="narrow panel reader">${group('CPU course')}<h1>Course files unavailable</h1>
   <p>${esc(index.message)}</p>${link('map','Skill map','primary')}</div>`;
  if(!id)return outline();
  if(!index.levels.some(l=>l.files.some(f=>f.id===id)))throw Error('Choose a file from the CPU course outline.');
  const item=await api('cpu/file/'+id);
  if(path()!==expected)return '';
  selectedChapter=groups().findIndex(g=>g.title===item.level.group);
  view={...item,sheetId:item.file.pdf,sheets:new Map([[item.file.pdf,item.theory]]),
        requested:quick(item.file).find(c=>c.id===expected.split('/')[2])?.id,
        companions:item.theory.companions||[],reading:'',offsets:new Map(),order:queueOrder(item.level)};
  ex={cpu:true,id,kind:item.file.path.endsWith('.sv')?'sv':'code',source:item.source,revision:item.revision};
  document.title='CPU '+id+' · '+item.file.title;
  return workspace();
 };
 mounts.cpu=id=>{
  if(!course.available)return;
  if(!id)return mountOutline();
  setupEditor();bindPage();lockButtons();
  const e=$('#code'),change=e.oninput;
  e.oninput=()=>{
   change();
   if($('#cpuResult'))$('#output').innerHTML=idle();
   if(done(view.level.id)){
    course.passed=course.passed.filter(id=>id!==view.level.id);
    $('.cpuPrepButton').outerHTML=prepLink(view.level);
   }
   for(const a of $$('.cpuTabs [aria-current] svg,.cpuTabs a:first-child svg'))a.remove();
  };
  const tab=$('.cpuTabs [aria-current]');
  if(tab)tab.parentElement.scrollLeft=Math.max(0,tab.offsetLeft-tab.parentElement.offsetLeft-80);
 };
 Object.assign(actionHandlers,{
  cpuPrep:()=>showPrep(view.level,course),
  cpuTrace:id=>{
   $('#cpuTraceFeedback').textContent=[
    'Correct. The registers differ, so the next PC is 0x1008 − 8 = 0x1000. If x3 were zero, the branch would fall through to 0x100C.',
    'That would be 0x100C − 8. Start at the branch address, 0x1008, before adding the offset.',
    'That is the next instruction in memory. The registers differ, so take the branch instead. Where does the offset of −8 lead?'
   ][id];
  },
  cpuGroup:id=>{
   selectedChapter=Number(id);
   const search=$('#cpuSearch');search.value='';search.oninput();
   const panel=$('#cpuGroup'+id),tab=$('.cpuJumpTo[aria-pressed=true]');
   tab.focus({preventScroll:true});
   tab.parentElement.scrollLeft=tab.offsetLeft-tab.parentElement.offsetLeft;
   if(panel.getBoundingClientRect().top<100)panel.scrollIntoView({block:'start'});
  },
  cpuRead:readCompanion,cpuGuide:showGuide,cpuPrev:()=>turn(-1),cpuNext:()=>turn(1),
  cpuZoom:()=>{
   const q=$('#cpuPaper'),y=q.scrollTop/q.scrollHeight;
   view.zoom=!view.zoom;q.classList.toggle('zoomed',view.zoom);
   q.scrollTop=y*q.scrollHeight;q.scrollLeft=(q.scrollWidth-q.clientWidth)/2;
   const b=$('[data-action="cpuZoom"]');
   b.innerHTML=view.zoom?'Fit':icon('cpuZoom',16);
   b.title=view.zoom?'Fit to width':'Zoom in';b.setAttribute('aria-label',b.title);
  },
  cpuText:()=>{view.keyText=!view.keyText;refreshSheet()},
  cpuMainSheet:()=>selectSheet(view.level.id),cpuPartSheet:()=>selectSheet(view.file.pdf),
  cpuTop:()=>$('#cpuSheet').scrollIntoView({block:'start'}),
  cpuCase:()=>run('case'),cpuAll:()=>run('all'),cpuPartAll:()=>run('part'),
  cpuNextCase:id=>{$('#cpuCases').value=id;$('#code').focus()},
  cpuRetry:()=>{
   const last=view.history[0];
   $('#cpuReference').checked=last.reference;
   if(last.selected)$('#cpuCases').value=last.selected;
   run(last.selected?'case':last.target===view.level.id?'all':'part',last);
  },
  cpuHint:hint,cpuHistory:showHistory,cpuInspect:()=>inspect(true),cpuOriginal:()=>inspect(false),
  cpuFiles:files,cpuDownload:()=>saveBlob(name(view.file),$('#code').value),
  cpuRecover:()=>saveBlob(name(view.file),savedEdits.get(ex.id)),
  cpuReload:async()=>{
   clearTimeout(savedTimer);
   if(pendingSave)await pendingSave.catch(()=>{});
   const keep=ex.dirty||ex.conflict;
   if(keep)savedEdits.set(ex.id,$('#code').value);
   ex.dirty=false;ex.conflict=false;
   dismiss();working=false;await render();
   if(keep)toast('Reloaded. Your earlier edits are available in Files for this tab.');
  },
 });
})();
