"""Learning and taking an assessment are two different events."""
from datetime import date, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import coach
import evolution
import reading
import runner
import studio
from catalogue import TOPICS
from training import CATALOGUE, Course


class Mastery(unittest.TestCase):
    def setUp(self):
        temp=TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.today=date(2026,12,16)
        self.course=Course(Path(temp.name)/'profile',clock=lambda:self.today)

    def routes(self):
        return [p['route'] for p in self.course.programme()['picks']]

    def open(self,key,blind=False):
        return studio.begin(self.course,dict(id=key,blind=blind))['id']

    def act(self,num,op,**fields):
        rev=studio.view(self.course,num)['revision']
        return studio.update(self.course,dict(draft=num,revision=rev,op=op,**fields))

    def submit(self,num):
        key=studio.view(self.course,num)['id']
        self.act(num,'save',source=CATALOGUE[key]['solution'])
        return self.act(num,'submit')['outcome']

    def record(self,db,key):
        t=CATALOGUE[key]
        graded=t['kind'] not in ('journal','experiment')
        self.course.log(db,key,'submit' if t['origin']=='week' else 'practice',
                        False,'synthetic',dict(ok=graded),0,task=t,run='study:'+key,verified=graded)

    @patch('hdl_runner.available',return_value=True)
    def test_automatic_practice_has_a_path_through_every_topic(self,_simulator):
        # Never submit a prerequisite manually or touch an optional guest.
        seen=set()
        with self.course.db() as db:
            for _ in range(len(TOPICS)):
                p=coach.profile(self.course,db,CATALOGUE)
                choices=[x['id'] for x in p['deck'] if x['ready'] and not x['reserved']
                         and x['id'] not in seen and x['kind']!='guest' and
                         (x['kind'] in ('code','shell','sv') or x['origin']=='week' or x['type']=='Project')]
                if not choices:
                    break
                for k in choices:
                    self.record(db,k)
                seen.update(choices)
            self.assertEqual(set(p['ready']),set(TOPICS))
            self.assertTrue(all(x['ready'] for x in p['deck'] if x['kind']!='guest'))
            self.assertIn('lab-7-delay',seen)
            self.assertIn('lab-a130',seen)
            # Six executable rounds now add implementation evidence. Neither
            # timed practice nor the older journals can confer transfer credit.
            self.assertTrue({f'contest-a{n:02}' for n in range(1, 7)} <= seen)
            self.assertEqual({k for k in p['state'] if k[0].startswith('A130.')},
                             {(f'A130.{n}','implementation') for n in (3, 4, 5)})

    def test_two_unrelated_early_programs_do_not_skip_two_chapters(self):
        with self.course.db() as db:
            for k in ('first-score','first-diagnostic','safe-lookup','rewind'):
                self.record(db,k)
            topics=coach.profile(self.course,db,CATALOGUE)['discover']
            self.assertIn('C101',topics)
            self.assertNotIn('C103',topics)

    def test_lecture_answer_only_earns_guided_credit_then_blind_challenge(self):
        r=self.submit(self.open('bench-c107'))
        self.assertTrue(r['ok'] and r['guided'] and r['assisted'])
        for s in ('C107.2','C107.3','C107.4'):
            f=evolution.report(self.course)['skills'][s]['implementation']
            self.assertEqual(f['status'],coach.GUIDED)
            self.assertEqual(f['independent'],0)
        self.today+=timedelta(days=6)
        self.assertFalse(any(k.endswith('/changed-echo') for k in self.routes()))
        self.today+=timedelta(days=1)
        self.assertIn('blind/changed-echo',self.routes())
        n=self.open('changed-echo',True)
        self.assertEqual(self.open('changed-echo',True),n)
        self.assertIn('draft/'+str(n),self.routes())
        self.assertNotIn('studio/changed-echo',self.routes())
        self.assertNotIn('harness',studio.view(self.course,n))
        self.assertTrue(self.submit(n)['transfer'])
        f=evolution.report(self.course)['skills']['C107.2']
        self.assertEqual(f['transfer']['status'],coach.INDEPENDENT)
        self.assertNotEqual(f['implementation']['status'],'Retained')

    def test_no_credit_for_peeking_or_delaying_submission_or_using_help(self):
        for i,mode in enumerate(['same-day','peek','wait','hint','labelled']):
            with self.subTest(mode=mode):
                self.course=Course(self.course.home.parent/f'trial{i}',clock=lambda:self.today)
                self.submit(self.open('repair-round'))
                if mode in ('peek','wait'):
                    first=self.open('repair-packs',True)
                if mode!='same-day':
                    self.today+=timedelta(days=7)
                n=first if mode=='wait' else self.open('repair-packs',mode!='labelled')
                if mode=='hint':
                    self.act(n,'hint')
                self.assertFalse(self.submit(n)['transfer'])
                self.assertNotIn('transfer',evolution.report(self.course)['skills']['C101.5'])

    def test_large_delayed_task_fits_in_main_block(self):
        self.submit(self.open('clean-calendar'))
        self.today+=timedelta(days=7)
        self.assertIn('blind/radio-quota',self.routes())
        self.assertNotIn('radio-quota',{t['id'] for t in reading.article(self.course,'A120')['checks']})
        self.assertTrue(self.submit(self.open('radio-quota',True))['transfer'])

    def test_checks_never_prove_transfer_and_a_later_submission_can(self):
        self.submit(self.open('line-cross'))
        self.today+=timedelta(days=7)
        num=self.open('changed-span',True)
        self.act(num,'save',source=CATALOGUE['changed-span']['solution'])
        self.assertTrue(self.act(num,'check')['outcome']['ok'])
        self.assertNotIn('transfer',evolution.report(self.course)['skills']['H116.5'])
        self.assertTrue(self.act(num,'submit')['outcome']['transfer'])

    def test_private_drivers_and_unseen_problems_stay_out_of_reading(self):
        for topic in ('H116','L106','H103','A120','A119','A106','C107'):
            article=reading.article(self.course,topic)
            for check in article['checks']:
                task=CATALOGUE[check['id']]
                self.assertFalse(task.get('transferFrom'))
                if task.get('privateChecks'):
                    self.assertNotIn('harness',check)
                    draft=studio.view(self.course,self.open(task['id']))
                    self.assertNotIn('harness',draft)
                    self.assertEqual(check.get('prelude'),draft.get('prelude'))

    def test_premature_successful_exit_cannot_pass_a_bench(self):
        task=CATALOGUE['bench-c101']
        answer='#include <stdlib.h>\n'+task['solution'].replace('{','{ exit(0);',1)
        result=runner.assess(task,answer)
        self.assertFalse(result['ok'])
        self.assertIn('Output mismatch',result['results'][-1]['reason'])

    def test_wrong_programs_fail_on_observed_outputs(self):
        for name,old,new in [
            ('two-words','IFS= read','read'),
            ('line-cross','return n/64 != (n+7)/64;', 'return n%8 != 0;'),
            ('line-cross','return n/64 != (n+7)/64;', 'return n == 57 || n == 4095;'),
            ('changed-echo','= t->data[first + count','= (uint8_t)t->data[first + count'),
            ('changed-echo','if (!p) return false;', 'if (!p) { t->len = 0; return false; }'),
            ('changed-span','uint64_t last','uint32_t last'),
            ('changed-span','if (bytes == 0) return 0;', 'if (bytes == 0) return 1;')]:
            with self.subTest(task=name,new=new):
                t=CATALOGUE[name]
                self.assertIn(old,t['solution'])
                r=runner.assess(t,t['solution'].replace(old,new))
                self.assertFalse(r['ok'])
                self.assertEqual(r['error'],'')
                self.assertIn('Output mismatch',r['results'][-1]['reason'])
