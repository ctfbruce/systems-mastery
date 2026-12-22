'use strict';

// Crash is presentation only. Never send a draft, write an attempt or ask the
// grader for extra tests to pick a line. The only preference is visibility.
window.crash=(()=>{
 const preference='systems-mastery.hide-crash';
 const menu=$('#crashMenu');
 let hidden=false,bank;
 try{hidden=localStorage.getItem(preference)==='1'}catch{}
 const ready=fetch('/crash/dialogue.json').then(r=>r.ok?r.json():null)
  .then(data=>{bank=data}).catch(()=>{}); // Training also works without the dialogue file.
 const pick=lines=>lines[Math.floor(Math.random()*lines.length)];
 const face=mood=>`<span aria-hidden="true" class="crashFace ${mood}"></span>`;
 const say=(line,mood='')=>`<div class="crashLine" data-mood="${mood}">
  ${face(mood)}<div><b>Crash</b><span>${inline(line)}</span></div></div>`;

 const welcome=[
  'I’m Crash. Go ahead and run it. I’d like to see how wrong I am.',
  'You write the code. I’ll sit here and have strong opinions.',
  'I brought my good glasses. Let’s find out what this thing does.',
  'Tell me what you think it’ll do. Then we’ll ask the machine.',
  'Try the smallest thing that could possibly work. I’m a big fan of going home early.'
 ];
 const advice={
  code:['Make a prediction before you hit Run. You can whisper it if you’re nervous.',
    'Change one thing, then run it. I’d like to know which bit to take credit for.',
    'I usually try the boring input first. It’s embarrassing how often that’s enough.',
    'Go on. I’ve got a theory and I’d rather you disproved it quickly.',
    'Read it once as if somebody else wrote it. You’ll be amazed how picky you get.',
    'I’m your second pair of eyes. Between the two of us we ought to have a good pair.'],
  sv:['Pick one signal and follow it. I can’t watch them all either.',
    'Guess the output before you run it. Then we’ll have something to argue about.',
    'I’ll take one good waveform over ten minutes of waving my hands.',
    'If the simulation surprises you, I want the first place it went wrong.',
    'Give me one input you’re absolutely sure about. We’ll start there.'],
  cpu:['Try one case first. My hair used to be brown before I started waiting for full builds.',
    'The testbench tells you exactly when it looks. That’s the part I always check twice.'],
  practice:['Pick the one you almost know how to do. That’s usually where it gets interesting.',
    'I’m partial to the ones that look easy. That’s where I learn the most about myself.',
    'Let’s see which parts you can still write without peeking.'],
  lecture:['Try the example on paper before you read the answer. That’s how I catch myself nodding along.',
    'If a sentence says “obviously,” give it a minute. Somebody skipped a step.',
    'Find the first bit you disagree with. That’s usually a good place to start.'],
  review:['Let’s find out what stuck. No need to look confident. It’s just us.',
    'Say it out loud before you check. It’s harder to pretend you meant the other one.'],
  interview:['Talk through the bit you’re unsure about. They can’t hear you thinking.',
    'If you need a minute to think, take it. I’ll keep my mouth shut.'],
  map:['Pick something you’d like to build. Work backwards until you hit something you can do today.',
    'Start with the lesson that makes you nosy. We can fill in the gaps on the way.'],
  evolution:['Find something you used to need help with. Try it cold.',
    'Pick an old attempt and explain it to me. I’ve forgotten what half my own code does.'],
  question:['Pick an answer you’d be willing to defend. I’ll be over here.',
    'Talk yourself through it once before you commit.'],
 };
 function intro(page,id){
  if(page==='cpu')return advice.cpu;
  if(page==='steps'&&id==='sv')return advice.sv;
  if(ex&&['steps','draft','lesson','learn'].includes(page)){
   return advice[ex.kind]||(['quiz','response'].includes(ex.kind)?advice.question:welcome);
  }
  const key=({library:'lecture',recognition:'review',session:'interview',history:'evolution'})[page]||page;
  return Object.hasOwn(advice,key)?advice[key]:welcome;
 }

 const compile=[
  'First diagnostic first. The compiler gets a little dramatic after that.',
  'I’d start with the first error. Half the others might be witnesses.',
  'Read the line above the one it’s pointing at. Humor me.',
  'We haven’t run anything yet. Let’s get it to compile first.'
 ];
 const stopped=[
  'That’s the first one that broke. We can leave the rest out of this for now.',
  'I’d run that input by hand. Find the first place you two disagree.',
  'See the input it stopped on? That’s the one I want.',
  'Before you change anything, tell me how it got that answer.',
  'I’m glad we stopped there. I want to see that one again.',
  'Let’s make that failing example as small as we can get away with.',
  'Give me a second. I’m trying to get the same wrong answer you did.',
  'Start with the first difference. The rest might be entirely its fault.',
  'If you can explain that output, you’re most of the way there.',
  'Don’t rewrite it yet. I’m still trying to figure out which one of us is wrong.',
  'That’s as far as we got. Go on, read me the bit you thought was safe.',
  'I would’ve put money on that one working. Small money.',
  'I’m going to shut up for a second and let you look at those two values.',
  'There it is. What’s special about that input?',
  'Well, shit. I liked that idea.',
  'All right. Tell me what you think went in. Then let’s see what actually went in.',
  'At least it breaks here. I used to have to drive to the customer’s house.',
  'Keep that input handy. I want to try it after the fix.',
  'This is where I normally discover I read one word wrong.',
  'We’ve got a way to break it. That’s more than I get in most bug reports.'
 ];
 const yes=['Yeah. That’s it.','I’d have picked that too.','Right. Can you explain why?','Good call.','Exactly. That’s the part people miss.'];
 const no=['Hang on. Talk me through that.','I can see the temptation. Give it another look.',
  'That would’ve been my second choice.','Walk through a small example. I’ll wait.','What would have to be true for that to work?'];

 // The original scripts use twelve tests. Only the mood is scaled. Preserve
 // one pass, one miss, a true tie and a perfect run for their own lines.
 function score(passed,total,sv){
  const ref=bank.total_tests;
  const value=passed===total?ref:passed===0?0:passed===1?1:passed===total-1?ref-1:
   passed*2===total?ref/2:passed*2<total?Math.max(2,Math.floor(ref*passed/total)):
   Math.min(ref-2,Math.ceil(ref*passed/total));
  const band=bank.score_bands.find(b=>b.min_passed<=value&&value<=b.max_passed);
  const pool=band.lines.filter(line=>
   (total===ref||!(/\b(five|six|eleven|twelve|ten percent)\b/i.test(line)))&&
   (total>1||!(/\b(all|every|them|ones|times)\b/i.test(line)))&&
   (!sv||!(/\b(array|function|returned|returning|print)\b/i.test(line))));
  return say(pick(pool),passed===total?'perfect':!passed?'zero':value>=9?'close':'suspect');
 }
 function comment(r){
  if(!r||r.unavailable||r.unverified)return '';
  if(r.status){
   if(r.status==='passed')return say(r.selected?'That case works. I’d check the others before we celebrate.':'Nicely done. I’d keep that version.','perfect');
   return r.status==='failed'?say('Check the first mismatch in the log. That’s where I’d start.','suspect'):'';
  }
  if(r.error){
   if(!/^Compilation failed/.test(r.error))return '';
   if(bank&&/error: (control reaches end of non-void function|no return statement in function returning non-void)/i.test(r.diagnostics))
    return say(pick(bank.bug_hints.missing_return.lines),'suspect');
   return say(pick(compile),'suspect');
  }
  if(typeof r.ok!=='boolean')return '';
  const {passed,total,results}=r;
  if(!Number.isInteger(total)||total<=0||!Number.isInteger(passed)||passed<0||passed>total||!bank)
   return say(pick(r.ok?yes:no),r.ok?'perfect':'suspect');
  // C and shell stop at the first mismatch. HDL counts the full simulation
  // even though the trace and results sent to the page are only an excerpt.
  if(!r.ok&&!r.trace&&results?.length<total)
   return say(pick(stopped),passed?'suspect':'zero');
  return score(passed,total,!!r.trace);
 }
 function react(r,target=$('#output')){
  if(!target)return;
  const text=comment(r);
  if(!text)return;
  const summary=target.querySelector('.cpuResultHead,.good,.bad,.retryHead');
  if(summary)summary.insertAdjacentHTML('afterend',text);
  else target.insertAdjacentHTML('afterbegin',text);
 }

 function mount(page,id){
  const lines=intro(page,id);
  const hero=$('#app .hero');
  if(hero)hero.insertAdjacentHTML('beforeend',`<button class="crashWelcome" data-action="meetCrash">
   <span><b>Crash</b>${esc(pick(lines))}</span><img src="/crash/crash.png" alt="" width="260" height="260"></button>`);
  const pageIntro={practice:'.pageHead',library:'.pageHead',review:'.narrow>h1',interview:'.pageHead',cpu:'.cpuIntro'};
  if(Object.hasOwn(pageIntro,page))
   $(pageIntro[page])?.insertAdjacentHTML('afterend',say(pick(lines)));
  if(ex&&!ex.done&&['steps','draft','learn','lesson'].includes(page)){
   const out=$('#output');
   if(out&&(!out.hasChildNodes()||out.querySelector('.idle')))out.insertAdjacentHTML('afterbegin',say(pick(lines)));
  }
 }
 function settings(){
  return `<div class="crashSettings"><div><b>Crash</b><small>Learning companion · Adult language · This browser</small></div>
    ${button('toggleCrash',hidden?'Show Crash':'Hide Crash')}</div>`;
 }
 function visibility(){
  document.documentElement.classList.toggle('noCrash',hidden);
  menu.hidden=hidden;
 }
 visibility();
 actionHandlers.toggleCrash=()=>{
  hidden=!hidden;
  try{localStorage.setItem(preference,hidden?'1':'0')}catch{}
  visibility();
  if($('#crashPanel')){
   dismiss();toast('Crash hidden. Bring him back in Local profile.');
  }
  else $('.crashSettings button').textContent=hidden?'Show Crash':'Hide Crash';
 };
 actionHandlers.meetCrash=async()=>{
  await ready;
  const [page,id]=path().split('/');
  const lines=intro(page,id);
  const notes=bank&&page!=='session'?bank.bug_hints:{};
  const labels=Object.fromEntries(Object.entries(notes).map(([k,v])=>[k,v.label]));
  show('Crash',`<div id="crashPanel"><div id="crashSays" role="status"></div>
   ${Object.keys(notes).length?`<div class="crashTopics">${picker('crashTopic','Bug notes',{'':'General advice',...labels},'')}</div>`:''}
   <div class="actions"><button class="primary" id="anotherLine">Another take</button>${button('toggleCrash','Hide Crash','subtle')}</div></div>`);
  const topic=$('#crashTopic');
  let current;
  function talk(){
   const note=notes[topic?.value];
   const choices=note?.lines||lines;
   current=pick(choices.filter(line=>line!==current));
   $('#crashSays').innerHTML=say(current,note?'suspect':'')+
    (note?`<p>${inline(note.when)}</p>`:'');
  }
  if(topic)topic.onchange=talk;
  $('#anotherLine').onclick=talk;
  talk();
 };
 return {mount,react,settings,reading:()=>say(pick(advice.lecture))};
})();
