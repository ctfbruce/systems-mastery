"""Check public C interfaces and distinguish failed reasoning from compiler errors."""
import re
import unittest

import guided
from guided.c_depth import CHANGES, tasks
import runner
from training import CATALOGUE


class PracticeContracts(unittest.TestCase):
    def test_blanks_supply_a_complete_interface_and_preserve_grading(self):
        original = {t['id']: t for t in guided.tasks()}
        for key, change in CHANGES.items():
            with self.subTest(key=key):
                self.assertLessEqual(set(change), {'starter', 'prompt', 'hints', 'theory', 'minutes'})
                previous = original[key]
                current = CATALOGUE[key]
                for field in ('solution', 'harness', 'prelude', 'environment', 'cases', 'files', 'examples'):
                    self.assertEqual(current.get(field, 'gcc' if field == 'environment' else None),
                                     previous.get(field, 'gcc' if field == 'environment' else None))
                if 'starter' not in change:
                    self.assertEqual(current['starter'], previous['starter'])
                    continue
                self.assertEqual(current['starter'], '')
                self.assertFalse(current['guided'])
                self.assertNotRegex(current['prompt'], r'stub|starter|temporary `\(void\)|above\.$')
                # Use exactly the includes, types and declarations learners see,
                # replacing only the last semicolon with a working function body.
                header, = re.findall(r'```c\n(.*?);\n```', change['prompt'], re.S)
                self.assertNotIn(') {', header)
                end = header.splitlines()[-1] + ' {\n'
                _, marker, body = current['solution'].partition(end)
                self.assertTrue(marker, end)
                result = runner.assess(current, header + ' {\n' + body)
                self.assertTrue(result['ok'], result)

    def test_extra_practice_precedes_the_correct_step(self):
        units = {unit['id']: [row['id'] for row in unit['lessons']] for unit in guided.index()[0]}
        for t in tasks(CATALOGUE):
            with self.subTest(task=t['id']):
                order = units[t['unit']]
                i = order.index(t['id'])
                self.assertLess(i, order.index(t['before']))
                for requirement in t['requires']:
                    self.assertIn(requirement, order[:i])
                current = CATALOGUE[t['id']]
                self.assertEqual(current['guided'], bool(t['starter']))
                self.assertTrue(current['privateChecks'])
                if not t['starter']:
                    signature, = re.findall(r'```c\n(.+);\n```', t['prompt'])
                    self.assertTrue(t['solution'].startswith(signature + ' {'))
                result = runner.assess(current, current['solution'])
                self.assertTrue(result['ok'], result)
                self.assertEqual(result['passed'], len(current['cases']))


class PracticalFailures(unittest.TestCase):
    def mismatch(self, slug, old='', new='', *, expected):
        t = CATALOGUE['bridge-c' + slug]
        if old:
            self.assertEqual(t['solution'].count(old), 1)
            source = t['solution'].replace(old, new)
        else:
            self.assertTrue(t['starter'])
            source = t['starter']
        result = runner.assess(t, source)
        self.assertFalse(result['ok'], result)
        self.assertFalse(result['error'] or result['diagnostics'], result)
        case = result['results'][-1]
        self.assertIn('Output mismatch', case['reason'], result)
        self.assertIn(expected, case['label'] + '\n' + case['actual'], result)

    def test_moved_borrow_and_incomplete_frame(self):
        self.mismatch('107-borrow', expected='-999')
        self.mismatch('113-fragments', 'if (!got) return n ? TAIL : END;',
                      'if (!got) { if (n) memcpy(out, tmp, n); return n ? TAIL : END; }',
                      expected='TAIL 01810AFF')
        self.mismatch('113-fragments', 'if (got < 0) return FAULT;',
                      'if (got < 0) return TAIL;', expected='Partial I/O failure')

    def test_tombstone_probe_and_reuse(self):
        self.mismatch('114-find', 'c.state == EMPTY', 'c.state != LIVE', expected='4 => -1')
        self.mismatch('114-find', '(pos + 1) % 5', '(key + n + 1) % 5', expected='Maximum key')
        self.mismatch('114-delete', 'p->channel = -2', 'p->channel = -1', expected='Update beyond')
        self.mismatch('114-delete', 'if (p->channel == -1) break;',
                      'if (p->channel < 0) break;', expected='Update beyond')
        self.mismatch('114-delete', 'first < 0 && p->channel < 0',
                      'p->channel < 0', expected='Reuse the first deletion')

    def test_critical_section_and_wait_predicate(self):
        self.mismatch('117-lock', expected='partial transfer')
        self.mismatch('117-lock', 'pthread_mutex_lock(&p->lock);\n    int ok = amount <= p->left;',
                      'int ok = amount <= p->left;\n    pthread_mutex_lock(&p->lock);',
                      expected='Someone else paid first')
        self.mismatch('117-block', 'while (p->ready < need', 'if (p->ready < need',
                      expected='wakeup alone')
        self.mismatch('117-block', 'int ok = p->ready >= need;',
                      'int ok = !p->closed && p->ready >= need;', expected='Last batch after close')
        self.mismatch('117-block', 'pthread_cond_broadcast', 'pthread_cond_signal',
                      expected='Wake suppliers')

    def test_failed_or_borrowed_snapshot(self):
        self.mismatch('120-clone', 'drop(copy);', '', expected='Release unfinished copies')
        self.mismatch('120-clone', 'memcpy(copy->data, src->data, bytes);',
                      'copy->data = src->data;', expected='its own descriptor')
        self.mismatch('120-clone', 'if (*dst == src) return 1;', '', expected='Assign to itself')

    def test_checksum_and_pairing(self):
        self.mismatch('121-trial', ' || r.new_sum != expected', '', expected='Fast but incomplete')
        self.mismatch('121-trial', 'r.old_us - r.new_us', 'r.new_us - r.old_us',
                      expected='Preserve pairing')

    def test_stop_byte_takes_priority_and_hangup_drains(self):
        self.mismatch('123-cancel', 'fds[1].revents & POLLIN',
                      '(fds[1].revents & POLLIN) && !fds[0].revents', expected='Shutdown with data')
        self.mismatch('123-cancel', 'unsigned char byte;',
                      'if (fds[0].revents & POLLHUP) return END;\n    unsigned char byte;',
                      expected='Data before hangup')
        self.mismatch('123-cancel', 'if (n < 0) return FAILED;', 'if (n < 0) return END;',
                      expected='Read error after readiness')
        self.mismatch('123-cancel', 'ready < 0 && errno == EINTR', '0', expected='retry only')

    def test_run_accepts_custom_inputs_beyond_graded_examples(self):
        for key, data, expected in (
            ('114-delete', '+7 +12 -7 +12 +17', '11111 | . . 17/1 12/2 .'),
            ('117-block', '4 0 16 .3.9', '1 0 0 4'),
            ('123-cancel', 'ABC 1 0 1', 'BYTE 65 2 0'),
        ):
            with self.subTest(key=key):
                t = CATALOGUE['bridge-c'+key]
                result = runner.assess(t, t['solution'], data)
                self.assertFalse(result['error'], result)
                self.assertEqual(result['output'].strip(), expected)
