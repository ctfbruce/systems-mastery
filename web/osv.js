'use strict';

// Only fetch the catalogue on pages with an entry point. A missing local pack
// must leave the lecture, editor and reading position unchanged.
const osVisuals=(()=>{
 const topics=window.osvLibrary?.topics||{};
 const samples={
  'scheduling-basics':'cpu','fcfs-sjf-srtf':'cpu','round-robin-priority':'cpu',
  'deadlock-conditions':'bank','deadlock-prevention':'bank','deadlock-detection':'bank',
  'page-replacement':'memory'
 };
 let request,lessons=[],labs=false;
 function load(key){
  if(key&&!topics[key])return;
  return request??=api('osv').then(pack=>{
   if(pack.available&&Array.isArray(pack.lessons))lessons=pack.lessons;
   labs=pack.labs===true;
  }).catch(()=>{});
 }
 function shelf(){
  if(!lessons.length)return '';
  return `<button class="primary" data-action="osAnimations" aria-haspopup="dialog">
   ${icon('play')}${lessons.length} OS animations</button>`;
 }
 function related(key){
  return (topics[key]||[]).map(({id,step})=>({lesson:lessons.find(l=>l.id===id),step}))
    .filter(({lesson,step})=>lesson?.steps[step-1]);
 }
 async function attach(heading,key,fallback){
  if(!topics[key])key=fallback;
  if(!heading||!topics[key])return;
  if(!lessons.length)await load(key);
  const matches=related(key);
  if(!heading.isConnected||!matches.length)return;
  const [{lesson,step}]=matches;
  heading.insertAdjacentHTML('afterend',`<button class="osvWatch" data-action="osAnimations/${esc(key)}" aria-haspopup="dialog">
   <span class="osvPlay">${icon('play',17)}</span>
   <span><strong>Watch ${esc(lesson.title)}</strong><small>Step ${step} · ${esc(lesson.steps[step-1])}</small></span>
   ${matches.length>1?`<span class="osvCount">+${matches.length-1} more</span>`:''}
   ${icon('right')}</button>`);
 }
 function options(){
  const chapters=new Map();
  for(const l of lessons){
   if(!chapters.has(l.chapter))chapters.set(l.chapter,[]);
   chapters.get(l.chapter).push(`<option value="${esc(l.id)}">${esc(l.title)}</option>`);
  }
  return [...chapters].map(([chapter,items])=>`<optgroup label="${esc(chapter)}">${items.join('')}</optgroup>`).join('');
 }
 actionHandlers.osAnimations=key=>{
  const matches=related(key);
  show('OS Visualized',`<div class="osvBrowser"><div id="osvStage"></div>
   ${matches.length?`<div id="osvRelated" role="group" aria-label="Animations for ${esc(key)}">
   <strong>For ${esc(key)}</strong>
   ${matches.map(({lesson})=>`<button>${esc(lesson.title)}</button>`).join('')}</div>`:''}
   </div>`);
  const title=$('#dtitle');
  title.innerHTML=`<a target="_blank" rel="noopener noreferrer" title="Original lesson on OS Visualized">OS Visualized ${icon('arrow',16)}</a>`;
  title.insertAdjacentHTML('afterend',`<div class="osvPicker">
    <button class="round" id="osvPrev" aria-label="Previous animation">${icon('right')}</button>
    <select id="osvPick" aria-label="All OS animations">${options()}</select>
    <button class="round" id="osvNext" aria-label="Next animation">${icon('right')}</button>
    <button id="osvLab" hidden>Try lab</button></div>`);
  const lab=$('#osvLab');
  const stage=$('#osvStage'),pick=$('#osvPick'),prev=$('#osvPrev'),next=$('#osvNext'),links=$$('#osvRelated button');
  function open(lesson,step=1){
   pick.value=lesson.id;
   prev.disabled=pick.selectedIndex===0;
   next.disabled=pick.selectedIndex===pick.length-1;
   const slug=encodeURIComponent(lesson.id);
   title.querySelector('a').href='https://os-visualized.com/'+slug;
   links.forEach((b,i)=>b.setAttribute('aria-pressed',matches[i].lesson===lesson));
   // Replace the iframe only on an explicit change, keeping navigation out of
   // browser history and leaving the lesson and any draft untouched.
   const frame=document.createElement('iframe');
   frame.id='osvFrame';
   frame.title=lesson.title+' animation';
   frame.setAttribute('sandbox','allow-scripts');
   frame.src=`/osv/player.html#/${slug}/${step}`;
   stage.replaceChildren(frame);
   const kind=labs&&samples[lesson.id];
   lab.hidden=!kind;
   lab.textContent='Try lab';
   // Keep the animation mounted so returning from a lab preserves its step.
   lab.onclick=()=>{
    if(!kind)return;
    if(frame.hidden){
     stage.lastElementChild.remove();
     frame.hidden=false;
     lab.textContent='Try lab';
     return;
    }
    const sample=document.createElement('iframe');
    sample.id='osvLabFrame';
    sample.title=lesson.title+' sample lab';
    sample.setAttribute('sandbox','allow-scripts');
    sample.src='/osv/lab.html#'+kind;
    frame.hidden=true;
    stage.append(sample);
    lab.textContent='Back to steps';
   };
  }
  links.forEach((b,i)=>b.onclick=()=>open(matches[i].lesson,matches[i].step));
  function choose(offset){
   const option=pick.options[pick.selectedIndex+offset];
   if(option)open(lessons.find(l=>l.id===option.value));
  }
  pick.onchange=()=>choose(0);
  prev.onclick=()=>choose(-1);
  next.onclick=()=>choose(1);
  // Escape pressed inside the sandbox cannot bubble to the parent dialog.
  function closeFromPlayer(event){
   if(event.origin==='null'&&event.data==='osv:close'&&event.source===stage.lastElementChild?.contentWindow)dismiss();
  }
  window.addEventListener('message',closeFromPlayer);
  dialog.addEventListener('close',()=>{
   window.removeEventListener('message',closeFromPlayer);
   stage.replaceChildren();
  },{once:true});
  open(matches[0]?.lesson??lessons[0],matches[0]?.step);
 };
 return {load,shelf,attach};
})();
