"""Algorithm lab contracts and independent expected results for the isolated C runner."""
from itertools import combinations
from pathlib import Path
import random

CHECKS = Path(__file__).parent / "lectures/algorithms/checks"


def lab(name, *, skills, cases, **metadata):
    before, driver = (CHECKS / f"{name}.c").read_text().split('#include "answer.c"')
    return dict(kind='code', type='Function', skill=skills[0], lecture=skills[0][:4],
                evidence={s: ['implementation'] for s in skills},
                solution=(CHECKS / f"{name}.answer.c").read_text(),
                prelude=before, harness=driver, privateChecks=True,
                cases=cases, examples=cases[:1], **metadata)


def merge_cases():
    def case(label, left, right):
        ticks = left + right
        pairs = sum(x > y for x in left for y in right)
        ordered = sorted(enumerate(ticks), key=lambda item: item[1])
        stdin = ' '.join(map(str, [len(ticks), len(left), *ticks]))
        out = ' '.join(f'{tick}@{i}' for i, tick in ordered)
        return label, stdin, f'{pairs}\n{out}'

    yield case('Ties between batches', [1, 3, 7], [0, 3, 5])
    yield case('Empty', [], [])
    yield case('No first batch', [], [2, 2, 3])
    yield case('No second batch', [-3, -2, -1], [])
    yield case('All ties', [0] * 11, [0] * 2)
    yield case('Maximum inversions', [1] * 64, [-1] * 64)
    yield case('Signed extremes', [-1, 2147483647], [-2147483648, 0])
    rng = random.Random(105)
    for i in range(12):
        left, right = (sorted(rng.choices(range(-6, 7), k=rng.randint(1, 64))) for _ in range(2))
        yield case(f'Interleaved batches {i + 1}', left, right)


def booking_cases():
    def case(label, jobs, expected=None):
        if expected is None:
            # Enumerate labelled subsets in start order. No prefix recurrence or search.
            best, ways = 0, 1
            for size in range(1, len(jobs) + 1):
                for chosen in combinations(sorted(jobs), size):
                    if any(a[1] + a[2] > b[0] for a, b in zip(chosen, chosen[1:])):
                        continue
                    reward = sum(j[3] for j in chosen)
                    if reward > best:
                        best, ways = reward, 1
                    elif reward == best:
                        ways += 1
            expected = best, ways
        inp = [str(len(jobs)), *(' '.join(map(str, j)) for j in jobs)]
        return label, '\n'.join(inp), '%d %d' % expected

    yield case('Room ready at a tie', [(3, 4, 0, 5), (0, 2, 1, 4), (0, 4, 2, 9)])
    yield case('Empty', [])
    yield case('Decline all', [(0, 1, 0, -1), (1, 4, 0, -3)])
    yield case('A free choice', [(0, 1, 0, 0)])
    yield case('Cleaning changes finish order', [(0, 1, 7, 9), (0, 3, 0, 7), (3, 4, 0, 5)])
    yield case('Two independent sets of twins', [(2, 4, 1, 8), (0, 1, 1, 2)] * 2)
    yield case('Two different schedules tie', [(0, 2, 0, 4), (0, 5, 0, 9), (2, 4, 0, 5)])
    yield case('Reward beats earliest finish', [(1, 3, 2, 8), (1, 5, 0, 14), (1, 2, 0, 1)])
    rng = random.Random(120)
    for i in range(14):
        jobs = []
        for _ in range(rng.randint(5, 10)):
            s = rng.randrange(14)
            jobs.append((s, s + rng.randint(1, 4), rng.randrange(4), rng.randint(-2, 6)))
        yield case(f'Against all labelled subsets {i + 1}', jobs)
    # Disjoint choices. These analytic cases exercise exact counts beyond 32 bits.
    yield case('A crowded diary', [(i, i+1, 0, 1000) for i in reversed(range(60))], (60000, 1))
    yield case('Independent free jobs', [(i, i+1, 0, 0) for i in range(60)], (0, 2**60))


def tasks():
    yield lab('merge', id='merge-readings', title='Recover the order of two batches',
              skills=['A105.2', 'A105.3'], minutes=30, difficulty='Intermediate',
              prompt="""Merge two adjacent batches of readings in place in a. Each batch is already sorted by tick. The split is the first index of the second batch. Keep all records and their IDs unchanged, with earlier arrivals first on ties. Return the number of pairs (i,j) with i < split ≤ j whose original tick at i exceeds that at j. Aim for linear time with one scratch array. Checks measure the output only.

Run takes n, split and n signed int ticks. 0 ≤ split ≤ n ≤ 128. IDs are original zero-based positions. The driver prints the pair count, then tick@id for every record.""",
              starter="""int merge(struct reading a[], int n, int split) {
    (void)a; (void)n; (void)split;
    return 0;
}
""",
              hints=['Which batch should win an equal tick?',
                     'When a right-hand reading wins strictly, how many unread left-hand readings did it pass?'],
              explain='The earlier batch wins ties. Charge a strictly smaller right tick once per unread left record. Validate the IDs as well as the ticks.',
              cases=list(merge_cases()))
    yield lab('tolls', id='toll-crossing', title='Give the inspector a route',
              skills=['A119.6', 'A119.7'], minutes=45, difficulty='Intermediate',
              prompt="""From 0 reach n by jumps of 1 or 3. Each landing has a toll in 0…100 or −1 for closed, including both endpoints. Open step 0 costs nothing. Return the count of ALL legal routes, minimum total cost, and one cheapest route in forward order, including both endpoints. Any cheapest witness is accepted. Use length for the number of landings. An open n=0 has one route of length 1. For no route return count 0, cost −1 and length 0.

Handle 0 ≤ n ≤ 100, repeatedly with fresh inputs. Run accepts n through 12 then n+1 tolls in order and checks your count, cost and witness against enumeration. It prints count and cost on success. Use −1 alone for all closure patterns through n=9, or −2 for the 100-step crossing with all tolls 100.""",
              starter="""struct route cross(const int toll[], int n) {
    (void)toll; (void)n;
    return (struct route){.cost = -1};
}
""",
              hints=['Can an expensive path contribute to the count but lose the price comparison?',
                     'Walk backwards using a parent written at the same moment as each best price.'],
              explain='Add all reachable predecessor counts. Only the cheapest predecessor determines the witness. The checker enumerates complete paths on small inputs and independently replays your landings.',
              cases=[('Skip a closed landing', '4 25 -1 0 5 2', '1 7'),
                     ('Free start', '0 31', '1 0'), ('Closed start', '0 -1', '0 -1'),
                     ('Count more than winners', '6 0 4 1 7 0 1 2', '6 7'),
                     ('Every closure, two price maps', '-1', '4092 staircases checked'),
                     ('Wide count', '-2', 'Long crossing checked')])
    yield lab('bookings', id='clean-calendar', title='One room, many optimal calendars',
              skills=['A120.4', 'A120.6'], minutes=55, difficulty='Advanced',
              prompt="""A room is occupied from a job's start up to but excluding end + clean. Return the maximum score (sum of rewards), ways (number of distinct optimal subsets of original job IDs), and one such schedule in chronological order in ids[0..length). Original IDs are zero-based input positions. Jobs may arrive unsorted. Reject overlaps even during cleanup. An empty schedule is legal. Identical offers still have different IDs. Any optimal schedule is accepted.

Run takes n, then start end clean reward for each job. 0 ≤ n ≤ 60, 0 ≤ start < end ≤ 1000, 0 ≤ clean ≤ 1000, −1000 ≤ reward ≤ 1000. The driver replays the schedule, then prints score and ways. Aim for O(n log n) and linear storage. Checks grade the result and witness, not the asymptotic bound.""",
              starter="""struct plan schedule(const struct job jobs[], int n) {
    (void)jobs; (void)n;
    return (struct plan){0};
}
""",
              hints=['When is the room available again? Does sorting by the end field give that order?',
                     'Compare optimal schedules that include the last job with those that omit it. Do those sets overlap?'],
              explain='Sort by release time, keeping the original ID. On equal rewards add counts from two disjoint decisions but save one decision to reconstruct. Exactly one subset of zero jobs attains score zero.',
              cases=list(booking_cases()))
