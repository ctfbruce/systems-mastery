'use strict';
shapes.tree='M3 3h6v5H3zM15 9h6v5h-6zM15 17h6v5h-6zM6 8v9q0 2.5 3 2.5h6M6 9q0 2.5 3 2.5h6';
// One recommended course order. The learner can branch from any level.
const courseTree=(()=>{
 const subjects={C:'C',K:'Kernel model',A:'Algorithms',S:'SystemVerilog',L:'Linux',H:'Hardware',P:'CPU'};
 const mark=k=>k[0]==='P'?'CPU '+num(+k.slice(1)):k;
 const badge=k=>`<span class="pathBadge subject${k[0]}" title="${subjects[k[0]]}">${mark(k)}</span>`;
 const treeLink=(k='',label='Course tree')=>link('path'+(k?'/'+k:''),icon('tree',16)+' '+label,'subtle');
 const number=k=>data.plan.path.numbers[k];
 function position(k){
  return number(k)?treeLink(k,'Level '+num(number(k))+' · Course tree'):treeLink();
 }
 function today(){
  const p=data.plan.path;
  return treeLink('',p.next?'Course tree · Level '+num(p.next.number)+' of '+p.total:'Course tree · Review');
 }
 function ids(g){
  if(g.ids)return g.ids;
  const [lo,hi]=g.cpu;
  return Array.from({length:hi-lo+1},(_,i)=>'P'+String(i+lo).padStart(3,'0'));
 }
 function action(n){
  if(n.id[0]==='P')return n.available?'Open level':'CPU setup';
  if(n.done)return 'Revisit';
  return n.total?(n.passed?'Continue':'Start coding'):'Try first';
 }
 function card(n){
  if(!n)return `<div class="pathCard"><h3>Core route covered</h3>
   <p>Try an independent build on fresh input or revisit the checks that took more than one attempt.</p>
   ${link('review','Review work '+icon('arrow'),'cta')}</div>`;
  return `<div class="pathCard"><div class="meta">Next on your path · ${n.id[0]==='P'?mark(n.id):'Level '+num(n.number)}</div>
   <h3>${esc(n.lesson||n.title)}</h3>
   <p>${esc(subjects[n.id[0]])} · ${n.id[0]==='P'?'Optional branch':n.id}${n.total?' · '+n.passed+' / '+n.total+' steps':''}</p>
   <div class="actions">${link(n.route,action(n)+' '+icon('arrow',16),'cta')}${link('path/'+n.id,'Locate','subtle')}</div></div>`;
 }
 function head(all){
  const core=all.filter(n=>n.id[0]!=='P'),count=core.filter(n=>n.done).length;
  return `<div class="pageHead"><div><h1>Course tree</h1>
   <p>${count} of ${core.length} core levels covered <span>·</span> ${all.length-core.length} optional CPU levels</p></div>
   <div class="treeSearch"><label>${icon('cpuSearch',19)}<input type="search" id="findLevel" aria-label="Find a level" placeholder="Find a level or topic" autocomplete="off"></label>
   <div class="searchLevels panel" id="levelMatches" hidden></div></div></div>`;
 }
 function info(){
  return `<details class="treeInfo"><summary>How progress works</summary>
    <p>Follow the numbers or choose a different goal. Each branch explains what to practise together. A C or SystemVerilog mini-project, or the study check for a lecture, advances the core route. Earlier study credit carries over.</p>
    <p>A kernel model counts only for its own level. CPU levels are optional and use separate quick checks. Some require local tools or assets. You can continue the main route at any time.</p>
    <p>These numbers track practice. For stronger evidence, tackle the independent builds and explain your results on new inputs.</p>
    <div class="actions">${link('map','Skill map','subtle')}${link('evolution','Your evidence','subtle')}</div></details>`;
 }
 function nodeView(n, current, chosen){
  const k=n.id,cpu=k[0]==='P',model=k[0]==='K';
  const side=n.done?'Covered':current?'Next':n.draft||n.passed?'Started':'';
  const priority=cpu?'CPU':num(n.number);
  const prompt=n.advice||n.goal;
  return `<details class="treeLevel ${current?'treeNext':''} ${n.done?'treeDone':''}" data-level="${k}" ${chosen?'open':''}>
   <summary><span class="treeOrder" aria-label="${cpu?'Optional':'Level '+n.number}">${cpu?icon('chip',15):priority}</span>
   ${badge(k)}<strong>${esc(n.title)}</strong>${side?`<span class="pathState">${side}</span>`:''}${icon('right',16)}</summary>
   <div class="treeExtra">
    ${n.total?`<p class="pathLesson">${n.passed} of ${n.total} steps passed · ${n.passed===n.total?'Review the project':esc(n.lesson)}</p>`:''}
    <div class="actions">${link(n.route,action(n)+' '+icon('arrow',16),'primary')}
      ${n.topic?link('lecture/'+n.topic,model?'Later in '+n.topic:'Read lecture','subtle'):''}
      ${n.check?link(n.draft?'draft/'+n.draft:'studio/'+n.check,n.draft?'Resume check':n.checked?'Review check':n.total?'Chapter check':'Graded exercise','subtle'):''}
      ${n.project&&n.route!=='steps/'+n.project?link('steps/'+n.project,'Mini-project','subtle'):''}</div>
    ${n.before.length?`<div class="pathParents">Builds on ${n.before.map(p=>link('path/'+p,mark(p),'pathParent')).join('')}
     ${link('path/to-'+k,'Trace prerequisites '+icon('right',13),'subtle')}</div>`:''}
    ${prompt?`<details class="treeTask"><summary>${n.advice?'Test your understanding':'Independent goal'}</summary><p>${inline(prompt)}</p>
      ${!cpu&&!model?link('studio/challenge-'+k.toLowerCase(),'Open project self-check '+icon('arrow',14),'subtle'):''}</details>`:''}
    ${cpu&&!n.available?'<p class="muted">This optional level needs the local CPU course.</p>':''}
   </div></details>`;
 }
 function stageView(tree,key){
  const {phases,nodes}=tree;
  const byStage=phases.map(p=>p.groups.flatMap(ids));
  const stage=byStage.findIndex(keys=>keys.includes(key));
  const phase=phases[stage],current=tree.next;
  const title=i=>num(i+1)+' · '+phases[i].title;
  const phaseLink=i=>'path/'+(byStage[i].includes(current)?current:byStage[i].find(k=>!nodes[k].done&&k[0]!=='P')||byStage[i][0]);
  const rail=phases.map((p,i)=>{
   const levels=byStage[i].filter(k=>k[0]!=='P'),done=levels.filter(k=>nodes[k].done).length;
   return `<a class="stageJump" href="#${phaseLink(i)}" ${stage===i?'aria-current="step"':''}>
    <span>${done===levels.length?icon('check',16):num(i+1)}</span><b>${esc(p.title)}</b><small>${done}/${levels.length}</small></a>`;
  }).join('');
  const groupView=g=>{
   const keys=ids(g),children=keys.map(k=>nodeView(nodes[k],k===current,k===key)).join('');
   if(!g.cpu)return `<section class="pathGroup"><p>${esc(g.why)}</p>${children}</section>`;
   const done=keys.filter(k=>nodes[k].done).length;
   return `<details class="pathGroup pathBranch" ${keys.includes(key)?'open':''}>
    <summary>${icon('chip',17)} Optional CPU · ${g.cpu.join('–')} <small>${tree.cpu?done+' / '+keys.length:'Setup needed'}</small>${icon('right',16)}</summary>
    <p>${esc(g.why)}</p>${children}</details>`;
  };
  return `<div class="pathBody"><aside>${card(nodes[current])}
    <div class="stageList panel"><h3>${phases.length} stages</h3>${rail}</div>
    <label class="stageSelect">Choose a stage<select id="stageSelect">${phases.map((p,i)=>`<option value="${phaseLink(i)}" ${i===stage?'selected':''}>${esc(title(i))}</option>`).join('')}</select></label>
    ${info()}</aside>
   <section class="stageBoard panel">
    <div class="stageHead"><div>${group('Stage '+num(stage+1)+' of '+phases.length)}<h2>${esc(phase.title)}</h2>
      <p>${esc(phase.purpose)}</p></div>
     <div class="stageArrows">${stage?link(phaseLink(stage-1),icon('back',16)+'<span>Previous stage</span>','btn'):''}
      ${stage<phases.length-1?link(phaseLink(stage+1),icon('arrow',16)+'<span>Next stage</span>','btn'):''}</div></div>
    <div class="branchLines">${phase.groups.map(groupView).join('')}</div>
    <div class="stageEnd">${stage?link(phaseLink(stage-1),icon('back',15)+' Previous','subtle'):''}
     ${stage<phases.length-1?link(phaseLink(stage+1),'Next · '+esc(phases[stage+1].title)+' '+icon('arrow',16),'subtle'):link('evolution','Review your evidence '+icon('arrow',16),'subtle')}</div>
   </section></div>`;
 }
 // A node may be shared by several branches. Render it in full once and
 // leave the other mentions as links to avoid expanding a graph exponentially.
 function toGoal(tree,all,key){
  const nodes=tree.nodes,seen=new Set();
  function branch(k,depth=0,extra=false){
   const n=nodes[k],more=n.before.length&&!seen.has(k);
   seen.add(k);
   const line=`${badge(k)} <span>${esc(n.title)}</span>${n.done?icon('check',17):''}${extra?'<small>Suggested</small>':''}`;
   if(!more)return `<li>${link('path/'+k,line,'goalLeaf')}</li>`;
   return `<li><details ${depth<2?'open':''}><summary>${line}</summary>
    ${link('path/'+k,'Locate '+mark(k)+' '+icon('right',12),'subtle')}
    <ul>${n.before.map(p=>branch(p,depth+1,p[0]!=='P'&&!n.requires?.includes(p))).join('')}</ul></details></li>`;
  }
  const diagram=branch(key);
  const selected=all.filter(n=>seen.has(n.id)),waiting=selected.filter(n=>!n.done);
  return `<div class="pathBody"><aside>${card(waiting[0])}${info()}</aside>
   <section class="stageBoard panel goalBoard">${treeLink(key,'Back to '+mark(key))}
    <h2>How to reach ${mark(key)}</h2><p>${esc(nodes[key].title)}</p>
    <p class="muted">${waiting.length} of ${selected.length} levels left on this route, including the goal. Suggested links add practice for the harder transitions. You can open any level.</p>
    <h3>Recommended order</h3><div class="goalOrder">${selected.map(n=>link('path/'+n.id,`${n.done?icon('check',13):''}${mark(n.id)}`,'pathParent')).join('')}</div>
    <h3>Prerequisite tree</h3><p class="muted">Expand a level to trace its inputs. Shared levels expand once.</p>
    <ul class="goalTree">${diagram}</ul></section></div>`;
 }
 let entries=[];
 pageHandlers.path=async id=>{
  const tree=await api('path'),all=Object.values(tree.nodes);
  if(path().split('/')[0]!=='path')return '';
  entries=all;
  const goal=id?.startsWith('to-'),name=goal?id.slice(3):id;
  const key=Object.hasOwn(tree.nodes,name)?name:tree.next||all.at(-1).id;
  document.title='Course tree · Systems Mastery';
  return `<div class="shell courseTree">${head(all)}${goal?toGoal(tree,all,key):stageView(tree,key)}</div>`;
 };
 mounts.path=()=>{
  const picker=$('#stageSelect'),input=$('#findLevel'),results=$('#levelMatches');
  if(picker)picker.onchange=()=>location.hash=picker.value;
  input.oninput=()=>{
   const q=input.value.trim().toLowerCase(),terms=q.split(/\s+/);
   if(!q){results.hidden=true;return}
   const matches=entries.filter(n=>{
    const haystack=[n.id,subjects[n.id[0]],mark(n.id),n.title,n.goal,n.lesson].join(' ').toLowerCase();
    return terms.every(term=>haystack.includes(term));
   });
   results.innerHTML=matches.slice(0,10).map(n=>link('path/'+n.id,badge(n.id)+esc(n.title),'goalLeaf')).join('')||'<p>No matching levels</p>';
   results.hidden=false;
  };
  input.onkeydown=e=>{
   if(e.key==='Escape')results.hidden=true;
   if(results.hidden)return;
   if(e.key==='Enter')results.querySelector('a')?.click();
   if(e.key==='ArrowDown'){e.preventDefault();results.querySelector('a')?.focus()}
  };
  input.onfocus=input.oninput;
  $('.treeSearch').onfocusout=e=>{
   if(!e.currentTarget.contains(e.relatedTarget))results.hidden=true;
  };
  const el=$('.treeLevel[open]');
  if(el&&el.getBoundingClientRect().top>window.innerHeight-160)
   el.scrollIntoView({block:'center'});
 };
 return {today,position,treeLink};
})();
