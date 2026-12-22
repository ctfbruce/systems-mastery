// Real local submissions exercise the handoff from the guided editor to Linux.
const {chromium}=require('playwright');
const {spawn}=require('node:child_process');
const {createInterface}=require('node:readline');
const {mkdtempSync,rmSync}=require('node:fs');
const path=require('node:path'),os=require('node:os'),assert=require('node:assert/strict');
const home=mkdtempSync(path.join(os.tmpdir(),'mastery-map-'));
const script=`from server import make_server
from training import CATALOGUE
import json, os
with make_server(0) as http:
    assert str(http.course.home)==os.environ['MASTERY_HOME']
    print(json.dumps([http.server_port,{k:t['solution'] for k,t in CATALOGUE.items()
         if k in ('step-c101-1','step-c101-6','build-c101','step-k101-5','step-c102-6','build-c102','step-k102-5','two-words')}]),flush=True)
    http.serve_forever()`;
const child=spawn('python3',['-B','-u','-c',script],{cwd:path.resolve(__dirname,'..'),
 env:{...process.env,MASTERY_HOME:home,MASTERY_INTERVIEW_PROVIDER:'test'},stdio:['ignore','pipe','inherit']});
let browser,p;
(async()=>{
 const [port,solutions]=await new Promise((resolve,reject)=>{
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
 await frame.locator('.mini .dot.next').click();
 await frame.locator('#modal .open a.nextLesson[href="/#steps/step-c101-1"]').waitFor();
 await frame.locator('#modal [data-close]').click();
 await frame.locator('nav [data-nav="C"]').click();
 await frame.locator('.skill.recommended[data-nav="C101.1"] .nextStar').waitFor();
 await frame.locator('.brand[href="/#library"]').click();await wait('#findLectures');
 await go('path/C119');await frame.locator('#modal .topicLinks a[href="/#lecture/C119"]').click();
 await wait('#articleBody');
 await p.click('.contents a[href="#map/C119"]');
 await frame.locator('#modal .topicLinks').waitFor();
 assert.equal((await api('state')).attempts,0);
 await go('path');await p.waitForURL('**/#map');await checkMap('C101.1','steps/step-c101-1');
 await frame.locator('.hub a.primary').click();await hasLesson();
 for(const key of ['step-c101-1','step-c101-6','build-c101','step-k101-5','step-c102-6','build-c102','step-k102-5']){
  if(key!=='step-c101-1')await go('steps/'+key);
  await p.waitForFunction(k=>document.querySelector('.stepPips [aria-current]')?.hash==='#steps/'+k&&!!document.querySelector('#code')?.oninput,key);
  await p.fill('#code',solutions[key]);await p.click('[data-action="stepCheck"]');await wait('#output .good');
  if(key==='step-c101-1'){
   await p.click('.stepTrail a[href="#map"]');await checkMap('C101.3','steps/step-c101-2');
   await frame.locator('.dot.next').click();
   await frame.locator('#modal .open [data-mark="yes"]').click();
   await frame.locator('.dot.next.done b').first().waitFor();
   await frame.locator('#modal [data-close]').click();
   await checkMap('C101.3','steps/step-c101-2');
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
   await frame.locator('#modal .open a.nextLesson[href="/#steps/step-k101-1"]').click();
   await hasLesson();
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
 await p.fill('#code',solutions['two-words']);await p.click('[data-action="submit"]');
 await p.click('#output a[href="#map"]');await checkMap('H102.5','lesson/H102');
 await go('lesson/L101');await wait('#output [data-action="retryLesson"]');
 await p.click('[data-action="retryLesson"]');await wait('[data-action="submit"]');await hasLesson();
 assert.notEqual(await p.inputValue('#code'),solutions['two-words']);
 await p.setViewportSize({width:360,height:820});
 await go('map');await checkMap('H102.5','lesson/H102');await shot('mobile');
 await frame.locator('.hub .nextName .nextStar').waitFor();
 await frame.locator('nav [data-nav="H"]').click();
 await frame.locator('.skill.recommended[data-nav="H102.5"] .nextStar').waitFor();
 await go('map/A101');await frame.locator('#modal a[href="/#lesson/A101"]').click();
 await hasLesson();
 if(process.env.SM_ALL_LESSONS){
  const topics=Object.keys((await api('library')).items).filter(id=>/^[AHL]/.test(id));
  assert.equal(topics.length,94);
  for(const id of topics){
   await go('lesson/'+id);
   await wait('.studybar a[href="#lecture/'+id+'"]');await hasLesson();
   assert.ok((await p.innerText('#lessonTheory')).length>75,id);
   await p.click('.lessonChapter>summary');await wait('.lessonChapter .chapter h1');
   await fit();
  }
  console.log('PASS all 94 paired chapter lessons with expanded theory at phone width');
 }
 assert.deepEqual(errors,[]);
 console.log('PASS skill map recommendation, bookmarks, self-ratings, graded progress, guided to shell handoff and drafts, desktop and mobile');
})().catch(async e=>{
 console.error(e,p?.url());
 if(p)console.error((await p.innerText('body')).slice(0,800));
 process.exitCode=1;
}).finally(async()=>{await browser?.close();child.kill();rmSync(home,{recursive:true,force:true})});
