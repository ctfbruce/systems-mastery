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
         if k in ('step-c101-6','step-k101-5','step-c102-6','step-k102-5','two-words')}]),flush=True)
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
 const open=k=>wait('.treeLevel[open][data-level="'+k+'"]');
 const href=async q=>p.getAttribute(q,'href');
 const api=async route=>(await p.request.get(base+'api/'+route)).json();
 await go('today');await p.click('.courseSwitch a[href="#path"]');await open('C101');
 await shot('start');await fit();
 assert.equal(await p.locator('.stageJump').count(),15);
 assert.equal(await href('.pathCard .cta'),'#steps/step-c101-1');
 await p.click('.pathCard .cta');await wait('#code');
 await p.click('.stepLinks a[href="#path/C101"]');await open('C101');
 await p.fill('#findLevel','L137');await p.press('#findLevel','Enter');await open('L137');
 await p.click('[href="#path/to-L137"]');await wait('.goalTree');
 assert.ok((await p.innerText('.goalOrder')).includes('A105'));
 assert.ok((await p.innerText('.goalOrder')).includes('C123'));
 assert.ok((await p.innerText('.goalOrder')).includes('K103'));
 assert.ok(!(await p.innerText('.goalOrder')).includes('CPU'));
 await shot('goal');await fit();
 await p.click('.goalOrder [href="#path/C123"]');await open('C123');
 await p.click('[data-level="C123"] .treeTask summary');await wait('[data-level="C123"] .treeTask p');
 await p.click('[data-level="C123"] a[href="#lecture/C123"]');await wait('#articleBody');
 await p.click('.contents a[href="#path/C123"]');await open('C123');
 assert.equal((await api('state')).attempts,0);
 for(const key of ['step-c101-6','step-k101-5','step-c102-6','step-k102-5']){
  await go('steps/'+key);
  await p.waitForFunction(k=>document.querySelector('.stepPips [aria-current]')?.hash==='#steps/'+k&&!!document.querySelector('#code')?.oninput,key);
  await p.fill('#code',solutions[key]);await p.click('[data-action="stepCheck"]');await wait('#output .good');
  if(key==='step-c101-6'){
   await wait('#output a[href="#studio/bench-c101"]');
   await p.locator('#output summary').filter({hasText:'Test your understanding'}).click();
   assert.match(await p.innerText('#output'),/two tasks arrive/);
  }
 }
 assert.equal(await href('.nextAction .primary'),'#discover/L101');
 await p.click('.nextAction .primary');await wait('#discovery');
 await p.click('nav [href="#today"]');await wait('.courseActions .cta[href="#discover/L101"]');
 await shot('handoff');
 await p.click('.courseActions a[href="#path/L101"]');await open('L101');
 assert.equal(await href('[data-level="L101"] .actions .primary'),'#discover/L101');
 await p.click('[data-level="L101"] a[href="#studio/two-words"]');
 await p.click('[data-action="fresh/two-words"]');await wait('#code');
 await p.fill('#code',solutions['two-words']);await p.click('[data-action="submit"]');
 await p.click('#output a[href="#path"]');await open('H102');
 assert.equal((await api('path')).next,'H102');
 await go('path/P040');await open('P040');
 const route=await href('[data-level="P040"] .primary');
 if(route!=='#cpu'){
  await p.click('[data-level="P040"] .primary');
  await p.click('a[href="#path/P040"]');await open('P040');
 }
 await p.setViewportSize({width:360,height:820});
 await go('path/to-P054');await wait('.goalTree');await fit();
 await p.locator('.goalTree details').evaluateAll(branches=>branches.forEach(d=>d.open=true));
 await fit();
 await go('path/C101');await open('C101');await fit();await shot('mobile');
 await p.selectOption('#stageSelect',{index:1});await open('C104');await fit();
 await p.click('.pathBranch>summary');await wait('[data-level="P001"]');await fit();
 // Check the route for every stage, including collapsed optional branches.
 const tree=await api('path');
 for(const phase of tree.phases){
  const key=phase.groups.find(g=>g.ids).ids[0];
  await go('path/'+key);await open(key);await fit();
  const count=phase.groups.reduce((s,g)=>s+(g.ids?.length||g.cpu[1]-g.cpu[0]+1),0);
  assert.equal(await p.locator('.treeLevel').count(),count);
 }
 assert.deepEqual(errors,[]);
 console.log('PASS all stages, search, prerequisites, guided to shell handoff, progress and CPU links, desktop and mobile');
})().catch(async e=>{
 console.error(e,p?.url());
 if(p)console.error((await p.innerText('body')).slice(0,800));
 process.exitCode=1;
}).finally(async()=>{await browser?.close();child.kill();rmSync(home,{recursive:true,force:true})});
