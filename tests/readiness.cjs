// UI only. Read the real CPU outline and stub progress without invoking a grader.
const assert=require('node:assert/strict');
const {spawn}=require('node:child_process');
const {mkdtempSync,rmSync}=require('node:fs');
const {createInterface}=require('node:readline');
const path=require('node:path'),os=require('node:os');
const {chromium}=require('playwright');
const home=mkdtempSync(path.join(os.tmpdir(),'mastery-readiness-'));
const script=`from server import make_server
import os
with make_server(0) as http:
    assert str(http.course.home)==os.environ['MASTERY_HOME']
    print(http.server_port,flush=True)
    http.serve_forever()`;
const child=spawn('python3',['-B','-u','-c',script],{cwd:path.resolve(__dirname,'..'),
 env:{...process.env,MASTERY_HOME:home,MASTERY_INTERVIEW_PROVIDER:'test'},stdio:['ignore','pipe','inherit']});
let browser;
(async()=>{
 const port=await new Promise((resolve,reject)=>{
  createInterface({input:child.stdout}).once('line',resolve);
  child.once('exit',status=>reject(Error('Server exited · '+status)));
 });
 const base='http://127.0.0.1:'+port+'/';
 browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH});
 const p=await browser.newPage({viewport:{width:1280,height:830}});
 p.setDefaultTimeout(8000);
 const errors=[];
 p.on('pageerror',e=>errors.push(e.message));
 await p.route('**/api/cpu',async r=>{
  if(r.request().method()!=='GET'){errors.push('Unexpected CPU submission');return r.abort();}
  await r.continue();
 });
 const index=await (await p.request.get(base+'api/cpu')).json();
 if(!index.available){console.log('Skipped · optional CPU course unavailable');return;}
 const plan=await (await p.request.get(base+'api/plan')).json();
 const {cpuPrep,cpuTopics}=plan.path;
 assert.deepEqual(Object.keys(cpuPrep),index.levels.map(l=>l.id));
 const row=i=>p.locator('.cpuLevel[data-level="'+i+'"]');
 const state=async(i,s)=>assert.equal(await row(i).locator('.cpuSignal').textContent(),s,'Level '+i);
 const fit=async()=>assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),p.url());
 const shot=async name=>{
  if(process.env.SM_SHOTS)await p.screenshot({path:path.join(process.env.SM_SHOTS,'cpu-cues-'+name+'.png')});
 };
 await p.goto(base+'#cpu');
 await p.waitForSelector('#cpuSearch');
 assert.equal(await p.locator('.cpuLevel .later').count(),54);
 // Old servers still send the position of the first uncompleted unit.
 const fallback=await p.evaluate(levels=>{
  const {cpuPrep,...old}=data.plan.path;
  data.plan.path=old;
  return Object.fromEntries(levels.map(l=>[l.id,window.cpuReadiness(l,[]).topics.map(t=>t.key)]));
 },index.levels);
 assert.deepEqual(fallback,cpuPrep);
 cpuTopics.S102.covered=cpuTopics.L120.covered=true;
 cpuTopics.S108.started=true;
 index.passed=['1','25','26.roots'];
 await p.route('**/api/plan',r=>r.fulfill({json:plan}));
 await p.route('**/api/cpu',r=>r.request().method()==='GET'?r.fulfill({json:index}):r.fallback());
 await p.reload();
 await p.waitForSelector('#cpuSearch');
 for(const [id,s] of [[1,'Passed'],[2,'Ready'],[3,'Ready'],[4,'Prep first'],[5,'Prep first'],
                       [9,'Later'],[26,'Ready'],[27,'Prep first']])await state(id,s);
 assert.match(await row(27).getAttribute('title'),/CPU level 26 first/);
 await p.locator('.cpuKey').evaluate(el=>el.scrollIntoView({block:'start'}));
 await fit();await shot('desktop');
 await p.setViewportSize({width:375,height:812});
 await p.fill('#cpuSearch','L120');
 assert(await row(27).isVisible());
 await row(27).scrollIntoViewIfNeeded();
 await fit();await shot('phone');
 await row(27).click();
 await p.locator('.cpuPrepButton').click();
 await p.waitForSelector('.cpuPrepInfo a[href="#lesson/L120"]');
 await p.waitForSelector('.cpuPrepInfo a[href="#cpu/'+index.levels[25].first.target+'"]');
 await fit();await shot('links');
 await p.keyboard.press('Escape');
 await p.setViewportSize({width:1280,height:830});
 await p.goto(base+'#map');
 const frame=p.frameLocator('.mapFrame');
 await frame.locator('#cpuPath .dot.ready').first().waitFor({state:'attached'});
 assert.equal(await frame.locator('#cpuPath .dot').count(),54);
 assert.equal(await frame.locator('#cpuPath .dot svg').count(),54);
 assert.deepEqual(await frame.locator('#cpuPath .cpuKey span').allTextContents(),['Ready','Prep first','Later','Passed']);
 const tlb=frame.locator('#cpuPath [data-cpu="27"]');
 assert.match(await tlb.getAttribute('aria-label'),/Prep first/);
 await frame.locator('#cpuPath .stack').evaluate(el=>el.scrollIntoView({block:'start'}));
 await frame.locator('#cpuPath [data-cpu="9"]').hover();
 const tip=frame.locator('#tip');
 await tip.waitFor();
 assert.match(await tip.innerText(),/Later.*S109/);
 await shot('map');
 await tlb.focus();
 await tip.waitFor();
 assert.match(await tip.innerText(),/Prep first.*CPU level 26/);
 await p.keyboard.press('Escape');
 await tip.waitFor({state:'hidden'});
 const phone=await browser.newPage({viewport:{width:375,height:812},hasTouch:true});
 phone.on('pageerror',e=>errors.push(e.message));
 phone.setDefaultTimeout(8000);
 await phone.goto(base+'#map');
 const chip=phone.frameLocator('.mapFrame').locator('#cpuPath [data-cpu="27"]');
 await chip.tap();
 await phone.waitForSelector('.cpuPrepInfo');
 assert.match(await phone.locator('.cpuPrepInfo').innerText(),/Later[\s\S]*L120/);
 const target='#cpu/'+index.levels[26].first.target;
 assert.equal(await phone.locator('.cpuPrepInfo .primary').getAttribute('href'),target);
 await phone.locator('.cpuPrepInfo .primary').click();
 await phone.waitForSelector('.cpuPrepButton');
 assert.equal(new URL(phone.url()).hash,target);
 await phone.close();
 index.passed.push('26');
 await p.goto(base+'#cpu');
 await p.waitForSelector('#cpuSearch');
 await state(26,'Passed');
 await state(27,'Ready');
 assert.deepEqual(errors,[]);
 console.log('Passed · 54 readiness indicators, desktop, mobile, lesson and CPU links, skill map');
})().catch(e=>{console.error(e);process.exitCode=1}).finally(async()=>{
 await browser?.close();child.kill();rmSync(home,{recursive:true,force:true});
});
