// Run a timed change and a measured algorithm in a disposable local course.
const {chromium}=require('playwright');
const {spawn}=require('node:child_process');
const {createInterface}=require('node:readline');
const {mkdtempSync,rmSync}=require('node:fs');
const path=require('node:path'),os=require('node:os'),assert=require('node:assert/strict');
const home=mkdtempSync(path.join(os.tmpdir(),'mastery-depth-'));
const script=`from server import make_server
from training import CATALOGUE
import json, os, hdl_runner
with make_server(0) as http:
    assert str(http.course.home)==os.environ['MASTERY_HOME']
    keys=['first-slot','contest-a03','bridge-s107-parity']
    print(json.dumps([http.server_port,{k:CATALOGUE[k]['solution'] for k in keys},
                      hdl_runner.available()]),flush=True)
    http.serve_forever()`;
const child=spawn('python3',['-B','-u','-c',script],{cwd:path.resolve(__dirname,'..'),
 env:{...process.env,MASTERY_HOME:home,MASTERY_INTERVIEW_PROVIDER:'test'},stdio:['ignore','pipe','inherit']});
let browser,page;
(async()=>{
 const [port,solutions,simulator]=await new Promise((resolve,reject)=>{
  createInterface({input:child.stdout}).once('line',line=>resolve(JSON.parse(line)));
  child.once('exit',status=>reject(Error('Server exited · '+status)));
 });
 const base='http://127.0.0.1:'+port+'/';
 browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH});
 page=await browser.newPage({viewport:{width:1340,height:900}});
 page.setDefaultTimeout(9000);
 const errors=[];
 page.on('pageerror',e=>errors.push(e.message));
 page.on('response',r=>{if(!r.ok())errors.push(r.status()+' '+r.url())});
 const wait=q=>page.waitForSelector(q);
 const go=async(route,q)=>{await page.goto(base+'#'+route);await wait(q)};
 const act=a=>page.click('[data-action="'+a+'"]');
 const edit=text=>page.fill('#code',text);
 const ensureMobile=async()=>{
  await page.setViewportSize({width:360,height:810});
  assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
 };
 for(const [topic,key] of [['S107','build-s107'],['S111','build-s111'],['C123','bridge-c123-stream']]){
  const selector='#articleBody a[href="#steps/'+key+'"]';
  await go('lecture/'+topic,selector);
  await page.click(selector);
  await wait('.stepsPage [data-action=stepCheck]');
  assert.equal(new URL(page.url()).hash,'#steps/'+key);
 }
 await go('lesson/A106','.lessonPrediction');
 assert.equal(await page.inputValue('#code'),'');
 await page.click('.lessonPrediction summary');
 await act('predictLab/1');
 assert.match(await page.innerText('.lessonPrediction [role=status]'),/Try again/);
 await act('predictLab/0');
 assert.match(await page.innerText('.lessonPrediction [role=status]'),/Correct/);
 await act('insertContract');
 assert.match(await page.inputValue('#code'),/^int locate\(.*\);$/);
 await edit('// my code');
 await act('insertContract');
 assert.equal(await page.inputValue('#code'),'// my code');
 await edit(solutions['first-slot']);
 await act('submit');await wait('.passnote');
 assert.match(await page.innerText('#output .runMetrics'),/ms across \d+ cases/);
 await page.click('.runMetrics summary');
 assert.match(await page.innerText('.runMetrics'),/112 block visits/);
 assert.match(await page.innerText('.passnote'),/without hints/);
 await act('retryLesson');await wait('[data-action=submit]');
 assert.equal(await page.inputValue('#code'),'');
 await edit(solutions['first-slot']);
 await act('submit');await wait('.passnote');
 await page.click('.runMetrics summary');
 assert.match(await page.innerText('.runMetrics'),/previous median/);

 await go('lecture/A130','#articleBody a[href="#studio/contest-a03"]');
 assert.equal(await page.locator('#articleBody a[href^="#studio/contest-"]').count(),6);
 await go('practice/rounds','[data-action="choose/contest-a03"]');
 assert.equal(await page.locator('#matches .item').count(),6);
 await act('choose/contest-a03');
 await act('fresh/contest-a03');await wait('.roundChange');
 assert.equal(await page.inputValue('#code'),'');
 const baseline=solutions['contest-a03'].replace('(mode && (code & 1))','(mode && 0)');
 assert.notEqual(baseline,solutions['contest-a03']);
 await edit(baseline);await act('submit');await wait('[data-action=gotoChange]');
 assert.equal(await page.locator('.passnote').count(),0);
 await act('gotoChange');await act('changeRule');await wait('.roundChange details');
 await ensureMobile();
 await page.reload();await wait('.roundChange details');
 await page.click('.roundChange summary');
 assert.equal(await page.textContent('.roundChange pre'),baseline);
 assert.equal(await page.inputValue('#code'),baseline);
 await act('submit');await wait('#output .bad');
 assert.match(await page.innerText('#output'),/Private case/);
 assert.doesNotMatch(await page.innerText('#output'),/undefined|Your output/);
 await edit(solutions['contest-a03']);await act('submit');await wait('.passnote');
 assert.match(await page.innerText('#output'),/Inside the target/);
 await ensureMobile();
 if(simulator){
  await go('steps/bridge-s107-parity','[data-action=stepCheck]');
  await act('stepCheck');await wait('#output .measurement');
  assert.match(await page.innerText('.measurement'),/930 ps/);
  await edit(solutions['bridge-s107-parity']);await act('stepCheck');
  await wait('#output .good');
  assert.match(await page.innerText('.measurement'),/490 ps/);
  await ensureMobile();
 }
 assert.deepEqual(errors,[]);
 console.log('PASS prediction, signature, retries, local measurements, six round links, saved rule change, private failure'+(simulator?', circuit timing':''));
})().catch(async error=>{
 console.error(error,page?.url(),(await page?.innerText('body'))?.slice(-620));
 process.exitCode=1;
}).finally(async()=>{
 await browser?.close();child.kill('SIGTERM');rmSync(home,{recursive:true,force:true});
});
