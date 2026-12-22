// Real local submissions exercise the handoff from the guided editor to Linux.
const {chromium}=require('playwright');
const {spawn}=require('node:child_process');
const {createInterface}=require('node:readline');
const {mkdtempSync,rmSync}=require('node:fs');
const path=require('node:path'),os=require('node:os'),assert=require('node:assert/strict');
const home=mkdtempSync(path.join(os.tmpdir(),'mastery-tree-'));
const script=`from server import make_server
from training import CATALOGUE
import json, os
with make_server(0) as http:
    assert str(http.course.home)==os.environ['MASTERY_HOME']
    print(json.dumps([http.server_port,{k:t['solution'] for k,t in CATALOGUE.items()
         if k in ('step-c101-1','step-c101-6','step-k101-5','step-c102-6','step-k102-5','two-words')}]),flush=True)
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
 const shot=async name=>{if(process.env.SM_SHOTS)await p.screenshot({path:path.join(process.env.SM_SHOTS,'tree-'+name+'.png')})};
 const fit=async()=>assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true,p.url());
 const open=k=>wait('#lessonPanel [data-selected="'+k+'"]');
 const level=k=>'.mapPoint[data-level="'+k+'"]';
 const href=async q=>p.getAttribute(q,'href');
 const api=async route=>(await p.request.get(base+'api/'+route)).json();
 const hasLesson=async()=>{
  for(const q of ['#lessonTheory p','#lessonExercise','#code'])await wait(q);
  await fit();
 };
 const search=async q=>{await p.fill('#findLevel',q);await p.press('#findLevel','Enter')};
 await go('today');await p.click('.courseSwitch a[href="#path"]');await open('step-c101-1');
 await shot('start');await fit();
 assert.equal(await p.locator('.lessonNode').count(),372);
 assert.equal(await p.locator('svg [d="undefined"]').count(),0);
 assert.equal(await href('.inspectHead .cta'),'#steps/step-c101-1');
 assert.equal(await p.locator('#lessonWires [data-from="step-c101-1"]').count(),2);
 await p.click(level('step-c101-3')+' .nodeNumber');await open('step-c101-3');
 await p.click('#lessonPanel [data-find="step-c101-1"]');await open('step-c101-1');
 await p.click('#densityDown');
 await p.selectOption('#treeSubject','S');await open('step-s101-1');
 assert.equal(await p.locator('.lessonNode').count(),66);
 await p.click('#findNext');await open('step-c101-1');
 await p.click(level('step-c101-1')+' .lessonNode');await hasLesson();
 await p.click('.stepTrail a[href="#path/step-c101-1"]');await open('step-c101-1');
 await search('54');await open('step-s101-1');
 await search('L137');await open('L137');
 await p.click('[href="#path/to-L137"]');await wait('.treeTop a[href="#path/L137"]');
 for(const k of ['K103','A105','C123'])await wait('.mapPoint[data-unit="'+k+'"] a');
 assert.equal(await p.locator('.mapPoint[data-unit^="P"]').count(),0);
 await shot('goal');await fit();
 await go('path/C119');await open('step-c119-1');
 assert.equal(await p.locator('.mapPoint[data-unit="C119"]').count(),5);
 await p.click('.treeReading a[href="#lecture/C119"]');await wait('#articleBody');
 await p.click('.contents a[href="#path/C119"]');await open('step-c119-1');
 assert.equal((await api('state')).attempts,0);
 for(const key of ['step-c101-1','step-c101-6','step-k101-5','step-c102-6','step-k102-5']){
  await go('steps/'+key);
  await p.waitForFunction(k=>document.querySelector('.stepPips [aria-current]')?.hash==='#steps/'+k&&!!document.querySelector('#code')?.oninput,key);
  await p.fill('#code',solutions[key]);await p.click('[data-action="stepCheck"]');await wait('#output .good');
  if(key==='step-c101-1'){
   await p.click('.stepTrail a[href="#path/step-c101-1"]');await open(key);
   await wait(level(key)+'.passed a');await wait(level('step-c101-2')+'.recommended a');
   assert.equal(await p.getAttribute(level('step-c101-3'),'data-state'),'Ready');
   await shot('passed');
  }
  if(key==='step-c101-6'){
   await wait('#output a[href="#studio/bench-c101"]');
   await p.locator('#output summary').filter({hasText:'Test your understanding'}).click();
   assert.match(await p.innerText('#output'),/two tasks arrive/);
  }
 }
 assert.equal(await href('.nextAction .primary'),'#lesson/L101');
 await p.click('.nextAction .primary');await hasLesson();
 await shot('handoff');
 await p.click('.lessonChapter summary');await wait('.lessonChapter .chapter h2');
 await p.click('.lessonChapter>summary');
 await p.fill('#code','# edit before leaving');
 await p.click('nav [href="#today"]');await wait('.courseActions .cta[href="#lesson/L101"]');
 await p.click('.courseActions a[href="#path/L101"]');await open('L101');
 assert.equal(await href('.inspectHead .cta'),'#lesson/L101');
 await p.click('.inspectHead .cta');await hasLesson();
 assert.equal(await p.inputValue('#code'),'# edit before leaving');
 await p.fill('#code',solutions['two-words']);await p.click('[data-action="submit"]');
 await p.click('#output a[href="#path"]');await open('H102');
 assert.equal((await api('path')).nextLesson,'H102');
 await p.click(level('L101')+' a');await wait('#output [data-action="retryLesson"]');
 await p.click('[data-action="retryLesson"]');await wait('[data-action="submit"]');await hasLesson();
 assert.notEqual(await p.inputValue('#code'),solutions['two-words']);
 await go('path/P040');await open('P040');
 if(await href('.inspectHead .cta')!=='#cpu'){
  await p.click('.inspectHead .cta');
  await p.click('a[href="#path/P040"]');await open('P040');
 }
 await p.setViewportSize({width:360,height:820});
 await go('path/to-P054');await wait('.treeTop a[href="#path/P054"]');await fit();
 await go('path/step-c101-1');await open('step-c101-1');await fit();await shot('mobile');
 await p.selectOption('#treeSubject','A');await open('A101');await fit();
 await p.click(level('A101')+' .lessonNode');await hasLesson();
 if(process.env.SM_ALL_LESSONS){
  const tree=await api('path');
  for(const item of Object.values(tree.lessons).filter(n=>n.route.startsWith('lesson/'))){
   await go(item.route);
   await wait('.studybar a[href="#path/'+item.id+'"]');await hasLesson();
   assert.ok((await p.innerText('#lessonTheory')).length>75,item.id);
   await p.click('.lessonChapter>summary');await wait('.lessonChapter .chapter h1');
   await fit();
  }
  console.log('PASS all 94 paired chapter lessons with expanded theory at phone width');
 }
 assert.deepEqual(errors,[]);
 console.log('PASS lesson nodes, search, prerequisites, guided to shell handoff, drafts, progress and CPU links, desktop and mobile');
})().catch(async e=>{
 console.error(e,p?.url());
 if(p)console.error((await p.innerText('body')).slice(0,800));
 process.exitCode=1;
}).finally(async()=>{await browser?.close();child.kill();rmSync(home,{recursive:true,force:true})});
