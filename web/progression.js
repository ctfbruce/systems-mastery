'use strict';
Object.assign(shapes,{
 tree:'M3 3h6v5H3zM15 9h6v5h-6zM15 17h6v5h-6zM6 8v9q0 2.5 3 2.5h6M6 9q0 2.5 3 2.5h6',
 locate:'M20 12a8 8 0 1 1-16 0 8 8 0 1 1 16 0M12 1v5m0 12v5M1 12h5m12 0h5M14 12a2 2 0 1 1-4 0 2 2 0 1 1 4 0',
 fork:'M6 4v10a5 5 0 0 0 5 5h3M6 9h6a5 5 0 0 0 5-5M14 1l3 3 3-3M11 16l3 3-3 3',
 logic:'M7 5h4a7 7 0 0 1 0 14H7zM2 8h5m-5 8h5m11-4h4',
 toggle:'M4 6h16M4 18h16M9 4v4m6 8v4M4 12h16m-8-2v4',
 pulse:'M2 12h5l3-9 4 18 3-9h5',
 sum:'M18 7V4H6l7 8-7 8h12v-3',
 stack:'M2 8l10-5 10 5-10 5zM2 12l10 5 10-5M2 16l10 5 10-5',
 plusOne:'M4 8v8M1 12h6M12 9l4-3v12m-4 0h8',
 branch:'M7 8v8M7 12h6a4 4 0 0 0 4-4m-7-3a3 3 0 1 1-6 0 3 3 0 1 1 6 0m10 0a3 3 0 1 1-6 0 3 3 0 1 1 6 0M10 19a3 3 0 1 1-6 0 3 3 0 1 1 6 0',
 lamp:'M9 18v-2a7 7 0 1 1 6 0v2zM10 22h4M12 18v-6l-2-2m2 2 2-2',
 limits:'M8 4H4v16h4m8 0h4V4h-4M8 12h8m-7-2-2 2 2 2m6-4 2 2-2 2',
 compare:'M4 6h16M4 18h16M6 3l-3 3 3 3m12 6 3 3-3 3',
 minus:'M5 12h14',plus:'M5 12h14M12 5v14'
});

// A topic can supply several short lessons. Only individual lessons are drawn.
// A route such as #path/C119 still locates the first unfinished one.
const courseTree=(()=>{
 const names={C:'C programming',K:'Kernel models',A:'Algorithms',S:'SystemVerilog',L:'Linux',H:'Hardware',P:'CPU'};
 const symbols={C:'code',K:'stack',L:'terminal',A:'branch',H:'chip',S:'wave',P:'chip'};
 const opening={C101:['terminal','plusOne','compare','limits','sum'],S101:['lamp','toggle','logic','compare','plusOne']};
 const symbol=n=>n.project?'flag':opening[n.unit]?.[n.step-1]||symbols[n.unit[0]];
 const cpu=n=>n.unit[0]==='P';
 const label=n=>cpu(n)?'CPU '+num(n.number):n.unit+(n.step?' · '+n.step:'');
 const order=n=>cpu(n)?'P'+num(n.number):num(n.number);
 const treeLink=(k='',text='Skill tree')=>link('path'+(k?'/'+k:''),icon('tree',16)+' '+text,'subtle');
 const position=k=>treeLink(k,'Skill tree');
 const today=()=>treeLink('','Skill tree');
 const tag=n=>`<span class="nodeKey lane-${n.unit[0]}">${label(n)}</span>`;
 const firstOf=(nodes,k)=>nodes.find(n=>n.unit===k&&!n.done)||nodes.find(n=>n.unit===k);
 let state;

 function graph(tree,target){
  const all=Object.values(tree.lessons),byId=new Map(all.map(n=>[n.id,n]));
  const after=new Map(all.map(n=>[n.id,[]]));
  for(const n of all)for(const k of n.before)after.get(k).push(n.id);
  const next=byId.get(tree.nextLesson);
  const goal=target?.startsWith('to-'),key=goal?target.slice(3):target;
  const selected=byId.get(key)||(goal?all.filter(n=>n.unit===key).at(-1):firstOf(all,key))||next||all[0];
  const ancestors=new Set();
  function visit(n){
   if(ancestors.has(n.id))return;
   ancestors.add(n.id);for(const id of n.before)visit(byId.get(id));
  }
  if(goal)visit(selected);
  const recommended=goal?all.find(n=>ancestors.has(n.id)&&!n.done):next;
  return {tree,all,byId,after,selected,recommended,goal:goal?selected:null,ancestors,filter:'',density:0};
 }

 // Fill each row only from lessons whose parents are above it. Prefer the
 // authored order and align children with their most recent parents.
 function layout(list,columns){
  const wanted=new Set(list.map(n=>n.id)),positions=new Map(),rows=[];
  let todo=list.slice();
  while(todo.length){
   const row=[];
   for(const n of todo){
    if(n.before.every(id=>!wanted.has(id)||positions.has(id)))row.push(n);
    if(row.length===columns)break;
   }
   if(!row.length)throw Error('Check the lesson prerequisites.');
   const anchors=new Map();
   for(const n of row){
    const parents=n.before.map(id=>positions.get(id)).filter(Boolean);
    const weights=parents.map(p=>1/(rows.length-p.row)**2);
    anchors.set(n,parents.length?parents.reduce((sum,p,i)=>sum+p.col*weights[i],0)/weights.reduce((a,b)=>a+b):row.indexOf(n));
   }
   row.sort((a,b)=>anchors.get(a)-anchors.get(b));
   row.forEach((n,i)=>{
    const ideal=rows.length?anchors.get(n):(i+.5)*columns/row.length-.5;
    const lo=i?positions.get(row[i-1].id).col+1:0,hi=columns-row.length+i;
    const col=Math.max(lo,Math.min(hi,Math.round(ideal*2)/2));
    positions.set(n.id,{col,row:rows.length});
   });
   rows.push(row);
   todo=todo.filter(n=>!positions.has(n.id));
  }
  return {rows,positions};
 }

 function status(n){
  if(n.done)return 'Passed';
  if(cpu(n)&&!state.tree.nodes[n.unit].available)return 'Setup needed';
  if(n.started)return 'In progress';
  if(n===state.recommended)return 'Recommended';
  return n.before.every(k=>state.byId.get(k).done)?'Ready':'Later';
 }
 function node(n,p){
  const s=status(n),active=n===state.selected,highlight=n===state.recommended;
  const title=esc(n.title),desc=esc(names[n.unit[0]]+' · '+label(n)+' · '+s);
  return `<div class="mapPoint lane-${n.unit[0]} ${active?'picked':''} ${highlight?'recommended':''} ${n.done?'passed':''}"
    data-level="${n.id}" data-unit="${n.unit}" data-state="${s}" style="left:${p.x}px;top:${p.y}px">
    <a href="#${n.route}" class="lessonNode" aria-label="${desc} · ${title}" title="${desc} · ${title}">
     <span class="nodeDisc">${icon(symbol(n),25)}${n.done?`<i>${icon('check',14)}</i>`:''}</span>
     <span class="nodeText">${title}</span>
    </a>
    <button type="button" class="nodeNumber" title="Suggested order · ${order(n)}" aria-label="Inspect lesson ${order(n)} · ${title}" aria-pressed="${active}">${order(n)}</button>
   </div>`;
 }

 // Route long connections through the gaps between columns. On the full
 // map, show the nearest inputs and reveal distant ones on selection.
 function wire(a,b,step,height){
  const y1=a.bottom+3,y2=b.top-4,mid=(y1+y2)/2;
  if(b.row===a.row+1)return `M${a.x},${y1} C${a.x},${mid+5} ${b.x},${mid-5} ${b.x},${y2}`;
  const lane=Math.max(5,Math.min(state.cols*step-5,(Math.round(b.col)+(a.col<=b.col?0:1))*step));
  const bend=height*.16;
  return `M${a.x},${y1} C${a.x},${y1+bend} ${lane},${y1} ${lane},${y1+bend*1.3}
    V${y2-bend*1.3} C${lane},${y2} ${b.x},${y2-bend} ${b.x},${y2}`;
 }
 function drawEdges(){
  const {positions,shown,selected,step,height}=state,plain=[],lit=[];
  for(const n of shown){
   const to=positions.get(n.id),inputs=n.before.filter(k=>positions.has(k));
   for(const k of inputs){
    const from=positions.get(k),active=selected.id===k||n===selected;
    if(!active&&to.row-from.row>2)continue;
    const passed=state.byId.get(k).done;
    (active?lit:plain).push(`<path data-from="${k}" data-to="${n.id}" class="${active?'hot':passed?'earned':''}" d="${wire(from,to,step,height)}"/>`);
   }
  }
  $('#lessonWires').innerHTML=plain.join('')+lit.join('');
 }
 function draw(){
  const viewport=$('#skillViewport'),plane=$('#skillPlane');
  const {all,filter,goal,ancestors}=state;
  const list=all.filter(n=>(!goal||ancestors.has(n.id))&&(!filter||n.unit[0]===filter));
  const width=viewport.clientWidth;
  const normal=width>=670?4:width>=480?3:2;
  const cols=Math.max(2,Math.min(6,Math.floor(width/129),normal+state.density));
  const step=width/cols, height=cols>normal?138:cols<normal?188:width<500?153:156;
  const {positions,rows}=layout(list,cols);
  for(const p of positions.values()){
   p.x=(p.col+.5)*step;
   p.y=height*(p.row+.39);
  }
  const total=Math.ceil(rows.length*height+42);
  Object.assign(state,{shown:list,positions,rows,step,height,cols,normal});
  plane.style.height=total+'px';
  plane.style.setProperty('--node-width',Math.min(step-13,190)+'px');
  plane.classList.toggle('dense',cols>normal||width<500);
  plane.innerHTML=`<svg id="lessonWires" width="${width}" height="${total}" aria-hidden="true"></svg>`+
    rows.flat().map(n=>node(n,positions.get(n.id))).join('');
  for(const el of plane.querySelectorAll('.mapPoint')){
   const p=positions.get(el.dataset.level),anchor=el.querySelector('a');
   p.top=p.y+anchor.offsetTop;
   p.bottom=p.top+anchor.offsetHeight;
  }
  drawEdges();
  $('#densityDown').disabled=cols>=Math.min(6,Math.floor(width/129));
  $('#densityUp').disabled=cols<=2;
 }
 function locate(n){
  const view=$('#skillViewport'),p=state.positions.get(n.id);
  if(!p)return;
  view.scrollTop=p.y-view.clientHeight*.39;
 }
 function related(title,ids){
  if(!ids.length)return '';
  return `<section class="treeRel"><h3>${title}</h3>${ids.map(k=>{
   const n=state.byId.get(k);
   return `<a href="#path/${k}" data-find="${k}">${n.done?icon('check',16):'<small>'+order(n)+'</small>'}<span>${esc(n.title)}</span>${icon('right',14)}</a>`;
  }).join('')}</section>`;
 }
 function panel(n){
  const record=state.tree.nodes[n.unit],family=n.unit[0],s=status(n);
  const more=state.after.get(n.id),unit=record.total;
  const cta=cpu(n)&&!record.available?'CPU setup':n.done?'Review lesson':n.started?'Continue lesson':'Start lesson';
  return `<div class="inspector lane-${family}" data-selected="${n.id}">
   <div class="inspectHead"><div class="nodeMeta">${tag(n)} <span>${esc(names[family])}</span></div>
   <h2>${esc(n.title)}</h2>
   <p class="lessonFacts">${s}${n.minutes?' · '+n.minutes+' min':''}${cpu(n)?' · Optional':n.project?' · Mini-project':''}</p>
   ${link(n.route,cta+' '+icon('arrow',16),'cta')}
   </div>
   <div class="inspectBody">
   <div class="lessonIntro">${group(cpu(n)?'In this lesson':record.title)}<p>${inline(n.intro||record.goal||'Read the handout and run the checks on your design.')}</p></div>
   ${related('Builds on',n.before)}
   ${n.before.length?link('path/to-'+n.id,'Show route here '+icon('tree',15),'subtle routeHere'):''}
   ${related('Leads to',more)}
   ${record.topic?`<div class="treeReading">${link('lecture/'+record.topic,icon('cpuBook',16)+' '+(family==='K'?'Later in '+record.topic:'Full chapter'),'subtle')}
    ${family==='C'&&n.project?link('studio/'+record.check,'Chapter check','subtle'):''}</div>`:''}
   ${(n.project||!unit)&&record.advice?`<details class="reflectTree"><summary>Test your understanding</summary><p>${inline(record.advice)}</p>
     ${!cpu(n)&&family!=='K'?link('studio/challenge-'+n.unit.toLowerCase(),'Project self-check','subtle'):''}</details>`:''}
   </div></div>`;
 }
 function inspect(n,scroll=false,remember=true){
  const prev=state.selected;
  const el=id=>$('#skillPlane [data-level="'+id+'"]');
  if(prev&&el(prev.id)){
   el(prev.id).classList.remove('picked');
   el(prev.id).querySelector('button').setAttribute('aria-pressed','false');
  }
  state.selected=n;
  if(el(n.id)){
   el(n.id).classList.add('picked');
   el(n.id).querySelector('button').setAttribute('aria-pressed','true');
  }
  $('#lessonPanel').innerHTML=panel(n);
  $('#lessonPanel').scrollTop=0;
  if(scroll)locate(n);
  if(remember&&!state.goal){
   currentRoute='path/'+n.id;
   history.replaceState(null,'','#'+currentRoute);
  }
  drawEdges();
 }

 function page(){
  const {all,tree,goal,selected,ancestors}=state;
  const list=all.filter(n=>goal?ancestors.has(n.id):!cpu(n)),passed=list.filter(n=>n.done).length;
  const progress=passed+' of '+list.length+(goal?' lessons on this route':' core lessons')+' passed';
  return `<div class="courseTree">
   <div class="treeTop">
    <div class="treeHeader"><h1>${goal?'Route to '+label(goal):'Skill tree'}</h1>
     <span>${progress}</span></div>
    <div class="treeSearch"><label>${icon('cpuSearch',18)}<input type="search" id="findLevel" aria-label="Find a lesson" placeholder="Find a lesson or topic" autocomplete="off"></label>
      <div class="searchLevels panel" id="levelMatches" hidden></div></div>
    ${goal?treeLink(goal.id,'Full tree'):link('map','Skill map '+icon('map',16),'subtle')}
   </div>
   <div class="treeWorkspace">
    <div class="panel mapBoard">
     <div class="mapTools">
      <select id="treeSubject" aria-label="Show a branch"><option value="">All branches</option>
      ${Object.entries(names).filter(([k])=>!goal||list.some(n=>n.unit[0]===k)).map(([k,v])=>`<option value="${k}">${v}${k==='P'?' · optional':''}</option>`).join('')}</select>
      <span class="legendItem"><i class="readyDot"></i>Ready</span><span class="legendItem"><i class="passedDot">${icon('check',11)}</i>Passed</span>
      <div class="line"></div>
      <button id="findNext" class="subtle">${icon('locate',17)}${state.recommended?'Next lesson':'Find selected'}</button>
      <div class="density"><button id="densityDown" aria-label="Zoom out">${icon('minus',17)}</button><button id="densityUp" aria-label="Zoom in">${icon('plus',17)}</button></div>
     </div>
     <div id="skillViewport" tabindex="0" role="region" aria-label="Branching lesson map">
      <div id="skillPlane"></div>
     </div>
     <div class="treeFoot"><span>${icon('tree',15)}Numbers suggest an order. Select a circle to start or a number for details.</span>
      <span>${goal?'':tree.cpu?all.filter(cpu).length+' optional CPU lessons':'CPU course optional'}</span></div>
    </div>
    <aside class="panel" id="lessonPanel" aria-label="Selected lesson">${panel(selected)}</aside>
   </div></div>`;
 }
 function search(){
  const field=$('#findLevel'),matches=$('#levelMatches');
  field.oninput=()=>{
   const q=field.value.trim().toLowerCase(),terms=q.split(/\s+/);
   if(!q){matches.hidden=true;return}
   const list=state.all.filter(n=>{
    if(/^\d+$/.test(q))return !cpu(n)&&n.number===Number(q);
    if(/^p\d+$/.test(q))return cpu(n)&&n.number===Number(q.slice(1));
    const haystack=[n.id,n.unit,n.title,names[n.unit[0]],label(n),state.tree.nodes[n.unit].title].join(' ').toLowerCase();
    return terms.every(t=>haystack.includes(t));
   });
   matches.innerHTML=list.slice(0,10).map(n=>link('path/'+n.id,tag(n)+esc(n.title),'searchResult')).join('')||'<p>No matching lessons</p>';
   matches.hidden=false;
  };
  field.onkeydown=e=>{
   if(e.key==='Escape')matches.hidden=true;
   if(matches.hidden)return;
   if(e.key==='Enter')matches.querySelector('a')?.click();
   if(e.key==='ArrowDown'){e.preventDefault();matches.querySelector('a')?.focus()}
  };
  field.onfocus=field.oninput;
  $('.treeSearch').onfocusout=e=>{if(!e.currentTarget.contains(e.relatedTarget))matches.hidden=true};
 }
 pageHandlers.path=async id=>{
  const tree=await api('path');
  if(path().split('/')[0]!=='path')return '';
  state=graph(tree,id);
  document.title='Skill tree · Systems Mastery';
  return page();
 };
 mounts.path=()=>{
  const plane=$('#skillPlane'),filter=$('#treeSubject'),view=$('#skillViewport');
  function jump(n){
   if(!state.positions.has(n.id)){
    if(state.goal&&!state.ancestors.has(n.id)){location.hash='path/'+n.id;return}
    filter.value=state.filter='';draw();
   }
   inspect(n,true);
  }
  draw();locate(state.selected);search();
  $('#findNext').onclick=()=>jump(state.recommended||state.selected);
  filter.onchange=()=>{
   state.filter=filter.value;
   draw();
   jump(state.shown.includes(state.selected)?state.selected:state.shown.find(n=>!n.done)||state.shown[0]);
  };
  const zoom=delta=>{state.density+=delta;draw();locate(state.selected)};
  $('#densityDown').onclick=()=>zoom(1);
  $('#densityUp').onclick=()=>zoom(-1);
  plane.onclick=e=>{
   const point=e.target.closest('[data-level]');
   if(!point)return;
   const n=state.byId.get(point.dataset.level);
   if(e.target.closest('button'))inspect(n);
   else if(e.target.closest('a')&&!e.ctrlKey&&!e.metaKey)inspect(n);
  };
  plane.onkeydown=e=>{
   const point=e.target.closest('[data-level]');
   if(!point||!['ArrowDown','ArrowUp','ArrowLeft','ArrowRight'].includes(e.key))return;
   const n=state.byId.get(point.dataset.level),p=state.positions.get(n.id);
   const row=p.row+(e.key==='ArrowDown'?1:e.key==='ArrowUp'?-1:0);
   const targets=state.rows[row]||[];
   const col=p.col+(e.key==='ArrowRight'?1:e.key==='ArrowLeft'?-1:0);
   const target=targets.slice().sort((a,b)=>Math.abs(state.positions.get(a.id).col-col)-Math.abs(state.positions.get(b.id).col-col))[0];
   if(target){
    e.preventDefault();inspect(target);
    plane.querySelector('[data-level="'+target.id+'"] a').focus();
   }
  };
  $('#lessonPanel').onclick=e=>{
   const target=e.target.closest('[data-find]');
   if(target&&!e.metaKey&&!e.ctrlKey){
    e.preventDefault();e.stopPropagation();jump(state.byId.get(target.dataset.find));
   }
  };
  let width=view.clientWidth;
  const resize=new ResizeObserver(()=>{
   if(width!==view.clientWidth){width=view.clientWidth;state.density=0;draw();locate(state.selected)}
  });
  resize.observe(view);leaveView=()=>resize.disconnect();
 };
 return {today,position,treeLink};
})();
