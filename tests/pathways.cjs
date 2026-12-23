// Exercise the routes against a fresh profile with a fake date. No external services.
'use strict';
const assert=require('node:assert/strict'),cp=require('node:child_process');
const fs=require('node:fs'),os=require('node:os'),path=require('node:path');
const {chromium}=require('playwright');
const home=fs.mkdtempSync(path.join(os.tmpdir(),'systems-path-'));
const server=cp.spawn('python3',['-Bu','-c',`
from server import make_server
from training import CATALOGUE
import json, datetime as dt
import coach
h=make_server(0)
with h.course.db() as db:
    coach.settings(db,dict(coach.DEFAULTS,frequency='Off'))
h.course.clock=lambda: dt.date(2026,12,16)+dt.timedelta(days=7*sum((h.course.home/k).exists() for k in ('later','again')))
print(json.dumps([h.server_port,{k:CATALOGUE[k].get('solution') for k in ['placement-1','placement-2','revisit-1','bench-c107','changed-echo','first-diagnostic','free-rows','build-s101','changed-s101']}]))
h.serve_forever()`],{cwd:path.resolve(__dirname,'..'),env:{...process.env,MASTERY_HOME:home},stdio:['ignore','pipe','inherit']});
let browser,p;
(async()=>{
 const [port,answers]=await new Promise((resolve,reject)=>{
  require('node:readline').createInterface({input:server.stdout}).once('line',s=>resolve(JSON.parse(s)));
  server.once('exit',()=>reject(Error('premature exit')));
 });
 const url='http://127.0.0.1:'+port+'/';
 const errors=[];
 browser=await chromium.launch({headless:true,executablePath:process.env.CHROMIUM_PATH});
 p=await browser.newPage({viewport:{width:1366,height:890}});
 p.on('pageerror',e=>errors.push(e.message));
 p.on('response',r=>{if(r.status()>=400)errors.push(r.url())});
 p.setDefaultTimeout(4500);
 const go=async (r,q)=>{await p.goto(url+'#'+r);await p.waitForSelector(q)};
 const act=k=>p.locator('[data-action="'+k+'"]').first().click();
 const state=async()=>await (await p.request.get(url+'api/state')).json();
 const shot=async name=>{
  const [a,b]=await p.evaluate(()=>[innerWidth,document.documentElement.scrollWidth]);
  assert.ok(a+1>=b,name+' '+a+' / '+b);
  if(process.env.SM_SHOTS)await p.screenshot({path:path.join(process.env.SM_SHOTS,name+'.png')});
 };
 await go('today','.hero');
 await shot('start');
 assert.equal(await p.locator('#app .cta').count(),1);
 await p.click('.alsoToday a[href="#day/1"]');
 await p.click('.heroRow a');
 await act('fresh/placement-1');
 await p.waitForSelector('#code');
 assert.equal(await p.locator('.ladder .hint,.ladder pre').count(),0);
 await p.fill('#code',answers['placement-1'].replace('proposed > 100','proposed >= 100'));
 await act('check');
 await p.waitForSelector('#output .investigate');
 assert.equal(await p.locator('.investigate[open]').count(),0);
 await p.fill('#code',answers['placement-1']);
 await act('submit');
 await p.waitForSelector('.pathFinish');
 const s=await state();
 assert.equal(s.done,0);assert.equal(s.optional,3);assert.equal(s.next,'first-diagnostic');
 await p.click('.pathFinish a.primary');
 await p.waitForSelector('#advance',{state:'attached'});
 await p.fill('#code',answers['first-diagnostic']);await act('submit');
 await p.waitForSelector('#advance button');
 await p.click('#advance button');
 await p.click('dialog a[href="#learn/whole-parties"]');
 await p.waitForSelector('.quizBox');
 await p.click('button[data-answer="1"]');await act('submit');
 await p.waitForSelector('#advance a[href="#learn/free-rows"]');
 await p.click('#advance a');
 await p.waitForSelector('#code');
 await p.fill('#code',answers['free-rows']);await act('submit');
 await p.waitForSelector('.passnote');
 assert.equal((await state()).active,2);
 await go('today','.hero');await shot('day-two');
 await p.click('.heroRow a');await act('fresh/placement-2');
 await p.waitForSelector('#code');
 await p.fill('#code','int buggy(void) { return 0 }');
 await act('check');await p.waitForSelector('.ladder button');
 await act('dhint');await p.fill('#pathPrediction','6 7');await act('dhint');
 await p.waitForSelector('.ladder .hint:nth-of-type(2)');
 await shot('guided');
 await p.fill('#code',answers['placement-2']);await act('submit');
 await p.waitForSelector('.pathFinish');
 assert.equal((await state()).optional,3);
 await go('connections','.bridge');assert.ok((await p.locator('.bridge').count())>=45);
 await go('lecture/A101','.bridgeStack .bridge[open]');
 await p.click('.bridge button');await p.waitForSelector('dialog[open]');await p.press('body','Escape');
 await go('library','.pilots');
 assert.equal(await p.locator('#shelfList .bookChoice a[href^="#discover/"]').count(),128);
 await go('map/H105.2','iframe.mapFrame');
 const frame=p.frameLocator('iframe.mapFrame');
 // The link shows where the skill sits. Its bubble opens the lecture after one notice
 // about the two unfinished lectures it builds on.
 await frame.locator('.miniline.here [data-nav="H105.2"]').click();
 assert.deepEqual(await frame.locator('#modal .chip').evaluateAll(list=>list.map(b=>b.dataset.nav)),['H102','C107']);
 await frame.locator('#modal [data-close]').last().click();
 assert.equal(await frame.locator('#modal[open]').count(),0);
 await frame.locator('.miniline.here .titlebtn').click();
 await frame.locator('#modal [data-open="H105"]').click();
 await p.waitForSelector('.contents a[href="#practice/H105"]');
 await p.click('.contents a[href="#discover/H105"]');
 await p.waitForSelector('#thought');
 assert.match(await p.innerText('#app'),/Build a trustworthy benchmark/);
 await go('practice/H105.2','#matches button');
 assert.match(await p.innerText('#matches'),/Across the second boundary/);
 await go('discover/A119','#thought');
 await p.fill('#thought','One way to reach zero.');
 await act('advanceIdea/1');
 assert.match(await p.innerText('#discovery'),/One way to reach zero/);
 assert.ok((await p.innerText('#discovery .callout')).length>70);
 await act('advanceIdea/2');
 assert.equal(await p.inputValue('#thought'),'');
 await p.fill('#thought','Now the boundary changed.');
 await act('advanceIdea/3');
 assert.match(await p.innerText('#discovery'),/Now the boundary changed/);
 await act('advanceIdea/4');
 await p.waitForSelector('#discovery .primary');
 await act('fresh/step-count');
 await p.waitForSelector('#code');
 await go('discover/L103','#thought');
 await act('advanceIdea/4');
 await act('fresh/challenge-l103');
 await p.waitForSelector('#code');
 await p.fill('#code','Independent investigation.');
 await act('dsubmit');
 await p.waitForSelector('.passnote');
 assert.match(await p.innerText('.passnote'),/Self-check/);
 await go('lecture/C107','[data-id="bench-c107"] textarea');
 assert.match(await p.innerText('[data-id="bench-c107"]'),/Guided build/);
 await p.fill('[data-id="bench-c107"] textarea',answers['bench-c107']);
 await act('inlineTest/bench-c107');
 await p.waitForSelector('[data-id="bench-c107"] .good');
 await go('recognition','#round');
 await act('beginRound');await p.waitForSelector('#timer');
 assert.equal(await p.locator('#round .answer').count(),0);
 await p.fill('#reasoning','My own approach.');await act('predictRound');
 await p.waitForSelector('.answers');
 await p.reload();await p.waitForSelector('.answers');
 assert.match(await p.innerText('#round'),/My own approach/);
 await shot('recognise');
 await act('finishRound/0');await p.waitForSelector('#round .callout');
 await p.setViewportSize({width:390,height:844});
 for(const [route,q] of [['recognition','#round'],['connections','.bridge'],['discover/H116','#thought'],['day/1','.hero'],['library','.pilots']]){
  await go(route,q);await shot('mobile-'+route.replace('/','-'));
 }
 fs.writeFileSync(path.join(home,'later'),'');
 await go('review','a[href="#return/1"]');
 await p.click('a[href="#return/1"]');await act('fresh/revisit-1');
 await p.waitForSelector('#code');await p.fill('#code',answers['revisit-1']);await act('submit');
 await p.waitForSelector('.passnote');
 assert.ok((await state()).days[0].placement.retained);
 await go('today','.dayPlan');
 assert.ok(await p.isVisible('.dayPlan[open] a[href="#review"]'));
 await p.click('a[href="#blind/changed-echo"]');
 await act('mystery/changed-echo');
 await p.waitForSelector('#code');
 assert.match(await p.innerText('.paper'),/Provided interface/);
 assert.doesNotMatch(await p.innerText('.paper'),/C107|Test driver/);
 await p.fill('#code',answers['changed-echo']);
 await act('submit');
 await p.waitForSelector('.passnote');
 assert.match(await p.innerText('.passnote'),/Independent transfer/);
 if((await (await p.request.get(url+'api/steps')).json()).simulator){
  await go('steps/build-s101','.stepPips');
  assert.doesNotMatch(await p.inputValue('#code'),/assign/);
  await p.fill('#code',answers['build-s101']);await act('stepCheck');
  await p.waitForSelector('#output .good');
  fs.writeFileSync(path.join(home,'again'),'');
  await go('review','#changedProblems a[href="#blind/changed-s101"]');
  await p.click('#changedProblems a[href="#blind/changed-s101"]');
  await act('mystery/changed-s101');await p.waitForSelector('#code');
  assert.match(await p.innerText('.paper h1'),/Mystery problem/);
  assert.match(await p.textContent('.runbar'),/Icarus/);
  await act('check');await p.waitForSelector('#output .wave .off');
  await p.fill('#code',answers['changed-s101']);await act('stepTrial');
  await p.fill('#stepInput','1 1 0 1 0');await act('stepSim');await p.waitForSelector('#trialResult .wave');
  await act('dismiss');await act('submit');await p.waitForSelector('.passnote');
  assert.match(await p.innerText('.passnote'),/Independent transfer/);
  await shot('delayed-sv');
 }
 assert.deepEqual(errors,[]);
 console.log('PASS challenges, skipped work, learning steps, evidence, bridges, recognition, mobile, delayed check');
})().catch(async e=>{
 console.error(e);
 if(p)console.error(p.url(), (await p.innerText('body')).slice(-1200));
 process.exitCode=1;
}).finally(async()=>{
 if(browser)await browser.close();
 server.kill();
 fs.rmSync(home,{recursive:true,force:true});
});
