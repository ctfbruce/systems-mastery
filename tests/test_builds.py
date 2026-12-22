"""Test the boundary between practice, independent work and a fresh assessment."""
from datetime import date, timedelta
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import coach
import evidence
import guided
import hdl_runner
import studio
from runner import assess
from training import Course, CATALOGUE


class Builds(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.today = date(2026, 12, 1)
        self.course = Course(Path(tmp.name) / 'profile', clock=lambda: self.today)

    def start(self, key, **options):
        draft = studio.begin(self.course, dict(id=key, **options))['id']
        return studio.view(self.course, draft)

    def act(self, draft, op, **values):
        data = dict(draft=draft['draft'], revision=draft['revision'], op=op, **values)
        return studio.update(self.course, data)

    def submit(self, draft):
        saved = self.act(draft, 'save', source=CATALOGUE[draft['id']]['solution'])
        return self.act(draft | saved, 'submit')

    def test_final_pipeline_requires_correct_worker_handoff(self):
        task = CATALOGUE['build-c123']
        src = task['solution']
        good = assess(task, src)
        self.assertTrue(good['ok'], good)
        self.assertEqual(good['passed'], 5)
        for mistake, edit in (
            ('drop on normal close', ('s->cancelled || !s->full', 's->cancelled || s->closed')),
            ('drain after cancel', ('s->cancelled || !s->full', '!s->full')),
            ('forget balances', ('emit(e, apply(&s->state, e));',
                                 'struct ledger scratch = {0}; emit(e, apply(&scratch, e));')),
        ):
            with self.subTest(mistake=mistake):
                broken = assess(task, src.replace(*edit))
                self.assertFalse(broken['ok'])
                self.assertFalse(broken['error'], broken)

    def test_all_units_offer_the_right_scaffold_and_a_private_change(self):
        builds = [t for t in CATALOGUE.values() if t['origin']=='build']
        self.assertEqual(len(builds), 34)
        self.assertEqual(len(guided.SUPPORTED), 88)
        for b in builds:
            with self.subTest(unit=b['unit']):
                self.assertFalse(b.get('guided') or b.get('supported'))
                self.assertTrue(CATALOGUE[b['requires'][0]]['project'])
                self.assertTrue(b['skill'].startswith(b['unit']+'.'))
                self.assertEqual(b['requires'], [next(t['id'] for t in CATALOGUE.values()
                    if t.get('unit') == b['unit'] and t.get('project'))])
                fresh = self.start(b['id'], resume=True)
                self.assertFalse({'solution','rows','cases','parameterChecks','harness','editLine'} & fresh.keys())
                self.assertFalse(fresh['hints'])
                if b['kind']=='sv':
                    self.assertNotRegex(fresh['source'], r'\b(assign|always|always_ff|always_comb|wire)\b')
                else:
                    self.assertEqual(fresh['source'], '')
                alt = CATALOGUE['changed-'+b['unit'].lower()]
                self.assertEqual(alt['transferFrom'], b['id'])
                self.assertEqual(alt['skill'], b['skill'])
                self.assertNotEqual(alt['solution'], b['solution'])
                self.assertEqual(alt['requires'], [b['id']])
                self.assertTrue(alt['privateChecks'])
        self.assertEqual(self.course.state()['attempts'], 0)

    def test_assisted_practice_does_not_advance_past_build_or_grant_transfer(self):
        self.submit(self.start('bench-c101'))
        self.assertEqual(self.course.programme()['path']['count'], 0)
        self.submit(self.start('step-c101-6'))
        plan = self.course.programme()['path']
        self.assertEqual(plan['count'], 0)
        self.assertEqual(plan['next']['route'], 'steps/build-c101')
        build = self.start('build-c101')
        self.assertEqual(build['draft'], self.start('build-c101', resume=True)['draft'])
        saved = self.act(build, 'save', source='int fits(int n,int d,int k){ return n+d<k; }')
        wrong = self.act(build | saved, 'submit')
        self.assertFalse(wrong['done'])
        self.assertIn('fits(', wrong['outcome']['diagnostics'])
        self.assertNotIn('d < 0 ?', wrong['outcome']['diagnostics'])
        helped = self.submit(self.act(wrong, 'hint'))
        self.assertTrue(helped['outcome']['assisted'])
        self.assertFalse(helped['outcome'].get('transfer'))
        self.assertEqual(helped['returnDue'], '2026-12-08')
        self.assertEqual(self.course.programme()['path']['next']['id'], 'K101')
        self.today += timedelta(days=6)
        self.assertEqual(self.course.programme()['changed'], [])
        self.today += timedelta(days=1)
        self.assertEqual(self.course.programme()['changed'][0]['route'], 'blind/changed-c101')
        challenge = self.start('changed-c101', blind=True)
        self.assertEqual(self.course.programme()['changed'][0]['route'], 'draft/'+str(challenge['draft']))
        self.assertTrue(self.submit(challenge)['outcome']['transfer'])
        self.assertEqual(self.course.programme()['changed'], [])

    def test_starter_only_updates_preserve_previous_drafts_and_evidence(self):
        key = 'step-c104-6'
        self.assertIn(key, guided.SUPPORTED)
        new = CATALOGUE[key]
        past = next(t for t in guided.tasks(original=True) if t['id']==key)
        old = dict(new, **past)
        del old['supported']
        with patch.dict(CATALOGUE, {key: old}):
            copy = self.submit(self.start(key))
        self.assertEqual(self.start(key, resume=True)['draft'], copy['draft'])
        self.assertNotEqual(self.start(key)['source'], old['starter'])
        with self.course.db() as db:
            profile = coach.aggregate(evidence.events(db), self.today, CATALOGUE)
        self.assertEqual(profile[new['skill'], 'implementation']['status'], coach.GUIDED)

    @unittest.skipUnless(hdl_runner.available(), 'Icarus required')
    def test_seven_days_to_a_blind_circuit_and_no_credit_for_seeing_it_early(self):
        for k in ('s101','s102','s103'):
            result = self.submit(self.start('build-'+k))
            self.assertFalse(result['outcome']['assisted'])
        early = self.start('changed-s101', blind=True)
        self.today += timedelta(days=7)
        due = self.course.programme()['changed']
        self.assertEqual({t['route'] for t in due}, {'blind/changed-s102','blind/changed-s103'})
        self.assertFalse(self.submit(early)['outcome']['transfer'])
        cold = self.start('changed-s102', blind=True)
        self.assertFalse(cold['skill'] or cold['hints'])
        self.assertFalse({'solution','rows','cases','parameterChecks','harness'} & cold.keys())
        self.assertTrue(self.submit(cold)['outcome']['transfer'])
        cold = self.start('changed-s103', blind=True)
        self.assertFalse(self.submit(self.act(cold, 'hint'))['outcome']['transfer'])
