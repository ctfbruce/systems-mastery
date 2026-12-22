"""Report the coverage of the skill bank without opening a learner profile."""
from collections import Counter

from catalogue import SKILLS
from training import CATALOGUE


def main():
    bank = [t for t in CATALOGUE.values() if t['origin'] == 'skill']
    automatic = {s for t in CATALOGUE.values() if t['kind'] in
                 ('code', 'shell', 'guest', 'quiz', 'response', 'sv') for s in t['evidence']}
    print(f'{len(automatic)} of {len(SKILLS)} skills have at least one automatic check.')
    print('Individual skill checks by format and assessment scope')
    print(f'{"Subject":<14}   C  Bash  Trace  Choice  Direct  Partial  Total')
    for lane,name in [('C','C'),('A','Algorithms'),('L','Linux'),('H','Hardware'),('','All')]:
        tasks = [t for t in bank if t['skill'].startswith(lane)]
        fmt = Counter(t['kind'] for t in tasks)
        scope = Counter(t['scope'] for t in tasks)
        print(f"{name:<14}{fmt['code']:4}{fmt['shell']:6}{fmt['response']:7}{fmt['quiz']:8}"
              f"{scope['D']:8}{scope['P']:9}{len(tasks):7}")
    print(f"{sum(len(t.get('cases', [])) for t in bank)} executable test cases.")
    print('Direct checks score a bounded result. Partial checks score one step in a larger task.')


if __name__ == '__main__':
    main()
