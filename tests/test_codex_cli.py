"""Exercise the CLI boundary with synthetic evidence. No live inference in CI."""
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import time
import unittest
from unittest.mock import patch

import codex_cli
import interviews
import providers
from training import CATALOGUE, Conflict, Course, Problem


QUESTION = dict(text='What changes for an empty input?', feedback='', hint='', depth='hold')


class CodexInterviews(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory(prefix='mastery-cli-test-')
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        env = patch.dict(os.environ, CODEX_HOME=tmp.name, MASTERY_HOME=str(self.root/'profile'),
                         MASTERY_CODEX_BIN=sys.executable, OPENAI_API_KEY='secret-test-only',
                         MASTERY_INTERVIEW_CALLS='6')
        env.start()
        self.addCleanup(env.stop)
        os.environ.pop('MASTERY_INTERVIEW_PROVIDER', None)
        os.environ.pop('MASTERY_INTERVIEW_MODEL', None)
        (self.root/'auth.json').write_text('fake-login')
        self.course = Course()
        self.session = dict(provider='codex',model=codex_cli.DEFAULT_MODEL)
        self.start = dict(provider='codex',level='Technical',scope='all',minutes=15,calls=4)
        http = patch('providers.http.client.HTTPSConnection',side_effect=AssertionError('Unexpected HTTPS'))
        http.start()
        self.addCleanup(http.stop)

    def test_local_discovery_consent_and_preview_opt_out(self):
        with patch('codex_cli.subprocess.Popen') as launch:
            menu = interviews.listing(self.course)
            self.assertEqual(menu['config']['live'],'codex')
            self.assertNotIn('secret-test-only',json.dumps(menu))
            self.assertNotIn(str(self.root),json.dumps(menu))
            self.assertIsNone(menu['config']['maxOutput'])
            with self.assertRaises(Problem):
                interviews.new(self.course,self.start)
            self.assertEqual(interviews.new(self.course,dict(self.start,provider='test'))['provider'],'test')
            with patch.dict(os.environ,MASTERY_INTERVIEW_PROVIDER=''):
                self.assertFalse(providers.config()['live'])
                with self.assertRaises(Problem):
                    interviews.new(self.course,dict(self.start,consent=True))
            with patch.dict(os.environ,MASTERY_CODEX_BIN=str(self.root/'missing')):
                self.assertFalse(providers.config()['live'])
            (self.root/'auth.json').unlink()
            self.assertFalse(providers.config()['live'])
            launch.assert_not_called()

    def test_sandbox_input_and_allowed_actions(self):
        command = codex_cli._command(*codex_cli.installation(), self.root/'schema',codex_cli.DEFAULT_MODEL)
        self.assertEqual(command[-1],'-')
        self.assertNotIn('--model', ' '.join(command))
        self.assertIn('--ephemeral',command)
        self.assertIn('--ignore-user-config',command)
        self.assertIn('--unshare-all',command)
        self.assertEqual(command[command.index('--sandbox')+1],'read-only')
        self.assertEqual(command[command.index(str(self.root/'auth.json'))-1],'--ro-bind')
        self.assertNotIn(str(self.course.home),command)
        self.assertNotIn('/bin/sh',command)
        self.assertNotIn('/usr',command)
        for feature in ('apps','shell_tool','unified_exec','plugins','hooks','multi_agent'):
            self.assertEqual(command[command.index(feature)-1],'--disable')
        with patch.dict(os.environ,MASTERY_INTERVIEW_MODEL='pinned-model'):
            self.assertIn('--model=pinned-model',codex_cli._command(
                *codex_cli.installation(), self.root/'schema',providers.config()['model']))
            with self.assertRaises(providers.Unavailable):
                self.invoke()
        # Test stdin, stdout and a schema on disk with a fixed, trusted Python
        # fixture in place of the whole launcher. No candidate input is executed.
        paths = []
        def fixture(binary,auth,schema,model):
            paths.append(schema)
            options = json.loads(schema.read_text())['properties']['action']['anyOf']
            self.assertEqual({o['properties']['name']['enum'][0] for o in options},{'present'})
            script = """import os,sys,json
request=json.load(sys.stdin)
assert request['evidence']['questions'][0]['answer']=='Evidence only'
assert set(request['actions'])=={'present'}
assert not {'OPENAI_API_KEY','MASTERY_HOME','CODEX_THREAD_ID'} & os.environ.keys()
assert 'secret-test-only' not in str(request)
print(json.dumps(dict(action=dict(name='present',arguments="""+repr(QUESTION)+"""))))
"""
            return [sys.executable,'-I','-B','-c',script]
        with patch('codex_cli._command',side_effect=fixture):
            self.assertEqual(self.invoke(),('present',QUESTION))
        self.assertFalse(paths[0].parent.exists())

    def invoke(self):
        return providers.invoke(self.session,'Conduct the interview.',
                                dict(questions=[dict(answer='Evidence only')]),providers.functions(False,False))

    def test_reject_invalid_commands_and_oversized_or_untrusted_responses(self):
        for name,args in [('shell',{}),('inspect_code',{}),('approved_tests',{}),('evaluate',{}),
                          ('present',dict(QUESTION,command='untrusted')),
                          ('present',dict(QUESTION,depth='jump')),
                          ('present',dict(QUESTION,text='z'*6001))]:
            with self.subTest(name=name), patch('codex_cli.invoke',return_value=(name,args)):
                with self.assertRaises(providers.Unavailable):
                    self.invoke()
        for code in ("print('not JSON')", "print('x'*70000)", "print('{}')",
                     "import sys;sys.stderr.write('secret-test-only');sys.exit(1)"):
            with patch('codex_cli._command',return_value=[sys.executable,'-I','-B','-c',code]):
                with self.assertRaises(providers.Unavailable) as exc:
                    self.invoke()
                self.assertNotIn('secret-test-only',str(exc.exception))

    def test_timeout_cancellation_and_recovery(self):
        asleep = [sys.executable,'-I','-B','-c','import time; time.sleep(30)']
        launched = []
        popen = subprocess.Popen
        def remember(*args,**kw):
            proc = popen(*args,**kw)
            launched.append(proc)
            return proc
        with patch('codex_cli._command',return_value=asleep), patch('codex_cli.subprocess.Popen',side_effect=remember):
            with patch('codex_cli.TIMEOUT',0.04), self.assertRaisesRegex(providers.Unavailable,'timed out'):
                self.invoke()
            polls = iter([False,True])
            start = time.monotonic()
            with self.assertRaisesRegex(providers.Unavailable,'paused'):
                providers.invoke(self.session,'Interview',{},providers.functions(False,False),
                                 cancelled=lambda: next(polls))
            self.assertLess(time.monotonic()-start,5)
        self.assertEqual(len(launched),2)
        self.assertTrue(all(p.poll() is not None for p in launched))
        # Both failures must release the single-user invocation slot.
        with patch('codex_cli._command',return_value=[sys.executable,'-I','-c',"print('bad')"]):
            with self.assertRaisesRegex(providers.Unavailable,'invalid action'):
                self.invoke()

    def test_codex_controller_and_independent_review(self):
        def send(s,op,**data):
            interviews.change(self.course,dict(id=s['id'],rev=s['rev'],op=op,**data))
            return interviews.get(self.course,s['id'])
        code = CATALOGUE['repair-round']['solution']
        report = {k:'Insufficient evidence' for k in providers.REPORT_FIELDS}
        answers = [('probe',dict(text='What forces an extra row?')),
                   ('probe',dict(text='What about an exact multiple?')),
                   ('inspect_code',{}),('present',dict(QUESTION,feedback='Questioner feedback')),
                   ('evaluate',report)]
        with patch('codex_cli.invoke',side_effect=answers) as run:
            s = interviews.new(self.course,dict(self.start,consent=True,calls=6))
            s = send(s,'save',draft='I rounded up.',source='// private scratch')
            s = send(s,'answer')
            self.assertEqual(s['calls'],1)
            self.assertEqual(len(s['questions']),1)
            s = send(s,'move')
            s = send(s,'save',draft='I checked zero.',source=code)
            s = send(s,'submit')
            s = send(s,'save',source='// private edit')
            s = send(s,'answer')
            s = send(s,'move')
            self.assertEqual(s['questions'][-1]['text'],QUESTION['text'])
            s = send(s,'finish')
            self.assertTrue(s['report']['independentPass'])
            self.assertEqual(s['calls'],5)
            payloads = [json.loads(call.args[1]) for call in run.call_args_list]
            self.assertEqual(set(payloads[0]['actions']),{'probe'})
            self.assertEqual(payloads[0]['evidence']['questions'][0]['answer'],'I rounded up.')
            self.assertEqual(payloads[1]['evidence']['questions'][0]['code'],code)
            self.assertNotIn('// private',json.dumps(payloads))
            self.assertEqual(set(payloads[2]['actions']),{'inspect_code','approved_tests','present'})
            self.assertEqual(payloads[3]['evidence']['tool']['result'],code)
            self.assertEqual(set(payloads[3]['actions']),{'present'})
            self.assertEqual(set(payloads[4]['actions']),{'evaluate'})
            self.assertNotIn('Questioner feedback',json.dumps(payloads[4]))
            self.assertNotIn(str(self.course.home),json.dumps(payloads))
            self.assertNotIn('secret-test-only',json.dumps(payloads))

    def test_clarification_context_latency_and_cancel(self):
        s=interviews.new(self.course,dict(self.start,consent=True))
        def send(op,**data):
            nonlocal s
            interviews.change(self.course,dict(id=s['id'],rev=s['rev'],op=op,**data))
            s=interviews.get(self.course,s['id'])
        send('save',draft='unsent draft',source='// unsent source',clarificationDraft='Is zero valid?')
        start=s['since']
        def reply(model,encoded,tools,cancelled):
            self.assertEqual([a[0] for a in tools],['clarify'])
            self.assertNotIn(b'unsent',encoded)
            self.assertFalse(cancelled())
            self.assertEqual(interviews.get(self.course,s['id'])['state'],'waiting')
            clock.return_value=start+49
            return 'clarify',dict(text='Yes, include zero.')
        with patch('interviews.time.time',return_value=start+9) as clock,patch('codex_cli.invoke',side_effect=reply):
            send('clarify')
            self.assertEqual(s['spent'],9)
            self.assertEqual(s['since'],start+49)
        send('save',clarificationDraft='What about a negative value?')
        def cancel(model,encoded,tools,cancelled):
            evidence=json.loads(encoded)['evidence']
            self.assertEqual(evidence['questions'],[dict(candidate='Is zero valid?',interviewer='Yes, include zero.')])
            self.assertEqual(evidence['candidateQuestion'],'What about a negative value?')
            interviews.change(self.course,dict(op='pause',id=s['id']))
            self.assertTrue(cancelled())
            return 'clarify',dict(text='Late reply.')
        with patch('codex_cli.invoke',side_effect=cancel),self.assertRaises(Conflict):
            send('clarify')
        s=interviews.get(self.course,s['id'])
        self.assertEqual(s['state'],'paused')
        self.assertEqual(s['clarificationDraft'],'What about a negative value?')
        self.assertNotIn('Late reply.',json.dumps(s))
        with patch('codex_cli.invoke') as run:
            send('resume')
            run.assert_not_called()
        self.assertEqual(s['calls'],2)
        self.assertEqual(s['draft'],'unsent draft')
        self.assertEqual(s['code'],'// unsent source')

    def test_clipping_and_available_budget(self):
        context = dict(questions=[dict(number=i,answer='é'*1600) for i in range(500)])
        thread=[dict(candidate='Which limit?',interviewer='x'*5000) for _ in range(12)]
        thread.append(dict(candidate='Including zero?',interviewer='Yes.'))
        context['questions'][-1]['clarifications']=thread
        with patch('codex_cli.invoke',return_value=('evaluate',{k:'unknown' for k in providers.REPORT_FIELDS})) as run:
            _,answer = providers.invoke(self.session,'Assess.',context,providers.functions(True,False))
            encoded = run.call_args.args[1]
            self.assertLessEqual(len(encoded),48000)
            self.assertIn('excerpts',answer['uncertainty'])
            self.assertEqual(len(context['questions']),500)
            view=json.loads(encoded)['evidence']
            self.assertTrue(view['partial'])
            self.assertEqual(view['questions'][-1]['clarifications'],[thread[-1]])
            self.assertEqual(len(context['questions'][-1]['clarifications']),13)
        with patch('codex_cli.invoke') as run:
            with self.assertRaises(providers.Unavailable):
                providers.invoke(self.session,'Ask.',dict(target='x'*48001),providers.functions(False,False))
            run.assert_not_called()
