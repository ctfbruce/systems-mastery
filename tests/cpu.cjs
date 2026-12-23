// Optional CPU64 checkout. Use a temporary profile and the app's isolated grader only.
const assert=require('node:assert/strict');
const {spawn}=require('node:child_process');
const {mkdtempSync,mkdirSync,rmSync}=require('node:fs');
const {createInterface}=require('node:readline');
const path=require('node:path'),os=require('node:os');
const {chromium}=require('playwright');

// Never depend on the contents of the learner's existing gate implementation.
const gates=`module course_not(input wire a, output wire y);
  nand invert(y, a, a);
endmodule

module course_and(input wire a, b, output wire y);
  wire negated;
  nand first(negated, a, b);
  nand second(y, negated, negated);
endmodule

module course_or(input wire a, b, output wire y);
  wire na, nb;
  nand left(na, a, a);
  nand right(nb, b, b);
  nand combine(y, na, nb);
endmodule

module course_xor(input wire a, b, output wire y);
  wire shared, left, right;
  nand both(shared, a, b);
  nand only_a(left, a, shared);
  nand only_b(right, b, shared);
  nand result(y, left, right);
endmodule
`;
const broken=gates.replace('invert(y, a, a)',"invert(y, a, 1'b0)");
const home=mkdtempSync(path.join(os.tmpdir(),'mastery-cpu-browser-'));
const script=`import os
from server import make_server
with make_server(0) as http:
    assert str(http.course.home)==os.environ['MASTERY_HOME']
    print(http.server_port,flush=True)
    http.serve_forever()`;
const child=spawn('python3',['-B','-u','-c',script],{cwd:path.resolve(__dirname,'..'),
 env:{...process.env,MASTERY_HOME:home,MASTERY_INTERVIEW_PROVIDER:'test'},stdio:['ignore','pipe','inherit']});

let browser,p;
(async()=>{
 const port=await new Promise((resolve,reject)=>{
  createInterface({input:child.stdout}).once('line',resolve);
  child.once('error',reject);
  child.once('exit',status=>reject(Error('Server exited · '+status)));
 });
 const base='http://127.0.0.1:'+port+'/';
 async function cpu(part=''){
  const res=await fetch(base+'api/cpu'+part);
  assert.ok(res.ok,res.status+' '+res.url);
  return res.json();
 }
 const course=await cpu();
 if(!course.available){
  console.log('SKIP CPU course · '+course.message);
  return;
 }
 assert.equal(course.levels.length,54);
 assert.deepEqual(course.passed,[]);
 const original=await cpu('/inspect/1');
 const first=await cpu('/file/1');
 const gradeReady=course.tools['Icarus Verilog']&&course.tools.Bubblewrap;
 browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH});
 p=await browser.newPage({viewport:{width:1440,height:900}});
 p.setDefaultTimeout(12000);
 const errors=[];
 p.on('pageerror',e=>errors.push(e.message));
 p.on('response',r=>{if(!r.ok())errors.push(r.status()+' '+r.url())});
 const act=name=>p.locator('[data-action="'+name+'"]').first().click();
 const go=hash=>p.goto(base+'#'+hash);
 const link=id=>p.locator('.cpuTabs a[href="#cpu/'+id+'"]').first().click();
 const shot=async name=>{
  if(process.env.SM_SHOTS){
   mkdirSync(process.env.SM_SHOTS,{recursive:true});
   await p.screenshot({path:path.join(process.env.SM_SHOTS,'cpu-'+name+'.png')});
  }
 };
 const fit=async()=>assert.ok(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),
                             'Page wider than viewport · '+p.url());
 const current=async id=>{
  await p.waitForFunction(id=>document.querySelector('.cpuWorkspace')?.dataset.file===id&&
                              document.querySelector('#code')?.oninput!=null,id);
  assert.ok(await p.locator('#code').isEditable());
 };
 const page=async (id,n)=>{
  await p.waitForFunction(src=>{
   const image=document.querySelector('#cpuPage');
   return image?.complete&&image.naturalWidth>0&&new URL(image.src).pathname===src;
  },'/api/cpu/page/'+id+'/'+n);
 };
 const grade=async (action,selected,status,reference=false)=>{
  const [response]=await Promise.all([
   p.waitForResponse(r=>r.url()===base+'api/cpu'&&r.request().method()==='POST'&&
                     r.request().postDataJSON().op==='grade',{timeout:45000}),
   act(action)
  ]);
  const run=await response.json();
  assert.equal(run.status,status,run.log||run.message);
  assert.equal(run.target,'1');
  assert.equal(run.selected,selected);
  assert.equal(run.reference,reference);
  assert.equal(run.current,true);
  const count=status==='failed'?'0/1':selected?'1/1':'2/2';
  assert.ok(run.log.includes(count+' cases passed'),run.log);
  await p.locator('#cpuResult[data-status="'+status+'"]').filter({hasText:count}).waitFor();
  return run;
 };

 // CPU is a primary section, including during editing.
 await go('map');
 await p.locator('#navigation a[href="#cpu"]').click();
 await p.waitForSelector('#cpuSearch');
 assert.equal(await p.getAttribute('#navigation [aria-current]','href'),'#cpu');
 assert.equal(await p.locator('.cpuOutline a[href="#steps/sv"]').count(),0);
 assert.equal(await p.locator('.cpuGroup').count(),6);
 assert.equal(await p.locator('.cpuLevel').count(),54);
 await fit();await shot('outline');
 for(let i=0;i<6;i++){
  await act('cpuGroup/'+i);
  assert.equal(await p.locator('.cpuGroup:visible').count(),1);
  assert.equal(await p.locator('.cpuGroup:visible').getAttribute('id'),'cpuGroup'+i);
  assert.ok(await p.locator('.cpuLevel:visible').count());
 }
 await act('cpuGroup/1');
 await p.click('.cpuWarmup summary');
 for(const [choice,response] of [[1,/branch address/],[2,/registers differ/],[0,/Correct.*0x1000/]]){
  await act('cpuTrace/'+choice);
  assert.match(await p.innerText('#cpuTraceFeedback'),response);
 }
 assert.deepEqual((await cpu()).passed,[]);
 await p.fill('#cpuSearch','level 09');
 await p.locator('.cpuWarmup').waitFor({state:'hidden'});
 await p.fill('#cpuSearch','missing-lesson-pattern');
 await p.waitForSelector('#cpuEmpty');
 // A level can begin on a helper even when the case belongs to Main.
 const find=async(q,id,href)=>{
  await p.fill('#cpuSearch',q);
  const row=p.locator('.cpuLevel[data-level="'+id+'"]');
  await row.waitFor();
  assert.equal(await row.getAttribute('href'),'#cpu/'+href,q);
  return row;
 };
 const queue=await find('HOLD-RETIRE',40,'40/hold-retire');
 assert.match(await queue.innerText(),/hold-retire/);
 await queue.click();await current('40');
 assert.equal(await p.inputValue('#cpuCases'),'hold-retire');
 await act('cpuRead/order');
 assert.equal(await p.locator('.cpuOrder a').count(),22);
 assert.equal(await p.locator('.cpuOrder a[href="#cpu/40.issue"] + a').getAttribute('href'),
              '#cpu/40/hold-retire');
 await p.locator('.cpuBread a[href="#cpu"]').click();
 await p.waitForSelector('#cpuSearch');
 await find('40.issue',40,'40.issue');
 await find('merge_code.sv',40,'40.merge');
 await find('level 40 turnover',40,'40.issue/turnover');
 await find('',40,'40.slots');
 assert.match(await queue.innerText(),/quick checks/);
 // A repeated case name alone cannot distinguish the part from Main.
 await find('packet_layout',17,'17.addressing');
 await find('17.parcels packet_layout',17,'17.parcels/packet_layout');
 const external=await find('cold-boots',54,'54');
 assert.match(await external.innerText(),/outside the app/);
 const helper=await find('turnover',40,'40.issue/turnover');
 await helper.click();await current('40.issue');
 assert.equal(await p.inputValue('#cpuCases'),'turnover');
 await p.locator('.cpuBread a[href="#cpu"]').click();
 await p.waitForSelector('#cpuSearch');
 await p.fill('#cpuSearch','NAND');
 const start=p.locator('.cpuLevel[data-level="1"]');
 await start.waitFor();
 await p.locator('.cpuLevel[data-level="54"]').waitFor({state:'hidden'});
 await start.click();
 await current('1');
 assert.equal(await p.getAttribute('#navigation [aria-current]','href'),'#cpu');
 await p.locator('.cpuBread a[href="#cpu"]').click();
 await p.waitForSelector('#cpuGroup0:not([hidden])');
 await p.click('#cpuStart');await current('1');
 assert.equal(await p.inputValue('#cpuCases'),'inversion');
 if(first.theory.renderable){
  await page('1',1);
  assert.equal(await p.locator('.cpuLoading').count(),0);
  assert.ok(await p.locator('[data-action="cpuPrev"]').isDisabled());
  await act('cpuNext');await page('1',2);
  await act('cpuZoom');await page('1',2);await fit();
  await act('cpuZoom');await act('cpuPrev');await page('1',1);
  await act('cpuText');await p.waitForSelector('#cpuText');
 }else{
  console.log('SKIP rendered pages · '+first.theory.error);
  await p.waitForSelector('#cpuText');
 }
 assert.match(await p.innerText('#cpuText'),/NAND/i);
 await act('cpuInspect');
 const bench=p.locator('dialog[open] #cpuTestbench');
 await bench.waitFor({state:'attached'});
 assert.ok((await bench.textContent()).trim()===original.test.trim(),'Unexpected testbench');
 assert.ok(await bench.evaluate(e=>e.tagName==='PRE'&&!e.isContentEditable));
 await act('dismiss');
 await p.fill('#code',broken);
 // Navigate immediately, before the debounced save would normally run.
 await go('practice');await p.locator('#navigation a[href="#cpu"]').click();
 await start.click();await current('1');
 assert.equal(await p.inputValue('#code'),broken);
 assert.equal((await cpu('/file/1')).source,broken);
 await act('cpuFiles');await act('cpuOriginal');
 const readOnly=p.locator('dialog[open] pre#cpuOriginal');
 await readOnly.waitFor();
 assert.ok((await readOnly.textContent()).trim()===original.source.trim(),'File viewer should show the original');
 assert.ok(await readOnly.evaluate(e=>!e.isContentEditable));
 await act('dismiss');
 if(first.theory.renderable)await page('1',1);
 await fit();await shot('workspace');

 if(gradeReady){
  const ref=p.locator('#cpuReference');
  if(await ref.isChecked())await ref.uncheck();
  const failure=await grade('cpuCase','inversion','failed');
  assert.match(failure.log,/NOT\(1\) expected 0, saw 1/);
  assert.deepEqual((await cpu()).passed,[]);
  await p.fill('#code',gates);
  await grade('cpuCase','inversion','passed');
  assert.deepEqual((await cpu()).passed,[],'One case must not complete a level');
  if(await ref.isEnabled()){
   await ref.check();await grade('cpuAll',null,'passed',true);
   assert.deepEqual((await cpu()).passed,[],'Reference dependencies must not award progress');
   await ref.uncheck();
  }
  await grade('cpuAll',null,'passed');
  assert.deepEqual((await cpu()).passed,['1']);
  const stored=await cpu('/file/1');
  assert.ok(stored.history[0].current&&!stored.history.at(-1).current);
  await p.reload();await current('1');
  assert.equal(await p.inputValue('#code'),gates);
  await act('cpuHistory');await p.waitForSelector('#cpuHistory');
  assert.match(await p.innerText('#cpuHistory'),/inversion/i);
  await act('dismiss');
  await shot('passed');
  await p.locator('.cpuBread a[href="#cpu"]').click();
  await p.waitForSelector('#cpuStart');
  assert.equal(await p.getAttribute('#cpuStart','href'),'#cpu/2');
 }else console.log('SKIP real grading · requires Icarus and Bubblewrap');

 // Edit two distinct files in an ungraded chapter and switch tabs immediately.
 await go('cpu/17.addressing');await current('17.addressing');
 const part='// temporary addressing draft\n',main='// separate level draft\n';
 await p.fill('#code',part);await link('17');await current('17');
 await p.fill('#code',main);await link('17.addressing');await current('17.addressing');
 assert.equal(await p.inputValue('#code'),part);
 assert.equal((await cpu('/file/17')).source,main);
 await p.reload();await current('17.addressing');
 assert.equal(await p.inputValue('#code'),part);
 await fit();
 // Clearing search must restore the saved file, even when it is not the opener.
 await go('cpu');await p.waitForSelector('#cpuSearch');
 await find('stack_code.sv',17,'17.stack');
 await find('',17,'17');
 assert.equal(await p.getAttribute('#cpuStart','href'),'#cpu/17');
 for(const id of ['44.ways','49.context','54']){
  await go('cpu/'+id);await current(id);
  const file=await cpu('/file/'+id);
  assert.deepEqual(file.history,[]);
  assert.ok((await p.inputValue('#code'))===file.source,'Wrong file · '+id);
  if(file.theory.renderable){
   await page(file.theory.pdf,1);
   if(id==='44.ways'){
    await act('cpuMainSheet');await page('44',1);
    await act('cpuPartSheet');await page(id,1);
   }
  }else await p.waitForSelector('#cpuText');
  await fit();
 }
 await p.setViewportSize({width:360,height:800});
 await go('cpu');await p.waitForSelector('#cpuSearch');await fit();await shot('mobile-outline');
 assert.equal(await p.locator('.cpuJumpTo[aria-pressed=true]').getAttribute('aria-controls'),'cpuGroup5');
 await act('cpuGroup/0');
 assert.equal(await start.evaluate(a=>a.classList.contains('complete')),!!gradeReady);
 await start.click();await current('1');
 if(first.theory.renderable)await page('1',1);
 await fit();await shot('mobile-workspace');
 await go('cpu/17.addressing');await current('17.addressing');await fit();
 const after=await cpu('/inspect/1');
 assert.ok(after.source===original.source&&after.test===original.test,'Original checkout was modified');
 assert.deepEqual(errors,[]);
 console.log('PASS CPU course navigation, handouts, read-only testbench, file and part autosave, advanced levels, desktop and mobile'+
             (gradeReady?', original grader and progress':''));
})().catch(e=>{
 console.error(e);
 if(p)console.error(p.url());
 process.exitCode=1;
}).finally(async()=>{
 if(browser)await browser.close();
 child.kill();rmSync(home,{recursive:true,force:true});
});
