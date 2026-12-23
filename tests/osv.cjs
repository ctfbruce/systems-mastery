// Check the optional local visual library without touching the learner's files.
const {chromium}=require('playwright');
const {spawn}=require('node:child_process');
const {createInterface}=require('node:readline');
const {mkdtempSync,rmSync}=require('node:fs');
const path=require('node:path'),os=require('node:os'),assert=require('node:assert/strict');
const home=mkdtempSync(path.join(os.tmpdir(),'mastery-osv-'));
const script=`from server import make_server
with make_server(0) as http:
    print(http.server_port,flush=True)
    http.serve_forever()`;
const child=spawn('python3',['-B','-u','-c',script],{cwd:path.resolve(__dirname,'..'),
 env:{...process.env,MASTERY_HOME:home},stdio:['ignore','pipe','inherit']});
let browser;
(async()=>{
 const port=await new Promise((resolve,reject)=>{
  createInterface({input:child.stdout}).once('line',resolve);
  child.once('exit',status=>reject(Error('Server exited with '+status)));
 });
 const base='http://127.0.0.1:'+port+'/';
 browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH});
 const page=await browser.newPage({viewport:{width:1280,height:800}});
 page.setDefaultTimeout(9000);
 const errors=[];
 page.on('pageerror',e=>errors.push(e.message));
 page.on('console',m=>{if(m.type()==='error')errors.push(m.text())});
 page.on('request',r=>{if(/^https?:/.test(r.url())&&!r.url().startsWith(base))errors.push(r.url())});
 const shelf=page.locator('button[data-action="osAnimations"]');
 const go=async(route,selector)=>{
  await page.goto(base+'#'+route);
  await page.locator(selector).first().waitFor();
 };

 // A missing pack should never hide the underlying course.
 await page.route('**/api/osv',route=>route.fulfill({json:{available:false}}));
 await go('library','#findLectures');
 assert.equal(await shelf.count(),0);
 await go('lecture/L124','#articleBody h1');
 assert.equal(await page.locator('.osvIntuition, #osvFrame').count(),0);
 assert.deepEqual(errors,[]);
 await page.unroute('**/api/osv');
 const pack=await (await page.request.get(base+'api/osv')).json();
 if(!pack.available)return console.log('Missing-pack checks passed. Install the archive to test playback.');
 const lessons=new Map(pack.lessons.map(l=>[l.id,l]));
 assert.equal(lessons.size,55);
 const {topics,intuition}=await page.evaluate(()=>window.osvLibrary);
 const {items}=await (await page.request.get(base+'api/library')).json();
 const linux=new Set();
 for(const [key,entries] of Object.entries(topics)){
  assert.ok(key.startsWith('K')||items[key],key);
  assert.ok(entries.length>0,key);
  assert.equal(new Set(entries.map(e=>e.id)).size,entries.length,key);
  for(const {id,step} of entries){
   assert.ok(lessons.get(id)?.steps[step-1],key+' → '+id+' step '+step);
   if(key.startsWith('L'))linux.add(id);
  }
 }
 // An animation sits only on pages that teach its subject. Three have no Linux lecture
 // of their own, and the shelf still lists all 55.
 assert.deepEqual([...lessons.keys()].filter(id=>!linux.has(id)).sort(),['inside-the-computer','raid','what-is-an-os']);
 for(const key of ['L101','L134','C102','C103','C104','C105','C106','C111','C114'])assert.equal(topics[key],undefined,key);
 assert.deepEqual(Object.keys(intuition).sort(),Object.keys(topics).sort());

 await page.reload();
 await go('library','#findLectures');
 const iframe=page.locator('#osvFrame'),player=page.frameLocator('#osvFrame');
 const check=async({id,step},key)=>{
  try{
   await player.locator('.stage svg').first().waitFor();
  }catch(error){
   console.error('Animation failed to load',key,id,step,errors,await iframe.getAttribute('src'));
   throw error;
  }
  assert.equal(await iframe.getAttribute('sandbox'),'allow-scripts');
  assert.equal(await iframe.getAttribute('src'),'/osv/player.html'+(key?'?inline='+key:'')+'#/'+id+'/'+step);
  assert.equal(await player.locator('#title').textContent(),lessons.get(id).steps[step-1]);
  if(!key||topics[key].length>1)assert.equal(await page.locator(key?'#osvTopics':'#osvPick').inputValue(),id);
 };
 const close=async()=>{
  await page.keyboard.press('Escape');
  await iframe.waitFor({state:'detached'});
 };
 assert.equal(await iframe.count(),0);
 await shelf.click();
 assert.equal(await page.locator('#osvPick option').count(),lessons.size);
 await page.selectOption('#osvPick','page-replacement');
 await check({id:'page-replacement',step:1});
 await player.locator('#next').click();
 assert.equal(await player.locator('#title').textContent(),'FIFO');
 await close();

 if(pack.labs){
  await shelf.click();
  const lab=page.frameLocator('#osvLabFrame'),toggle=page.locator('#osvLab');
  assert.ok(await toggle.isHidden());
  for(const [slug,kind] of [['page-replacement','memory'],['scheduling-basics','cpu'],['deadlock-conditions','bank']]){
   await page.selectOption('#osvPick',slug);
   await player.locator('#next').click();
   await toggle.click();
   await lab.locator('.ol-stage svg').first().waitFor();
   assert.equal(await page.locator('#osvLabFrame').getAttribute('sandbox'),'allow-scripts');
   if(kind==='memory'){
    const faults=lab.locator('.ol-stats strong').first();
    assert.equal(await faults.innerText(),'9');
    await lab.locator('[name=count]').selectOption('4');
    assert.equal(await faults.innerText(),'10');
   }else if(kind==='cpu'){
    await lab.locator('[name=policy]').selectOption('SRTF');
    assert.match(await lab.locator('.ol-progress').innerText(),/^SRTF/);
   }else{
    const sequence=lab.locator('#ol-sequence');
    await lab.locator('[name=scenario]').selectOption('Circular wait');
    assert.match(await sequence.innerText(),/^Unresolved/);
    await lab.locator('[data-do=recover]').click();
    assert.match(await sequence.innerText(),/^Completion order/);
   }
   await lab.locator('[data-do=next]').click();
   await lab.locator('button[type=submit]').click();
   assert.match(await lab.locator('.ol-progress').innerText(),/1 of /);
   await toggle.click();
   assert.equal(await player.locator('#title').innerText(),lessons.get(slug).steps[1]);
  }
  await toggle.click();
  await lab.locator('[data-do=next]').click();
  await close();
 }

 const routes=process.env.SM_ALL_OSV==='1'?Object.keys(topics):['L117','L124','H110','K103','C117'];
 const openInline=async(route,key)=>{
  // A paired lesson leads with its task. Its animation waits, closed, after the reading.
  const lesson=route.startsWith('lesson/');
  await go(route,'.osvIntuition[data-topic="'+key+'"]'+(lesson?'':' #osvFrame'));
  assert.equal(await page.locator('#dialog[open],.osvWatch').count(),0);
  if(lesson){
   assert.equal(await page.locator('#lessonExercise ~ #lessonTheory .lessonChapter + .osvIntuition .osvToggle[aria-expanded=false]').count(),1);
   assert.equal(await page.locator('#osvFrame').count(),0);
   assert.deepEqual(await page.locator('.runbar button').allInnerTexts(),['Try input','Run checks','Submit']);
   await page.click('.osvToggle');
  }else assert.equal(await page.locator('h1 + .osvIntuition').count(),1);
  await check(topics[key][0],key);
  assert.equal(await player.locator('.step-card__body').first().textContent(),intuition[key]);
 };
 for(const key of routes){
  const route=key.startsWith('K')?'steps/step-'+key.toLowerCase()+'-1':'lecture/'+key;
  await openInline(route,key);
  const history=await page.evaluate(()=>window.history.length);
  if(topics[key].length>1){
   assert.equal(await page.locator('#osvTopics option').count(),topics[key].length);
   const other=topics[key].at(-1);
   await page.selectOption('#osvTopics',other.id);
   await check(other,key);
  }
  assert.equal(await page.evaluate(()=>window.history.length),history);
  assert.equal(page.url(),base+'#'+route);
 }
 // Start in the split editor, navigate the animation and expand the notes.
 // Nothing should take over the page, scroll inside the frame or replace the draft.
 for(const [route,key] of [['lesson/L106','L106'],['lesson/L111','L111'],['steps/step-k103-1','K103']]){
  await openInline(route,key);
  const editor=page.locator('#code');
  await editor.fill('/* unfinished edit */');
  const history=await page.evaluate(()=>window.history.length);
  await player.locator('#next').click();
  const title=await player.locator('#title').innerText();
  await player.locator('#notesToggle').click();
  await player.locator('#extra').waitFor();
  await page.waitForFunction(()=>document.querySelector('#osvFrame').style.height!=='');
  await page.click('.osvToggle');
  assert.ok(await iframe.isHidden());
  await page.click('.osvToggle');
  assert.equal(await player.locator('#title').innerText(),title);
  if(key==='K103'&&pack.labs){
   await page.click('#osvLab');
   const lab=page.frameLocator('#osvLabFrame');
   await lab.locator('[data-do=next]').click();
   await page.keyboard.press('Escape');
   await page.locator('#osvLabFrame').waitFor({state:'detached'});
   assert.equal(await player.locator('#title').innerText(),title);
  }
  assert.equal(await editor.inputValue(),'/* unfinished edit */');
  assert.equal(await page.evaluate(()=>window.history.length),history);
  assert.equal(page.url(),base+'#'+route);
 }
 await page.setViewportSize({width:355,height:780});
 await openInline('lesson/L124','L124');
 if(pack.labs){
  const picker=page.locator('#osvTopics');
  assert.ok(await picker.evaluate(el=>el.clientWidth>=el.parentElement.clientWidth-24));
  await page.click('.osvToggle');
  assert.ok(await page.locator('#osvLab').isHidden());
  await page.click('.osvToggle');
  await page.click('#osvLab');
  await page.frameLocator('#osvLabFrame').locator('.ol-stage svg').first().waitFor();
  await page.click('#osvLab');
  assert.equal(await player.locator('#title').textContent(),'No free frame');
 }
 await player.locator('#notesToggle').click();
 await page.waitForFunction(()=>document.querySelector('#osvFrame').offsetHeight>450);
 assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
 assert.equal(page.context().pages().length,1);
 assert.deepEqual(errors,[]);
 console.log('OS visuals passed for '+Object.keys(topics).length+' topics and '+lessons.size+
             ' lessons. Opened the player on '+routes.length+' course pages.');
})().catch(e=>{console.error(e);process.exitCode=1}).finally(async()=>{
 await browser?.close();
 child.kill();
 rmSync(home,{recursive:true,force:true});
});
