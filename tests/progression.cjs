// Real local submissions exercise the handoff from the guided editor to Linux.
const {chromium}=require('playwright');
const {spawn}=require('node:child_process');
const {createInterface}=require('node:readline');
const {mkdtempSync,rmSync}=require('node:fs');
const path=require('node:path'),os=require('node:os'),assert=require('node:assert/strict');
const home=mkdtempSync(path.join(os.tmpdir(),'mastery-map-'));
const script=`from server import make_server
from training import CATALOGUE
from progression import lesson_ids, paired_id
import json, os
with make_server(0) as http:
    assert str(http.course.home)==os.environ['MASTERY_HOME']
    steps = ['step-c101-1', 'step-c101-6', 'build-c101', 'step-k101-5',
             'step-c102-6', 'bridge-c102-marks', 'build-c102', 'step-k102-5']
    solutions = {key:CATALOGUE[key]['solution'] for key in steps}
    for topic in ('L101', 'A115'):
        for key in lesson_ids()[topic]:
            solutions[key] = CATALOGUE[paired_id(key)]['solution']
    print(json.dumps([http.server_port,steps,solutions]),flush=True)
    http.serve_forever()`;
const child=spawn('python3',['-B','-u','-c',script],{cwd:path.resolve(__dirname,'..'),
 env:{...process.env,MASTERY_HOME:home,MASTERY_INTERVIEW_PROVIDER:'test'},stdio:['ignore','pipe','inherit']});
let browser,p;
(async()=>{
 const [port,steps,solutions]=await new Promise((resolve,reject)=>{
  createInterface({input:child.stdout}).once('line',line=>resolve(JSON.parse(line)));
  child.once('exit',status=>reject(Error('Server exited · '+status)));
 });
 const base='http://127.0.0.1:'+port+'/';
 browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH});
 p=await browser.newPage({viewport:{width:1366,height:910}});
 p.setDefaultTimeout(7500);
 const errors=[];
 p.on('pageerror',e=>errors.push(e.message));
 p.on('response',r=>{if(!r.ok())errors.push(r.status()+' '+r.url())});
 const wait=q=>p.waitForSelector(q);
 const go=async target=>{await p.goto(base+'#'+target)};
 const shot=async name=>{if(process.env.SM_SHOTS)await p.screenshot({path:path.join(process.env.SM_SHOTS,'map-'+name+'.png')})};
 const fit=async()=>assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true,p.url());
 const href=async q=>p.getAttribute(q,'href');
 const api=async route=>(await p.request.get(base+'api/'+route)).json();
 const frame=p.frameLocator('.mapFrame');
 const hasLesson=async()=>{
  for(const q of ['#lessonTheory p','#lessonExercise','#code'])await wait(q);
  await fit();
 };
 const checkMap=async(skill,route)=>{
  await frame.locator('.hub .nextName[data-nav="'+skill+'"]').waitFor();
  assert.equal(await frame.locator('.hub a.primary').getAttribute('href'),'/#'+route);
  const star=frame.locator('.mini .dot.next');
  assert.equal(await star.count(),1);
  assert.equal(await star.getAttribute('data-nav'),skill);
  assert.match(await star.getAttribute('aria-label'),/Recommended next/);
  assert.equal(await p.locator('a[href^="#path"]').count(),0);
  await fit();
 };
 await go('today');await p.click('nav a[href="#map"]');
 await checkMap('C101.1','steps/step-c101-1');await shot('start');
 const cpu=await api('cpu');
 if(cpu.available){
  await frame.locator('#cpuPath .dot').first().waitFor();
  assert.equal(await frame.locator('#cpuPath .dot').count(),cpu.levels.length);
  assert.deepEqual(await frame.locator('#cpuPath .dot').evaluateAll(links=>links.map(a=>a.getAttribute('href'))),
                   cpu.levels.map(l=>'/#cpu/'+l.first.target));
  await frame.locator('#cpuPath .cap').click();
  await wait('.cpuOutline');
  assert.equal(await p.getAttribute('#navigation [aria-current]','href'),'#cpu');
  await go('map');await checkMap('C101.1','steps/step-c101-1');
 }
 await frame.locator('nav .cpuNav').click();await p.waitForURL('**/#cpu');await wait('h1');
 assert.equal(await p.getAttribute('#navigation [aria-current]','href'),'#cpu');
 await go('map');await checkMap('C101.1','steps/step-c101-1');
 // The starred bubble opens its lecture. The lesson's name opens the lesson.
 assert.equal(await frame.locator('.hub a.nextName').getAttribute('href'),'/#steps/step-c101-1');
 await frame.locator('.mini .dot.next').click();await p.waitForURL('**/#lecture/C101');await wait('#articleBody');
 await go('map');await checkMap('C101.1','steps/step-c101-1');
 assert.equal(await frame.locator('#due').isVisible(),false);
 await frame.locator('nav [data-nav="C"]').click();
 await frame.locator('.skill.recommended[data-nav="C101.1"] .nextStar').waitFor();
 await frame.locator('.brand[href="/#library"]').click();await wait('#findLectures');
 await go('path/C119');await frame.locator('.miniline.here .titlebtn[data-nav="C119"]').click();
 assert.deepEqual(await frame.locator('#modal .chip').evaluateAll(list=>list.map(b=>b.dataset.nav)),['C109','C112']);
 await frame.locator('#modal [data-open="C119"]').click();
 await wait('#articleBody');
 await p.click('.contents a[href="#map/C119"]');
 await frame.locator('.miniline.here .titlebtn[data-nav="C119"]').waitFor();
 assert.equal(await frame.locator('#modal[open]').count(),0);
 // The learner already chose to continue, so the notice stays away for this visit.
 await frame.locator('.miniline.here .titlebtn').click();await p.waitForURL('**/#lecture/C119');
 assert.equal((await api('state')).attempts,0);
 await go('path');await p.waitForURL('**/#map');await checkMap('C101.1','steps/step-c101-1');
 await frame.locator('.hub a.primary').click();await hasLesson();
 for(const key of steps){
  if(!p.url().endsWith('#steps/'+key))await go('steps/'+key);
  await p.waitForFunction(k=>document.querySelector('.stepPips [aria-current]')?.hash==='#steps/'+k&&!!document.querySelector('#code')?.oninput,key);
  await p.fill('#code',solutions[key]);await p.click('[data-action="stepCheck"]');await wait('#output .good');
  if(key==='step-c101-1'){
   await p.click('.stepTrail a[href="#map"]');await checkMap('C101.3','steps/step-c101-2');
   // The passed step fills in its own bubble.
   await frame.locator('.mini .dot.done[data-nav="C101.1"]').waitFor();
   assert.equal(await frame.locator('.mini .dot.done').count(),1);
  }
  if(key==='step-c101-6'){
   await wait('#output a[href="#studio/bench-c101"]');
   await p.locator('#output summary').filter({hasText:'Test your understanding'}).click();
   assert.match(await p.innerText('#output'),/two tasks arrive/);
   await p.click('.stepTrail a[href="#map"]');await checkMap('C101.4','steps/build-c101');
   await frame.locator('.hub a.primary').click();await hasLesson();
   assert.equal(await p.inputValue('#code'),'');
  }
  if(key==='build-c101'){
   assert.match(await p.innerText('#output'),/blind attempt/);
   await p.click('.stepTrail a[href="#map"]');await checkMap('L105.7','steps/step-k101-1');
   await frame.locator('.hub .nextName').click();
   await hasLesson();
  }
  if(key==='step-c102-6'){
   assert.equal(await href('.nextAction .primary'),'#steps/bridge-c102-marks');
   await p.click('.stepTrail a[href="#map"]');await checkMap('C102.5','steps/bridge-c102-marks');
   await frame.locator('.hub a.primary').click();await hasLesson();
  }
  if(key==='bridge-c102-marks'){
   assert.equal(await href('.nextAction .primary'),'#steps/build-c102');
   await p.reload();await p.click('.nextAction .primary[href="#steps/build-c102"]');
  }
 }
 assert.equal(await href('.nextAction .primary'),'#lesson/L101');
 await p.reload();await wait('.nextAction .primary[href="#lesson/L101"]');
 await p.click('.nextAction .primary');await hasLesson();
 await p.click('.lessonChapter summary');await wait('.lessonChapter .chapter h2');
 await p.click('.lessonChapter>summary');
 await p.fill('#code','# edit before leaving');
 await p.click('nav [href="#today"]');await wait('.courseActions .cta[href="#lesson/L101"]');
 await p.click('.courseActions a[href="#map"]');await checkMap('L101.3','lesson/L101');
 await frame.locator('.hub a.primary').click();await hasLesson();
 assert.equal(await p.inputValue('#code'),'# edit before leaving');
 await p.fill('#code',solutions.L101);await p.click('[data-action="submit"]');
 await p.click('#output a[href="#map"]');await checkMap('H102.5','lesson/H102');
 await go('lesson/L101');await wait('#output [data-action="retryLesson"]');
 await p.click('[data-action="retryLesson"]');await wait('[data-action="submit"]');await hasLesson();
 assert.notEqual(await p.inputValue('#code'),solutions.L101);
 // A skipped-ahead chapter has two preparatory labs, a primary check and an integration lab.
 const sequence=(await api('lecture/A115')).activities.map(a=>a.id);
 assert.deepEqual(sequence,['bridge-a115-fares','bridge-a115-rebates','A115','bridge-a115-capacity']);
 const coverage=(await api('plan')).path.count;
 await go('lesson/'+sequence[0]);
 for(const [i,key] of sequence.entries()){
  const current='.labSequence [aria-current="step"][href="#lesson/'+key+'"]';
  await wait(current);await hasLesson();
  assert.deepEqual(await p.locator('.labSequence a').evaluateAll(links=>links.map(a=>a.hash)),
                   sequence.map(k=>'#lesson/'+k));
  await p.fill('#code',solutions[key]);await p.click('[data-action="submit"]');
  const next='#output a.primary[href="#lesson/'+(sequence[i+1]||'H102')+'"]';
  await wait(next);
  const plan=(await api('plan')).path;
  assert.equal(plan.count,coverage+Number(i===sequence.length-1));
  assert.equal(plan.next.id,'H102');
  if(key==='A115'){await p.reload();await wait(current);await wait(next)}
  if(sequence[i+1])await p.click(next);
 }
 await p.setViewportSize({width:360,height:820});
 await go('map');await checkMap('H102.5','lesson/H102');await shot('mobile');
 await frame.locator('.hub .nextName .nextStar').waitFor();
 await frame.locator('nav [data-nav="H"]').click();
 await frame.locator('.skill.recommended[data-nav="H102.5"] .nextStar').waitFor();
 // A101 builds on C102, which is complete by now. Its lecture opens without a notice.
 await go('map/A101');await frame.locator('.topic.here>button[data-nav="A101"]').click();
 // A101 has no embedded box, so one link under the reading leads to its lesson.
 await wait('.gradedIntro a[href="#lesson/A101"]');
 assert.equal(await p.locator('.contents a[href^="#lesson/"]').count(),1);
 await p.click('.gradedIntro a[href="#lesson/A101"]');
 await hasLesson();
 if(process.env.SM_ALL_LESSONS){
  const topics=Object.keys((await api('library')).items).filter(id=>/^[AHL]/.test(id));
  assert.equal(topics.length,94);
  let checked=0;
  for(const id of topics){
   const {activities}=await api('lecture/'+id);
   assert.ok(activities.some(a=>a.id===id));
   for(const activity of activities){
    await go('lesson/'+activity.id);
    await wait('.studybar a[href="#lecture/'+id+'"]');
    if(activities.length>1)await wait('.labSequence [aria-current="step"][href="#lesson/'+activity.id+'"]');
    await hasLesson();
    assert.equal(await p.innerText('#lessonHead h1'),activity.title);
    assert.ok((await p.innerText('#lessonTheory')).length>75,activity.id);
    await p.click('.lessonChapter>summary');await wait('.lessonChapter .chapter h1');
    await fit();checked++;
   }
  }
  console.log('PASS',checked,'paired lessons across all 94 chapters with expanded theory at phone width');
 }
 assert.deepEqual(errors,[]);
 console.log('PASS skill map recommendation, bookmarks, lecture links, prerequisite notices, graded progress, guided to shell handoff and drafts, desktop and mobile');
})().catch(async e=>{
 console.error(e,p?.url());
 if(p)console.error((await p.innerText('body')).slice(0,800));
 process.exitCode=1;
}).finally(async()=>{await browser?.close();child.kill();rmSync(home,{recursive:true,force:true})});
