"""Session transitions, explicit permissions and mocked HTTPS transports."""
import json
import os
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import MagicMock,patch

from training import Course, CATALOGUE, Problem, Conflict
import interviews as iv
import providers
import coach


class InterviewTests(unittest.TestCase):
    def setUp(self):
        tmp=TemporaryDirectory(prefix='mastery-panel-')
        self.addCleanup(tmp.cleanup)
        env=patch.dict(os.environ,MASTERY_HOME=tmp.name,MASTERY_INTERVIEW_PROVIDER='openai',
                       MASTERY_INTERVIEW_MODEL='test-model',OPENAI_API_KEY='synthetic-key',
                       ANTHROPIC_API_KEY='synthetic-anthropic',MASTERY_INTERVIEW_CALLS='8')
        env.start()
        self.addCleanup(env.stop)
        self.c=Course()
        network=patch('providers.http.client.HTTPSConnection')
        self.http=network.start()
        self.addCleanup(network.stop)
        self.start=dict(level='Technical',scope='all',minutes=20)

    def new(self,**opts):
        self.s=iv.new(self.c,self.start|opts)
        return self.s

    def send(self,op,**opts):
        s=iv.change(self.c,dict(id=self.s['id'],rev=self.s['rev'],op=op)|opts)
        self.s=iv.get(self.c,self.s['id']) if op=='save' else s
        return self.s

    def answer(self,text='A boundary case.',source=''):
        self.send('save',draft=text,source=source)
        self.send('answer')

    def ask(self,text):
        self.send('save',clarificationDraft=text)
        return self.send('clarify')

    def test_clarifications_preserve_the_question_answer_code_and_submission(self):
        s=self.new()
        # A session saved before the question composer was added can continue.
        with self.c.db() as db:
            old=iv.read(db,s['id'])
            old.pop('clarificationDraft')
            iv.save(db,old)
        self.s=iv.get(self.c,s['id'])
        self.send('save',draft='The remainder matters.',source='// exploring')
        a=self.ask('Can there be zero items?')
        self.assertEqual(a['questions'][0]['text'],s['questions'][0]['text'])
        self.assertEqual(a['draft'],'The remainder matters.')
        self.assertEqual(a['code'],'// exploring')
        self.assertNotIn('answer',a['questions'][0])
        self.assertIn('including zero',a['events'][-1]['text'])
        self.assertEqual(a['events'][-1]['role'],'Ada')
        self.send('answer')
        self.send('save',source=CATALOGUE['repair-round']['solution'],draft='Exact multiples.')
        a=self.ask('Can the input be negative?')
        self.assertIn('0 ≤ n ≤ 600',a['events'][-1]['text'])
        self.assertEqual(a['events'][-1]['role'],'Lin')
        sub=self.send('submit')['questions'][-1]['submission']
        self.ask('What should I return?')
        self.send('pause')
        self.c=Course()
        a=self.send('resume')
        self.assertEqual(a['calls'],0)
        self.assertEqual(a['depth'],0)
        self.assertEqual(len(a['questions']),2)
        self.assertFalse(a['questions'][-1]['hint'])
        self.assertEqual(a['questions'][-1]['submission'],sub)
        self.assertEqual(len(a['questions'][-1]['clarifications']),2)
        self.assertEqual(a['clarificationDraft'],'')
        self.assertEqual([e['kind'] for e in a['events'] if e['kind'] in ('inquiry','clarification')],
                         ['inquiry','clarification']*3)
        self.send('answer')
        done=self.send('finish')
        self.assertFalse(done['benchmark']['assisted'])
        self.assertEqual(done['questions'][1]['answer'],'Exact multiples.')
        self.assertNotIn('clarifications',self.new(mode='retry',parent=s['id'])['questions'][0])
        self.http.assert_not_called()

    def test_clarification_limits_and_unanswered_report(self):
        s=self.new()
        with self.assertRaises(Problem):
            self.ask('   ')
        for invalid in (42,'x'*1201):
            with self.assertRaises(Problem):
                self.ask(invalid)
        self.send('save',clarificationDraft='Can the input be empty?')
        with patch('interviews.time.time',return_value=s['since']+1300),self.assertRaises(Problem):
            self.send('clarify')
        self.send('clarify')
        result=self.send('finish')['report']
        self.assertEqual(result['unanswered'],[1])
        self.assertFalse(result['signals'])

    def test_clarification_failure_keeps_both_drafts_and_the_evaluation_reserve(self):
        self.new(provider='openai',consent=True,calls=3)
        self.send('save',draft='My own answer.')
        with patch.object(providers,'invoke',side_effect=[providers.Unavailable('Offline'),('clarify',dict(text='Yes.'))]) as run:
            self.ask('May I assume positive sizes?')
            self.assertEqual(self.s['state'],'paused')
            self.assertEqual(self.s['clarificationDraft'],'May I assume positive sizes?')
            self.send('resume')
            self.assertEqual(run.call_count,1)
            self.send('clarify')
            self.assertEqual(self.s['calls'],2)
            self.assertEqual([e['kind'] for e in self.s['events']].count('inquiry'),1)
            with self.assertRaisesRegex(Problem,'reserved'):
                self.ask('And widths?')
            self.assertEqual(run.call_count,2)
            self.send('answer')
            self.assertEqual(self.s['questions'][0]['answer'],'My own answer.')
            self.assertEqual(self.s['clarificationDraft'],'')
        with patch.object(providers,'invoke',return_value=('evaluate',{k:'Open' for k in providers.REPORT_FIELDS})):
            self.assertEqual(self.send('finish')['calls'],3)

    def test_consent_and_scope(self):
        with self.assertRaises(Problem):
            self.new(provider='openai')
        with self.assertRaises(Problem):
            self.new(scope='studied')
        with self.assertRaises(Problem):
            self.new(level='Easy')
        with self.c.db() as db:
            self.c.log(db,'first-score','submit',False,'private code',dict(ok=True),2)
        s=self.new(scope='studied')
        self.assertEqual(s['questions'][0]['skill'],'C101.1')
        self.assertNotIn('private code',json.dumps(s))
        self.assertEqual(len(iv.LEVELS),3)
        self.assertNotIn('synthetic-key',json.dumps(iv.listing(self.c)))
        self.assertNotIn('synthetic-key',json.dumps(s))
        self.http.assert_not_called()

    def test_replay_retry_rematch_durable_comparison(self):
        s=self.new()
        original=s['questions'][0]['text']
        self.answer()
        self.send('save',draft='It rounds up if the remainder is positive.',source=CATALOGUE['repair-round']['solution'])
        self.send('test')
        self.send('submit')
        self.send('answer')
        self.send('pause')
        self.c=Course()
        self.send('resume')
        old=self.send('finish')
        self.assertEqual(old,iv.get(self.c,s['id']))
        self.assertTrue(old['report']['verifiedStrengths'])
        self.assertFalse(old['report']['independentPass'])
        self.assertTrue({'snapshot','answer','question','test','submit','assessment'}<={e['kind'] for e in old['events']})
        self.assertTrue(all('at' in e for e in old['events']))
        with self.assertRaises(Problem):
            self.send('answer')
        retry=self.new(mode='retry',parent=s['id'])
        self.assertEqual(original,retry['questions'][0]['text'])
        self.answer()
        self.send('save',draft='Exact multiples.',source=CATALOGUE['repair-round']['solution'])
        self.send('submit')
        self.send('answer')
        replay=self.send('finish')
        self.assertTrue(replay['comparison']['pairs'][0]['same'])
        self.assertEqual([q['text'] for q in old['questions']],[q['text'] for q in replay['questions']])
        re=self.new(mode='rematch',parent=s['id'])
        self.assertNotEqual(re['questions'][0]['text'],original)
        self.answer()
        self.assertEqual(self.s['questions'][1]['code'],'repair-packs')
        self.assertEqual(self.s['questions'][1]['skill'],old['questions'][1]['skill'])
        self.http.assert_not_called()

    def test_unresolved_dispute_suppresses_revision_signal(self):
        self.new()
        self.answer()
        self.send('save',source='int solve(int n){return n;}',draft='Wrong claim.')
        self.send('submit')
        self.send('answer')
        self.send('finish')
        def suggested():
            with self.c.db() as db:
                return [t['skill'] for t in coach.profile(self.c,db,CATALOGUE)['deck'] if t['needed']]
        self.assertIn('C101.5',suggested())
        self.send('dispute',text='Review this contract.')
        self.assertFalse(suggested())
        self.assertTrue(self.s['disputes'])
        self.assertEqual(self.c.state()['attempts'],0)

    def test_a_fresh_independent_correction_retires_the_recommendation(self):
        self.new()
        self.answer()
        self.send('save',source='int solve(int n){return n;}',draft='Boundary.')
        self.send('submit')
        self.send('answer')
        old=self.send('finish')
        with self.c.db() as db:
            def suggested():
                return {t['id'] for t in coach.profile(self.c,db,CATALOGUE)['deck'] if t['needed']}
            self.assertIn('repair-round',suggested())
            for k,assisted in [('repair-packs',False),('repair-round',True),('repair-round',False)]:
                self.c.log(db,k,'practice',assisted,'synthetic',dict(ok=True),10,task=CATALOGUE[k],
                           run='new-copy-'+k+str(assisted))
                self.assertEqual(bool(suggested()),k!='repair-round' or assisted)
        self.assertEqual(iv.get(self.c,old['id'])['report'],old['report'])

    def test_real_adapters_with_mock_http_and_independent_pass(self):
        for provider in ('openai','anthropic'):
            with self.subTest(provider=provider),patch.dict(os.environ,MASTERY_INTERVIEW_PROVIDER=provider):
                connection=self.http.return_value
                def response(tool,payload):
                    r=MagicMock(status=200)
                    r.read.return_value=json.dumps(dict(
                        output=[dict(type='function_call',name=tool,arguments=json.dumps(payload))],
                        content=[dict(type='tool_use',name=tool,input=payload)])).encode()
                    return r
                connection.getresponse.side_effect=[
                    response('clarify',dict(text='Use nonnegative inputs.')),
                    response('approved_tests',{}),
                    response('present',dict(text='Defend the boundary.',feedback='Independent judgment will follow.',hint='',depth='increase')),
                    response('evaluate',{k:'Insufficient evidence' for k in providers.REPORT_FIELDS})]
                self.new(provider=provider,consent=True)
                self.ask('Which inputs?')
                self.assertEqual(self.s['events'][-1]['text'],'Use nonnegative inputs.')
                self.answer()
                self.send('save',draft='Explanation.',source=CATALOGUE['repair-round']['solution'])
                self.send('submit')
                self.send('answer')
                self.assertEqual(self.s['depth'],1)
                self.assertEqual(self.s['calls'],3)
                self.assertEqual(self.s['questions'][-1]['text'],'Defend the boundary.')
                self.assertIn('Use nonnegative inputs.',connection.request.call_args.args[2].decode())
                s=self.send('finish')
                self.assertEqual(s['calls'],4)
                self.assertTrue(s['report']['independentPass'])
                payload=connection.request.call_args.args[2].decode()
                self.assertIn('Which inputs?',payload)
                self.assertIn('Use nonnegative inputs.',payload)
                self.assertNotIn('Independent judgment will follow.',payload)
                self.assertNotIn('synthetic-key',payload)
                self.assertNotIn(str(self.c.home),payload)
                self.assertNotIn('synthetic-key',json.dumps(s))
                self.assertNotIn('approved_tests',payload)

    def test_failure_recovery_budget_and_cancellation(self):
        self.new(provider='openai',consent=True,calls=3)
        self.answer()
        self.send('save',draft='Boundary.',source=CATALOGUE['repair-round']['solution'])
        self.send('submit')
        with patch.object(providers,'invoke',side_effect=providers.Unavailable('Offline')):
            self.send('answer')
        self.assertEqual(self.s['state'],'paused')
        self.assertEqual(self.s['questions'][-1]['answer'],'Boundary.')
        def cancel(s,*_):
            iv.change(self.c,dict(op='pause',id=s['id']))
            return 'present',dict(text='Too late',hint='',feedback='',depth='hold')
        with patch.object(providers,'invoke',side_effect=cancel),self.assertRaises(Conflict):
            self.send('resume')
        self.s=iv.get(self.c,self.s['id'])
        self.assertEqual(self.s['state'],'paused')
        self.assertNotIn('Too late',json.dumps(self.s))
        self.send('resume')
        self.assertIn('budget',self.s['error'])
        self.assertEqual(self.s['calls'],2)
        self.send('local')
        self.assertEqual(self.s['state'],'complete')
        self.assertFalse(self.s['report']['independentPass'])

    def test_expiry_conflict_and_malformed_output(self):
        s=self.new()
        self.send('save',draft='Keep this.')
        with self.assertRaises(Conflict):
            iv.change(self.c,dict(id=s['id'],op='save',rev=s['rev'],draft='stale'))
        with patch('interviews.time.time',return_value=s['since']+1250),self.assertRaises(Problem):
            self.send('answer')
        bad=self.http.return_value.getresponse.return_value
        bad.status=200
        bad.read.return_value=b'{"output":[{"type":"function_call","name":"shell","arguments":"{}"}]}'
        with self.assertRaises(providers.Unavailable):
            providers.invoke(dict(provider='openai',model='test-model'),'ask',{},providers.functions(False,True))


    def test_tool_request_does_not_change_the_next_contract(self):
        self.new(provider='openai',consent=True,level='Elite')
        self.answer()
        key=self.s['questions'][-1]['code']
        self.send('save',source=CATALOGUE[key]['solution'],draft='An independent implementation.')
        self.send('submit')
        follow=dict(text='Explain the next boundary.',feedback='',hint='Unsolicited',depth='increase')
        with patch.object(providers,'invoke',side_effect=[
                 ('present',dict(follow)), ('approved_tests',{}), ('present',dict(follow))]):
            self.send('answer')
            self.assertFalse(self.s['questions'][-1]['hint'])
            self.answer()
        q=self.s['questions'][-1]
        self.assertEqual(self.s['state'],'active')
        self.assertEqual(q['code'],'read-head')
        self.assertEqual(q['contract'],CATALOGUE['read-head']['prompt'])
        self.assertEqual(self.s['code'],CATALOGUE['read-head']['starter'])
        self.assertEqual(len([x for x in self.s['events'] if x['kind']=='tool']),1)
        self.http.assert_not_called()

    def test_long_evaluation_discloses_excerpts_and_preserves_original(self):
        transcript=[dict(number=i+1,text='Observed behaviour?',answer='é'*1600,code='x'*1800)
                    for i in range(90)]
        context=dict(questions=transcript,rubric=providers.RUBRIC)
        original=json.dumps(context)
        conn=self.http.return_value
        payload={k:'Check the trace.' for k in providers.REPORT_FIELDS}
        response=MagicMock(status=200)
        response.read.return_value=json.dumps(dict(output=[dict(
            type='function_call',name='evaluate',arguments=json.dumps(payload))])).encode()
        conn.getresponse.return_value=response
        _,assessment=providers.invoke(dict(provider='openai',model='test-model'),
            'Review independently',context,providers.functions(True,False))
        data=conn.request.call_args.args[2]
        self.assertLessEqual(len(data),48000)
        excerpt=json.loads(json.loads(data)['input'])
        self.assertEqual(excerpt['questions'][0]['number'],1)
        self.assertEqual(excerpt['questions'][-1]['number'],90)
        self.assertTrue(excerpt['partial'])
        self.assertIn('excerpt',assessment['uncertainty'])
        self.assertEqual(json.dumps(context),original)
        self.assertEqual(iv.agenda(set(iv.SKILLS),'Elite',60,True),
                         iv.agenda(set(iv.SKILLS),'Elite',60,True))

