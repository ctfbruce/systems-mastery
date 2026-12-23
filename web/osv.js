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
 // Use the same sandbox for the lesson illustration and the full catalogue.
 function frameFor(id,title,url){
  const frame=document.createElement('iframe');
  frame.id=id;
  frame.title=title;
  frame.setAttribute('sandbox','allow-scripts');
  frame.src=url;
  return frame;
 }
 function play(stage,lab,lesson,step,topic){
  const mode=topic?'?inline='+encodeURIComponent(topic):'';
  const frame=frameFor('osvFrame',lesson.title+' animation',
   `/osv/player.html${mode}#/${encodeURIComponent(lesson.id)}/${step}`);
  stage.replaceChildren(frame);
  const kind=labs&&samples[lesson.id];
  lab.hidden=!kind;
  lab.textContent='Try lab';
  lab.onclick=()=>{
   if(!kind)return;
   // Keep the diagram mounted at its current step while experimenting.
   if(frame.hidden){
    stage.lastElementChild.remove();
    frame.hidden=false;
    lab.textContent='Try lab';
   }else{
    frame.hidden=true;
    stage.append(frameFor('osvLabFrame',lesson.title+' sample lab','/osv/lab.html'+(topic?'?inline':'')+'#'+kind));
    lab.textContent='Back to steps';
   }
  };
 }
 // The sandbox has an opaque origin. Only accept changes from the current
 // visible frame, never from another page or an earlier lesson.
 window.addEventListener('message',event=>{
  if(event.origin!=='null')return;
  const frame=$('#osvStage iframe:not([hidden])');
  if(!frame||event.source!==frame.contentWindow)return;
  const inline=frame.closest('.osvIntuition');
  if(event.data==='osv:close'){
   if(!inline)dismiss();
   else if(frame.id==='osvLabFrame')inline.querySelector('#osvLab').click();
   return;
  }
  if(inline&&event.data?.type==='osv:height'){
   const height=event.data.height;
   if(!Number.isInteger(height)||height<=0||height>12000)return;
   // At the foot of a lesson a shorter step would shrink the page and slide the
   // controls from under the pointer. Keep the room the tallest step needed.
   if('foot' in inline.dataset){
    const room=Math.max(+inline.dataset.room||0,height);
    inline.dataset.room=room;
    inline.style.marginBottom=22+room-height+'px';
   }
   frame.style.height=height+'px';
  }
 });
 // A lesson page starts closed and loads the player on first use.
 async function attach(heading,key,fallback,{closed=false,label='Intuition'}={}){
  if(!topics[key])key=fallback;
  if(!heading||!topics[key])return;
  if(!lessons.length)await load(key);
  const matches=related(key);
  if(!heading.isConnected||!matches.length)return;
  const panel=document.createElement('section');
  panel.className='osvIntuition';
  panel.dataset.topic=key;
  panel.setAttribute('aria-label',label);
  if(closed)panel.dataset.foot='';
  const choice=matches.length===1?`<span class="osvName">${esc(matches[0].lesson.title)}</span>`:
   `<select id="osvTopics" aria-label="Animations for ${esc(key)}">
     ${matches.map(({lesson})=>`<option value="${esc(lesson.id)}">${esc(lesson.title)}</option>`).join('')}
    </select>`;
  panel.innerHTML=`<div class="osvIntro">
   <button class="osvToggle" aria-expanded="true" aria-controls="osvStage" type="button">
    ${icon('key',17)} ${esc(label)} ${icon('right',15)}
   </button>
   ${choice}
   <button id="osvLab" type="button" hidden>Try lab</button>
   </div><div id="osvStage"></div>`;
  heading.after(panel);
  const stage=panel.querySelector('#osvStage'),lab=panel.querySelector('#osvLab');
  const toggle=panel.querySelector('.osvToggle'),select=panel.querySelector('select');
  function reveal(open){
   toggle.setAttribute('aria-expanded',String(open));
   stage.hidden=!open;
  }
  toggle.onclick=()=>stage.childElementCount?reveal(stage.hidden):choose();
  function choose(){
   const {lesson,step}=matches[select?.selectedIndex??0];
   reveal(true);
   play(stage,lab,lesson,step,key);
  }
  if(select)select.onchange=choose;
  if(closed)reveal(false);
  else choose();
 }
 function options(){
  const chapters=new Map();
  for(const l of lessons){
   if(!chapters.has(l.chapter))chapters.set(l.chapter,[]);
   chapters.get(l.chapter).push(`<option value="${esc(l.id)}">${esc(l.title)}</option>`);
  }
  return [...chapters].map(([chapter,items])=>`<optgroup label="${esc(chapter)}">${items.join('')}</optgroup>`).join('');
 }
 actionHandlers.osAnimations=()=>{
  show('OS Visualized','<div class="osvBrowser"><div id="osvStage"></div></div>');
  const title=$('#dtitle');
  title.innerHTML=`<a target="_blank" rel="noopener noreferrer" title="Original lesson on OS Visualized">OS Visualized ${icon('arrow',16)}</a>`;
  title.insertAdjacentHTML('afterend',`<div class="osvPicker">
    <button class="round" id="osvPrev" aria-label="Previous animation">${icon('right')}</button>
    <select id="osvPick" aria-label="All OS animations">${options()}</select>
    <button class="round" id="osvNext" aria-label="Next animation">${icon('right')}</button>
    <button id="osvLab" hidden>Try lab</button></div>`);
  const lab=$('#osvLab');
  const stage=$('#osvStage'),pick=$('#osvPick'),prev=$('#osvPrev'),next=$('#osvNext');
  function open(lesson){
   pick.value=lesson.id;
   prev.disabled=pick.selectedIndex===0;
   next.disabled=pick.selectedIndex===pick.length-1;
   const slug=encodeURIComponent(lesson.id);
   title.querySelector('a').href='https://os-visualized.com/'+slug;
   play(stage,lab,lesson,1);
  }
  function choose(offset){
   const option=pick.options[pick.selectedIndex+offset];
   if(option)open(lessons.find(l=>l.id===option.value));
  }
  pick.onchange=()=>choose(0);
  prev.onclick=()=>choose(-1);
  next.onclick=()=>choose(1);
  dialog.addEventListener('close',()=>{
   // Remove the shelf controls too. A subsequent lesson owns its own controls.
   if(dialog.contains(stage))dialog.replaceChildren();
  },{once:true});
  open(lessons[0]);
 };
 return {load,shelf,attach};
})();
