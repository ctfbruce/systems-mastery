"""Exercise the real draft, grading and evidence paths without a learner profile."""
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import evidence
import pathways
import reading
import runner
import studio
from catalogue import SKILLS
from training import CATALOGUE, Course, Problem

CHECKS = {t['skill']:t for t in CATALOGUE.values() if t['origin']=='skill'}


class SkillChecks(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory(prefix='skill-checks-')
        self.addCleanup(tmp.cleanup)
        self.course = Course(Path(tmp.name))

    def test_scope_and_reachability(self):
        # Preserve the original bank. Later coding labs and timed rounds
        # add implementation evidence for some of these same skills.
        old = {s for t in CATALOGUE.values() if t['origin'] not in ('skill','lab','contest') and
               not t.get('bridge') and
               (t['origin']!='steps' or t['kind']=='sv') and
               t['kind'] in ('quiz','code','shell','guest','sv') for s in t['evidence']}
        self.assertEqual(set(CHECKS), SKILLS.keys() - old)
        self.assertEqual(set(SKILLS),{s for t in CATALOGUE.values()
                         if t['kind'] in ('quiz','response','code','shell','guest','sv')
                         for s in t['evidence']})
        self.assertEqual(Counter(k[0] for k in CHECKS), dict(C=120,A=142,L=215,H=155))
        self.assertEqual(Counter(t['scope'] for t in CHECKS.values()),dict(D=153,P=479))
        self.assertEqual(Counter(t['kind'] for t in CHECKS.values()),
                         dict(code=107,shell=6,response=294,quiz=225))
        self.assertEqual(len(set(t['prompt'] for t in CHECKS.values())),len(CHECKS))
        links = {}
        for topic in {s[:4] for s in CHECKS}:
            article = reading.article(self.course,topic)
            self.assertNotIn(article['intro']['build'], {t['id'] for t in CHECKS.values()})
            for item in article['skillChecks']:
                self.assertFalse({'answer','solution','cases','harness','explain'} & item.keys())
                links[item['skill']] = item['id']
        self.assertEqual(links,{s:t['id'] for s,t in CHECKS.items()})
        self.assertEqual(set(links.values()), {t['id'] for t in CATALOGUE.values() if t['origin']=='skill'})

    def submit(self, item, answer):
        request = dict(draft=item['draft'],revision=item['revision'])
        if item['kind']=='quiz':
            request['choice']=answer
        else:
            request.update(studio.update(self.course,dict(request,op='save',source=answer)))
        return studio.update(self.course,dict(request,op='submit'))

    def test_positive_and_negative_controls(self):
        for skill,t in CHECKS.items():
            with self.subTest(skill=skill):
                num = studio.begin(self.course,{'id':t['id']})['id']
                view = studio.view(self.course,num)
                self.assertFalse({'solution','answer','explain','cases','harness'} & view.keys())
                if t['kind']=='quiz':
                    correct = t['answer']
                    wrong = [i for i in range(len(t['choices'])) if i!=correct]
                elif t['kind']=='response':
                    expected = t['solution'] if t['literal'] else t['solution'].swapcase()
                    correct = ', '.join(expected.replace('-', '−').split())
                    wrong = [correct+' extra', 'incorrect']
                    if t['literal']:
                        wrong.append(correct.swapcase())
                else:
                    correct = t['solution']
                    wrong = [t['starter']]
                    self.assertGreaterEqual(len(set(c[1] for c in t['cases'])),5)
                    self.assertEqual(len(set(c[1] for c in t['cases'])),len(t['cases']))
                    self.assertGreaterEqual(len(set(c[2] for c in t['cases'])),2)
                for invalid in wrong:
                    view = self.submit(view,invalid)
                    self.assertFalse(view['done'])
                    self.assertFalse(view['outcome'].get('error'))
                    self.assertNotIn('solution',view)
                passed = self.submit(view,correct)
                self.assertTrue(passed['done'],passed['outcome'])
                self.assertEqual(passed['explain'],t['explain'])
                self.assertEqual(passed['scope'],t['scope'])
        with self.course.db() as db:
            rows = evidence.events(db)
        self.assertEqual(pathways.study_progress(rows,CATALOGUE)[0],set())
        successes = [r for r in rows if r['ok'] and r['counted']]
        self.assertEqual(len(successes),len(CHECKS))
        for row in successes:
            t = CATALOGUE[row['exercise']]
            dim = dict(quiz='understanding',response='tracing',code='implementation',shell='implementation')[t['kind']]
            self.assertEqual(row['facets'],[(t['skill'],dim)])

    def test_example_only_answers_fail_private_tests(self):
        for skill,t in CHECKS.items():
            if t['kind']!='code':
                continue
            with self.subTest(skill=skill):
                example=t['examples'][0][2].split()
                if t['starter'].startswith('void'):
                    values=','.join(x+'LL' for x in example)
                    stub=('const long long v[] = {'+values+'};\n'
                          f'    for(int i=0;i<n;++i) out[i]=v[i%{len(example)}];')
                    src=t['starter'].replace('/* Your code here. */',stub)
                else:
                    src=t['starter'].replace('return 0;',f'return {example[0]}LL;')
                result=runner.assess(t,src)
                self.assertFalse(result['error'],result)
                self.assertGreaterEqual(result['passed'],1)
                self.assertFalse(result['ok'])
                self.assertIn('mismatch',result['results'][-1]['reason'])

    def test_mistakes_with_plausible_outputs(self):
        for skill,old,new in (
            ('C106.3','<= UINT16_MAX','< UINT16_MAX'),
            ('A104.2','count+=(l-i)*(j-r)','count+=1'),
            ('A106.4','a[i]-last>=mid','a[i]-last>mid'),
            ('L101.5','set -o pipefail','set +o pipefail'),
            ('L102.2','[[ "$file" -ef original ]]','cmp -s "$file" original'),
            ('L102.3','cat "$dest/link"','cat left/data'),
            ('L102.5','truncate -s "$hole" sample','printf "%*s" "$hole" "" >sample'),
            ('L103.5','umask "$mask"','umask 0022'),
            ('L104.4','"$fs" "$effective"','"$effective" "$fs"'),
            ('L117.3','lag[i]>=0','lag[i]>0'),
            ('L128.5','delta<abs','delta<=abs'),
            ('H107.5','i>=2','i>2'),
            ('H125.6','a[j]<=deadline','a[j]<deadline'),
            ('H127.1','next<=65535','next<65535'),
        ):
            with self.subTest(skill=skill):
                t=CHECKS[skill]
                self.assertIn(old,t['solution'])
                r=runner.assess(t,t['solution'].replace(old,new))
                self.assertFalse(r['error'],r)
                self.assertFalse(r['ok'])
                self.assertTrue(r['results'])
                if t['kind']=='code':
                    self.assertIn('mismatch',r['results'][-1]['reason'])

    def test_reveal_and_assistance(self):
        t = CHECKS['C104.4']
        draft = studio.begin(self.course,{'id':t['id'],'blind':True})['id']
        initial = studio.view(self.course,draft)
        self.assertFalse(initial['skill'])
        self.assertNotIn('notebook',initial)
        with self.assertRaises(Problem):
            studio.update(self.course,dict(draft=draft,revision=0,op='submit'))
        failed = self.submit(initial,'7 9')
        shown = studio.update(self.course,dict(draft=draft,revision=failed['revision'],op='reveal'))
        passed = self.submit(shown,shown['solution'])
        self.assertTrue(passed['outcome']['assisted'])
        self.assertEqual(passed['notebook'],t['notebook'])
        self.assertEqual(passed['fullTask'],CATALOGUE[t['notebook']]['prompt'])
        article = reading.article(self.course,'C104')
        item = next(x for x in article['skillChecks'] if x['skill']=='C104.4')
        self.assertEqual(item['status'],'Passed with support')
