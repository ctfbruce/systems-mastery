'use strict';
// A trace is a pure replay from inputs. Stepping back cannot mutate later frames.
const traces={};
function traceBox(name){
 const m=traces[name];
 return `<section class="trace" data-trace="${name}">
 <div class="between">${group('Interactive model')}<small id="step"></small></div>
 <h2>${m.title}</h2><p>${m.intro}</p>
 <div class="traceInputs">${m.controls}</div>
 <div class="traceState" aria-live="polite"></div>
 <div class="actions">
 <button class="btn" data-step="first" aria-label="Reset trace">↺</button>
 <button class="btn" data-step="prev">Back</button><input type="range" min="0" step="1" aria-label="Trace position">
 <button class="primary" data-step="next">Step ${icon('arrow',15)}</button>
 <button class="btn" data-step="last">End</button></div></section>`;
}
function wireTrace(el){
 const m=traces[el.dataset.trace];
 const one=q=>el.querySelector(q);
 const slider=one('[type=range]');
 const fields=[...el.querySelectorAll('.traceInputs [name]')];
 let frames=[],pos=0;
 function draw(n){
  pos=Math.max(0,Math.min(n,frames.length-1));
  slider.max=frames.length-1;slider.value=pos;
  one('#step').textContent=pos+' / '+(frames.length-1);
  one('.traceState').innerHTML=m.draw(frames[pos],pos);
  for(const b of el.querySelectorAll('[data-step]'))b.disabled=['prev','first'].includes(b.dataset.step)?!pos:pos===frames.length-1;
 }
 function build(){
  const inputs=Object.fromEntries(fields.map(f=>[f.name,f.value]));
  try{
   frames=m.compute(inputs);
   slider.disabled=false;draw(0);
  }catch(e){
   one('.traceState').innerHTML='<p class="bad">'+esc(e.message)+'</p>';
   slider.disabled=true;
   el.querySelectorAll('[data-step]').forEach(b=>b.disabled=true);
  }
 }
 el.addEventListener('click',e=>{
  const b=e.target.closest('[data-step]');
  if(b)draw(({first:0,prev:pos-1,next:pos+1,last:frames.length-1})[b.dataset.step]);
 });
 fields.forEach(f=>f.oninput=build);
 slider.oninput=()=>draw(+slider.value);build();
}
const cells=(label,list)=>`<div class="strip"><strong>${label}</strong>${list.map(([v,l,cls])=>`<span class="cell ${cls||''}"><small>${esc(l)}</small><b>${esc(v)}</b></span>`).join('')}</div>`;
const insight=(a,b)=>`<div class="insight"><b>${esc(a)}</b><p>${esc(b)}</p></div>`;
traces.steps={
 title:'Before the overwrite',
 intro:'Count routes using jumps of 1 or 3. Gold marks a dependency. Watch the old value in the three-slot buffer before you write.',
 controls:`<label>Last step<input type="number" name="n" min="0" max="12" value="6"></label><label>Closed steps<input name="closed" type="text" placeholder="e.g. 1, 3"></label>`,
 compute({n,closed}){
  if(!/^\d+$/.test(n)||+n>12)throw Error('Use a last step from 0 to 12.');
  const shut=new Set(closed.trim()?closed.split(/[,\s]+/).filter(Boolean).map(Number):[]);
  if([...shut].some(i=>!Number.isInteger(i)||i<0||i>+n))throw Error('Use valid step numbers separated by commas.');
  const frames=[],table=Array(+n+1).fill(null),buffer=Array(3).fill(null),calls=[];
  const snap=(i,phase,note)=>frames.push({i,phase,note,table:[...table],buffer:[...buffer],shut,calls:[...calls]});
  snap(-1,'Ready','The empty route counts once unless the start is closed.');
  for(let i=0;i<=+n;i++){
   const a=table[i-1]??0,b=table[i-3]??0;
   const x=shut.has(i)?0:i===0?1:a+b;
   calls.push(shut.has(i)||i===0?1:1+(calls[i-1]||1)+(calls[i-3]||1));
   snap(i,'Read',shut.has(i)?'This step is closed. No route can end here.':i===0?'Start with one empty route.':
        `W(${i-1}) + W(${i-3}) = ${a} + ${b} = ${x}. ${i>=3?'Slot '+(i%3)+' still holds W('+(i-3)+').':'A negative step contributes zero.'}`);
   table[i]=x;buffer[i%3]={i,x};
   snap(i,'Write',`Store ${x} in slot ${i%3}. ${i>=3?'W('+(i-3)+') has had its final use.':'The buffer has room.'}`);
  }
  return frames;
 },
 draw({i,phase,note,table,buffer,shut,calls}){
  const w=table.length>1?540/(table.length-1):0;
  const x=j=>30+j*w;
  const cls=j=>j===i?'hot':(j===i-1||j===i-3)&&!shut.has(i)?'gold':'';
  const graph=`<svg viewBox="0 0 600 134" role="img" aria-label="Dependencies for each landing">
   ${table.map((_,j)=>[1,3].map(delta=>j>=delta&&!shut.has(j)?`<path d="M${x(j-delta)} 78 Q ${x(j-delta/2)} ${delta===3?-49:14} ${x(j)} 78" fill="none" stroke="${j===i?'#e38641':'#c5dad5'}" stroke-width="${j===i?3:1.4}"/>`:'').join('')).join('')}
   ${table.map((v,j)=>`<circle cx="${x(j)}" cy="79" r="19" fill="${cls(j)==='hot'?'#087060':cls(j)?'#ffc18e':'#edf3f1'}"/>
   <text x="${x(j)}" y="85" text-anchor="middle" fill="${j===i?'white':'#133a3e'}">${v??'·'}</text>
   <text x="${x(j)}" y="121" text-anchor="middle" fill="#56716e">${shut.has(j)?'×':j}</text>`).join('')}</svg>`;
  return graph+cells('Rolling',buffer.map((v,j)=>[v?.x??'–',v?'W('+v.i+')':'slot '+j,j===i%3&&phase==='Write'?'hot':v&&phase==='Read'?cls(v.i):'']))+
   insight(i<0?phase:phase+' · step '+i,note)+`<small>${i>=0?'Naive calls to solve W('+i+') · '+calls[i]+'  /  table entries filled · '+table.filter(x=>x!==null).length:'Follow the arcs from left to right.'}</small>`;
 }
};
traces.handles={
 title:'Who moved the bookmark?',
 intro:'Each open creates a description. A duplicate shares it. Change the file or the sequence of one-byte reads.',
 controls:`<label>File bytes<input type="text" name="bytes" maxlength="12" value="ABCDEFG"></label>
 <label>Operations<input type="text" name="ops" value="a b c @b5 b -a +d d"></label>
 <small>a, b, c read · @b5 reads at offset 5 · -a closes · +d opens · =bd duplicates b into unused d · !b toggles close-on-exec · ~b toggles nonblocking</small>`,
 compute({bytes,ops}){
  if(!/^[ -~]{0,12}$/.test(bytes))throw Error('Use up to 12 single-byte ASCII characters.');
  const f={a:0,b:0,c:1},clo={},desc=[{offset:0},{offset:0}],frames=[];
  let out='';
  const snap=(name,why)=>frames.push({name,why,bytes,out,f:{...f},clo:{...clo},desc:desc.map(d=>({...d}))});
  snap('After open, dup, open','The two descriptions point at the same file. Each has its own offset.');
  const list=ops.trim().split(/[ ,]+/).filter(Boolean);
  if(list.length>40)throw Error('Use up to 40 operations.');
  for(const op of list){
   if(!/^(?:[-+~!]?[a-f]|@[a-f]\d{1,2}|=[a-f]{2})$/.test(op))throw Error('Use handles a–f and the operation syntax above.');
   const ch=op[0],key=op.length===1?ch:op[1],idx=f[key],d=desc[idx];
   if(ch==='+'){
    if(d)throw Error(key+' is already open.');
    f[key]=desc.push({offset:0})-1;snap(op,'New open description. Position starts at zero.');continue;
   }
   if(!d){snap(op,'Bad descriptor. No state changed.');continue}
   if(ch==='-'){
    delete f[key];delete clo[key];
    snap(op,Object.values(f).includes(idx)?'The description is still referenced.':'Last reference dropped. The description is released.');
   }else if(ch==='='){
    if(op[2] in f)throw Error('Choose a free destination.');
    f[op[2]]=idx;snap(op,'Both entries now share an offset and status flags.');
   }else if(ch==='!'){
    clo[key]=!clo[key];snap(op,'Close-on-exec belongs to this descriptor alone.');
   }else if(ch==='~'){
    d.nb=!d.nb;snap(op,'The status flag changes for every alias of this description.');
   }else{
    const pos=ch==='@'?Number(op.slice(2)):d.offset,v=bytes[pos];
    if(v!==undefined){out+=v;if(ch!=='@')d.offset++}
    snap(op,v===undefined?'EOF. The offset stays where it was.':`Read “${v}” at ${pos}. ${ch==='@'?'Positional I/O leaves the offset alone.':'Advance description '+(idx+1)+' to '+d.offset+'.'}`);
   }
  }
  return frames;
 },
 draw({name,why,bytes,out,f,clo,desc}){
  const keys=Object.keys(f).sort(),live=[...new Set(Object.values(f))];
  const height=Math.max(1,keys.length)*52+14;
  return `<div class="fdLabels"><span>Descriptors</span><span>Open descriptions</span></div>
  <svg viewBox="0 0 540 ${height}" role="img" aria-label="Descriptor references">
  ${keys.map((k,j)=>`<path d="M130 ${32+52*j} C200 ${32+52*j},190 ${32+52*live.indexOf(f[k])},266 ${32+52*live.indexOf(f[k])}" stroke="${['#218675','#d88943','#6a79be'][f[k]%3]}" stroke-width="3" fill="none"/>
  <rect x="5" y="${12+52*j}" width="128" height="39" rx="8" fill="#e5f3ed"/><text x="18" y="${37+52*j}">${k} ${clo[k]?'· CLOEXEC':''}</text>`).join('')}
  ${live.map((id,j)=>`<rect x="260" y="${12+52*j}" width="274" height="39" rx="8" fill="#103c3f"/><text x="273" y="${37+52*j}" fill="white">#${id+1} · pos ${desc[id].offset} · refs ${keys.filter(k=>f[k]===id).length} ${desc[id].nb?'· NB':''}</text>`).join('')}
  ${keys.length?'':'<text x="16" y="33">All descriptors closed</text>'}</svg>`+
  cells('File',[...bytes,'EOF'].map((v,j)=>[v,live.filter(i=>desc[i].offset===j).map(i=>'#'+(i+1)).join(',')||j,live.some(i=>desc[i].offset===j)?'gold':'']))+
  insight(name+' · output '+(out||'—'),why);
 }
};
traces.lines={
 title:'Pass the line',
 intro:'A touches x and B touches y. Replay the same operations under three layouts. This two-core write-back model counts invalidations, not elapsed time.',
 controls:`<label>Layout<select name="layout"><option value="near">Neighbours</option><option value="split">Separate lines</option><option value="same">Same word</option></select></label>
 <label>Operations<input type="text" name="ops" value="Ar Br Aw Aw Bw Be Ar"></label>
 <small>Ar reads · Aw increments · Ae evicts · use B for the other core</small>`,
 compute({layout,ops}){
  const states=layout==='split'?[['I','I'],['I','I']]:[['I','I']];
  const mem=[0,0],values=[0,0],frames=[];
  let invalidations=0,transfers=0;
  const snap=(op,msg)=>frames.push({op,msg,states:states.map(x=>[...x]),mem:[...mem],values:[...values],layout,invalidations,transfers});
  snap('Cold caches','Both cores start invalid. Memory holds the latest values.');
  const commands=ops.split(/[,\s]+/).filter(Boolean);
  if(commands.length>60)throw Error('Use at most 60 operations.');
  for(const op of commands){
   if(!/^[AB][rwe]$/.test(op))throw Error('Use Ar, Aw, Ae, Br, Bw or Be.');
   const c=Number(op[0]==='B'),peer=1-c,l=layout==='split'?c:0;
   const line=states[l],w=layout==='same'?0:c;
   function writeback(){for(let i=0;i<2;i++)if(layout!=='split'||i===l)mem[i]=values[i]}
   let msg='';
   if(op[1]==='e'){
    if(line[c]==='M'){writeback();msg='Write back the modified line.'}
    else msg='No dirty bytes to write back.';
    line[c]='I';
   }else if(op[1]==='r'){
    if(line[c]!=='I')msg='Read hit. Keep the current permissions.';
    else if(line[peer]==='I'){line[c]='E';msg='No peer copy. Read into Exclusive.'}
    else{
     if(line[peer]==='M'){writeback();msg='Write back the dirty line. '}
     line[peer]=line[c]='S';msg+='Both cores now share the latest bytes.';
    }
    msg+=' Read '+values[w]+'.';
   }else{
    if(line[peer]!=='I'){
     invalidations++;
     if(line[peer]==='M'){transfers++;msg='The peer forwards the whole dirty line. Memory stays unchanged.'}
     else msg='Invalidate the peer before modifying the line.';
     line[peer]='I';
    }else msg=line[c]==='M'?'Already modified. No other core needs to respond.':'Take exclusive write permission.';
    values[w]++;line[c]='M';
   }
   snap(op,msg);
  }
  return frames;
 },
 draw({op,msg,states,mem,values,layout,invalidations,transfers}){
  return states.map((pair,i)=>`<div class="coherence"><b>Line ${i}</b>${pair.map((s,c)=>`<div class="permission ${s}"><small>Core ${c?'B':'A'}</small><b>${s}</b> ${s==='I'?'—':states.length===2?values[i]:values.join(' · ')}</div>`).join('')}</div>`).join('')+
   cells('Words',[[values[0],'latest x','hot'],[values[1],layout==='same'?'unused y':'latest y','hot'],[mem[0],'RAM x'],[mem[1],'RAM y']])+
   insight(op,msg)+`<small>${invalidations} invalidations · ${transfers} dirty forwards to a writer</small>`;
 }
};

