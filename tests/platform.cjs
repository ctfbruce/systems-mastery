// Real HTTP, Chromium and isolated GCC. Never point this test at a running server.
const fs=require('node:fs'),os=require('node:os'),cp=require('node:child_process');
const path=require('node:path'),assert=require('node:assert/strict'),{chromium}=require('playwright');
const cwd=path.resolve(__dirname,'..'), home=fs.mkdtempSync(path.join(os.tmpdir(),'mastery-ui-'));
const env={...process.env,MASTERY_HOME:home,MASTERY_INTERVIEW_PROVIDER:'',PYTHONDONTWRITEBYTECODE:'1'};
const script=`from server import make_server
from training import CATALOGUE
import json,os,codex_cli,providers
# Exercise the CLI consent and session UI without ever running a live model.
def fake_codex(model,encoded,tools,cancelled):
    if tools[0][0]=='probe':
        data=json.loads(encoded)['evidence']
        assert len(tools)==1
        if data['role']=='Ada':
            assert data['questions'][-1]['answer']=='Use quotient and remainder.'
            return 'probe',dict(text='Which remainders force another row?')
        assert data['questions'][0]['code']==CATALOGUE['repair-round']['solution']
        return 'probe',dict(text='Why did you test nine bottles?')
    if tools[0][0]=='clarify':
        data=json.loads(encoded)['evidence']
        assert len(tools)==1 and data['target']['role']=='Lin'
        assert b'private draft' not in encoded and b'private source' not in encoded
        if data['candidateQuestion']=='Can n be zero?':
            import time
            time.sleep(0.6)
            return 'clarify',dict(text='Yes, zero is in range.')
        assert data['questions'][-1]['interviewer']=='Yes, zero is in range.'
        return 'clarify',dict(text='The upper limit is 600 bottles.')
    if tools[0][0]=='evaluate':
        return 'evaluate',{k:'Synthetic CLI assessment' for k in providers.REPORT_FIELDS}
    return 'present',dict(text='Synthetic CLI follow-up',hint='',feedback='',depth='hold')
codex_cli.installation=lambda: ('fixture','fixture')
codex_cli.invoke=fake_codex
os.environ.update(MASTERY_INTERVIEW_PROVIDER='codex',MASTERY_INTERVIEW_MODEL='',MASTERY_INTERVIEW_CALLS='6')
http=make_server(0)
assert str(http.course.home)==os.environ["MASTERY_HOME"]
print(json.dumps([http.server_port,{k:v.get('solution') for k,v in CATALOGUE.items() if k in ['repair-round','repair-packs','step-count','two-words','lab-a104','lab-l128','lab-h126','skill-h101-finite-state-machines','skill-l102-identify-an-object']}]),flush=True)
http.serve_forever()`;
const server=cp.spawn('python3',['-B','-u','-c',script],{cwd,env,stdio:['ignore','pipe','inherit']});
let browser,page;
(async()=>{
 const [port,sol]=await new Promise((res,rej)=>{
  require('node:readline').createInterface({input:server.stdout}).once('line',x=>res(JSON.parse(x)));
  server.once('exit',()=>rej(Error('server exited')));
 });
 const base='http://127.0.0.1:'+port+'/';
 browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH,headless:true});
 const p=page=await browser.newPage({viewport:{width:1366,height:880}});
 const errors=[];
 p.setDefaultTimeout(6000);
 p.on('pageerror',e=>{errors.push(e.message); console.log('PAGE ERROR',e)});
 p.on('response',r=>{if(r.status()>=400)errors.push(r.status()+' '+r.url())});
 p.on('console',m=>{if(m.type()==='error')console.error(m.text())});
 const act=a=>p.locator('[data-action="'+a+'"]').first().click();
 const wait=q=>p.locator(q).first().waitFor();
 const go=async(hash,q)=>{await p.goto(base+'#'+hash);await wait(q)};
 const shot=async name=>{
  const overflow=await p.evaluate(()=>[innerWidth,document.documentElement.scrollWidth]);
  if(overflow[1]>overflow[0]+1)console.error('overflow',name,overflow);
  if(process.env.SM_SHOTS)await p.screenshot({path:path.join(process.env.SM_SHOTS,name+'.png')});
  assert.ok(overflow[1]<=overflow[0]+1,name+' overflow');
 };
 await go('today','.hero');await shot('today');
 assert.equal(await p.locator('nav>a').count(),5);
 assert.equal(await p.locator('nav .navMenu a').count(),2);
 assert.equal(await p.locator('nav>a[href="#cpu"]').count(),1);
 await act('settings');await p.selectOption('#frequency','Often');await act('prefs');
 await p.locator('dialog').waitFor({state:'hidden'});
 await go('practice','#matches .item');await shot('practice');
 for(const i of [1,2,3,4,5,6,7,8,9,0])await p.selectOption('#mode',String(i));
 await p.selectOption('#subject','C');await p.selectOption('#topic','C101');await p.selectOption('#skill','C101.5');
 await p.selectOption('#level','Foundation');await p.selectOption('#format','Debugging');
 await p.selectOption('#duration','5');await p.selectOption('#status','Unseen');
 await act('choose/repair-round');await act('blank/repair-round');
 await wait('#code');assert.equal(await p.inputValue('#code'),'');
 await p.fill('#code',sol['repair-round']);await act('check');await wait('#output .good');await act('submit');
 await wait('.passnote');await wait('.quick');await act('defer');
 await go('practice','#matches');await act('clearFilter');await wait('#matches .item');
 assert.equal(await p.inputValue('#status'),'');
 await p.selectOption('#mode','9');await act('choose/repair-round');
 await act('personal/repair-round');await wait('#timer');
 await go('practice','#matches');await act('surprise');await wait('dialog .quick');await act('accept');
 await wait('#timer');await go('evolution','.evolution');await shot('evolution');
 await p.locator('.domain>summary').first().click();await p.selectOption('#span','180');await wait('.evolution');
 await go('library','.pilots');await shot('library');
 for(const [id,expected] of [['A119','Store 6'],['L106','ABAFCA'],['H116','Read 2']]){
  await go('lecture/'+id,'.trace');await act('traceJump');await p.click('[data-step=last]');
  const trace=await p.innerText('.traceState');
  assert.ok(trace.includes(expected),id+' '+trace);
  await p.click('[data-step=prev]');await p.click('[data-step=next]');
  assert.equal(await p.innerText('.traceState'),trace);
  await shot(id);
  await p.click('[data-step=first]');
  if(id==='A119'){
   await p.fill('[name=closed]','1,3');await p.click('[data-step=last]');
   assert.match(await p.innerText('.traceState'),/Store 0/);
   await p.click('#bookNotes summary');await p.fill('#readingNotes','Check the empty route.');
   await act('bookmark/1');await act('saveNotes');
   await p.reload();await wait('.trace');assert.equal(await p.inputValue('#readingNotes'),'Check the empty route.');
   await act('inlineTest/step-six/1');await wait('.inlineCheck .good');
   await p.fill('[data-id=step-count] textarea',sol['step-count']);
   await p.locator('[data-id=step-count] .inlineState').filter({hasText:'Saved locally'}).waitFor();
   await p.reload();await wait('[data-id=step-count] textarea');
   assert.equal(await p.inputValue('[data-id=step-count] textarea'),sol['step-count']);
   await act('inlineTest/step-count');
   await wait('[data-id=step-count] .good');
  }else if(id==='L106'){
   await p.fill('[name=ops]','a b c');await p.click('[data-step=last]');assert.match(await p.innerText('.traceState'),/output ABA/);
  }else{
   await p.selectOption('[name=layout]','split');await p.click('[data-step=last]');assert.match(await p.innerText('.traceState'),/0 invalidations/);
  }
 }
 await go('lecture/C111','[data-id="two-objects"] textarea');
 await act('example/Makefile');await wait('dialog pre');await act('dismiss');
 await p.fill('[data-id="two-objects"] textarea','echo draft');await act('fullInline/two-objects');
 await wait('#code');assert.equal(await p.inputValue('#code'),'echo draft');
 await go('lecture/L106','[data-action="example/README.md"]');
 await act('example/README.md');await wait('dialog h1');await act('dismiss');
 for(const topic of ['A104','L128','H126']){
  const id='lab-'+topic.toLowerCase(), box='[data-id="'+id+'"]';
  await go('lecture/'+topic,box+' textarea');
  await act('jumpLab/'+id);
  await p.locator(box+' summary').filter({hasText:'Example'}).click();
  assert.match(await p.innerText(box),/Expected output/);
  if(topic==='L128')await shot('directory-lab');
  await act('inlineTest/'+id);
  await wait(box+' [role=status] a');
  assert.match(await p.innerText(box),/mismatch/i);
  await p.fill(box+' textarea',sol[id]);
  await act('inlineTest/'+id);await wait(box+' .good');
 }
 // A lecture with no embedded box has one way to its exercise: the lesson page.
 await go('lecture/H101','.graded a[href="#lesson/H101"]');
 assert.equal(await p.locator('.contents a[href^="#lesson/"]').count(),1);
 await p.click('.graded a');await wait('#lessonExercise');
 // A Build section says where its project happens. The checked exercise has its own heading.
 await go('lecture/L123','.gradedIntro + .inlineCheck[data-id="lab-l123"]');
 assert.equal(await p.innerText('.gradedIntro h2'),'Graded exercise');
 assert.match(await p.innerText('#articleBody h2:has-text("Build it") + .placeNote'),/disposable Linux guest[^]*does not run or check it/);
 assert.match(await p.innerText('#outline'),/Surprise round\s+☆\s+Graded exercise/);
 await p.click('.placeNote [data-action="jumpLab/lab-l123"]');
 await go('lecture/L101','.gradedIntro a[href="#lesson/L101"]');
 assert.match(await p.innerText('.placeNote.page'),/checks the graded exercise at the end of this page[^]*own terminal or notes/);
 assert.match(await p.innerText('.placeNote:not(.page)'),/your own machine[^]*does not run or check it/);
 await go('lecture/S101','.placeNote.here a[href="#steps/step-s101-6"]');
 assert.equal(await p.innerText('.gradedIntro h2'),'Guided steps');
 await wait('.gradedIntro a[href="#steps/step-s101-1"]');
 await go('lecture/H116','.trace');
 assert.equal(await p.locator('.gradedIntro').count(),0);
 await go('lecture/C104','#skillChecks');
 await act('jumpSkills');await shot('skill-checks');
 const openCheck=async id=>{
  await p.locator('#skillChecks a[href="#studio/'+id+'"]').click();
  await act('fresh/'+id);
 };
 await openCheck('skill-c104-field-layout');
 await wait('#code');assert.match(await p.innerText('.paper'),/Partial check/);
 await p.fill('#code','7 12');await act('dsubmit');await wait('#output .bad');
 await p.reload();await wait('#code');assert.equal(await p.inputValue('#code'),'7 12');
 await p.fill('#code','8, 12');await act('dsubmit');await wait('.passnote');
 await p.getByText('Still to demonstrate').waitFor();
 await wait('a[href="#studio/notebook-c104-field-layout"]');
 await p.getByText('Return to lecture').click();await wait('#skillChecks');
 await p.locator('#skillChecks a').filter({hasText:'Passed without hints'}).first().click();
 await wait('a[href^="#draft/"]');await p.getByText('Review last pass').click();
 await wait('.passnote');await p.getByText('Return to lecture').click();await wait('#skillChecks');
 await openCheck('skill-c104-named-alternatives');
 await p.locator('.answer').filter({hasText:'.kind = 7'}).click();
 await act('dsubmit');await wait('#output .bad');await act('dreveal');
 await p.locator('.worked strong').filter({hasText:'.kind = REMOVE'}).waitFor();
 await p.locator('.answer').filter({hasText:'.kind = REMOVE'}).click();
 await act('dsubmit');await wait('.passnote');assert.match(await p.innerText('.passnote'),/with support/);
 for(const [topic,id] of [['H101','skill-h101-finite-state-machines'],['L102','skill-l102-identify-an-object']]){
  await go('lecture/'+topic,'#skillChecks');
  await openCheck(id);await wait('#code');await act('check');await wait('#output .bad');
  await p.fill('#code',sol[id]);await act('submit');await wait('.passnote');
 }
 await go('practice/skills','#matches');
 assert.equal(await p.innerText('#count'),'632 exercises');
 for(const [label,count] of [['Direct checks',153],['Partial checks',479],['Skill checks',632]]){
  await p.selectOption('#mode',{label});
  assert.equal(await p.innerText('#count'),count+' exercises');
 }
 await act('clearFilter');
 if(process.env.SM_ALL_LECTURES){
  const library=await (await p.request.get(base+'api/library')).json();
  for(const k of Object.keys(library.items)){
   await p.goto(base+'#lecture/'+k);
   await p.locator('#articleBody h1').filter({hasText:k}).first().waitFor();
   assert.equal(await p.locator('.graded :is(button,a)').count(),1,k);
   if(k[0]==='C')assert.ok(await p.locator('#articleBody a[href^="#steps/step-'+k.toLowerCase()+'-"]').count(),k);
   const mismatches=await p.evaluate(()=>{
    const article=document.querySelector('#articleBody');
    const links=[...article.querySelectorAll('a')].filter(a=>!a.hash&&!a.href.startsWith('https://')&&!a.href.startsWith('http://'));
    // The app's own sandboxed animation frame is allowed. Lecture text must not add frames or scripts.
    return [links.length,article.querySelectorAll('script,iframe:not(.osvIntuition iframe)').length,document.documentElement.scrollWidth>innerWidth];
   });
   assert.deepEqual(mismatches,[0,0,false],k);
  }
  console.log('Opened',Object.keys(library.items).length,'lectures');
 }
 await go('studio/round-01','[data-action="fresh/round-01"]');await act('fresh/round-01');
 await wait('#timer');await p.fill('#code','int main(void){return 0;}');
 await act('run');await wait('#output pre');await act('submit');await wait('.passnote');
 await go('studio/two-words','[data-action="fresh/two-words"]');await act('fresh/two-words');await wait('#code');
 await p.fill('#code',sol['two-words']);await act('submit');await wait('.passnote');
 await go('studio/row-lab','[data-action="fresh/row-lab"]');await act('fresh/row-lab');await act('measure');await wait('#samples pre');
 await p.fill('#code','Hypothesis: stride matters\nControls: hold size fixed\nCorrectness: checksum\nReproduce: same probe\nUnits: ticks\nBaseline: 1 2 3\nVariant: 2 1 3\nInterpretation: mixed\nAlternative: noise');
 await act('dsubmit');await wait('.passnote');assert.match(await p.innerText('#output'),/human review/);
 await go('interview','#level');await shot('interview');
 await act('launch/new');await wait('#reply');await shot('room');
 await p.fill('#reply','Count complete rows and add one for a nonzero remainder.');
 await act('compose/ask');await p.fill('#inquiry','Can there be zero items?');
 await p.getByText('Saved locally',{exact:true}).waitFor();await p.reload();await wait('#inquiry');
 assert.equal(await p.inputValue('#inquiry'),'Can there be zero items?');
 await p.press('#inquiry','Control+Enter');await p.getByText('Ada · Clarification',{exact:false}).waitFor();
 assert.match(await p.innerText('#messages'),/nonnegative/);assert.equal(await p.inputValue('#inquiry'),'');
 await p.press('#inquiry','Escape');await wait('#reply');
 assert.match(await p.inputValue('#reply'),/complete rows/);
 await p.press('#reply','Control+Enter');await wait('[data-action="iv/move"]');
 assert.match(await p.innerText('#messages'),/Ada · Follow-up 1/);
 assert.match(await p.innerText('#messages'),/17 items/);
 assert.match(await p.innerText('.problem'),/Question 1 · Follow-up 1/i);
 await p.fill('#reply','Two rows can only hold sixteen items.');await act('iv/answer');
 await p.getByText('Ada · Follow-up 2',{exact:false}).waitFor();await shot('follow-up');
 await p.fill('#reply','One fewer row must have capacity strictly less than n.');await act('iv/answer');
 await wait('[data-action="iv/submit"]');
 await p.fill('#code',sol['repair-round']);await act('iv/test');await wait('#output .good');
 await act('iv/submit');await wait('.problem small');await act('iv/pause');await wait('[data-action="iv/resume"]');
 await p.reload();await act('iv/resume');await wait('#reply');assert.equal(await p.inputValue('#code'),sol['repair-round']);
 await p.fill('#reply','Zero and exact multiples need no extra carton.');await act('iv/answer');
 await p.getByText('Lin · Follow-up 1',{exact:false}).waitFor();await shot('code-defense');
 assert.equal(await p.locator('[data-action="iv/submit"]').count(),0);
 assert.equal(await p.inputValue('#code'),sol['repair-round']);
 await act('iv/finish');await wait('#replay');await shot('report');
 assert.match(await p.innerText('.report'),/Open follow-ups · Q2.1/);
 await act('replay');await wait('#replay li');assert.match(await p.innerText('#replay'),/Can there be zero items\?/);
 await p.fill('#dispute','Can we verify this assumption?');await act('dispute');
 await p.getByText('Unresolved · Can we verify this assumption?').waitFor();
 await act('again/retry');await act('launch/retry');await wait('#reply');await act('iv/finish');await wait('#replay');
 await go('session/1','#replay');await act('again/rematch');await act('launch/rematch');await wait('#reply');
 assert.match(await p.innerText('#messages'),/pages/);
 await go('evolution','.evolution');await wait('.domain>summary');
 await p.locator('.domain>summary').first().click();
 await p.locator('.domain .branch>summary').first().click();
 await p.locator('.domain .branch .branch>summary').first().click();await wait('.facet');
 const download=p.waitForEvent('download');await act('exportReport');const exported=await download;
 const data=JSON.parse(fs.readFileSync(await exported.path(),'utf8'));
 assert.ok(data.completed>=3);
 assert.ok(data.rows.some(r=>r.exercise==='repair-round'&&r.counted&&r.ok));
 const note=data.rows.find(r=>r.exercise==='row-lab');
 assert.ok(note&&!note.counted&&!note.verified);
 assert.ok(data.openWork['H109.7'].communication.includes(note.id));
 assert.ok(!data.skills['H109.7']?.communication);
 await go('history','[data-action="record/'+note.id+'"]');
 assert.match(await p.locator('[data-action="record/'+note.id+'"]').innerText(),/Ungraded record/);
 await act('record/'+note.id);await wait('dialog pre');await act('dismiss');
 await p.setViewportSize({width:390,height:844});
 await go('lecture/H101','#skillChecks');await act('jumpSkills');await shot('mobile-skill-checks');
 await openCheck('skill-h101-overflow');await wait('#code');await shot('mobile-trace-answer');
 await p.fill('#code','1 0 0 1');await act('dsubmit');await wait('.passnote');
 await go('lecture/H114','[data-id="lab-h114"] textarea');
 await act('jumpLab/lab-h114');await shot('mobile-matrix-lab');
 for(const [hash,q] of [['today','.hero'],['practice','#filters'],['lecture/H116','.trace'],['library','.pilots'],['review','.narrow'],['interview','#level'],['session/3','#reply'],['evolution','.evolution'],['map/A119','.mapFrame']]){
  await go(hash,q);if(hash.includes('H116'))await act('traceJump');await shot('mobile-'+hash.replace('/','-'));
 }
 await go('session/3','#reply');await act('compose/ask');await p.fill('#inquiry','Can the size be zero?');await act('iv/clarify');
 await p.getByText('Ada · Clarification',{exact:false}).waitFor();await shot('mobile-clarification');
 await act('compose/answer');await p.fill('#reply','Use shifts.');await act('iv/answer');
 await wait('[data-action="iv/move"]');await shot('mobile-follow-up');
 await go('interview','#provider');
 assert.equal(await p.inputValue('#provider'),'test');
 await p.selectOption('#provider','codex');await wait('#consent');
 assert.match(await p.innerText('#consentPanel'),/signed-in Codex CLI/);
 assert.doesNotMatch(await p.innerText('#consentPanel'),/null|1600 output/);
 await p.locator('#consentPanel').scrollIntoViewIfNeeded();await shot('mobile-codex-consent');
 await act('launch/new');assert.ok(await p.locator('#consent').evaluate(e=>e===document.activeElement));
 await p.check('#consent');await p.selectOption('#provider','test');await p.selectOption('#provider','codex');
 assert.equal(await p.isChecked('#consent'),false);
 await p.setViewportSize({width:1366,height:880});await p.locator('#toast').waitFor({state:'hidden'});await shot('codex-choice');
 await p.check('#consent');await act('launch/new');await wait('#reply');
 await p.fill('#reply','Use quotient and remainder.');await act('iv/answer');await p.getByText('Which remainders force another row?').waitFor();
 await p.fill('#reply','Only positive ones.');await p.getByRole('button',{name:'Send and move on'}).click();await wait('[data-action="iv/submit"]');
 await p.fill('#reply','private draft');await p.fill('#code','// private source');await act('compose/ask');
 await p.fill('#inquiry','Can n be zero?');await act('iv/clarify');await wait('#cancelInquiry');
 assert.match(await p.innerText('#pendingInquiry'),/Lin is replying/);await shot('pending-clarification');
 await p.getByText('Yes, zero is in range.').waitFor();
 assert.match(await p.innerText('#askNote'),/1 Codex run/);
 await p.fill('#inquiry','And the upper limit?');await p.press('#inquiry','Control+Enter');
 await p.getByText('The upper limit is 600 bottles.').waitFor();await shot('live-clarification');
 assert.match(await p.innerText('.problem'),/Question 2/i);assert.match(await p.innerText('.studybar'),/3 \/ 6 Codex runs/);
 await p.getByRole('button',{name:'Back to answer'}).click();
 assert.equal(await p.inputValue('#reply'),'private draft');assert.equal(await p.inputValue('#code'),'// private source');
 await p.fill('#code',sol['repair-round']);await act('iv/submit');await wait('#output .good');
 await p.fill('#reply','I tested nine.');await act('iv/answer');await p.getByText('Why did you test nine bottles?').waitFor();
 await act('iv/move');await p.getByText('Synthetic CLI follow-up').waitFor();
 await act('compose/ask');assert.ok(await p.isDisabled('[data-action="iv/clarify"]'));
 await act('iv/finish');await wait('#replay');
 assert.match(await p.innerText('.report'),/Synthetic CLI assessment/);
 assert.match(await p.innerText('.report'),/Codex CLI/);
 assert.deepEqual(errors,[]);console.log('PASS desktop, mobile, drafts, filters, grading, surprises, notes, traces, interviews and reports');
})().catch(async e=>{
 console.error(e);if(page){console.error(page.url(),(await page.innerText('body')).slice(-1600))}
 process.exitCode=1;
}).finally(async()=>{if(browser)await browser.close();server.kill();fs.rmSync(home,{recursive:true,force:true})});

