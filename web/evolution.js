'use strict';
let trend,period=0,evidenceLinks=[];
function inspectIds(ids,label){
 if(!ids?.length)return '';
 evidenceLinks.push(ids);
 return button('proof/'+(evidenceLinks.length-1),label||ids.length+' records','subtle');
}
function metric(value,name,ids,definition){
 return `<div class="panel"><strong>${esc(value)}</strong><span>${esc(name)}</span><small>${esc(definition)}</small>${inspectIds(ids,'Inspect '+icon('right',14))}</div>`;
}
function domainView(k,lane){
 const ids=Object.keys(trend.registry).filter(s=>s[0]===k);
 const topics=[...new Set(ids.map(s=>s.slice(0,4)))];
 return `<details class="domain panel">
 <summary><div class="between"><h3><i class="lane mark${k}"></i> ${esc(lane.name)}</h3><span>${lane.current} / ${lane.total}</span></div>
 ${ribbon(lane.current*100/lane.total)}
 <small>${lane.tested?lane.tested+' assessed · '+lane.depth+' current dimensions · '+lane.retained+' retained':'No verified assessments yet'}</small></summary>
 <p>Best month by skills passed without hints · ${lane.peak?lane.peak+' ('+lane.best+')':'no record'}<br>This month · ${lane.now} ${inspectIds(lane.ids,'Inspect')}</p>
 ${topics.map(t=>`<details class="branch"><summary>${esc(trend.topics[t])} <small>${ids.filter(s=>s.startsWith(t)&&trend.skills[s]).length} / ${ids.filter(s=>s.startsWith(t)).length} assessed</small></summary>
 ${ids.filter(s=>s.startsWith(t)).map(s=>`<details class="branch"><summary>${esc(trend.registry[s])} <small>${Object.keys(trend.skills[s]||{}).length} / 8</small></summary>
 ${trend.dimensions.map(d=>{
  const f=trend.skills[s]?.[d],notes=trend.openWork?.[s]?.[d];
  return `<div class="facet"><b>${d}</b><span>${f?esc(f.status):notes?'No verified evidence':'Unseen'}</span>${f?inspectIds(f.ids,f.n+' encounters'):''}${notes?inspectIds(notes,notes.length+' ungraded'):''}</div>${f?`<small>Last seen ${f.last} · Revisit ${f.next}</small>`:''}`;
 }).join('')}<div class="actions">${link('practice/'+s,'Practise','primary')}${link('map/'+s,'Map','subtle')}</div></details>`).join('')}</details>`).join('')}</details>`;
}
function evidenceTrend(changes){
 return changes.length?changes.map(x=>`<div class="between change"><div>${esc(trend.registry[x.skill])}<small>${x.dim}</small></div>${inspectIds(x.ids,x.text)}</div>`).join(''):'<p class="muted">Needs at least two encounters in each window and a change in results.</p>';
}
function historyGraph(buckets){
 const keys=Object.keys(buckets);
 if(!keys.length)return `<div class="blankTrend">${coachPortrait()}<div><h3>Start a record you can return to.</h3><p>Training time and independent work appear here as you practise.</p>${link('today','Start today '+icon('arrow'),'subtle')}</div></div>`;
 const max=Math.max(...keys.map(k=>buckets[k].seconds),1);
 return `<div class="months">${keys.map(k=>{
  const x=buckets[k];
  return `<button data-action="month/${k}" title="${x.passed} verified solves"><small>${duration(x.seconds)}</small><span style="height:${Math.max(3,115*x.seconds/max)}px"></span>${esc(k)}</button>`;
 }).join('')}</div><small>Recorded time by active month. Select a column for attempts and activities.</small>`;
}
pageHandlers.evolution=async()=>{
 trend=await api('evolution/'+period);evidenceLinks=[];
 const t=trend,m=t.metrics,r=m.recall?.length||0;
 const misses={};
 t.rows.filter(x=>!x.ok&&x.counted).forEach(x=>(misses[x.exercise]??=[]).push(x));
 const recurring=Object.values(misses).filter(v=>v.length>=2).sort((a,b)=>b.length-a.length);
 return `<div class="shell evolution">
 <div class="pageHead"><div>${group('Your technical history')}<h1>Evolution</h1>${link('history','Submission history & notes '+icon('arrow'),'subtle')}</div>
 <div class="actions"><select id="span" aria-label="Reporting period">${options({0:'All time',30:'30 days',180:'6 months',365:'1 year',1825:'5 years'},period)}</select>${button('exportReport','Export report')}</div></div>
 <div class="metrics">
 ${metric(duration(t.seconds),'Training time',t.rows.map(r=>r.id),'Recorded work, time corrections and logged activities')}
 ${metric(t.completed,'Exercises solved',m.passed,'Distinct verified tasks, excluding recall')}
 ${metric((m.solo?.length||0)+' / '+(m.assisted?.length||0),'No hints / supported',m.passed,'One pass per copy. Lecture builds count as supported.')}
 </div>
 <div class="panel reader"><div class="between"><h2>Training rhythm</h2>${button('activity','Time log','subtle')}</div>${historyGraph(t.buckets)}</div>
 <div class="board"><section>
 <h2>Across the curriculum</h2><p class="muted">Current evidence across all dates. Breadth counts skills with a current pass without hints. Depth counts the demonstrated dimensions within them.</p>
 ${Object.entries(t.domains).map(([k,v])=>domainView(k,v)).join('')}
 <details class="panel mini"><summary>How to read the evidence</summary><p>Verified results apply only to the dimensions an exercise checks. A regular pass records that you used no hints in that attempt. Independent transfer requires a changed problem opened blind at least a week after the original pass, solved without help. Repeating the same code exercise cannot earn retention. Recall is tracked separately. A recent miss after success or a long gap flags rust. Longer gaps leave too little recent evidence.</p><p>Intervals reflect difficulty, prior outcomes and solve time. They are scheduling estimates. The counts describe observations and never certify an entire subject.</p></details>
 <div class="panel reader"><h2>Implementation time</h2><p>Median active time to a solution without hints, grouped by exercise and version. Includes earlier checks in the same copy.</p>
 ${t.speed.map(x=>`<div class="between change"><span>${esc(x.name)} · v${x.version}</span>${inspectIds(x.samples.map(y=>y[1]),duration(x.median)+' · '+x.samples.length+' solves')}</div>`).join('')||'<small>No timed independent implementations in this period.</small>'}</div>
 <div class="panel reader"><h2>Recurring difficulties</h2><p>Repeated unsuccessful attempts in this period. Inspect the answers to distinguish a misconception from a typo.</p>${recurring.map(v=>`<div class="between change">${esc(v[0].title)} ${inspectIds(v.map(x=>x.id),v.length+' misses')}</div>`).join('')||'<small>No repeated misses recorded.</small>'}</div>
 </section><aside>
 <div class="panel mini">${group('Recall checks')}<h2>${r?(m.remembered?.length||0)+' of '+r+' correct':'Waiting for a review'}</h2><p>Due questions answered in this period.</p>${inspectIds(m.recall)} ${link('review','Review','subtle')}</div>
 <div class="panel mini">${group('Balance')}<h3>${t.weakest?esc(t.domains[t.weakest].name):'Gather more evidence'}</h3>
 <p>Lowest share of assessed skills currently demonstrated, among subjects with at least three assessed skills and five encounters.</p>
 ${Object.values(t.domains).filter(x=>!x.tested).map(v=>'<small>'+esc(v.name)+' · unassessed</small><br>').join('')}</div>
 <div class="panel mini">${group('Last 30 days')}<p>Outcomes without hints in up to ten recent encounters compared with up to ten earlier ones.</p><h3>Improving fastest</h3>${evidenceTrend(t.changes.filter(x=>x.delta>0).slice(0,5))}<h3>Slipping</h3>${evidenceTrend(t.changes.filter(x=>x.delta<0).reverse().slice(0,5))}</div>
 <div class="panel mini"><h3>Interviews</h3>${t.sessions.map(i=>link('session/'+i.id,esc(i.level+' · '+i.provider+' · '+i.state+' · '+i.started.slice(0,10)),'item')).join('')||'<p>Your interviews will appear here.</p>'}${link('interview','Open interviews','subtle')}</div>
 </aside></div>
 <div class="panel reader"><h2>Monthly field notes</h2><p>All active months. Completed summaries stay in this profile.</p>${t.summaries.map((m,i)=>`<details ${!i?'open':''}><summary>${m.period} · ${m.attempts} records · ${m.independent} passes without hints</summary>${m.items.map(x=>`<p>${esc(x.text)} ${button('record/'+x.id,'View','subtle')}</p>`).join('')||'<p>No first demonstrations or repeated misses.</p>'}</details>`).join('')}</div>
 </div>`;
};
mounts.evolution=()=>{
 $('#span').onchange=e=>{period=+e.target.value;render()};
 const graph=$('.months');if(graph)graph.scrollLeft=graph.scrollWidth;
};
const records=ids=>[...ids].reverse().map(id=>button('record/'+id,'Attempt '+id+' '+icon('right',15),'item')).join('');
const timeLog=month=>trend.activity.filter(a=>a.day.startsWith(month)).map(a=>`<p>${esc(a.day+' · '+a.kind+' '+a.ref+' · '+duration(a.seconds))}</p>`).join('');
Object.assign(actionHandlers,{
 proof:i=>show('Supporting attempts',records(evidenceLinks[i])),
 month:m=>show(m,records(trend.buckets[m].ids)+timeLog(m)),
 activity:()=>show('Training time',`<p>Checks and submissions record active seconds. A manual course-day total replaces earlier time on that day and is attributed to its last recorded attempt. Reading and interview time are listed separately.</p>${timeLog('')}${trend.rows.map(r=>button('record/'+r.id,esc(r.title)+' · '+duration(r.seconds),'item')).join('')}`),
 exportReport:()=>saveBlob('systems-mastery-'+trend.asof+'.json',JSON.stringify(trend,null,2))
});

