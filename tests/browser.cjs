const fs=require('node:fs'), assert=require('node:assert/strict'), cp=require('node:child_process');
const {once}=require('node:events'), readline=require('node:readline');
// Optional, requires Playwright with Chromium. No data in your normal profile is touched.
const {chromium}=require('playwright');
const executablePath=process.env.CHROMIUM_PATH;
const cwd=require('node:path').resolve(__dirname,'..');
const py=[
 'import os, json, datetime as dt',
 'from pathlib import Path',
 'import training, server',
 'with server.make_server(port=0,home=Path(os.environ["MASTERY_HOME"])) as httpd:',
 '    assert httpd.course.home == Path(os.environ["MASTERY_HOME"])',
 '    assert httpd.course.state()["done"] == 0',
 '    start=dt.date.today()',
 '    httpd.course.clock=lambda: start+dt.timedelta(days=int((httpd.course.home/"tomorrow").exists()))',
 '    tasks=[dict(id=t["id"],kind=t["kind"],title=t["title"],answer=t.get("answer"),solution=t.get("solution"),total=len(t.get("cases",[])),day=training.TASK_DAY[t["id"]]) for t in training.TASKS.values()]',
 '    if os.environ.get("SM_WORKSHOPS"):',
 '        with httpd.course.db() as db:',
 '            for t in tasks[:6]:',
 '                httpd.course.log(db,t["id"],"submit",False,t["solution"] or t["answer"],dict(ok=True),100)',
 '    first_lab=training.LABS[1][0]',
 '    print(json.dumps(dict(port=httpd.server_port,tasks=tasks,lab=first_lab,answers={k:c["answer"] for k,c in training.CARDS.items()})),flush=True)',
 '    httpd.serve_forever()'
].join('\n');

async function bootstrap(server){
 const lines=readline.createInterface({input:server.stdout});
 return new Promise((resolve,reject)=>{
  const timer=setTimeout(()=>reject(new Error('Server startup timed out')),12000);
  lines.once('line',s=>{
   clearTimeout(timer);
   try{resolve(JSON.parse(s))}catch(e){reject(e)}
  });
  server.once('error',e=>{clearTimeout(timer);reject(e)});
  server.once('exit',(code,signal)=>{clearTimeout(timer);reject(new Error('Server exited '+(code??signal)))});
 });
}

(async()=>{
 const home=fs.mkdtempSync('/tmp/sm-training-pilot-');
 const env={...process.env,MASTERY_HOME:home,PYTHONDONTWRITEBYTECODE:'1'};
 const server=cp.spawn('python3',['-B','-u','-c',py],{cwd,env,stdio:['ignore','pipe','inherit']});
 let browser,p;
 const errors=[];
 try{
  const {port,tasks,answers,lab}=await bootstrap(server);
  const root='http://127.0.0.1:'+port;
  assert.equal(tasks.length,36);
  console.log('Isolated run at',root,'with',tasks.length,'tasks, in',home);
  browser=await chromium.launch({headless:true,executablePath});
  p=await browser.newPage({viewport:{width:1366,height:768}});
  p.on('pageerror',e=>{console.error(e);errors.push(String(e))});
  p.on('response',r=>{if(!r.ok()){const e=r.status()+' '+r.url();errors.push(e);if(r.status()!==409)console.error(e)}});
  p.on('console',m=>{if(m.type()==='error'&&!m.text().includes('409 (Conflict)'))errors.push(m.text())});
  p.setDefaultTimeout(5500);
  const state=async()=>await (await p.request.get(root+'/api/state')).json();
  if(process.env.SM_WORKSHOPS){
   const action=name=>p.locator('button[data-action="'+name+'"]').first().click();
   await p.goto(root+'/#today');
   await p.locator('.carry').click();
   await p.locator('#note').waitFor();
   assert.match(await p.locator('.workshopHead').innerText(),/140 minutes/);
   await p.locator('#note').fill('This draft must survive.');
   await action('pace/1');
   await p.locator('#focusMinutes').fill('155');
   await action('setTime/1');
   await p.locator('.workshopHead').filter({hasText:'Time to reflect'}).waitFor();
   assert.equal(await p.locator('#note').inputValue(),'This draft must survive.');
   await action('pace/1');
   await action('autoTime/1');
   await p.locator('.workshopHead a').click();
   await p.locator('#code').waitFor();
   assert.equal(await p.locator('.paper h1').innerText(),lab.title);
   await p.locator('#code').fill(lab.solution);
   await action('submit');
   await p.locator('#output .good').waitFor();
   await p.locator('#advance a').click();
   await p.waitForFunction(title=>document.querySelector('.paper h1')?.textContent!==title,lab.title);
   await p.goto(root+'/#today');
   await p.reload();
   assert.equal((await state()).next,tasks[6].id);
   assert.equal((await state()).done,6);
   assert.equal((await state()).labsDone,1);
   await p.setViewportSize({width:390,height:844});
   await p.locator('.carry').click();
   await p.locator('#note').waitFor();
   await p.locator('.labList summary').click();
   await p.locator('.labList .item.complete').waitFor();
   assert.equal(await p.locator('.labList .item').count(),5);
   assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true);
   assert.deepEqual(errors,[]);
   console.log('PASS existing progress, adaptive workshop list and plan correction, grade, next lab and phone display');
   return;
  }
  if(process.env.SM_NEGATIVE){
   const t=tasks[0],e=p.locator('#code');
   const action=name=>p.locator('button[data-action="'+name+'"]').first().click();
   await p.goto(root+'/#learn/'+tasks[1].id);
   await p.locator('a[href="#learn/'+t.id+'"]').first().click();
   await e.waitFor();
   await e.fill('#include <stdio.h>\nint main(void) { puts("hello"); fputs("debug",stderr); }');
   await p.getByRole('button',{name:'Run',exact:true}).click();
   await p.locator('#output pre').first().waitFor();
   assert.deepEqual(await p.locator('#output pre').allTextContents(),['hello\n','debug']);
   assert.equal(await p.locator('dialog[open]').count(),0);
   await e.fill('int main(void) {return 0}');
   await e.press('Control+Shift+Enter');
   await p.locator('#output .bad').waitFor();
   assert.match(await p.locator('#output').innerText(),/Compilation failed/);
   await e.fill('#include <stdio.h>\nint main(void) { putchar(getchar()); }');
   await action('trial');
   await p.locator('#stdin').fill('Banana');
   await action('experiment');
   await p.locator('#trialResult pre').waitFor();
   assert.equal(await p.locator('#trialResult pre').innerText(),'B');
   assert.equal((await state()).attempts,0);
   await action('dismiss');
   await action('run');
   await p.locator('#output pre').waitFor();
   assert.equal(await p.locator('#output pre').innerText(),'B');
   assert.equal((await state()).attempts,0);
   assert.equal((await state()).done,0);
   console.log('PASS one-click Run, diagnostics, shortcut and reuse of custom input without grading');
   const path=(await (await p.request.get(root+'/api/lesson/'+t.id)).json()).path;
   assert.ok(path.startsWith(home+'/'));
   const external='int main(void) {return 0;}';
   fs.writeFileSync(path,external);
   await e.fill('/* Unsaved */');
   await p.locator('#saved').filter({hasText:'File conflict'}).waitFor();
   assert.equal(fs.readFileSync(path,'utf8'),external);
   assert.equal(await e.inputValue(),'/* Unsaved */');
   await action('files');await action('reload');
   await p.waitForFunction(s=>document.querySelector('#code')?.value===s,external);
   console.log('PASS preview, external editor conflict and reload');
   await action('check');await p.locator('#output .bad').waitFor();
   assert.match(await p.locator('#output').innerText(),/Your output/);
   await e.fill('int main(void) {return 0}');
   await e.press('Control+Enter');
   await p.locator('#output .bad').waitFor();
   await p.locator('.repair summary').first().click();
   await p.locator('.repair[open]').waitFor();
   await action('hint');
   await p.locator('.hint').first().waitFor();
   await action('answer');await action('reveal');
   await p.locator('.worked[open]').waitFor();
   await e.fill(t.solution);
   await action('check');
   await p.locator('#output .good').waitFor();
   assert.equal((await state()).done,0);
   await action('submit');
   await p.locator('.passnote').filter({hasText:'with support'}).waitFor();
   const s=await state();
   assert.equal(s.done,1);assert.equal(s.independent,0);assert.equal(s.attempts,4);
   console.log('PASS bad output, Ctrl+Enter, compiler diagnostics, repair prompt, hints, reveal, check vs submit and assisted credit');
   await p.locator('.navMore>button').click();
   await p.locator('.navMenu a[href="#evolution"]').click();
   await p.locator('.evolution a[href="#history"]').click();
   await p.locator('button[data-action="record/1"]').click();
   await p.locator('dialog[open]').waitFor();
   assert.equal(await p.locator('dialog pre').last().textContent(),external);
   await action('dismiss');
   await p.locator('nav a[href="#map"]').click();
   const frame=p.frameLocator('iframe.mapFrame');
   await frame.locator('button.dot').first().click();
   await p.waitForURL(root+'/#lecture/C101');
   await p.locator('#articleBody h1').waitFor();
   await p.goto(root+'/#learn/'+t.id);
   await e.waitFor();
   assert.equal(await e.inputValue(),t.solution);
   // The app no longer asks for self-ratings. An imported one still shows as practised.
   const saved=await p.request.post(root+'/api/marks',{headers:{'X-Mastery':'week',Origin:root},data:{marks:{'H101.1':{level:1,when:99999}}}});
   assert.ok(saved.ok());
   assert.equal((await state()).marks['H101.1'].level,1);
   await p.goto(root+'/#map/H101.1');
   await frame.locator('.miniline.here .dot.done[data-nav="H101.1"]').waitFor();
   assert.equal(await frame.locator('#modal[open]').count(),0);
   assert.equal(await frame.locator('#due').isVisible(),false);
   console.log('PASS history and linked map');
   await p.goto(root+'/#today');
   await p.setViewportSize({width:390,height:844});
   await p.locator('.heroRow .cta').click();
   await p.locator('[data-action=jump]').click();
   await p.locator('#code').waitFor();
   assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true);
   await p.locator('nav a[href="#today"]').click();
   for (let n=1;n<=7;n++){
    await p.locator('a.dayrow[href="#day/'+n+'"]').click();
    await p.locator('.dayrow.sel[href="#day/'+n+'"]').waitFor();
    assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true);
   }
   console.log('PASS phone display, jump to editor and day previews');
   assert.deepEqual(errors,['409 '+root+'/api/save']);
   return;
  }
  let cases=0,codes=0,quizzes=0;
  for(const [i,t] of tasks.entries()){
   console.log('Day '+t.day+' ['+(i+1)+'/'+tasks.length+'] '+t.id);
   if(i===0||t.day!==tasks[i-1].day){
    await p.goto(root+'/#today');
    // A new learner sees the guided step first. The week opens from the list below it.
    if(i===0)await p.locator('.alsoToday a[href="#day/1"]').click();
    await p.locator('a.warm[href="#warm/'+t.day+'"]').click();
    await p.locator('.reader details summary').click();
    await p.locator('.reader details[open] p').waitFor();
    await p.locator('button[data-action="warmed/'+t.day+'"]').click();
    await p.waitForURL(root+'/#learn/'+t.id);
   }else await p.waitForURL(root+'/#learn/'+t.id);
   await p.waitForFunction(title=>document.querySelector('.paper h1')?.textContent===title,t.title);
   assert.equal(await p.locator('.passnote').count(),0);
   assert.equal(await p.evaluate(id=>taskRepairs[id]?.length,t.id),3);
   assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true);
   if(t.kind==='code'){
    await p.locator('#code').fill(t.solution);
    codes++;
   }else{
    const choice=p.locator('button[data-answer="'+t.answer+'"]');
    await choice.click();
    assert.equal(await choice.getAttribute('aria-pressed'),'true');
    quizzes++;
   }
   const [response]=await Promise.all([
    p.waitForResponse(r=>r.url()===root+'/api/grade',{timeout:20000}),
    p.locator('button[data-action=submit]').click()
   ]);
   const result=await response.json();
   assert.equal(result.ok,true,JSON.stringify(result).slice(-1400));
   if(t.kind==='code'){
    assert.equal(result.passed,t.total);
    cases+=result.passed;
   }
   await p.locator('.passnote').waitFor();
   await p.locator('#advance a, #advance button').first().waitFor();
   await p.locator('#output .good').waitFor();
   assert.match(await p.locator('.passnote').innerText(),/independently/i);
   const advance=p.locator('#advance a, #advance button').first();
   const dest=(await advance.getAttribute('href'))||(await advance.getAttribute('data-action'));
   const next=tasks[i+1];
   if(!next||next.day!==t.day){
    assert.equal(dest,'#reflect/'+t.day);
    await p.reload();
    await p.locator('.passnote').waitFor();
    if(t.kind==='code')assert.equal(await p.locator('#code').inputValue(),t.solution);
    await advance.click();
    await p.locator('#note').waitFor();
    const note='Debrief for day '+t.day;
    await p.locator('#note').fill(note);
    await Promise.all([p.waitForResponse(r=>r.url()===root+'/api/note'),p.locator('button[data-action="note/'+t.day+'"]').click()]);
    const s=await state();
    assert.equal(s.days[t.day-1].warm,true);assert.equal(s.days[t.day-1].note,note);
    assert.equal(s.done,i+1);assert.equal(s.next,next?.id??null);assert.equal(s.independent,i+1);
    console.log('Day '+t.day+' saved. Progress '+s.done+'/'+s.total+', '+cases+' cases');
   }else{
    assert.ok(['#learn/'+next.id,'break/'+next.id].includes(dest),dest);
    await advance.click();
    if(dest.startsWith('break/'))await p.locator('dialog a[href="#learn/'+next.id+'"]').click();
   }
  }
  const s=await state();
  assert.equal(s.attempts,36);assert.equal(s.total,36);assert.equal(s.done,36);
  assert.equal(s.independent,36);assert.equal(s.reviews,0);assert.equal(s.next,null);
  assert.ok(s.upcoming);
  fs.writeFileSync(home+'/tomorrow','1');
  let reviewed=0;
  while(reviewed<28){
   await p.goto(root+'/#review');
   await p.reload();
   const now=await state();
   assert.equal(now.due,28-reviewed);
   assert.equal(now.queue.length,Math.min(8,now.due));
   await p.locator('button[data-action=recall]').click();
   for(const k of now.queue){
    const right=answers[k];
    const choice=reviewed===0?Number(right===0):right;
    await p.locator('button[data-action=rate]').waitFor();
    await p.locator('button[data-answer="'+choice+'"]').click();
    const [response]=await Promise.all([p.waitForResponse(r=>r.url()===root+'/api/review'),p.locator('button[data-action=rate]').click()]);
    const graded=await response.json();
    assert.equal(graded.ok,reviewed!==0);
    assert.equal(graded.answer,right);
    await p.locator('button.winner').waitFor();
    assert.equal(await p.locator('button.winner').getAttribute('data-answer'),String(right));
    assert.equal(await p.locator('button.picked').getAttribute('data-answer'),String(choice));
    const days=(Date.parse(graded.due)-Date.parse(now.today))/86400000;
    assert.equal(days,reviewed===0?1:3);
    await p.locator(graded.ok?'#reviewAnswer .good':'#reviewAnswer .bad').waitFor();
    await p.locator('button[data-action=more]').click();
    reviewed++;
   }
   await p.locator('h1').filter({hasText:'Review complete'}).waitFor();
   console.log('Recall',reviewed,'/ 28 saved');
  }
  const after=await state();
  assert.equal(after.reviews,28);
  assert.equal(after.due,0);
  assert.equal(after.done,36);
  assert.deepEqual(errors,[]);
  await p.goto(root+'/#history');
  await p.locator('[data-action="record/4"]').click();
  await p.locator('dialog[open]').waitFor();
  assert.match(await p.locator('dialog').innerText(),/Your choice/);
  console.log('PASS',codes,'programs,',cases,'cases,',quizzes,'quizzes. Next reviews',s.upcoming);
 }catch(e){
  if(p) {
   console.error('At',p.url());
   console.error((await p.locator('body').innerText({timeout:1250}).catch(()=>'' )).slice(-1650));
   
  }
  throw e;
 }finally{
  if(browser)await browser.close().catch(()=>{});
  if(server.pid && server.exitCode===null && server.signalCode===null){
   const done=once(server,'exit');server.kill('SIGTERM');await done;
  }
  fs.rmSync(home,{recursive:true,force:true});
 }
})().catch(e=>{console.error(e);process.exitCode=1});
