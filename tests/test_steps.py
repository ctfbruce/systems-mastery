"""Exercise the real editors' shared storage with temporary learner profiles."""
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import coach
import evidence
import evolution
import guided
import hdl_runner
import interviews
import pathways
import reading
import studio
from catalogue import SKILLS
from training import CATALOGUE, Conflict, Course, Problem


class GuidedSteps(unittest.TestCase):
    def setUp(self):
        home=TemporaryDirectory(prefix='mastery-steps-')
        self.addCleanup(home.cleanup)
        self.course=Course(Path(home.name))

    def begin(self,key,**options):
        num=studio.begin(self.course,dict(id=key,**options))['id']
        return studio.view(self.course,num)

    def act(self,copy,op,**kwargs):
        return studio.update(self.course,dict(draft=copy['draft'],revision=copy['revision'],op=op,**kwargs))

    def solve(self,copy):
        saved=self.act(copy,'save',source=CATALOGUE[copy['id']]['solution'])
        return self.act(copy|saved,'submit')

    def studied(self):
        with self.course.db() as db:
            return pathways.study_progress(evidence.events(db),CATALOGUE)[0]

    def test_order_links_and_unseen_answers(self):
        info=guided.outline(self.course)
        self.assertEqual(info['progress'],{})
        units=info['units']
        self.assertEqual(Counter(u['id'][0] for u in units),dict(C=23,K=7,S=11))
        self.assertEqual([u['id'] for u in units[:5]],['C101','K101','C102','K102','C103'])
        lessons=[l for u in units for l in u['lessons']]
        self.assertEqual(len(lessons),279)
        self.assertEqual(sum(l['stage']=='Build' for l in lessons),34)
        bridges=[l for l in lessons if l['id'].startswith('bridge-')]
        self.assertEqual(Counter(l['skill'][0] for l in bridges),dict(C=16,S=5))
        self.assertEqual(Counter(l['stage'] for l in bridges),dict(Independent=18,Guided=3))
        self.assertEqual({l['id'] for l in lessons},{k for k,t in CATALOGUE.items() if t['origin'] in ('steps','build')})
        self.assertEqual({l['skill'] for l in lessons if l['skill'][0]=='S'},{k for k in SKILLS if k[0]=='S'})
        shelf=reading.library(self.course)['items']
        for unit in units:
            ids=[l['id'] for l in unit['lessons']]
            core=[key for key in ids if not key.startswith('bridge-')]
            self.assertEqual([l['id'] for l in unit['lessons'] if l['project']],
                             [core[-1] if unit['after'] else core[-2]])
            if unit['after']:
                self.assertIn(unit['after'],[u['id'] for u in units[:units.index(unit)]])
            else:
                self.assertEqual(core[-1], 'build-'+unit['id'].lower())
            for l in unit['lessons']:
                self.assertFalse({'hints','cases','rows','solution','starter','explain'} & l.keys())
                task=CATALOGUE[l['id']]
                if task.get('bridge'):
                    i=ids.index(l['id'])
                    self.assertGreater(i,0)
                    self.assertEqual(task['requires'],[ids[i-1]])
                    if task.get('before'):
                        self.assertIn(task['before'],ids[i+1:])
                    else:
                        self.assertEqual(ids[i-1],task['after'])
                    self.assertFalse(l['project'])
                    self.assertEqual(l['stage'],'Guided' if task['guided'] else 'Independent')
            links=shelf[unit['topic']]
            self.assertIn(links['guided'],CATALOGUE)
            if unit['id'][0]=='S':
                self.assertEqual(list(links['guidedSkills'].values()),core[:-1])
                self.assertEqual(reading.article(self.course,unit['topic'])['intro']['build'],core[-2])
        self.assertEqual(self.course.state()['attempts'],0)

    def test_resume_conflict_hints_and_scratch_credit(self):
        key='step-c101-1'
        a=self.begin(key,resume=True)
        self.assertFalse({'solution','explain','cases'} & a.keys())
        self.assertEqual(a['hints'],[])
        with self.assertRaises(Problem):
            self.act(a,'reveal')
        self.act(a,'save',source='// my first edit')
        with self.assertRaises(Conflict):
            self.act(a,'submit')
        b=self.begin(key,resume=True)
        self.assertEqual(a['draft'],b['draft'])
        self.assertEqual(b['source'],'// my first edit')
        passed=self.solve(b)
        self.assertTrue(passed['outcome']['assisted'])
        self.assertTrue(self.begin(key,resume=True)['done'])
        self.assertNotIn('C101',self.studied())
        self.assertIn('Ready = 3',self.act(passed,'run')['output'])
        with self.assertRaises(Conflict):
            self.act(passed,'save',source='oops')
        clean=self.begin(key,blank=True)
        self.assertFalse(clean['source'])
        self.assertNotIn('starter',clean)
        self.assertTrue(clean['theory'])
        self.assertTrue(guided.outline(self.course)['progress'][key]['passed'])
        hinted=self.act(clean,'hint')
        self.assertEqual(hinted['starter'],a['starter'])
        self.assertTrue(self.solve(hinted)['outcome']['assisted'])
        solo=self.solve(self.begin(key,blank=True))
        self.assertFalse(solo['outcome']['assisted'])
        self.assertFalse(solo['outcome'].get('transfer'))
        self.assertEqual(self.course.state()['attempts'],3)
        self.assertEqual(self.course.state()['done'],0)
        self.assertEqual(studio.view(self.course,a['draft']),passed)

    def test_projects_and_kernel_scope(self):
        for key in ['step-c101-1','step-k101-5']:
            v=self.solve(self.begin(key,blank=key.startswith('step-k')))
            self.assertTrue(v['done'] and v['outcome']['guided'])
        self.assertEqual(self.course.state()['optional'],0)
        self.assertEqual(evolution.report(self.course)['metrics'].get('solo',[]),[])
        self.assertEqual(self.studied(),set())
        project=self.solve(self.begin('step-c101-6'))
        self.assertTrue(project['done'] and project['fromSpec'])
        self.assertFalse(project['outcome']['assisted'])
        self.assertEqual(self.studied(),{'C101'})
        self.assertEqual(evolution.report(self.course)['metrics']['solo'],[project['outcome']['attempt']])

    def check_units(self,letters):
        prior={t['id']:t['starter'] for t in guided.tasks()}
        expected={}
        for k,t in CATALOGUE.items():
            if t['origin']!='steps' or t['unit'][0] not in letters:
                continue
            with self.subTest(step=k):
                fresh=self.begin(k)
                self.assertEqual(fresh['source'],t['starter'])
                self.assertEqual(fresh['fromSpec'],not t['guided'])
                self.assertFalse({'solution','rows','cases','parameterChecks','explain'} & fresh.keys())
                if t.get('bridge'):
                    self.assertTrue(fresh['bridge'])
                    self.assertNotIn('harness',fresh)
                bad=self.act(fresh,'submit')
                self.assertFalse(bad['done'])
                if not t['starter']:
                    self.assertIn('Write some C code',bad['outcome']['error'])
                    self.assertEqual(bad['outcome']['results'],[])
                    if k in prior:
                        # A blank default must still reject the original incomplete answer.
                        saved=self.act(bad,'save',source=prior[k])
                        bad=self.act(bad|saved,'submit')
                if t['starter'] or k in prior:
                    self.assertFalse(bad['done'])
                    self.assertFalse(bad['outcome']['error'],bad['outcome'])
                    self.assertFalse(bad['outcome']['results'][-1]['ok'])
                self.assertNotIn('solution',bad)
                good=self.solve(bad)
                self.assertTrue(good['done'],good['outcome'])
                self.assertEqual(good['outcome']['assisted'],t['guided'])
                self.assertEqual(good['outcome']['guided'],t['guided'])
                expected[k]=t['guided']
                self.assertEqual(good['explain'],t['explain'])
                self.assertEqual(good['outcome']['passed'],len(t.get('rows') or t['cases']))
                self.assertEqual(good['solution'],t['solution'])
        with self.course.db() as db:
            rows=[r for r in evidence.events(db) if r['ok']]
        self.assertEqual({r['exercise']:r['guided'] for r in rows},expected)
        self.assertEqual({r['exercise']:bool(r['assisted']) for r in rows},expected)
        progress=guided.outline(self.course)['progress']
        self.assertEqual(set(progress), set(expected))
        self.assertTrue(all(p['passed'] and not p['open'] for p in progress.values()))
        self.assertEqual(self.studied(),{u['topic'] for u in guided.index()[0] if u['id'][0] in letters and not u['after']})

    def test_every_c_and_kernel_edit(self):
        self.check_units('CK')

    @unittest.skipUnless(hdl_runner.available(),'Icarus Verilog required')
    def test_all_simulations_through_saved_drafts(self):
        self.check_units('S')
        stats=evolution.report(self.course)['domains']['S']
        # The last graded activity on a skill controls its current status.
        # S107.4 ends with the guided parity repair after the independent budget.
        self.assertEqual((stats['tested'],stats['current']),(66,31))

    @unittest.skipUnless(hdl_runner.available(),'Icarus Verilog required')
    def test_trial_and_scratch_circuit(self):
        key='step-s101-1'
        copy=self.begin(key,blank=True)
        saved=self.act(copy,'save',source=CATALOGUE[key]['solution'])
        r=self.act(copy|saved,'run',stdin='0\n1')
        self.assertEqual([s['actual'] for s in r['trace']['rows']],[[0],[1]])
        self.assertEqual(self.course.state()['attempts'],0)
        self.assertFalse(self.act(copy|saved,'submit')['outcome']['assisted'])
        self.assertNotIn('S101',self.studied())
        self.assertEqual(evolution.report(self.course)['domains']['S']['current'],1)
        with self.course.db() as db:
            scope=interviews.studied(db)
        self.assertEqual(scope,{'S101.1'})
        self.assertTrue(all(q['skill'] in scope for q in interviews.agenda(scope,'Technical',10,True)))

    @patch('hdl_runner._toolchain',return_value=None)
    def test_missing_simulator_leaves_other_subjects_usable(self,_tools):
        self.assertFalse(guided.outline(self.course)['simulator'])
        copy=self.begin('step-s101-1')
        with self.assertRaisesRegex(Problem,'Icarus'):
            self.act(copy,'submit')
        self.assertEqual(self.course.state()['attempts'],0)
        with self.course.db() as db:
            deck=coach.profile(self.course,db,CATALOGUE)['deck']
        self.assertFalse(any(t['ready'] for t in deck if t['kind']=='sv'))
        self.assertTrue(self.solve(self.begin('step-c101-1'))['done'])
