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
from catalogue import entry
from guided import builds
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
        practice = self.submit(self.act(self.start('step-c101-6'), 'hint'))
        self.assertTrue(practice['outcome']['assisted'])
        self.assertFalse(practice['outcome']['guided'])
        plan = self.course.programme()['path']
        self.assertEqual(plan['count'], 0)
        self.assertEqual(plan['next']['route'], 'steps/build-c101')
        build = self.start('build-c101')
        self.assertEqual(build['draft'], self.start('build-c101', resume=True)['draft'])
        bad = CATALOGUE['build-c101']['solution'].replace('proposed <= capacity', 'proposed < capacity')
        saved = self.act(build, 'save', source=bad)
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

    def test_blank_default_records_independent_attempts_and_keeps_hint_history(self):
        for key in ('step-c101-2','bridge-c101-slices','step-c103-6','bridge-c103-pair'):
            with self.subTest(key=key):
                fresh = self.start(key, resume=True)
                self.assertTrue(fresh['fromSpec'])
                self.assertFalse(fresh['scratch'] or fresh['guided'] or fresh['source'])
                self.assertEqual(fresh['draft'], self.start(key, resume=True)['draft'])
                clean = self.submit(fresh)
                hinted = self.submit(self.act(self.start(key), 'hint'))
                self.assertFalse(clean['outcome']['assisted'])
                self.assertTrue(hinted['outcome']['assisted'])
                with self.course.db() as db:
                    rows = [r for r in evidence.events(db) if r['exercise']==key]
                    self.assertNotIn('changed-'+clean['unit'].lower(), evidence.transfer_dates(db, CATALOGUE))
                self.assertEqual([r['draft_kind'] for r in rows], ['independent','independent'])
                self.assertEqual([r['assisted'] for r in rows], [0,1])
                self.assertFalse(any(r['guided'] for r in rows))
                profile = coach.aggregate(rows, self.today, CATALOGUE)
                facet = profile[clean['skill'], 'implementation']
                self.assertEqual(facet['independent'], 1)
                self.assertEqual(facet['status'], coach.ASSISTED)
                self.assertNotIn((clean['skill'], 'transfer'), profile)

    def test_starter_only_updates_preserve_previous_drafts_and_evidence(self):
        key = 'step-c104-6'
        self.assertIn(key, guided.SUPPORTED)
        new = CATALOGUE[key]
        self.assertFalse(new['starter'] or new['guided'])
        guided.index()
        for original in (True,False):
            past = next(t for t in guided.tasks(original=original) if t['id']==key)
            old = entry(past, 'steps')
            with patch.dict(CATALOGUE, {key: old}):
                prior = self.start(key)
                self.assertTrue(prior['guided'] and prior['source'])
            resume = self.start(key, resume=True)
            self.assertEqual(resume['draft'], prior['draft'])
            self.assertEqual(resume['source'], old['starter'])
            copy = self.submit(resume)
            self.assertTrue(copy['done'] and copy['outcome']['assisted'])
            self.assertEqual(self.start(key, resume=True)['draft'], copy['draft'])
        with self.course.db() as db:
            profile = coach.aggregate(evidence.events(db), self.today, CATALOGUE)
        self.assertEqual(profile[new['skill'], 'implementation']['status'], coach.GUIDED)
        fresh = self.start(key)
        self.assertEqual(fresh['source'], '')
        self.assertFalse(self.submit(fresh)['outcome']['assisted'])
        with self.course.db() as db:
            rows = evidence.events(db)
        self.assertEqual([r['draft_kind'] for r in rows], ['step','step','independent'])
        self.assertEqual([r['assisted'] for r in rows], [1,1,0])

    def test_previous_gate_answer_is_preserved_but_cannot_unlock_new_return(self):
        key = 'build-c101'
        old = entry(next(t for t in builds.tasks(CATALOGUE) if t['id']==key), 'build')
        self.assertLess(old['version'], CATALOGUE[key]['version'])
        guided.index()
        with patch.dict(CATALOGUE, {key: old}):
            past = self.submit(self.start(key))
            self.assertTrue(past['done'])
        kept = studio.view(self.course, past['draft'])
        self.assertEqual(kept['source'], old['solution'])
        self.assertNotIn('run_gate', kept['source'])
        self.assertNotIn(key, guided.outline(self.course)['progress'])
        fresh = self.start(key, resume=True)
        self.assertNotEqual(fresh['draft'], past['draft'])
        self.assertIn('run_gate', fresh['prompt'])
        self.assertFalse(fresh['done'])
        self.today += timedelta(days=7)
        self.assertEqual(self.course.programme()['changed'], [])
        self.assertEqual(self.submit(fresh)['returnDue'], '2026-12-15')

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
