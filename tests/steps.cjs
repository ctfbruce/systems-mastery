// Use a real loopback server, saved drafts and the local C and SV runners.
const {chromium}=require('playwright');
const {spawn}=require('node:child_process');
const {createInterface}=require('node:readline');
const {mkdtempSync,rmSync}=require('node:fs');
const path=require('node:path'),os=require('node:os'),assert=require('node:assert/strict');
const home=mkdtempSync(path.join(os.tmpdir(),'mastery-steps-browser-'));
const script=`from server import make_server
from training import CATALOGUE
import json, os
with make_server(0) as http:
    assert str(http.course.home)==os.environ['MASTERY_HOME']
    print(json.dumps([http.server_port,{k:t['solution'] for k,t in CATALOGUE.items()
         if t.get('unit') in ('C101','K101','C123','S101','S103','S110','S111')
         or (t['origin']=='steps' and t.get('bridge'))}]),flush=True)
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
 p=await browser.newPage({viewport:{width:1366,height:825}});
 p.setDefaultTimeout(8500);
 const errors=[];
 p.on('pageerror',e=>errors.push(e.message));
 p.on('response',r=>{if(!r.ok())errors.push(r.status()+' '+r.url())});
 const info=async()=>await (await p.request.get(base+'api/steps')).json();
 const wait=q=>p.waitForSelector(q);
 const act=name=>p.locator('[data-action="'+name+'"]').first().click();
 const current=key=>p.waitForFunction(key=>document.querySelector('.stepPips [aria-current]')?.hash==='#steps/'+key &&
     document.querySelector('#code')?.oninput!=null,key);
 const go=async hash=>{await p.goto(base+'#'+hash);if(/^steps\/(step|build|bridge)-/.test(hash))await current(hash.slice(6))};
 const shot=async name=>{if(process.env.SM_SHOTS)await p.screenshot({path:path.join(process.env.SM_SHOTS,name+'.png')})};
 const solve=async key=>{
  await current(key);await p.fill('#code',solutions[key]);await act('stepCheck');await wait('#output .good');
  assert.equal(await p.locator('#code').isEditable(),false);
 };
 const fromSpec=async key=>{
  await current(key);
  const text=await p.inputValue('#code');
  if(key.includes('-s1')){
   assert.match(text,/module dut\(/,key);
   assert.doesNotMatch(text,/\b(assign|always|always_ff|always_comb|wire)\b/,key);
  }else assert.equal(text,'',key);
  assert.equal(await p.locator('.stepLinks [data-action="stepBlank"]').count(),0,key);
 };
 const fit=async()=>assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true,p.url());
 await go('today');await wait('.courseActions .cta');await shot('steps-today');
 await p.click('.courseActions .cta');await current('step-c101-1');await shot('steps-first');
 const first=await p.inputValue('#code');
 assert.match(first,/int ready = 0/);
 await act('stepTrial');await act('stepSim');await wait('#trialResult pre');
 assert.match(await p.innerText('#trialResult'),/Ready = 0/);
 await act('dismiss');
 await p.press('#code','Control+Enter');await wait('.retryHead');
 assert.match(await p.innerText('.stepCompare'),/Ready = 3/);
 await act('stepHint');await wait('#stepHelp .hint');await act('stepReveal');await wait('.stepSolution');
 await act('dismiss');
 await p.fill('#code',first+'// saved');
 await p.click('nav a[href="#today"]');await wait('.courseHero');
 await p.click('.courseActions .cta');await current('step-c101-1');
 assert.equal(await p.inputValue('#code'),first+'// saved');
 await wait('#stepHelp .hint');
 const firstUnit=['step-c101-1','step-c101-2','step-c101-3','step-c101-4',
                  'bridge-c101-slices','step-c101-5','step-c101-6'];
 for(const key of firstUnit){
  if(key!=='step-c101-1')await fromSpec(key);
  if(key==='step-c101-2'){
   await act('stepTools');await wait('dialog[open]');
   assert.equal(await p.locator('dialog[open] [data-action="stepBlank"]').count(),0);
   await act('dismiss');
   await act('insertContract');
   assert.equal((await p.inputValue('#code')).trim(),'int next_count(int ready, int change);');
   assert.equal(await p.locator('#stepHelp .hint').count(),0);
  }
  await solve(key);
  if(key==='step-c101-1'){
   await act('stepCompare');await wait('.stepSolution');await act('dismiss');
   await act('stepTrial');await act('stepSim');await wait('#trialResult pre');
   assert.match(await p.innerText('#trialResult'),/Ready = 3/);await act('dismiss');
  }
  if(key==='step-c101-6'){
   assert.match(await p.innerText('#output'),/Build independently/);
   await act('stepTrial');
   for(const [edit,state] of [['1','1 ready'],['2','3 ready'],['2','3 ready · 1 refused'],['-1','2 ready'],['0','0 ready']]){
    await act('burst/'+edit);await p.locator('#readySlots').filter({hasText:state}).waitFor();
    if(state.includes('refused'))await shot('steps-queue');
   }
   await act('dismiss');
  }
  await p.click('.nextAction .primary');
 }
 await fromSpec('build-c101');
 assert.match(await p.innerText('#lessonExercise'),/run_gate/);
 await solve('build-c101');assert.match(await p.innerText('#output'),/Unit complete/);
 await p.click('.nextAction .primary');await current('step-k101-1');
 await act('stepList');await wait('dialog .item');await act('dismiss');
 await solve('step-k101-1');await shot('steps-kernel');
 await go('steps/kernel');await wait('.kernelUnit');assert.equal(await p.locator('.kernelUnit').count(),7);
 await p.click('.courseStrip a[href="#map/L"]');
 await p.frameLocator('.mapFrame').getByText(/Investigate a machine from the shell/i).first().waitFor();
 await go('lecture/C103');await wait('#articleBody a[href="#steps/step-k103-5"]');
 await p.click('#articleBody a[href="#steps/step-k103-5"]');await current('step-k103-5');
 await wait('#code');await shot('steps-scheduler');
 await go('steps/step-c101-1');await wait('#output .good');
 await act('stepBlank');await wait('[data-action="stepCheck"]');
 assert.equal(await p.inputValue('#code'),'');await act('stepHint');await wait('#stepHelp details');
 await act('stepAgain');await p.waitForFunction(()=>document.querySelector('#code')?.value.includes('int ready = 0'));
 await act('stepTools');await wait('dialog[open]');await act('dismiss');
 await go('steps/step-c123-5');await fromSpec('step-c123-5');await solve('step-c123-5');
 await p.click('.nextAction .primary');await fromSpec('bridge-c123-cancel');
 await solve('bridge-c123-cancel');
 await p.click('.nextAction .primary');await fromSpec('build-c123');
 assert.equal(await p.getAttribute('.stepLinks a[href^="#studio/"]','href'),'#studio/bench-c123');
 assert.match(await p.textContent('.stepExtras'),/struct stream/);
 await solve('build-c123');
 await p.click('.nextAction .primary');await fromSpec('bridge-c123-stream');
 await solve('bridge-c123-stream');
 await act('stepTrial');await wait('#stepInput');await act('stepSim');await wait('#trialResult pre');
 assert.match(await p.innerText('#trialResult'),/16909060 APPLIED 256/);
 await act('dismiss');
 await go('steps/sv');await wait('.courseUnit');
 assert.equal(await p.locator('.courseUnit').count(),11);
 await p.click('.courseActions .cta');await current('step-s101-1');
 const state=await info();
 assert.ok(state.progress['step-c101-1'].passed&&state.progress['step-c101-1'].open);
 assert.ok(state.progress['bridge-c123-cancel'].passed&&!state.progress['bridge-c123-cancel'].open);
 const bridges=state.units.flatMap(u=>u.lessons).filter(l=>l.id.startsWith('bridge-'));
 assert.equal(bridges.length,22);
 if(state.simulator){
  await act('stepCheck');await wait('.wave .off');
  assert.match(await p.innerText('.stepCompare'),/lamp=1/);await shot('steps-trace');
  await solve('step-s101-1');await act('stepTrial');await wait('.lamp');
  assert.match(await p.innerText('.lamp'),/lamp = 0/);
  await act('pinSwitch/0');await wait('.lit');await shot('steps-switch');
  await p.fill('#stepInput','1\n0\n1');await act('stepSim');await wait('#trialResult table');
  assert.equal(await p.locator('#trialResult td').count(),6);await act('dismiss');
  await go('steps/step-s103-1');
  await p.fill('#code','module dut(input logic clk,d,output logic q); assign q=d; endmodule');
  await act('stepCheck');await wait('.signalFocus');assert.match(await p.innerText('.retryHead'),/before/);
  await solve('step-s103-1');
  await go('steps/step-s110-6');await solve('step-s110-6');
  await go('map/S111.6');
  const map=p.frameLocator('.mapFrame');
  await map.locator('.miniline.here [data-nav="S111.6"]').click();
  await map.locator('#modal [data-open="S111"]').click();
  await p.click('.chapter a[href="#steps/step-s111-6"]');
  await solve('step-s111-6');
  await p.reload();await wait('.nextAction');await wait('.wave');
  await go('lecture/S111');await wait('#articleBody h1');
  await p.click('.graded a');await current('step-s111-6');await wait('#output .good');
  await p.click('.nextAction .primary');await fromSpec('build-s111');await solve('build-s111');
  await p.click('.nextAction .primary');await fromSpec('bridge-s111-testbench');await solve('bridge-s111-testbench');
  assert.match(await p.innerText('#output'),/12 devices/);
 }else await wait('.stepDesk .callout');
 await go('evolution');await wait('.domain');assert.equal(await p.locator('.domain').count(),5);
 await go('practice');await wait('#subject');await p.selectOption('#subject','S');
 await p.selectOption('#format','Circuit');assert.match(await p.innerText('#count'),/55 exercises/);
 await p.click('#matches .item:first-child');await wait('.stepsPage');
 for(const lesson of bridges){
  if(state.progress[lesson.id]?.passed||lesson.id==='bridge-s111-testbench')continue;
  if(lesson.skill.startsWith('S')&&!state.simulator)continue;
  await go('steps/'+lesson.id);
  if(lesson.stage==='Independent')await fromSpec(lesson.id);
  else assert.ok((await p.inputValue('#code')).trim(),lesson.id);
  await solve(lesson.id);
 }
 const completed=await info();
 for(const lesson of bridges){
  if(state.simulator||lesson.skill.startsWith('C'))assert.ok(completed.progress[lesson.id].passed,lesson.id);
 }
 for(const width of [390,320,768,1024]){
  await p.setViewportSize({width,height:844});
  for(const [hash,q] of [['today','.courseHero'],['steps/c','.courseList'],['steps/step-k101-1','#code'],['steps/step-s111-6','#code']]){
   await go(hash);await wait(q);await fit();
   if(width===390)await shot('phone-'+hash.split('/').at(-1));
  }
 }
 if(process.env.SM_ALL_STEPS){
  await p.setViewportSize({width:360,height:800});
  for(const u of state.units)for(const l of u.lessons){
   await go('steps/'+l.id);await fit();
   assert.equal(await p.innerText('.paper h1'),l.title);
  }
  console.log('Opened every step at phone width');
 }
 assert.deepEqual(errors,[]);
 console.log('PASS guided and independent routes, bridges, first unit, kernel and ledger, auto-save, retries, progress and mobile layouts'+(state.simulator?', switches, timing, pipeline, scoreboard and testbench':' (simulator unavailable)'));
})().catch(async e=>{
 console.error(e);
 if(p)console.error(p.url(),(await p.innerText('#app').catch(()=>'')).slice(0,800));
 process.exitCode=1;
}).finally(async()=>{
 if(browser)await browser.close();
 child.kill();rmSync(home,{recursive:true,force:true});
});
