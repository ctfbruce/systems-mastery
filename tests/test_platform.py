"""Entirely synthetic profiles. These tests never look up the learner home."""
import datetime as dt
import json
import os
import sqlite3
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path
import shutil

import catalogue
import coach
import evidence
import evolution
import maintenance
import reading
import runner
import studio
from training import Course, CATALOGUE, CARDS, Problem, Conflict, DAYS


class PlatformTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix='mastery-platform-')
        self.addCleanup(tmp.cleanup)
        self.home=Path(tmp.name)/'learner'
        self.today=dt.date(2020,1,1)
        env=patch.dict(os.environ,MASTERY_HOME=str(self.home))
        env.start()
        self.addCleanup(env.stop)
        self.c=Course(clock=lambda:self.today)

    def solve(self,k,seconds=20,assisted=False,ok=True):
        t=CATALOGUE[k]
        with self.c.db() as db:
            return self.c.log(db,k,'practice',assisted,'solution',dict(ok=ok),seconds,
                              run=k+str(self.today),task=t)

    def profile(self):
        with self.c.db() as db:
            return coach.profile(self.c,db,CATALOGUE)

    def test_v0_copy_preserves_answers_schedule_and_history(self):
        original=self.home.parent/'old'
        original.mkdir()
        db=sqlite3.connect(original/'progress.sqlite3')
        db.executescript('''
          CREATE TABLE attempts(id INTEGER PRIMARY KEY, exercise TEXT,version INT,at TEXT,mode TEXT,
               ok INT, assisted INT,answer TEXT,result TEXT,seconds INT);
          INSERT INTO attempts VALUES(105,'first-score',1,'2019-12-15','submit',1,1,'source','{"ok":true}',83);
          CREATE TABLE reviews(card TEXT PRIMARY KEY,stage INT,due TEXT,misses INT);
          CREATE TABLE notes(day INT PRIMARY KEY,body TEXT);
          INSERT INTO notes VALUES(1,'saved');
          CREATE TABLE help(exercise TEXT PRIMARY KEY,hints INT,solution INT);
          INSERT INTO help VALUES('first-score',2,1);
        ''')
        key=next(iter(CARDS))
        db.execute('INSERT INTO reviews VALUES(?,3,?,4)',(key,'2020-04-06'))
        db.commit()
        db.close()
        path=original/'work/first-score/main.c'
        path.parent.mkdir(parents=True)
        path.write_text('do not overwrite')
        copy=self.home.parent/'copy'
        maintenance.copy_profile(original,copy)
        for _ in range(2):
            c=Course(copy,clock=lambda:self.today)
            self.assertEqual(c.state()['done'],1)
            self.assertEqual(c.state()['days'][0]['note'],'saved')
            self.assertEqual(c.state()['upcoming'],'2020-04-06')
            self.assertEqual(c.lesson('first-score')['source'],'do not overwrite')
            self.assertEqual(c.snapshot(105)['answer'],'source')
            with c.db() as db:
                self.assertEqual(db.execute('SELECT count(*) FROM facets').fetchone()[0],1)
                self.assertEqual(db.execute('SELECT count(*) FROM platform_version').fetchone()[0],len(evidence.MIGRATIONS))
                self.assertEqual(tuple(db.execute('SELECT * FROM reviews').fetchone()),(key,3,'2020-04-06',4))
                self.assertEqual(db.execute('PRAGMA integrity_check').fetchone()[0],'ok')
        with self.assertRaises(Problem):
            maintenance.copy_profile(copy,original)
        restored=maintenance.copy_profile(copy,self.home.parent/'restored')
        self.assertEqual(Course(restored).snapshot(105)['seconds'],83)

    def test_catalogue_integrity(self):
        self.assertEqual(len(catalogue.TOPICS),117)
        self.assertEqual(len(catalogue.SKILLS),808)
        self.assertEqual(reading.validate(),[])
        with self.assertRaises(ValueError):
            catalogue.walk(dict(a=['b'],b=['a']))
        for bad in [dict(id='bad'),dict(requires=['bad']),dict(evidence={'missing':['unknown']}),
                    dict(cases=[['bad']]),dict(prompt='[bad](missing.md)'),dict(variants=['nothing'])]:
            with self.assertRaises(ValueError):
                catalogue.validate({'repair-round':dict(CATALOGUE['repair-round'],variants=[],remedial=[],**{k:v for k,v in bad.items() if k not in ('variants',)})|bad})

    def test_day_plan_simulations_over_five_years(self):
        self.assertFalse(next(x for x in self.profile()['deck'] if x['id']=='step-count')['ready'])
        first=self.c.programme()['picks'][0]
        self.assertIn(first['reason'],('Guided C','Challenge first'))
        self.assertIn(first['route'],('warm/1','challenge/1','learn/first-score'))
        for day in DAYS:
            with self.c.db() as db:
                for t in day['tasks']:
                    self.c.log(db,t['id'],'submit',False,'x',dict(ok=True),45)
            self.today+=dt.timedelta(days=1)
        with self.c.db() as db:
            db.executemany("INSERT INTO reviews VALUES(?,0,'2018-07-01',0)",((k,) for k in CARDS))
            coach.settings(db,dict(budget=90,priority='Balanced',frequency='Rare'))
        self.assertEqual(len(self.c.state()['queue']),8)
        for month in range(61):
            self.today+=dt.timedelta(days=30 if month!=10 else 180)
            self.solve('repair-round',ok=month%4!=0,seconds=120+month)
            self.solve('first-slot',assisted=month%6==0)
            plan=self.c.programme()
            self.assertLessEqual(sum(x['minutes'] for x in plan['picks'])+plan['spent'],90)
            self.assertLessEqual(len(plan['picks']),11)
            self.assertLessEqual(sum(x['minutes'] for x in plan['picks'] if x['reason']=='Cold review'),40)
            self.assertFalse(any('lecture/H116' in x['route'] for x in plan['picks']))
        r=evolution.report(self.c)
        self.assertGreater(len(r['summaries']),50)
        self.assertEqual(r['summaries'],evolution.report(self.c)['summaries'])
        self.assertLess(len(evolution.report(self.c,30)['rows']),len(r['rows']))

    def test_graded_paths_can_reach_every_pilot_without_guest_or_self_rating(self):
        # Follow prerequisite gates. Only a successfully submitted, eligible
        # exercise may produce new coverage in this simulation.
        targets={'A119','L106','H116'}
        solved=set()
        with self.c.db() as db:
            for _ in range(80):
                p=coach.profile(self.c,db,CATALOGUE)
                if not solved:
                    self.assertFalse(targets.intersection(p['ready']))
                choices=[t for t in p['deck'] if t['kind'] in ('quiz','shell','code')
                         and t['origin']!='card' and t['ready'] and t['id'] not in solved]
                if not choices:
                    break
                for t in choices:
                    k=t['id']
                    self.c.log(db,k,'submit' if t['origin']=='week' else 'practice',
                               False,'synthetic',dict(ok=True),30,task=CATALOGUE[k],run='path:'+k)
                    solved.add(k)
            self.assertTrue(targets.issubset(p['ready']),targets.difference(p['ready']))
            self.assertTrue({'two-objects','query-ledger','weigh-packets','last-ticket',
                             'wrapper-boundary','elapsed-ns','parts-of-an-address','first-gap'}<=solved)
            self.assertNotIn('guest-identity',solved)

    def test_prerequisite_lab_contracts(self):
        for t in json.loads((catalogue.ROOT/'content/foundations.exercise.json').read_text()):
            with self.subTest(exercise=t['id']):
                task=CATALOGUE[t['id']]
                result=runner.assess(task,task['solution'])
                self.assertTrue(result['ok'],result)
                self.assertFalse(runner.assess(task,task['starter'])['ok'])


    def test_fast_slow_and_missed_days(self):
        def estimate(seconds):
            with self.c.db() as db:
                db.execute('DELETE FROM attempts')
                db.execute('DELETE FROM observations')
                db.execute('DELETE FROM facets')
            for key in ['repair-round','repair-packs','repair-leap']:
                self.solve(key,seconds)
            return next(t['minutes'] for t in self.profile()['deck'] if t['id']=='sum-wire')
        self.assertLess(estimate(30),estimate(900))
        self.today+=dt.timedelta(days=500)
        self.assertEqual(self.c.programme()['spent'],0)
        self.assertTrue(self.c.programme()['picks'])

    def test_decay_recovery_multi_dimension_and_no_duplicate_credit(self):
        self.solve('first-score',assisted=True)
        key=('C101.1','implementation')
        self.assertEqual(self.profile()['state'][key]['status'],coach.ASSISTED)
        self.today+=dt.timedelta(days=1)
        self.solve('first-score')
        self.assertEqual(self.profile()['state'][key]['status'],coach.PRACTISED)
        self.today+=dt.timedelta(days=6)
        self.solve('first-score')
        self.assertEqual(self.profile()['state'][key]['status'],coach.PRACTISED)
        self.assertEqual(self.profile()['state'][key]['independent'],2)
        self.today+=dt.timedelta(days=30)
        self.assertEqual(self.profile()['state'][key]['status'],'Rusty')
        self.today+=dt.timedelta(days=150)
        self.assertEqual(self.profile()['state'][key]['status'],coach.STALE)
        self.solve('first-score')
        self.assertIn(self.profile()['state'][key]['status'],coach.POSITIVE)
        self.solve('ferry')
        self.assertEqual(len(self.profile()['rows'][-1]['facets']),2)
        self.assertEqual(evolution.report(self.c)['completed'],2)
        with self.c.db() as db:
            self.c.log(db,next(iter(CARDS)),'review',False,1,dict(ok=True),0)
        self.assertEqual(self.profile()['state'][key]['n'],4)
        self.assertIn(('C101.1','recall'),self.profile()['state'])

    def test_misses_change_stability(self):
        key=next(iter(CARDS))
        with self.c.db() as db:
            db.execute('INSERT INTO reviews VALUES(?,0,?,0)',(key,str(self.today)))
        self.c.review(key,(CARDS[key]['answer']+1)%len(CARDS[key]['choices']))
        self.today+=dt.timedelta(days=1)
        self.c.review(key,CARDS[key]['answer'])
        with self.c.db() as db:
            self.assertGreater(db.execute('SELECT stability FROM memory').fetchone()[0],0)
        self.assertGreater(coach.retrievability(1,4),coach.retrievability(7,4))

    def test_timed_comparisons_filter_assistance_and_wrong_answers(self):
        for i in range(4):
            d=studio.begin(self.c,dict(id='snapshot',group='Quick draw'))['id']
            view=studio.view(self.c,d)
            if i==1:
                view=studio.update(self.c,dict(op='hint',draft=d,revision=0))
            r=studio.update(self.c,dict(op='submit',draft=d,choice=1,revision=view['revision']))
            self.assertEqual(r['outcome'].get('samples'),2 if i==3 else None)
        with self.c.db() as db:
            coach.settings(db,dict(frequency='Off',priority='H',budget=60))
        self.assertEqual(studio.offer(self.c),{})

    def test_frozen_retries_do_not_change_original(self):
        original=self.c.lesson('first-score')
        k='repair-round'
        d=studio.begin(self.c,dict(id=k,blank=True))['id']
        t=CATALOGUE[k]
        with patch.dict(CATALOGUE,{k:dict(t,version=2,cases=[['Changed','7','999']])}):
            self.assertEqual(studio.view(self.c,d)['version'],1)
            studio.update(self.c,dict(op='save',revision=0,draft=d,source=t['solution']))
            with self.assertRaises(Conflict):
                studio.update(self.c,dict(op='save',revision=0,draft=d,source='overwrite'))
            studio.update(self.c,dict(op='check',revision=1,draft=d,seconds=40))
            r=studio.update(self.c,dict(op='submit',revision=2,draft=d,seconds=12))
            self.assertTrue(r['done'])
            self.assertEqual(sum(x['counted'] for x in self.profile()['rows']),1)
            self.assertEqual(evolution.report(self.c)['speed'],[])  # diagnosis only
            self.assertTrue(next(x for x in self.profile()['deck'] if x['id']==k)['fresh'])
            self.assertEqual(self.c.snapshot(r['outcome']['attempt'])['version'],1)
        self.assertEqual(self.c.lesson('first-score')['source'],original['source'])
        self.assertEqual(self.c.state()['done'],0)
        self.assertNotIn('previous',self.c.lesson('first-score'))

    def test_assisted_then_independent_and_transfer(self):
        for k,hint,blind in [('repair-round',True,False),('repair-round',False,False),('repair-packs',False,True)]:
            if blind:
                self.today+=dt.timedelta(days=7)
            d=studio.begin(self.c,dict(id=k,blind=blind))['id']
            if hint:
                studio.update(self.c,dict(op='hint',draft=d,revision=0))
            studio.update(self.c,dict(op='save',draft=d,revision=int(hint),source=CATALOGUE[k]['solution']))
            studio.update(self.c,dict(op='submit',draft=d,revision=int(hint)+1))
        r=evolution.report(self.c)
        self.assertEqual(len(r['metrics']['assisted']),1)
        self.assertEqual(len(r['metrics']['solo']),2)
        self.assertEqual(r['skills']['C101.5']['transfer']['independent'],1)
        self.assertEqual(r['skills']['C101.5']['transfer']['status'],coach.INDEPENDENT)
        self.assertEqual(r['skills']['C101.5']['diagnosis']['status'],'Retained')

    def test_reading_notes_and_reflection_conflicts(self):
        p=dict(topic='H116',section='Intro',marks=['Intro'],notes='my note',revision=0,seconds=15)
        reading.note(self.c,p)
        with self.assertRaises(Conflict):
            reading.note(self.c,p)
        self.assertEqual(reading.article(self.c,'H116')['notes'],'my note')
        self.assertEqual(evolution.report(self.c)['seconds'],15)
        with self.assertRaises(Problem):
            reading.companion('../server.py')
        day=dict(day=str(self.today),body='new note',revision=0)
        self.c.reflect(day)
        with self.assertRaises(Conflict):
            self.c.reflect(day)

    def test_generated_differential_reduction_and_resource_limits(self):
        for k in ['first-slot','last-slot','step-count','stride-count','sum-wire','boundary-probes']:
            t=CATALOGUE[k]
            self.assertTrue(runner.assess(t,t['solution'])['ok'])
        fail=runner.assess(CATALOGUE['step-count'],'int solve(int n){return n+2;}')
        self.assertEqual(fail['reduced']['input'],'0')
        lab=CATALOGUE['private-streams']
        self.assertTrue(runner.assess(lab,lab['solution'])['ok'])
        result=runner.assess(lab,'test ! -e /home && test ! -e /proc && touch local && echo ok','')
        self.assertEqual(result['output'],'ok\n')
        self.assertFalse((self.home/'local').exists())
        with patch.dict(os.environ,MASTERY_VM_KERNEL=''):
            self.assertTrue(runner.assess(CATALOGUE['guest-identity'],'uname -s')['unavailable'])
        r=runner.assess(CATALOGUE['two-words'],'while true; do echo xxxxxxxxxxxx; done')
        self.assertFalse(r['ok'])
        self.assertLess(len(r['results'][0]['actual']),5000)

    def test_method_check_never_awards_verified_optimisation(self):
        task=CATALOGUE['row-lab']
        self.assertFalse(runner.assess(task,'')['unverified'])
        r=runner.assess(task,'\n'.join(k+': 1 2 3' for k in task['rubric']))
        self.assertTrue(r['unverified'])
        self.assertFalse(r['ok'])
        measured=runner.benchmark()
        self.assertFalse(measured.get('error'),measured)
        self.assertEqual(len(measured['variant']),5)
        self.assertEqual(len(measured['baseline']),5)
        self.assertTrue(all(t>0 for t in measured['baseline']+measured['variant']))
        self.assertEqual(measured['checksum'],512*512*511*measured['scans'])

    def test_coarse_clock_restarts_the_whole_matched_series(self):
        # Deterministically put the first pair inside one clock tick. Keep
        # both the real checksum and the actual isolated measurement loops.
        run=runner.grader.experiment
        def coarse(source,stdin):
            return run(source.replace('static volatile',"""
static clock_t sampled(void){
    static long n;
    ++n;
    return n<=2?0:n;
}
#define clock sampled
static volatile"""),stdin)
        with patch('runner.grader.experiment',side_effect=coarse):
            measured=runner.benchmark()
        self.assertFalse(measured.get('error'),measured)
        self.assertEqual(measured['scans'],8)
        self.assertEqual(measured['baseline'],[1]*5)
        self.assertEqual(measured['variant'],[1]*5)

