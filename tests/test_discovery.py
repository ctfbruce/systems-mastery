"""Plan navigation is independent of the assessment record."""
import datetime as dt
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import coach
import evidence
import pathways
import reading
import runner
import studio
from catalogue import TOPICS
from training import CATALOGUE, Course


class Discovery(unittest.TestCase):
    def setUp(self):
        tmp=TemporaryDirectory(prefix='mastery-discovery-')
        self.addCleanup(tmp.cleanup)
        self.home=Path(tmp.name)/'profile'
        env=patch.dict(os.environ,MASTERY_HOME=str(self.home))
        env.start()
        self.addCleanup(env.stop)
        self.today=dt.date(2026,12,16)
        self.c=Course(self.home,clock=lambda:self.today)

    def test_two_unique_questions_per_lecture_and_projects_match(self):
        questions=set()
        contracts=pathways.builds(CATALOGUE)
        for lane,name in pathways.SUBJECT_FILES.items():
            bank=pathways.bank('openers-'+name)
            self.assertEqual(set(bank),{k for k in TOPICS if k[0]==lane})
            for k,pair in bank.items():
                with self.subTest(topic=k):
                    intro=reading.article(self.c,k)['intro']
                    self.assertEqual(len(pair),2)
                    self.assertEqual(intro['steps'],pair)
                    self.assertEqual(intro['independent'],CATALOGUE[intro['project']]['prompt'])
                    self.assertEqual(bool(intro['build']),k in contracts)
                    if k in contracts:
                        self.assertIn(CATALOGUE[intro['build']],contracts[k])
                    for stage in pair:
                        self.assertEqual(set(stage),{'question','theory'})
                        self.assertNotIn(stage['question'],questions)
                        questions.add(stage['question'])
                        self.assertTrue(all(v.strip() for v in stage.values()))
        self.assertEqual(len(questions),2*len(TOPICS))
        self.assertEqual(self.c.state()['attempts'],0)

    def test_opening_is_not_study_and_a_journal_cannot_bypass_a_lab(self):
        with self.c.db() as db:
            start=coach.profile(self.c,db,CATALOGUE)
            for k in ['C101','L101','H101']:
                self.assertIn(k,start['discover'])
                key='challenge-'+k.lower()
                self.c.log(db,key,'practice',False,'Notes',dict(ok=False,unverified=True),
                           5,task=CATALOGUE[key],run=k,verified=False)
            later=coach.profile(self.c,db,CATALOGUE)
            self.assertEqual(later['discover'],start['discover'])
            self.assertEqual(later['ready'],start['ready'])
            self.assertFalse(later['state'])

    def test_previous_project_unlock_survives_without_granting_evidence(self):
        with self.c.db() as db:
            for key in ['two-words','last-ticket']:
                self.c.log(db,key,'practice',False,'synthetic',dict(ok=True),30,
                           task=CATALOGUE[key],run='practice:'+key)
            before=coach.profile(self.c,db,CATALOGUE)
        self.assertIn('L103',before['discover'])
        self.assertNotIn('L104',before['discover'])
        prior=dict(CATALOGUE['challenge-l103'],version=1)
        prior.pop('legacyStudyVersion')
        with patch.dict(CATALOGUE,{'challenge-l103':prior}):
            num=studio.begin(self.c,dict(id='challenge-l103'))['id']
        studio.update(self.c,dict(draft=num,op='save',source='My own analysis',revision=0))
        with self.c.db() as db:
            self.assertEqual(before['discover'],coach.profile(self.c,db,CATALOGUE)['discover'])
        studio.update(self.c,dict(draft=num,op='submit',revision=1))
        with self.c.db() as db:
            after=coach.profile(self.c,db,CATALOGUE)
        self.assertEqual(before['state'],after['state'])
        self.assertNotIn('L104',before['ready'])
        self.assertIn('L104',after['ready'])
        self.assertTrue(next(t['ready'] for t in after['deck'] if t['id']=='challenge-l104'))
        self.assertIn('L104',after['discover'])
        self.assertNotIn('L103',after['discover'])
        self.assertEqual(reading.article(self.c,'L103')['intro']['project'],'return-l103')
        self.today+=dt.timedelta(days=180)
        with self.c.db() as db:
            self.assertIn('L104',coach.profile(self.c,db,CATALOGUE)['discover'])

    def test_current_project_requires_graded_lab_to_advance(self):
        with self.c.db() as db:
            for key in ['two-words','last-ticket']:
                self.c.log(db,key,'practice',False,'synthetic',dict(ok=True),30,
                           task=CATALOGUE[key],run='practice:'+key)
        for key,answer in [('challenge-l103','Project notes'),
                           ('lab-l103',CATALOGUE['lab-l103']['solution'])]:
            num=studio.begin(self.c,dict(id=key))['id']
            studio.update(self.c,dict(draft=num,op='save',source=answer,revision=0))
            result=studio.update(self.c,dict(draft=num,op='submit',revision=1))
            self.assertTrue(result['done'])
            with self.c.db() as db:
                profile=coach.profile(self.c,db,CATALOGUE)
            self.assertEqual('L104' in profile['discover'],key=='lab-l103')
            self.assertEqual(('L103.2','implementation') in profile['state'],key=='lab-l103')

    def test_follow_only_recommended_choices_to_the_last_lecture(self):
        # Simulate accepted results in prerequisite order. These are reachability
        # checks, separate from tests of the actual compilers and grading.
        seen=set()
        with self.c.db() as db:
            for _ in range(len(TOPICS)):
                p=coach.profile(self.c,db,CATALOGUE)
                if not p['discover']:
                    break
                for k in p['discover']:
                    self.assertNotIn(k,seen)
                    self.assertTrue(set(TOPICS[k]['requires'])<=seen)
                    intro=pathways.introduction(db,self.c,k)
                    key=intro['build'] or intro['project']
                    graded=bool(intro['build'])
                    self.c.log(db,key,'practice',False,'synthetic',dict(ok=graded),
                               5,task=CATALOGUE[key],run='draft:'+k,verified=graded)
                    seen.add(k)
        self.assertEqual(set(TOPICS),seen)

    def test_reopened_draft_never_hides_newest_attempt(self):
        with self.c.db() as db:
            k='repair-round'
            for run,ok in [('a',False),('b',True),('a',False)]:
                self.c.log(db,k,'trial' if not ok else 'practice',False,'source',dict(ok=ok),
                           30,task=CATALOGUE[k],run=run)
            profile=coach.aggregate(evidence.events(db),self.today,CATALOGUE)
        self.assertEqual(profile['C101.5','diagnosis']['ids'],[2,3])
        self.assertEqual(profile['C101.5','diagnosis']['status'],'Rusty')


    def test_diagnostics_reject_plausible_partial_programs(self):
        for key,old,new in (
                ('placement-4','while (scanf','while (step < 4 && scanf'),
                ('placement-5','a[pos]','a[pos == n-1 ? pos : 0]')):
            with self.subTest(key=key):
                task=CATALOGUE[key]
                source=task['solution'].replace(old,new)
                result=runner.assess(task,source)
                self.assertFalse(result['ok'])
                self.assertIn('Output mismatch',result['results'][-1]['reason'])

    def test_empty_field_credit_requires_that_case(self):
        self.assertNotIn('C102.4',CATALOGUE['field-boundaries']['evidence'])
        for key in ('placement-6','revisit-6','bench-c102'):
            self.assertIn('C102.4',CATALOGUE[key]['evidence'])

    def test_ring_buffer_reference_uses_the_learners_actual_program(self):
        k='bench-c118'
        self.assertFalse(any(t.get('attempt') for t in reading.article(self.c,'H107')['bridges']))
        with self.c.db() as db:
            num=self.c.log(db,k,'practice',False,'synthetic',dict(ok=True),5,
                           task=CATALOGUE[k],run='practice:'+k)
        first=reading.article(self.c,'H107')['bridges'][0]
        self.assertEqual((first['from'],first['attempt']),('C118.4',num))
