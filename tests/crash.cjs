// Run only against a throwaway course. Never touch the learner's progress.
'use strict';
const assert=require('node:assert/strict');
const {spawn}=require('node:child_process');
const {createInterface}=require('node:readline');
const {chromium}=require('playwright');
const path=require('node:path');
const server=spawn('./mastery',['preview','--port','0'],{cwd:path.resolve(__dirname,'..'),stdio:['ignore','pipe','inherit']});

(async()=>{
 let browser;
 try{
  const base=await new Promise((resolve,reject)=>{
   createInterface({input:server.stdout}).on('line',line=>{
    const url=line.match(/http:\/\/127\.0\.0\.1:\d+\//);
    if(url)resolve(url[0]);
   });
   server.once('error',reject);
   server.once('exit',status=>reject(Error('Preview exited '+status)));
  });
  browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH});
  const p=await browser.newPage({viewport:{width:1366,height:825}});
  const errors=[];
  p.on('pageerror',e=>errors.push(e.message));
  p.on('response',r=>{if(!r.ok())errors.push(r.status()+' '+r.url())});
  p.setDefaultTimeout(8000);
  const act=a=>p.click('[data-action="'+a+'"]');
  const go=async(route,selector)=>{await p.goto(base+'#'+route);await p.waitForSelector(selector)};
  const fits=async()=>assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
  const attempts=async()=>(await (await p.request.get(base+'api/state')).json()).attempts;

  await go('today','.crashWelcome');
  assert(await p.evaluate(()=>document.querySelector('.crashWelcome img').naturalWidth>0));
  await p.click('#crashMenu');await p.waitForSelector('#crashTopic');
  const bank=await (await p.request.get(base+'crash/dialogue.json')).json();
  const lines=[...bank.score_bands,...Object.values(bank.bug_hints)].flatMap(g=>g.lines);
  assert.equal(new Set(lines).size,300);
  const plain=s=>s.replaceAll(String.fromCharCode(96),'');
  for(const [name,hint] of Object.entries(bank.bug_hints)){
   await p.selectOption('#crashTopic',name);
   const read=()=>p.textContent('#crashSays .crashLine div span');
   const before=await read();
   assert(hint.lines.map(plain).includes(before));
   await p.click('#anotherLine');assert.notEqual(await read(),before);
  }
  await act('toggleCrash');await p.reload();await p.waitForSelector('.courseHero');
  assert.equal(await p.locator('#crashMenu:visible,.crashWelcome:visible').count(),0);
  await act('settings');await act('toggleCrash');await act('dismiss');
  await p.waitForSelector('.crashWelcome');
  assert.equal(await attempts(),0);

  // Exercise each full score, short-circuiting runners and unrelated statuses
  // independently of the number of tests configured for the current syllabus.
  const render=r=>p.evaluate(report=>{
   const out=document.createElement('div');
   window.crash.react(report,out);
   return {line:out.querySelector('.crashLine div span')?.textContent,
            mood:out.querySelector('.crashLine')?.dataset.mood};
  },r);
  for(let passed=0;passed<=12;passed++){
   const group=bank.score_bands.find(g=>g.min_passed<=passed&&passed<=g.max_passed);
   const {line}=await render({ok:passed===12,passed,total:12,results:Array(12).fill({})});
   assert(group.lines.map(plain).includes(line),passed+' / 12');
  }
  assert.equal((await render({ok:false,total:12,passed:11,results:[{}],trace:{}})).mood,'close');
  assert.equal((await render({ok:false,total:3,passed:1,results:[{},{}]})).mood,'suspect');
  assert.equal((await render({ok:true,total:1,passed:1})).mood,'perfect');
  for(const r of [{error:'Compiler unavailable',unavailable:true},{unverified:true},{status:'blocked'},{output:'Ungraded'}])
   assert.equal((await render(r)).line,undefined);
  const error={error:'Compilation failed.',diagnostics:'solution.c:2:1: error: control reaches end of non-void function'};
  assert(bank.bug_hints.missing_return.lines.map(plain).includes((await render(error)).line));

  await go('steps/step-c101-1','#code');
  await p.waitForSelector('#output .crashLine');
  const starter=await p.inputValue('#code');
  await act('stepCheck');
  await p.waitForSelector('#output .crashFace.zero');
  assert.match(await p.innerText('.stepCompare'),/Ready = 3/);
  await p.fill('#code',starter.replace('ready = 0','ready = 3'));
  assert.equal(await p.locator('#output .crashFace.zero').count(),0);
  await p.press('#code','Control+Enter');await p.waitForSelector('#output .crashFace.perfect');
  await p.waitForSelector('.nextAction .primary');assert.equal(await attempts(),2);
  await go('lecture/C101','.chapter .crashLine');
  await go('review','.narrow .crashLine');
  await go('practice','.shell .crashLine');
  await go('today','.crashWelcome');
  for(const width of [320,390,720,768,1024,1152]){
   await p.setViewportSize({width,height:820});await fits();
   await p.click('#crashMenu');await p.selectOption('#crashTopic','print_instead_of_return');
   await fits();await act('dismiss');
  }
  assert.deepEqual(errors,[]);
  console.log('PASS Crash · score bands, six bug topics, visibility, graded attempts and responsive UI');
 }finally{
  if(browser)await browser.close();
  server.kill('SIGINT');
 }
})().catch(e=>{console.error(e);process.exitCode=1});
