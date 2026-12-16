"""Day 4. Independent programming after the bus report."""
from week.labs import lab


def undo(capacity, actions):
    before = None
    count = refused = 0
    for x in actions:
        if x == 999:
            if before is None:
                refused += 1
            else:
                count, before = before, None
        elif 0 <= count + x <= capacity:
            before, count = count, count + x
        else:
            refused += 1
    return f"{count} {refused}"


def run_range(capacity, actions):
    # An intentionally slow independent model. Try every starting count.
    legal = []
    for start in range(capacity + 1):
        count = start
        for x in actions:
            count += x
            if not 0 <= count <= capacity:
                break
        else:
            legal.append(start)
    return f"{min(legal)} {max(legal)}" if legal else "-1"


def input_case(label, capacity, actions, oracle):
    return label, " ".join(map(str, [capacity, *actions])) + "\n", oracle(capacity, actions) + "\n"


def schedule(label, intervals):
    occupied = set()
    for a, b in intervals:
        occupied.update(range(a, b))
    starts = sum(i - 1 not in occupied for i in occupied)
    return label, "".join(f"{a} {b}\n" for a, b in intervals), f"{len(occupied)} {starts}\n"


def reservoir(label, rate, samples):
    backlog = 0
    total = dropped = 0
    # The last unserviced passenger determines the clearing time.
    for arrival in samples:
        for _ in range(arrival):
            if backlog < rate * 2:
                backlog += 1
            else:
                dropped += 1
        total += min(rate, backlog)
        backlog = max(0, backlog - rate)
    tail = (backlog + rate - 1) // rate
    return label, " ".join(map(str,[rate,*samples]))+"\n", f"{total} {dropped} {tail}\n"


def passes(label, n, a, b, c):
    # Exhaust all potentially useful counts of both passes.
    choices = []
    for long in range(n // 10 + 2):
        for short in range(n // 3 + 2):
            singles = max(0, n - 10*long - 3*short)
            slots = singles + 10*long + 3*short
            choices.append((singles*a + short*b + long*c, slots-n, -long, -short, singles))
    cost, _, x, y, singles = min(choices)
    return label, f"{n} {a} {b} {c}\n", f"{cost} {singles} {-y} {-x}\n"


ROUTES = [
    ("No stops", 8, []), ("Initial state matters", 7, [-3]),
    ("Fill twice", 5, [5, 5]), ("One legal origin", 6, [-3, 6, -6]),
    ("Empty after full", 4, [4, -4]), ("End alone is misleading", 5, [4, 2, -6]),
    ("Arrive, leave, return", 9, [3, -5, 4]), ("Zero counts", 3, [0, 0, 0]),
    ("Many stops", 100, [1, -1] * 500),
    ("Too many departures", 100, [-1] * 101), ("One seat", 1, [0, -1, 1, 0]),
    ("Beyond either limit", 3, [4, -4]),
]

LABS = {4: [
    lab("lab-4-undo", "Give the driver one undo", "C101.8", 15,
        theory="""## A button that remembers

The bus driver wonders if an undo button can cost just one integer. What if the last saved count happens to be zero? Test a representation on the smallest possible trip before designing around it.

Keep two different pieces of information. One tells you what an undo would restore. The other tells you whether the button is active. In C a plain `int` set to 0 or 1 can store that second fact. If you prefer a single saved value, prove that its “unavailable” value can never be a legitimate count.

Trace one accepted request and a refusal on two pieces of paper. What would you have to erase if you later undid the accepted request?""",
        prompt="""Repair this C program. Read a capacity from 1 to 100 and then at most 1,000 integer events through end of input. The bus starts empty.

- A change from −100 to 100 succeeds if the new count would be legal. Save the previous count for a single undo. Zero is a real accepted change and replaces the saved count.
- Event 999 undoes the latest accepted change and consumes the saved count. A second undo needs another accepted change first.
- Reject an illegal change or unavailable undo once. A refusal leaves any saved count intact.

Print the final count and number of refusals. For `5 3 4 999 999` print `0 2`.

Before touching the code, find one input per bug. Try to make each input expose a different broken rule. Run them again after your repairs.""",
        starter=r"""
        #include <stdio.h>
        int main(void) {
            int limit, delta;
            int used = 0, saved = 0, refused = 0;
            if (scanf("%d", &limit) != 1) return 1;
            while (scanf("%d", &delta) == 1) {
                if (delta == 999) {
                    if (saved) used = saved;
                    else refused++;
                } else {
                    saved = used;
                    if (used + delta < 0 || used + delta > limit) refused++;
                    else used += delta;
                }
            }
            printf("%d %d\n", used, refused);
            return 0;
        }
        """,
        solution=r"""
        #include <stdio.h>
        int main(void) {
            int limit, delta;
            int used = 0, saved = -1, refused = 0;
            if (scanf("%d", &limit) != 1) return 1;
            while (scanf("%d", &delta) == 1) {
                if (delta == 999) {
                    if (saved < 0) refused++;
                    else {
                        used = saved;
                        saved = -1;
                    }
                } else if (used + delta < 0 || used + delta > limit) {
                    refused++;
                } else {
                    saved = used;
                    used += delta;
                }
            }
            printf("%d %d\n", used, refused);
            return 0;
        }
        """,
        cases=[input_case(*row,undo) for row in ROUTES + [
            ("Empty snapshot",5,[2,999]), ("Double press",5,[2,2,999,999]),
            ("Failed write",5,[2,2,2,999]), ("Zero is accepted",6,[4,0,999]),
            ("Undo first",4,[999,999,0,999]), ("Reuse the button",7,[4,-3,999,-4,999]),
            ("Interleaved",4,[3,3,999,999,-1,0,999,4,-2,999,0,999]),
        ]],
        hints=["Trace the saved value on the very first boarding. Can a count of 0 be an actual snapshot?",
               "Only an accepted ordinary change may write a new snapshot. Only a successful undo may consume it."],
        explain="""Every real count is nonnegative, so −1 unambiguously means no snapshot. The starter conflates zero with absent, overwrites on failure and fails to invalidate after an undo. Tests `5 2 999`, `5 2 1 4 999` and `5 2 1 999 999` separate those errors. A stack of old counts would support multiple undos, but one slot exactly matches this contract.""",
        repair=["Which page did we save?", "A reader can return to page 0. If a saved page number of zero also means “no bookmark”, how could you distinguish the two?", "Keep an explicit flag or use a value such as −1 that no page can have."]),
    lab("lab-4-origin", "Find every possible starting load", "C101.8", 25,
        theory="""## Follow a bus whose windows are fogged

You know how many people got on or off at each stop. You never saw inside. Can the trip still tell you how many people were on board initially?

Start with a symbol, x. At the first stop two people get off, leaving x − 2. At the next stop five get on, leaving x + 3. On a six-seat bus the first stop requires x ≥ 2 and the second requires x ≤ 3. The possible starts have narrowed to 2 or 3.

Write the allowed interval after every stop. If an arrival narrows the upper end, can any later departure make the earlier arrival legal again? This is a streaming algorithm. Once a stop has contributed its constraint, you can forget that stop.""",
        prompt="""From a blank file, read a capacity 1–100 followed by up to 1,000 signed changes from −100 to 100. All input is valid. Find all initial passenger counts for which **every** request can happen with no refusal. Include the opening state in your reasoning.

Print the smallest and largest feasible starting counts on one line, or just `-1` if none exist. For `9 3 -5 4`, print `2 6`. Capacity 5 with no changes yields `0 5`.

Read each change once. Before submitting, invent a case that finishes with zero net change but has no solution. Explain why feasible starting counts cannot have holes.""",
        starter="",
        solution=r"""
        #include <stdio.h>
        int main(void) {
            int cap, delta;
            if (scanf("%d", &cap) != 1) return 1;
            int lo = 0, hi = cap, offset = 0;
            while (scanf("%d", &delta) == 1) {
                offset += delta;
                if (-offset > lo) lo = -offset;
                if (cap - offset < hi) hi = cap - offset;
            }
            if (lo > hi) puts("-1");
            else printf("%d %d\n", lo, hi);
            return 0;
        }
        """,
        hints=["Every count is x plus the running sum s. Rearrange the two inequalities 0 ≤ x + s and x + s ≤ capacity.",
               "A new lower bound can only raise the old one. A new upper bound can only lower the old one. Equality between them still leaves one possible start."],
        cases=[input_case(*row,run_range) for row in ROUTES],
        explain="""The allowed starts at a prefix with sum s form the closed interval [−s, capacity − s]. Intersect it with every earlier interval. Intersections keep the larger lower bound and the smaller upper bound, so no holes can appear. The opening interval is [0, capacity]. For `5 4 2 -6` an intermediate offset reaches six and defeats every starting load. With at most 1,000 changes, the offset fits the 32-bit int on this machine.""",
        repair=["A partly filled jar", "A jar holds 5. One marble leaves and then 4 enter. Which initial counts work?", "At least one is needed for the first move. After both moves the net gain is three, so at most two could have been there initially."]),
    lab("lab-4-platform", "Count minutes without double billing", "C101.8", 30,
        theory="""## Put a pencil on the timeline

Two buses can use the same platform at once. The station bills the platform once per occupied minute. Sketch the example.

```text
minutes    0123456789
bus A      .####.....
bus B      ...####...
bus C      .......##.
```

An interval [a,b) begins at minute a and ends just before minute b. Its duration is b − a. Touching visits leave no free minute between them.

Visits arrive ordered by start, so only the rightmost continuous stretch can still grow. A useful tactic is to keep that stretch unbilled until you know its end. When is it safe to finalise the bill?""",
        prompt="""Read 0–1,000 pairs `start end` until end of input. Each satisfies 0 ≤ start < end ≤ 1440. Start times never decrease. Duplicate visits and nested intervals are legal.

Print two integers, the total number of occupied minutes and the number of uninterrupted stretches. The diagram's input `1 5 3 7 7 9` yields `8 1`. Input `0 4 1 2 6 8` yields `6 2`.

Use only a fixed number of counters. Test a nested visit, an empty timetable and a visit finishing at midnight. Then explain which part of your algorithm breaks if the input is reordered.""",
        starter="",
        solution=r"""
        #include <stdio.h>
        int main(void) {
            int start, end;
            int left = 0, right = 0, stretches = 0, minutes = 0;
            while (scanf("%d%d", &start, &end) == 2) {
                if (!stretches || start > right) {
                    minutes += right - left;
                    left = start;
                    right = end;
                    stretches++;
                } else if (end > right) {
                    right = end;
                }
            }
            minutes += right - left;
            printf("%d %d\n", minutes, stretches);
            return 0;
        }
        """,
        cases=[schedule(*r) for r in [
            ("No visitors",[]), ("Last minute",[(1439,1440)]), ("Nested",[(0,8),(1,2),(7,9)]),
            ("Repeated",[(5,7)]*8), ("Touching",[(1,5),(5,9),(9,12)]),
            ("Single free minute",[(0,4),(5,7)]), ("Same arrival",[(5,6),(5,11),(5,7)]),
            ("All day",[(0,1440),(7,8),(500,900)]),
            ("Mixed",[(0,1),(2,3),(2,5),(5,7),(7,8),(9,10),(25,29),(27,33)]),
            ("Busy",[(i,i+2) for i in range(1000)]),
        ]],
        hints=["Start a new stretch if there is no previous visit or the next start strictly exceeds the current end.",
               "When visits overlap, the end can move right but never left. Bill the final unbilled stretch after the loop."],
        explain="""The unbilled stretch is [left,right). Sorted starts ensure a gap can never be filled by a future visit. Bill the old stretch at a gap and begin a new one. A nested interval changes neither endpoint. Billing an initial empty stretch of length zero keeps the empty-input case simple. If unsorted, a late visit could bridge two stretches already billed separately.""",
        repair=["No gap on the clock", "One visit runs from 2 until 5 and another from 5 until 6. Which minute, if any, lies between them?", "None. The first covers 2, 3 and 4. The second covers 5. Together they cost four minutes."]),
    lab("lab-4-coach", "Drain a crowded stop", "C101.8", 25,
        theory="""## Order inside a single tick

The driver's report treated a group as indivisible. Now a queue accepts as many passengers as fit, and the rest walk away. Arrivals happen **before** service in the same minute.

Draw two rows for each minute. One captures the queue after arrivals. The other captures it after service. This makes it difficult to accidentally use space a departing bus has not freed yet.

Throughout the simulation every arrival is either served, still waiting, or lost. That conservation rule can catch mistakes even if you do not know the correct final answer.""",
        prompt="""The first integer `r` (1–100) gives the number a bus can take each minute. The waiting area has 2 × r spaces. The queue starts empty. Up to 1,000 arrival counts (0–500) follow, one per minute.

First add as many people as space permits. Count the excess as lost. Then serve up to r people. After the final recorded minute, buses continue with no new arrivals.

Print three integers. Give the number served during the recorded minutes only, total lost, and extra minutes required to clear the remaining queue. For `3 8 2` print `6 2 1`. With no recorded minutes print `0 0 0`.

Draw a counterexample for a colleague who serves first. Explain why an extra recorded minute with zero arrivals can change the report.""",
        starter="",
        solution=r"""
        #include <stdio.h>
        int main(void) {
            int rate, arrivals;
            if (scanf("%d", &rate) != 1) return 1;
            int waiting = 0, served = 0, lost = 0;
            while (scanf("%d", &arrivals) == 1) {
                waiting += arrivals;
                if (waiting > 2 * rate) {
                    lost += waiting - 2 * rate;
                    waiting = 2 * rate;
                }
                int boarding = rate;
                if (waiting < rate) boarding = waiting;
                served += boarding;
                waiting -= boarding;
            }
            int extra = (waiting + rate - 1) / rate;
            printf("%d %d %d\n", served, lost, extra);
            return 0;
        }
        """,
        cases=[reservoir(*r) for r in [
            ("No arrivals",5,[]), ("Immediate ride",3,[1]), ("Exact service",5,[5]),
            ("Full waiting area",3,[6]), ("Limited room",3,[8,2]), ("Return",3,[8,2,0]),
            ("Partial bus",7,[9,0,8]), ("Heavy traffic",1,[500]*1000),
            ("Mixed",10,[9,19,12,0,20,21,22,1,0]), ("Idle",100,[0,0,0]),
        ]],
        hints=["Add arrivals to waiting, then move any excess above twice the rate into the lost tally before boarding.",
               "Count boarding only inside the loop. Divide the final queue by the rate and round upward for the additional time."],
        explain="""Each minute splits the old queue plus arrivals into three disjoint parts. The first is lost, the second boarded, and the third carried forward. Since waiting never exceeds 2r before service, at most r remain afterward. The last answer is consequently either zero or one. A minute with no arrivals still offers a bus, unlike the end of the log.""",
        repair=["One minute early", "Two people arrive at an empty stop and a two-seat bus leaves that minute. How many are served before the log ends?", "Two, because arrivals come first. Serving before arrivals would wrongly leave both waiting."]),
    lab("lab-4-fares", "Sell the cheapest bundle", "C101.8", 40,
        theory="""## The obvious discount can be expensive

An unlimited number of tickets can be bought singly, in threes or in tens. A ten-pack may beat every other offer per ride and still be a terrible choice for a passenger going home after one trip.

Try every plausible count of ten-packs. For each count, restart a second loop over the possible three-packs. The two counters name a single candidate order. The cheapest number of singles for that order follows directly from the unmet demand.

```text
outer loop   fix one choice
inner loop   try all partner choices for it
comparison   remember the best pair seen so far
```

A C `while` may contain another `while`. Initialise the inner counter inside the outer loop. Forgetting to reset it silently skips nearly the whole search. A useful initial answer is a real order that always works.""",
        prompt="""Read four integers `rides single triple ten`. The rider needs 0–200 rides. The other three numbers are **pack prices**, each 1–100. Buy at least enough rides. Unused rides are allowed.

Minimise cost. If tied, minimise unused rides. If still tied, prefer more ten-packs, then more three-packs. Print cost followed by the counts of singles, three-packs and ten-packs.

For `5 4 5 12` print `10 0 2 0`. For `10 1 3 10` print `10 0 0 1`.

Write a complete C17 program. Put the tie-breaking rules where a colleague can read them in order. Before coding, find one case where overbuying wins and one where it loses on the second rule. Afterward, justify the upper bound of each loop.""",
        starter="",
        solution=r"""
        #include <stdio.h>

        int better(int price, int rides, int tens, int threes,
                   int best_price, int best_rides, int best_tens, int best_threes) {
            if (price != best_price) return price < best_price;
            if (rides != best_rides) return rides < best_rides;
            if (tens != best_tens) return tens > best_tens;
            return threes > best_threes;
        }

        int main(void) {
            int n, one, three, ten;
            if (scanf("%d%d%d%d", &n, &one, &three, &ten) != 4) return 1;
            int cost = n * one, slots = n;
            int singles = n, triples = 0, bundles = 0;
            int x = 0;
            while (x <= (n + 9) / 10) {
                int y = 0;
                while (y <= (n + 2) / 3) {
                    int s = n - 10 * x - 3 * y;
                    if (s < 0) s = 0;
                    int total = s + 10 * x + 3 * y;
                    int price = x * ten + y * three + s * one;
                    if (better(price, total, x, y, cost, slots, bundles, triples)) {
                        cost = price;
                        slots = total;
                        bundles = x;
                        triples = y;
                        singles = s;
                    }
                    y++;
                }
                x++;
            }
            printf("%d %d %d %d\n", cost, singles, triples, bundles);
            return 0;
        }
        """,
        cases=[passes(*r) for r in [
            ("No journey",0,1,1,1), ("One ride",1,3,7,8), ("Cheaper extra rides",5,4,5,12),
            ("One more ticket",11,2,6,8), ("Fewer unused",2,2,4,4),
            ("Prefer ten",10,1,3,10), ("Prefer three",6,1,3,100),
            ("Mixed sizes",17,8,11,25), ("Expensive singles",8,100,11,34),
            ("All singles",14,1,5,50), ("Biggest order",200,100,99,100),
            ("Awkward order",199,13,14,42), ("Greedy trap",9,6,10,31),
            ("Tie on packs",30,1,3,10), ("Restart inner search",35,9,12,21),
        ]],
        hints=["Start with n singles. No winning order needs more than ceil(n/10) ten-packs or ceil(n/3) three-packs, since every price is positive.",
               "For x tens and y threes take max(0, n − 10x − 3y) singles. Compare price first. Only for equal prices compare total rides purchased, then packs."],
        explain="""For fixed counts of larger packs, removing any surplus singles lowers cost. Considering the minimum singles is sufficient. Buying more than enough of either large pack by itself cannot win, as one could discard the last pack and still meet demand. Every remaining candidate is visited exactly once. The comparison uses total rides in place of unused rides since n is constant. This takes quadratic time in the requested number of rides and a fixed number of integers.""",
        repair=["A spare ride", "You need two rides. A single costs 3 and a three-pack costs 5. Now raise the pack price to 6. What changes?", "At 5 the three-pack wins despite one unused ride. At 6 the cost ties and two singles win on waste."]),
]}
