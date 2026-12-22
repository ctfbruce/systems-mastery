"""A130 timed C17 contracts. Public interfaces precede the private reference and driver."""
from math import comb
from pathlib import Path

from algorithm_tasks import work_limited

ROOT = Path(__file__).with_name('blind')


def _round(number, minutes, prompt, cases, limit, explain, *, change='', extra=()):
    interface, answer, harness = (ROOT / f'{number:02}.c').read_text().split('/* --- */')
    skill = {45: 'A130.3', 60: 'A130.5', 70: 'A130.4'}[minutes]
    prompt += ('\n\nStart with a blank C17 file. The declarations below are supplied. '
               'Implement the requested functions without a main. Put an independent test, '
               'a correctness argument and your time and storage calculations in comments. '
               'The executable checks cover behaviour on finite inputs. A reviewer checks '
               'the argument, scratch space and your own test.')
    checks = [(name, data, result + '\n') for name, data, result in [*cases, *extra]]
    task = dict(id=f'contest-a{number:02}', title=f'Blind round {number:02}', type='Timed round',
                minutes=minutes, clocked=True, kind='code', difficulty='Advanced',
                skill=skill, evidence={skill: ['implementation']}, privateChecks=True,
                prompt=prompt, hints=[], explain=explain, starter='', prelude=interface.strip(),
                solution=answer.strip()+'\n', harness=harness, cases=checks, examples=checks[:1])
    if change:
        task.update(change=change, baselineCases=len(cases))
    return work_limited(task, limit, 'Check how much work repeats when the input grows.')


def tasks(catalogue):
    yield _round(1, 45,
        """A session records one H or T per toss. Find the longest uninterrupted section with equally many heads and tails. Prefer the earliest start on a tie. Ask what result an empty session should have before writing code.

Implement `fair`. The n read-only bytes contain only H and T. Write the zero-based start and exclusive end to bounds. Use [0,0) if no nonempty section qualifies. Return 1 on success and 0 on allocation failure. Allocate variable-size workspace with `reserve` and release it with `release` on every exit. The supplied allocator may return NULL. Use at most 16 MiB working memory and worst-case O(n) time for 0 ≤ n ≤ 1,000,000.

Run takes n and the H/T string, omitted for n = 0. Output is the two boundaries or NO MEMORY.""",
        [('Several valid sections', '9 HHTHTTHTH', '0 8'),
         ('No tosses', '0', '0 0'), ('First equal-length choice', '3 HTH', '0 2'),
         ('Single side', '7 TTTTTTT', '0 0'),
         ('All sessions through ten tosses', '-1', '2047 sessions checked'),
         ('Million-toss extremes', '-2', 'Long sessions checked'),
         ('Failed workspace reservation', '-3', 'Failure path checked')], 100_000_000,
        'Equal running balances delimit a fair section. For each balance the earliest boundary '
        'maximises all future lengths. A table of 2n+1 signed 32-bit indices takes 8,000,004 bytes at the limit.')

    yield _round(2, 60,
        """A scanner must report a known byte marker across borrowed packets. Any byte, including zero, is legal. Report overlapping matches too. Decide what must survive when a packet is returned.

Define `struct scan` and implement init, feed and finish. Init starts or resets a stream, borrowing a stable marker for its lifetime. Accept lengths 1–4096 only. Feed consumes its borrowed packet once and calls the supplied `emit` with each zero-based match start as soon as the match completes. Empty packets may have a null pointer. A failed emission stops the scan immediately. Finish ignores partial matches. Return true for a successful operation, false for failure. After invalid initialisation, failed emission or finish, feed and finish must return false until a new valid init.

Support up to 2⁴⁰ bytes in O(marker length + bytes + reports) time. Keep all retained state in each scan object. Two scanners may receive alternating packets. No heap or external matching library. Include local scratch in a 10,240-byte budget, excluding borrowed memory, callback internals and compiler overhead. Grade checks the object size.

Run takes marker length, packet count, rejected emission number (1-based, 0 for none), then decimal marker bytes. Each packet gives its length followed by decimal bytes. For custom inputs use 1–64 marker bytes, up to 32 packets and 512 data bytes total. Output is OK or FAILED followed by accepted offsets.""",
        [('Across an empty packet', '3 3 0 0 1 0\n2 0 1\n0\n3 0 1 0', 'OK 0 2'),
         ('Rejected overlapping match', '3 1 2 65 65 65\n5 65 65 65 65 65', 'FAILED 0'),
         ('Single byte marker', '1 2 0 255\n1 255\n2 255 255', 'OK 0 1 2'),
         ('Partial at end', '3 2 0 5 5 5\n2 5 5\n0', 'OK'),
         ('Invalid markers and reuse', '-1', 'Lifecycle checked'),
         ('Packet boundaries and sink failures', '-2', 'Small streams checked'),
         ('Maximum marker and repeated near misses', '-3', 'Long streams checked')], 16_000_000,
        'Retain the length of the longest prefix matching a suffix. Follow shorter borders '
        'after a mismatch and after each report. The largest border is 4095. A 16-bit '
        'table uses 8192 bytes, leaving space for the borrowed pointer, cursor and local work.')

    yield _round(3, 70,
        """A bus travels from s to t on directed roads. Up to k passes each waive the entire toll on one traversal. Unused passes, repeated roads and zero tolls are allowed. Return a cheapest total and a route that attains it. With s equal to t an empty route is valid.

Implement `trip`. Vertices are 0 through n−1. The outgoing edge IDs for v start at g->head[v] and follow each edge’s next until −1. Input order gives edge IDs starting at 0. Write the total to out->price, the traversal count to out->length and each road ID and waived bit to out->path in travel order. Capacity is 70,000 traversals. Return 1 for success, 0 if unreachable and −1 on resource failure. Any optimum within capacity is acceptable.

Use the supplied priority queue. It starts empty after heap_init. Push returns false on allocation failure. Pop returns false when empty and otherwise removes a cheapest entry. The state number is yours. Always destroy an initialised heap. Use near-linear work in the expanded graph allowing logarithmic factors. Bound the state and transition counts in your explanation.

Run takes n (1–5000), m (0–20000), s, t, k (0–6) and mode, then m rows of source, destination and toll (0–10⁶). Output is the verified route cost, UNREACHABLE or RESOURCE. Start with mode 0. Save a working baseline for the rule change at minute 35.""",
        [('Two passes', _roads(0, 2), '0'), ('One pass', _roads(0, 1), '6'),
         ('Pay every toll', _roads(0, 0), '12'), ('Same endpoint', '1 0 0 0 6 0', '0'),
         ('Unreachable', '3 1 1 2 1 0\n2 1 4', 'UNREACHABLE'),
         ('Small graphs and parallel roads', '-1 0', 'Small graphs checked'),
         ('Large totals', '-2 0', '4993000000'),
         ('Queue allocation refused', '-3 0', 'RESOURCE')], 150_000_000,
        'Use a state for vertex, number of passes already used and whether the preceding '
        'traversal was waived. Paying resets the final bit even for a zero toll. Strict '
        'improvements preserve an acyclic predecessor chain. At most 2(k+1)n states and '
        '4(k+1)m transitions suffice. Skip stale queue entries and backtrack by state.',
        change="""Keep mode 0. In mode 1 two consecutive traversals cannot both use passes. Paying the normal price of a zero-toll road breaks the sequence. Use the same entry point and return a route in both modes. For the example with two passes the new minimum is 2. Explain which two arrivals at a vertex may now allow different continuations.""",
        extra=[('Changed pass rule', _roads(1, 2), '2'),
               ('Paid zero still counts', '4 3 0 3 2 1\n0 1 9\n1 2 0\n2 3 8', '0'),
               ('Consecutive roads', '3 2 0 2 2 1\n0 1 9\n1 2 8', '8'),
               ('Revisit a vertex', '3 3 0 2 2 1\n0 1 9\n1 1 0\n1 2 8', '0'),
               ('Changed small graphs', '-1 1', 'Small graphs checked'),
               ('Changed long route', '-2 1', '4993000000')])

    yield _round(4, 45,
        """An inspection counts for every request whose window includes its date. Both endpoints are included. Find the fewest distinct inspection dates covering all requests. Any optimal list in strictly increasing order is acceptable.

Implement `inspect` on a writable array of n requests. Return the number of dates and write them to the beginning of days, which has capacity n. Empty input needs zero dates. If any start exceeds its end, return −1 without writing to days. Dates span the entire signed 32-bit range. Aim for O(n log(n+1)) time and O(n) working storage through n = 1,000,000.

You may call the supplied worst-case O(n log(n+1)) comparison sort with O(n) scratch. Its comparator must return a negative, zero or positive result for before, equivalent or after. Supply that function yourself if you use the sort.

Run takes n followed by n pairs of start and end. Output is the count after checking the returned dates, or INVALID. Explain why no smaller list can work.""",
        [('A shared endpoint', '3 1 3 3 5 4 4', '2'), ('One date', '2 1 3 3 5', '1'),
         ('The empty calendar', '0', '0'),
         ('Invalid final request', '3 1 3 4 6 8 7', 'INVALID'),
         ('Extreme days', '3 2147483647 2147483647 -2147483648 -2147483648 -9 11', '3'),
         ('Small calendars', '-1', 'Small calendars checked'),
         ('One million windows', '-2', '500000')], 180_000_000,
        'Take the end of the earliest-finishing uncovered window. Each request forcing '
        'another choice starts after the previous forcing window ended. Those disjoint '
        'windows give a lower bound attained by the returned dates.')

    yield _round(5, 70,
        """An archive must cut an R/B film strip into exactly q nonempty consecutive reels covering every frame in order. Recolour individual frames at unit cost so that each reel has one colour. Neighbouring reels may finish in the same colour.

Implement `restore`. Return the minimum cost or −1 if impossible. Empty film with zero reels costs zero. On success write q−1 increasing exclusive cut positions (omit n) and q final colour characters to out. Any optimal arrangement works. In mode 0 leave ways unused. Use O(qn²+n+1) time and under 2 MiB working storage.

Run takes n (0–500), q (0–20), mode and the n characters, omitted when n is zero. Output in mode 0 is the verified minimum cost or IMPOSSIBLE. Start with mode 0. Save a working baseline at minute 35 and retain that mode when the request changes.""",
        [('Three reels', '7 3 0 RBRRBBR', '1'), ('Same colour allowed', '3 2 0 RRR', '0'),
         ('No frames', '0 0 0', '0'), ('No reels', '1 0 0 B', 'IMPOSSIBLE'),
         ('Too many reels', '2 3 0 RB', 'IMPOSSIBLE'),
         ('Short films', '-1 0', 'Short films checked'),
         ('Full strip', '-2 0', '0')], 200_000_000,
        'For each prefix length and reel count keep separate optima for each last colour. '
        'Price a final reel from prefix colour counts. Add ways on equal-cost choices '
        'and keep one predecessor to recover a witness. Alternation constrains the '
        'previous colour. A zero count modulo the modulus can still represent a reachable state.',
        change="""In mode 1 adjacent reels must have different final colours. Also write to out->ways the number of optimal (cut list, colour list) pairs modulo 1,000,000,007. The empty solution counts once. Output is now cost and count, or IMPOSSIBLE. For RRR with two reels the minimum becomes 1 and two arrangements attain it. Keep the mode 0 contract and bounds.""",
        extra=[('Two tied colours', '2 1 1 RB', '1 2'), ('Same colours forbidden', '3 2 1 RRR', '1 2'),
               ('Tied cuts', '4 3 1 RBRB', '1 2'), ('Empty arrangement', '0 0 1', '0 1'),
               ('Too few frames', '1 2 1 B', 'IMPOSSIBLE'),
               ('Small alternating films', '-1 1', 'Short films checked'),
               ('Many optimal cut lists', '-2 1', f'10 {2*comb(489, 9)%1_000_000_007}')])

    yield _round(6, 60,
        """Merge up to 512 telescope feeds without loading their logs. Order by unsigned timestamp, then smaller source ID, then original order in that source. Keep duplicates. The caller supplies synchronous `next` and `emit` callbacks.

Define `struct workspace` and implement `merge`. First request one reading per source in increasing ID order. Then emit the smallest pending reading and request exactly one replacement from its source after acceptance. OK supplies a reading. END permanently exhausts a source. On ERROR return INPUT_ERROR. If emit returns false, return SINK_ERROR without retrying. A replacement earlier than the preceding timestamp from that source requires ORDER_ERROR. Make no more callbacks after any failure. Prior accepted readings remain delivered. Return MERGED on success, including zero sources.

Keep arrays in the supplied workspace. No heap allocation or container library. Account for at most 32 KiB including local scratch, excluding callback internals and compiler overhead. Grade checks workspace size. Aim for O(s + N log(s+1)) work for s sources and N readings.

Run takes source count s and the rejected emission number (1-based, 0 for none). Each source gives count, a flag for ERROR instead of END after the last record, then unsigned timestamp and payload pairs. For custom input use at most 128 readings total. Output lists accepted readings as source, timestamp, payload, then the status name.""",
        [('Tied readings and an empty source', '3 0\n3 0 2 10 2 11 4 12\n2 0 2 13 3 14\n0 0',
          '0 2 10\n0 2 11\n1 2 13\n1 3 14\n0 4 12\nMERGED'),
         ('No sources', '0 0', 'MERGED'), ('All empty', '3 0 0 0 0 0 0 0', 'MERGED'),
         ('Largest timestamp', '2 0 1 0 18446744073709551615 4 1 0 0 3',
          '1 0 3\n0 18446744073709551615 4\nMERGED'),
         ('Error in initial reads', '3 0 1 0 5 1 0 1 0 0', 'INPUT_ERROR'),
         ('Error after delivery', '2 0 1 1 2 7 1 0 4 9', '0 2 7\nINPUT_ERROR'),
         ('Sink refuses second reading', '1 2 2 0 0 1 1 2', '0 0 1\nSINK_ERROR'),
         ('Decreasing time', '1 0 2 0 5 11 4 99', '0 5 11\nORDER_ERROR'),
         ('Duplicate readings', '1 0 2 0 8 7 8 7', '0 8 7\n0 8 7\nMERGED'),
         ('Empty then error', '3 0 0 0 0 1 1 0 8 2', 'INPUT_ERROR'),
         ('Equal times from 512 sources', '-1', 'Ties checked'),
         ('Interleaved stream stress', '-2', '81920 readings checked')], 53_000_000,
        'One pending head per active source suffices because a later reading cannot '
        'precede that head. Order the heads by unsigned timestamp and source. After '
        'delivery replace only the root and sift down. A 16-byte entry costs 8192 bytes '
        'for 512 sources. Check the actual array and your local scratch separately.')


def _roads(mode, passes):
    return f'5 5 0 3 {passes} {mode}\n0 1 9\n1 2 2\n2 3 8\n0 4 6\n4 3 6'
