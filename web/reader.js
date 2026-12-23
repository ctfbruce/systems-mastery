'use strict';
let library,article,chapter,readPending,readingDirty=false,readTimer,readTick,readSeconds=0;
const lectureLink=k=>link((library.items[k]?'lecture/':'map/')+k,esc(k),'skillLink');
pageHandlers.library=async()=>{
 [library]=await Promise.all([api('library'),osVisuals.load()]);
 const keys=Object.keys(library.items);
 const last=keys.filter(k=>library.items[k].reading).sort((a,b)=>library.items[b].reading.updated.localeCompare(library.items[a].reading.updated));
 return `<div class="shell"><div class="pageHead"><div>${group('Skill map · '+keys.length+' lectures')}<h1>Lecture shelf</h1>
 <p>Stop at a prediction. Test it. Keep the first surprise in your notes.</p></div><div class="actions">${osVisuals.shelf()}${link('map','Skill map '+icon('map'))}</div></div>
 <div class="pilots">${['A119','L106','H116'].filter(k=>library.items[k]).map(k=>`<a class="panel" href="#discover/${k}">${group(k+' · Interactive')}<h3>${esc(library.items[k].title)}</h3><span class="subtle">Try first ${icon('arrow')}</span></a>`).join('')}</div>
 ${last.length?`<div class="rowHeading"><h2>Continue reading</h2></div>${last.slice(0,3).map(k=>libraryRow(k)).join('')}`:''}
 <div class="rowHeading"><h2>All lectures</h2><input type="search" id="findLectures" placeholder="Find a lecture" aria-label="Search lectures"></div>
 <div id="shelfList"></div></div>`;
};
function libraryRow(k){
 const l=library.items[k];
 return `<div class="bookChoice"><a href="#lecture/${k}" class="item"><span class="skillLink">${k}</span><span class="grow">${esc(l.title)}<small>${esc(l.topic)}${l.reading?.marks?.length?' · '+l.reading.marks.length+' bookmarks':''}</small></span>${icon('right')}</a>${link('discover/'+k,'Try first','subtle')}</div>`;
}
mounts.library=()=>{
 const search=$('#findLectures');
 function fill(){
  const keys=Object.keys(library.items).filter(k=>(k+' '+library.items[k].topic+' '+library.items[k].title).toLowerCase().includes(search.value.toLowerCase()));
  $('#shelfList').innerHTML=Object.keys(library.subjects).map(s=>{
   const list=keys.filter(k=>k[0]===s);
   if(!list.length)return '';
   return `<details class="panel shelfGroup" ${search.value?'open':''}><summary>${esc(library.subjects[s])} · ${list.length}</summary>${list.map(libraryRow).join('')}</details>`;
  }).join('')||'<p>No matching lectures.</p>';
 }
 search.oninput=fill;fill();
};
const markdown=markdownit({
 html:false,linkify:false,
 highlight:(s,l)=>l&&hljs.getLanguage(l)?hljs.highlight(s,{language:l,ignoreIllegals:true}).value:esc(s)
}).disable('image');
function lectureBody(raw){
 // Only the three exact disclosure tokens are allowed through from HTML.
 const sections=raw.split(/^(<details>(?:<summary>.*?<\/summary>)?|<\/details>|<summary>.*?<\/summary>)\s*$/gm);
 const html=sections.map((part,i)=>{
  if(i%2===0)return markdown.render(part);
  return part.replace(/<summary>(.*?)<\/summary>/,(_,title)=>'<summary>'+markdown.renderInline(title)+'</summary>');
 }).join('');
 const body=document.createElement('article');body.innerHTML=html;
 for(const a of body.querySelectorAll('a')){
  const url=a.getAttribute('href');
  const id=url.match(/(?:^|\/)([CHLAS]\d{3})\.md(?:#.*)?$/)?.[1];
  if(/^#steps\/(?:step-[cks]\d{3}-\d+|bridge-[cs]\d{3}-[a-z0-9-]+|build-[cs]\d{3})$/.test(url))continue;
  if(id)a.href='#'+(library.items[id]?'lecture/':'map/')+id;
  else if(/^rounds\/\d{2}\.md$/.test(url))a.href='#studio/contest-a'+url.slice(7,9);
  else if(url==='README.md'||/^(?:examples(?:\/C(?:111|120|122|123))?|checks)\/[\w.-]+$/.test(url)){
   const b=document.createElement('button');b.textContent=a.textContent;b.className='subtle';b.dataset.action='example/'+url.split('/').at(-1);a.replaceWith(b);
  }else if(/^https?:\/\//.test(url)){a.target='_blank';a.rel='noopener noreferrer';a.title='External reference'}
  else a.href=url.includes('syllabi')||url.includes('skill-map')?'#map':'#library';
 }
 for(const t of body.querySelectorAll('table')){
  const box=document.createElement('div');box.className='scrollTable';t.replaceWith(box);box.append(t);
 }
 for(const pre of body.querySelectorAll('pre'))pre.className='hljs';
 return body.innerHTML;
}
function checkBox(q){
 const code=['code','shell'].includes(q.kind);
 return `<section class="inlineCheck" data-id="${q.id}" data-key="${q.key}" data-copy="${q.copy||''}" data-revision="${q.revision||0}">${group((code?'Try it here':'Predict first')+(q.skill?' · '+q.skill:''))}<h3>${esc(q.title)}</h3>
 ${md(q.prompt)}
 ${(q.examples||[]).map(([label,input,output])=>`<details><summary>Example · ${esc(label)}</summary>
 <strong>Input</strong><pre>${esc(input)}</pre><strong>Expected output</strong><pre>${esc(output)}</pre></details>`).join('')}
 ${q.guided?'<small>Guided build · Compare with the lecture after your attempt. This check earns practice credit.</small>':''}
 ${q.prelude?'<details open><summary>Provided interface</summary><pre>'+esc(q.prelude)+'</pre></details>':''}
 ${q.harness?'<details><summary>Test driver</summary><pre>'+esc(q.harness)+'</pre></details>':''}${code?`<textarea class="notes" spellcheck="false" aria-label="Embedded code" rows="7">${esc(q.starter)}</textarea>
 <div class="actions">${button('inlineTest/'+q.id,'Submit code','primary')}${button('fullInline/'+q.id,'Full editor')}<small class="inlineState">${q.copy?'Saved locally':''}</small></div>`:
 q.choices.map((c,i)=>button('inlineTest/'+q.id+'/'+i,inline(c),'btn')).join(' ')}
 <div role="status"></div></section>`;
}
// Name the boxes under the reading. Without a heading they read as part of the last section.
function gradedIntro(book,boxes,route,steps){
 if(book.pilot)return ''; // An interactive lecture places its boxes beside the text they test.
 const many=boxes>1;
 if(boxes)return `<div class="gradedIntro"><h2>Graded exercise${many?'s':''}</h2>
  <p>The app checks ${many?'these':'this'} here. ${many?'They are':'It is'} separate from any project described in the reading.</p></div>`;
 if(steps)return `<div class="gradedIntro"><h2>Guided steps</h2><p>You practise this topic step by step in the app, and every step is checked.</p>
  ${link('steps/'+steps,'Learn step by step '+icon('arrow'),'primary')}</div>`;
 return route?`<div class="gradedIntro"><h2>Graded exercise</h2><p>The app checks one exercise for this lecture. It opens in its own editor.</p>
  ${link(route,'Open the graded exercise '+icon('arrow'),'primary')}</div>`:'';
}
// The reading was written for a terminal of the learner's own. Say up front which parts the app checks.
function pageNote(book,graded,steps){
 const checked=[steps&&'the '+link('steps/'+steps,'guided steps','subtle'),
  book.pilot?'the boxes set inside the reading':graded&&'the graded exercise at the end of this page'].filter(Boolean).join(' and ');
 const guest=/\*\*Guest|\bguest\b/i.test(book.body.split(/\n\s*\n/)[1]||'')||book.body.includes('**Guest');
 return `${checked?'The app checks '+checked+'. ':''}Other tasks in the reading are for your own terminal or notes, and the app does not check them.
  ${guest?'Guest work needs a throwaway Linux virtual machine that you prepare yourself. Without one, work those cases on paper.':''}`;
}
// A Build section is a project. Say where it happens and whether the app checks it.
function placeNotes(body){
 const opening=body.querySelector('h1')?.nextElementSibling,about=document.createElement('p');
 about.className='placeNote page';
 about.innerHTML=article.about;
 (opening?.tagName==='P'?opening:body.querySelector('h1'))?.after(about);
 // A lecture names its guided steps in bold. Link each name to its step.
 for(const name of body.querySelectorAll('strong')){
  const id=article.stepNames?.[name.textContent.trim()];
  if(!id||name.closest('a'))continue;
  const a=document.createElement('a');
  a.href='#steps/'+id;
  name.replaceWith(a);
  a.append(name);
 }
 const build=article.intro.build,step=library.items[article.topic].guided&&build?.startsWith('step-')&&build;
 const box=$('#labs .inlineCheck'),mentionsGuest=text=>/\bguest\b/i.test(text||'');
 // "Guest only." in bold covers the whole lecture. "Guest only for the image lab" covers one part.
 const guestOnly=[...body.querySelectorAll('h1+p strong')].some(s=>/\bguest\b.*only\.$/i.test(s.textContent.trim()));
 for(const h of body.querySelectorAll('h2')){
  if(!/^Build\b/.test(h.textContent)||h.closest('details'))continue;
  let text='';
  for(let e=h.nextElementSibling;e&&e.tagName!=='H2';e=e.nextElementSibling)text+=e.textContent;
  const note=document.createElement('p');
  note.className='placeNote'+(step?' here':'');
  note.innerHTML=step?`You build and check this in the app. ${link('steps/'+step,'Open the project step '+icon('arrow',15),'subtle')}`:
   `${guestOnly||mentionsGuest(text)?'A project for a disposable Linux guest, a throwaway virtual machine on your own computer.':'A project for your own machine.'}
    The app does not run or check it. ${box?button('jumpLab/'+box.dataset.id,'Go to the graded exercise '+icon('arrow',15),'subtle'):''}`;
  h.after(note);
 }
}
pageHandlers.lecture=async k=>{
 [library,article]=await Promise.all([api('library'),api('lecture/'+k),osVisuals.load(k)]);
 const book=article;
 const qs=book.checks.filter(t=>t.kind==='quiz'),code=book.checks.filter(t=>['code','shell'].includes(t.kind));
 const exercise=code.find(t=>t.id===book.intro.build)||code[0];
 const entry=library.items[k].guided;
 // One name and one way in. A paired topic opens its lesson page.
 const elsewhere=exercise?'':library.items[k].paired?'lesson/'+library.items[k].paired:
  book.intro.build?(k[0]==='S'?'steps/':'studio/')+book.intro.build:'';
 book.about=pageNote(book,exercise||!entry&&elsewhere,entry);
 if(entry){
  const unit=(await api('steps')).units.find(u=>u.id===k||u.topic===k&&u.lessons.some(l=>l.id===entry));
  book.stepNames=Object.fromEntries((unit?.lessons||[]).map(l=>[l.title,l.id]));
 }
 return `<div class="shell book"><aside class="contents panel mini">
 ${link('library',icon('back')+' Lecture shelf','subtle')}
 <div class="actions">${link('map/'+k,k+' · Map','skillLink')}${link('practice/'+k,'Practice','subtle')}${link('discover/'+k,'Try before reading','subtle')}</div>
 <div class="actions graded">${exercise?button('jumpLab/'+exercise.id,'Graded exercise'):elsewhere?link(elsewhere,'Graded exercise'):''}</div>
 ${entry?link('steps/'+entry,icon('code')+' Learn step by step','subtle'):''}
 ${book.skillChecks?.length?button('jumpSkills','Skill checks · '+book.skillChecks.length,'subtle'):''}
 ${book.pilot?'<div class="actions">'+button('traceJump','Explore model '+icon('arrow'),'primary')+'</div>':''}
 <div id="outline"></div>
 <details id="bookNotes"><summary>Personal notes</summary><textarea class="notes" id="readingNotes" maxlength="24000" rows="6" placeholder="What changed your mind?">${esc(book.notes)}</textarea>
 ${button('saveNotes','Save notes','subtle')} ${button('copyNotes','Export','subtle')}</details><small id="readState">Saved locally</small>
 </aside>
 <article class="chapter panel reader">${group(k+' · '+book.title)}
 ${k[0]==='S'?'<div class="actions">'+Object.entries(library.items[k].guidedSkills||{}).map(([skill,id])=>link('steps/'+id,skill,'skillLink')).join('')+'</div>':''}
 <div class="actions">${book.requires.length?'Before this '+book.requires.map(lectureLink).join(''):''}</div>
 ${bridgeIntro(book.bridges)}
 ${window.crash?.reading()||''}
 <div id="articleBody">${lectureBody(book.body)}</div>
 <div id="labs">${gradedIntro(book,qs.length+code.length,elsewhere,entry)}${qs.map(checkBox).join('')}${book.pilot?traceBox(book.pilot):''}${code.map(checkBox).join('')}</div>
 ${book.skillChecks?.length?`<section id="skillChecks"><h2>Skill checks</h2>
 <p>Practise one skill at a time. The graded exercise above advances the study plan.</p>
 ${book.skillChecks.map(t=>link('studio/'+t.id,`<span class="skillLink">${esc(t.skill)}</span>
 <span class="grow">${esc(t.title)}<small>${esc(t.type)} · ${t.minutes} min · ${t.scope==='P'?'Partial check':'Direct check'}${t.status?' · '+esc(t.status):''}</small></span>${icon('right',16)}`,'item')).join('')}</section>`:''}
 <div class="actions">${book.related.length?'Continue with '+book.related.map(lectureLink).join(''):''}</div>
 <div class="actions">${button('finishSection','Finish reading','primary')}${link('practice/'+k,'Practise this topic')}</div><div id="endOffer"></div>
 </article></div>`;
};
function tableOfContents(){
 $('#outline').innerHTML=chapter.map((h,i)=>`<div class="outlineRow ${article.section===h.dataset.key?'selected':''}">
 ${button('section/'+i,esc(i?h.textContent:'Introduction'),'toc')}
 <button aria-label="Bookmark section ${i+1}" aria-pressed="${article.marks.includes(h.dataset.key)}" data-action="bookmark/${i}">${article.marks.includes(h.dataset.key)?'★':'☆'}</button></div>`).join('');
}
function readTime(){
 const now=performance.now();
 if(readTick!=null)readSeconds+=Math.min(180,(now-readTick)/1000);
 readTick=document.hidden?null:now;
}
function readChange(){
 readingDirty=true;
 $('#readState').textContent='Saving…';clearTimeout(readTimer);
 readTimer=setTimeout(()=>saveReading().catch(e=>toast(e.message)),600);
}
async function saveReading(){
 clearTimeout(readTimer);
 if(readPending)await readPending;
 if(!readingDirty)return;
 readTime();
 const seconds=Math.floor(readSeconds);
 readingDirty=false;
 readPending=api('reading',{topic:article.topic,section:article.section,notes:$('#readingNotes').value,marks:article.marks,revision:article.revision,seconds});
 try{
  const r=await readPending;article.revision=r.revision;readSeconds-=seconds;
  $('#readState').textContent=readingDirty?'Saving…':'Saved locally';
 }catch(e){
  readingDirty=true;$('#readState').textContent=e.message;throw e;
 }finally{readPending=null}
 if(readingDirty)return saveReading();
}
mounts.lecture=()=>{
 readSeconds=0;readTick=document.hidden?null:performance.now();
 const body=$('#articleBody');
 const lab=$('#labs');
 if(article.pilot){
  const heads=body.querySelectorAll('h2');
  const pos=article.topic==='A119'?5:1;
  if(heads[pos])heads[pos].before(lab);
  const tolls=lab.querySelector('[data-id="toll-crossing"]');
  if(tolls&&heads[6])heads[6].before(tolls);
  const prediction=lab.querySelector('.inlineCheck'),opener=body.querySelector('details');
  if(prediction&&opener&&article.topic!=='H116')opener.before(prediction);
  wireTrace($('.trace'));
 }
 typesetLecture(body);
 placeNotes(body);
 osVisuals.attach(body.querySelector('h1'),article.topic);
 chapter=$$('#articleBody h1,#articleBody h2,#labs .trace h2,#labs .gradedIntro h2').filter(h=>!h.closest('details'));
 chapter.forEach(h=>h.dataset.key=h.textContent.trim().slice(0,300));
 // Retain bookmarks when a numbered lecture or section gets a clearer title.
 function renamed(key){
  const prefix=key?.match(/^[CS]\d{3}(?:\.\d+(?:[–-]\d+)?)? · /)?.[0];
  if(!prefix)return key;
  const matches=chapter.filter(h=>h.dataset.key.startsWith(prefix));
  return matches.length===1?matches[0].dataset.key:key;
 }
 article.section=renamed(article.section);
 article.marks=article.marks.map(renamed);
 const current=chapter.find(h=>h.dataset.key===article.section);
 if(current)current.scrollIntoView();
 else article.section=chapter[0]?.dataset.key||'';
 tableOfContents();readChange();
 $('#readingNotes').oninput=readChange;
 for(const field of $$('.inlineCheck textarea')){
  const box=field.closest('.inlineCheck');
  field.oninput=()=>{
   box.unsaved=true;
   box.querySelector('.inlineState').textContent='Saving…';
   clearTimeout(box.debounce);
   box.debounce=setTimeout(()=>syncInline(box).catch(e=>toast(e.message)),450);
  };
 }
 const track=()=>{
  const h=chapter.filter(h=>h.getBoundingClientRect().top<170).at(-1)||chapter[0];
  if(h&&article.section!==h.dataset.key){article.section=h.dataset.key;tableOfContents();readChange()}
 };
 addEventListener('scroll',track,{passive:true});
 document.addEventListener('visibilitychange',readTime);
 leaveView=async()=>{
  for(const box of $$('.inlineCheck'))if(box.unsaved||box.pending)await syncInline(box);
  readChange();await saveReading();
  removeEventListener('scroll',track);document.removeEventListener('visibilitychange',readTime);
 };
};
async function syncInline(box){
 clearTimeout(box.debounce);
 if(box.pending)await box.pending;
 if(box.dataset.copy&&!box.unsaved)return;
 const label=box.querySelector('.inlineState');
 const state=box.dataset;
 box.pending=(async()=>{
  if(!state.copy)state.copy=(await api('begin',{id:state.id,inline:state.key})).id;
  while(box.unsaved){
   const source=box.querySelector('textarea').value;
   const r=await api('draft',{op:'save',draft:+state.copy,revision:+state.revision,source});
   state.revision=r.revision;
   box.unsaved=box.querySelector('textarea').value!==source;
  }
  if(label)label.textContent='Saved locally';
 })();
 try{await box.pending}
 catch(e){if(label)label.textContent='Unsaved · copy before reloading';throw e}
 finally{box.pending=null}
}
window.addEventListener('beforeunload',e=>{if(readingDirty||readPending||$$('.inlineCheck').some(b=>b.pending||b.unsaved)){e.preventDefault();e.returnValue=true}});
Object.assign(actionHandlers,{
 section:id=>chapter[+id].scrollIntoView(),traceJump:()=>$('.trace').scrollIntoView(),
 jumpLab:id=>$('.inlineCheck[data-id="'+id+'"]').scrollIntoView(),
 jumpSkills:()=>$('#skillChecks h2').scrollIntoView(),
 bookmark:id=>{
  const k=chapter[+id].dataset.key;
  article.marks=article.marks.includes(k)?article.marks.filter(x=>x!==k):[...article.marks,k];
  tableOfContents();readChange();
 },
 saveNotes:async()=>{readChange();await saveReading();toast('Reading position and notes saved.')},
 copyNotes:()=>saveBlob(article.topic+'.md',$('#readingNotes').value),
 example:async id=>{const r=await api('example/'+id);show(id,id==='README.md'?lectureBody(r.body):'<pre>'+esc(r.body)+'</pre>')},
 finishSection:async()=>{readChange();await saveReading();toast('Reading position saved.');$('#endOffer').innerHTML='';await suggest($('#endOffer'))},
 fullInline:async id=>{
  const box=$('.inlineCheck[data-id="'+id+'"]');
  await syncInline(box);
  location.hash='draft/'+box.dataset.copy;
 },
 inlineTest:async(id,action)=>{
  const box=$('.inlineCheck[data-id="'+id+'"]'),target=box.querySelector('[role=status]');
  const code=box.querySelector('textarea');
  if(code)code.readOnly=true;
  let r;
  try{
   await syncInline(box);
   target.textContent='Checking…';
   const draft=+box.dataset.copy;
   r=await api('draft',{op:'submit',draft,revision:+box.dataset.revision,choice:+action.split('/')[2]});
   box.dataset.revision=r.revision;
  }finally{if(code)code.readOnly=false}
  const draft=+box.dataset.copy;
  target.innerHTML=feedback(r.outcome)+(r.done?md(r.explain):'')+link('draft/'+draft,'Open this copy '+icon('arrow'),'subtle');
  window.crash?.react(r.outcome,target);
  if(r.done){
   box.querySelectorAll('button,textarea').forEach(b=>b.disabled=true);
   if(code)target.insertAdjacentHTML('beforeend','<div>'+link('map','Skill map','subtle')+'</div>');
  }
 }
});

function typesetLecture(body){
 for(const el of body.querySelectorAll('p,li,td,th'))renderMathInElement(el,{throwOnError:false,trust:false,maxExpand:500,delimiters:[
  {left:'$$',right:'$$',display:true},{left:'$',right:'$',display:false},{left:'\\(',right:'\\)',display:false},{left:'\\[',right:'\\]',display:true}]});
}
