"""Algorithm lab contracts and independent expected results for the isolated C runner."""
from itertools import combinations
import json
from math import comb
from pathlib import Path
import random

CHECKS = Path(__file__).parent / "lectures/algorithms/checks"


def work_limited(task, limit, advice, *, calls=False):
    """Count GCC basic-block entries in submitted functions, including helpers.

    Only trusted drivers are wrapped. Each case gets a fresh process. Exclude
    the wrapper, its I/O loop and the coverage callback itself from the count.
    A finite workload can detect repeated scans but cannot establish big-O.
    """
    driver = r"""
#include <stdio.h>
static unsigned long long sm_visits;
__attribute__((no_sanitize_coverage))
void __sanitizer_cov_trace_pc(void) {
    ++sm_visits;
}

__attribute__((no_sanitize_coverage))
static int sm_driver(void);
#define main sm_driver
""" + task['harness'] + rf"""
#undef main
__attribute__((no_sanitize_coverage))
int main(void) {{
    int status = sm_driver();
    if (status) return status;
    if (!sm_visits) {{
        fputs("The compiler did not record any work. Check GCC coverage support.\n", stderr);
        return 1;
    }}
    if (sm_visits > {limit}) {{
        fprintf(stderr, "Work budget exceeded. Your code entered %llu blocks of statements "
                "against a limit of {limit}.\n%s\n", sm_visits, {json.dumps(advice)});
        return 65;
    }}
    fprintf(stderr, "Work used %llu / {limit} block visits.\n", sm_visits);
    return 0;
}}
"""
    note = (f'Each input allows {limit:,} block visits. GCC counts each time your code '
            'enters a group of statements, including repeated loop iterations. '
            'Run a custom input to see the count. Explain the time and space bounds separately.')
    if calls:
        driver = driver.replace('no_sanitize_coverage))', 'no_sanitize_coverage, no_instrument_function))')
    return dict(task, privateChecks=True, environment='dp-work' if calls else 'work-budget', harness=driver,
                prompt=task['prompt'] + '\n\n' + note)


def measured_checks(t):
    """Keep the old drivers intact in saved drafts. Only new attempts get stricter limits."""
    if t['id'] in ('first-slot', 'last-slot'):
        # The harness becomes an ordinary function in the instrumented program.
        driver = t['harness'].rstrip().removesuffix('}') + 'return 0;}'
        task = dict(t, version=3, harness=driver, prompt=t['prompt'].replace(' Checks verify results only.', ''))
        return work_limited(task,112,'Use each comparison to rule out a range, including on a miss.')
    if t['id'] in ('step-count','stride-count'):
        driver = (CHECKS/'call_budget.c').read_text().replace(
            'no_instrument_function))', 'no_instrument_function, no_sanitize_coverage))')
        return work_limited(dict(t,version=3,harness=driver),1024,
                            'Count different landings. Reuse an earlier count instead of listing every route.',
                            calls=True)
    return t


def ledger():
    def case(label, values, queries):
        endpoints = [x for pair in queries for x in pair]
        data = [len(values), len(queries), *values, *endpoints]
        # Direct summation gives a reference independent of the prefix table.
        totals = [str(sum(values[left:right])) for left, right in queries]
        return label, ' '.join(map(str, data)), '\n'.join(totals)

    cases = [
        case('Middle', [2, -5, 4], [(0, 2), (1, 3), (2, 2)]),
        case('No rows', [], [(0, 0)]),
        case('No queries', [7], []),
        case('Wide totals', [10**9] * 64, [(0, 64), (3, 64), (63, 64)]),
        case('Below zero', [-10**9] * 7, [(0, 7), (1, 1), (3, 6)]),
        case('All pairs', [2, 0, -2, 5, 6, -8],
             [(i, j) for i in range(7) for j in range(i, 7)]),
        case('Left boundary moves back', [5, 6, -2], [(1, 3), (0, 2), (1, 2)]),
        # Distinct, heavily overlapping intervals require 3,648 additions if rescanned.
        case('Work budget · 64 overlapping ranges', [i % 13 - 6 for i in range(64)],
             [(i, 64 - j) for i in range(8) for j in range(8)]),
    ]
    signature = """#include <stdio.h>
#include <stdint.h>

void ranges(const int a[], unsigned n, const unsigned l[], const unsigned r[], unsigned q) {
"""
    task = dict(
        id='query-ledger', version=3, title='Return a slice of the ledger',
        kind='code', type='Function', minutes=16, skill='A103.2', lecture='A103',
        difficulty='Intermediate', evidence={'A103.1': ['implementation'], 'A103.2': ['implementation']},
        prompt='Given n signed daily changes and q requests, print one total for each half-open '
               'interval [l, r) in request order. Queries can arrive in any order. '
               'The driver reads n, q, then n values, then q pairs. Both n and q '
               'are at most 64. Each change is between minus and plus one billion. Build a prefix '
               'table once and answer each request in constant time.',
        starter=signature + '    (void)a; (void)n; (void)l; (void)r; (void)q;\n}\n',
        solution=signature + r"""    long long prefix[65] = {0};
    for (unsigned i = 0; i < n; ++i)
        prefix[i + 1] = prefix[i] + a[i];
    for (unsigned i = 0; i < q; ++i)
        printf("%lld\n", prefix[r[i]] - prefix[l[i]]);
}
""",
        cases=cases, examples=cases[:1],
        hints=['Write down the prefix for zero entries.',
               'The prefix at index r covers exactly r elements. Subtract the part before l.'],
        explain='The empty prefix gives the left boundary a uniform meaning. A 64-bit accumulator '
                'handles the largest valid sum. Building the table takes n additions. '
                'Each request now needs two lookups and one subtraction.',
        harness=r"""
int main(void) {
    unsigned n, q, l[64], r[64];
    int a[64];
    if (scanf("%u%u", &n, &q) != 2 || n > 64 || q > 64) return 1;
    for (unsigned i = 0; i < n; ++i)
        if (scanf("%d", &a[i]) != 1) return 1;
    for (unsigned i = 0; i < q; ++i)
        if (scanf("%u%u", &l[i], &r[i]) != 2 || l[i] > r[i] || r[i] > n) return 1;
    ranges(a, n, l, r, q);
    return 0;
}
""")
    # GCC 15 uses under 600 visits for prefix/suffix tables with helpers,
    # versus over 7,500 when every request recomputes its sum.
    return work_limited(task, 2048, 'Check whether your query loop scans the same entries repeatedly. '
                        'Build the totals once, then use only the two endpoints of each interval.')


def lab(name, *, skills, cases, **metadata):
    contract = "bookings" if name == "quota" else name
    before, driver = (CHECKS / f"{contract}.c").read_text().split('#include "answer.c"')
    if name == 'quota':
        driver = '#define EXACT_QUOTA\n' + driver
    if 'transferFrom' not in metadata:
        metadata['lecture'] = skills[0][:4]
    return dict(kind='code', type='Function', skill=skills[0],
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


def booking_cases(exact=False):
    def case(label, jobs, expected=None, quota=None):
        if expected is None:
            # Enumerate labelled subsets in start order. No prefix recurrence or search.
            best, ways = None, 0
            for size in (range(len(jobs)+1) if quota is None else [quota]):
                for chosen in combinations(sorted(jobs), size):
                    if any(a[1] + a[2] > b[0] for a, b in zip(chosen, chosen[1:])):
                        continue
                    reward = sum(j[3] for j in chosen)
                    if best is None or reward > best:
                        best, ways = reward, 1
                    elif reward == best:
                        ways += 1
            expected = best or 0, ways
        header = str(len(jobs)) if quota is None else f'{len(jobs)} {quota}'
        inp = [header, *(' '.join(map(str, j)) for j in jobs)]
        return label, '\n'.join(inp), '%d %d' % expected

    if exact:
        yield case('Required loss', [(3, 5, 0, -2), (0, 1, 2, 9), (0, 5, 0, 20)], quota=2)
        yield case('Empty and done', [], quota=0)
        yield case('Empty but required', [], quota=1)
        yield case('All conflict', [(0, 2, 1, 7), (2, 3, 0, 4)], quota=2)
        yield case('Stay silent', [(0, 2, 1, 7)], quota=0)
        yield case('Only losses', [(0, 1, 0, -3), (3, 4, 0, -7)], quota=1)
        yield case('Twin offers', [(1, 3, 1, 5), (4, 5, 0, 1)] * 2, quota=2)
        yield case('Trimming a full plan fails', [(0, 1, 0, 6), (1, 2, 0, 6), (0, 2, 0, 9)], quota=1)
        rng = random.Random(307)
        for i in range(14):
            jobs = []
            for _ in range(10):
                s = rng.randrange(16)
                jobs.append((s, s + rng.randint(1, 5), rng.randrange(4), rng.randint(-5, 4)))
            yield case(f'Exact subset comparison {i + 1}', jobs, quota=i % 5 + 1)
        chain = [(i, i+1, 0, -1) for i in reversed(range(60))]
        yield case('Many tied choices', chain, (-30, comb(60, 30)), 30)
        yield case('Last possible quota', chain, (-60, 1), 60)
        return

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
    yield ledger()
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
    yield lab('quota', id='radio-quota', title='A promise to the radio crews',
              skills=['A120.4', 'A120.6'], minutes=50, difficulty='Advanced',
              transferFrom='clean-calendar', requires=['clean-calendar'],
              prompt="""A relay must transmit exactly k of n offers. An offer occupies the half-open interval [start, end + clean) including its reset time. Selected intervals cannot overlap. Rewards can be negative and the contract still holds. Find the largest possible total reward, the exact number of distinct optimal subsets, and one such schedule of original zero-based IDs in chronological order. Identical offers have different IDs. Input is unsorted.

Return score, ways and length with the chosen ids. If impossible return all three numbers zero. For k=0 one empty plan is feasible. Run reads n k followed by n groups of start end clean reward. Both n and k are in 0…60. Use 0 ≤ start < end ≤ 1000, 0 ≤ clean ≤ 1000, −1000 ≤ reward ≤ 1000. The driver checks the schedule and prints score and ways. Give a time and memory bound for your own solution.""",
              starter="""struct plan transmit(const struct job jobs[], int n, int k) {
    (void)jobs; (void)n; (void)k;
    return (struct plan){0};
}
""",
              hints=['Which two schedules could earn the same reward and still leave you with different obligations?',
                     'What does zero ways mean? Can a feasible negative reward beat an impossible zero?'],
              explain='Track exactly how many offers each prefix serves. Only zero offers on an empty prefix are feasible. Taking an offer consumes one obligation. Count tied legal choices and trace one of them using the original IDs.',
              cases=list(booking_cases(exact=True)))
