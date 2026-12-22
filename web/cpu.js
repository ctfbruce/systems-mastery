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

 function diagram(){
  // An instructional five-stage datapath, drawn in the same palette as the editor.
  const stages=['IF','ID','EX','MEM','WB'];
  return `<svg class="cpuPipeline" viewBox="0 0 410 180" role="img" aria-label="Pipeline stages. Fetch, decode, execute, memory and writeback.">
    <g fill="none" stroke="#639892" stroke-width="1.6">
     <path d="M4 91h400M363 118v27H129v-27M205 64V35H47v29"/>
     <path d="m42 55 5 9 5-9M124 127l5-9 5 9"/>
    </g>
    ${stages.map((stage,i)=>`<g transform="translate(${16+i*79} 65)">
      <rect width="62" height="52" rx="7" fill="${i===2?'#ffa66b':'#17494a'}" stroke="${i===2?'#ffa66b':'#81cbb9'}"/>
      <text x="31" y="32" text-anchor="middle" font-size="17" fill="${i===2?'#102930':'#dff7ef'}">${stage}</text>
      ${i!==4?'<path d="M66 22l7 4-7 4" stroke="#a4dcca" fill="none"/>':''}</g>`).join('')}
    <g font-size="11" fill="#a0cebf" letter-spacing="1.2"><text x="47" y="24">BRANCH TARGET</text><text x="190" y="166">REGISTER WRITEBACK</text></g>
   </svg>`;
 }
 function outline(){
  const l=course.levels.find(l=>l.files.some(f=>f.id===course.resume))||course.levels[0];
  const total=course.levels.length,n=completed(course.levels);
  const start=course.resume===course.levels[0].first.target&&!course.passed.length;
  return `<div class="shell cpuOutline"><div class="cpuBread"><div>${link('steps/sv',icon('back')+' SystemVerilog','subtle')}${link('path','Learning path','subtle')}</div>${book()}</div>
   <section class="cpuIntro">
    <div><div class="meta">${icon('chip',21)}<span>CPU course</span><i></i>${total} levels</div>
    <h1>Build a <span>64-bit</span> <span>RISC-V</span> CPU</h1>
    <p>Start with NAND gates and build up to a pipelined processor. Follow an instruction through memory, retirement and a multicore system.</p>
    <div class="actions"><a id="cpuStart" class="cta" href="#cpu/${esc(course.resume)}">${start?'Start':'Resume'} level ${esc(l.id)} ${icon('arrow')}</a>
     <span>${n} of ${total} levels passed${ribbon(100*n/total)}</span></div></div>${diagram()}
   </section>
   <div class="cpuFind"><h2>Course outline</h2><label>${icon('cpuSearch')}<input id="cpuSearch" type="search" aria-label="Search CPU levels" placeholder="Search levels, files or cases"></label></div>
   <div class="cpuContents"><aside>
    <div class="cpuJump">${groups().map(({title},i)=>button('cpuGroup/'+i,`<span>${num(i+1)}</span>${esc(title)}`,'cpuJumpTo')).join('')}</div>
    <details class="cpuTools" ${missing()?'open':''}><summary>Local tools</summary>${tools()}
     ${missing()?'<p>You can still read and edit. Some checks need the missing tools.</p>':''}</details>
    <p>Run quick cases in your browser. Passing the level’s quick checks with your own prerequisites records progress. Full runs and long boots are separate.</p>
   </aside>
   <div><p id="cpuEmpty" role="status" hidden>No matching levels. Try a level number, file name or instruction.</p>
   ${groups().map(({title,list},i)=>`<section class="cpuGroup panel" id="cpuGroup${i}"><div class="cpuHeading">${group(num(i+1))}<h3>${esc(title)}</h3>
    <small>${completed(list)} / ${list.length}</small></div>
    ${list.map(level=>`<a class="cpuLevel item ${done(level.id)?'complete':level===l?'now':''}" data-level="${esc(level.id)}" href="#cpu/${esc(level.first.target)}">
     <span class="tile">${done(level.id)?icon('check'):num(level.id)}</span>
     <span class="grow">${esc(level.title)}<small>${done(level.id)?'Quick checks passed':esc(level.first.case)}${level.files.length>1?' · '+level.files.length+' files':''}</small></span>
     ${icon('right')}</a>`).join('')}</section>`).join('')}</div></div></div>`;
 }
 function mountOutline(){
  const search=$('#cpuSearch');
  const terms=course.levels.map(l=>[l.id,num(l.id),'level '+l.id,l.group,l.title,...l.files.flatMap(f=>[f.id,f.title,name(f),...f.cases.map(c=>c.id)])].join(' ').toLowerCase());
  search.oninput=()=>{
   const query=search.value.trim().toLowerCase().split(/\s+/);
   $$('.cpuLevel').forEach((a,i)=>a.hidden=!query.every(word=>terms[i].includes(word)));
   $$('.cpuGroup').forEach(g=>g.hidden=!g.querySelector('.cpuLevel:not([hidden])'));
   $('#cpuEmpty').hidden=!!$('.cpuLevel:not([hidden])');
  };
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
      `<img id="cpuPage" src="/api/cpu/page/${esc(t.pdf)}/${p}" alt="${esc(file.title)}, page ${p} of ${t.pages}. Use Text for a readable transcript.">`}
   </div>`;
 }
 function bindPage(){
  const picker=$('#cpuCompanion');
  if(picker)picker.onchange=()=>readCompanion(picker.value);
  const img=$('#cpuPage');
  if(!img)return;
  img.onerror=()=>{
   if(img!==$('#cpuPage'))return;
   view.keyText=true;
   refreshSheet();
   toast('Page preview unavailable. Showing the text instead.');
  };
  if(img.complete&&!img.naturalWidth)img.onerror();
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
  show('Using the handout',`<p>Use the controls here for the commands printed in the PDF. No terminal is needed for quick checks. Edits save to this profile, leaving the course files unchanged.</p>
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
   <div class="cpuBread"><div>${link('cpu',icon('back')+' CPU course','subtle')}${link('path/P'+level.id.padStart(3,'0'),'Learning path','subtle')}<span>${esc(level.group)}</span></div>
    <div>${book()}${button('cpuGuide','How to run','subtle')}${button('cpuHistory',icon('history',16)+' History','subtle')}</div></div>
   <div class="cpuTitle"><span>${num(level.id)}</span><h1>${esc(level.title)}</h1>
    <div>${jump(prev,'Previous')}${jump(next,'Next')}</div></div>
   <div class="cpuHintBar">${icon('terminal',16)}<span>No terminal needed. Use <b>Run case</b> for <code>--case</code> in the handout. <b>Check level</b> runs the quick suite.</span>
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
    output.scrollTop=0;
    if(r.status==='passed'&&r.current&&!r.selected&&!r.reference){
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
  if(path()!==expected)return '';
  course=index;
  document.title='CPU course · Systems Mastery';
  if(!index.available)return `<div class="narrow panel reader">${group('CPU course')}<h1>Course files unavailable</h1>
   <p>${esc(index.message)}</p>${link('steps/sv','Open SystemVerilog','primary')}</div>`;
  if(!id)return outline();
  if(!index.levels.some(l=>l.files.some(f=>f.id===id)))throw Error('Choose a file from the CPU course outline.');
  const item=await api('cpu/file/'+id);
  if(path()!==expected)return '';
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
   for(const a of $$('.cpuTabs [aria-current] svg,.cpuTabs a:first-child svg'))a.remove();
  };
  const tab=$('.cpuTabs [aria-current]');
  if(tab)tab.parentElement.scrollLeft=Math.max(0,tab.offsetLeft-tab.parentElement.offsetLeft-80);
 };
 Object.assign(actionHandlers,{
  cpuGroup:id=>{
   const search=$('#cpuSearch');search.value='';search.oninput();
   $('#cpuGroup'+id).scrollIntoView({block:'start'});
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
