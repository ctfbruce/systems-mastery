"""Week-one transfer problems. The original diagnostic gives no answer to these."""
from textwrap import dedent


def line(*items):
    return " ".join(map(str, items)) + "\n"


def revisit(day, title, minutes, skill, prompt, cases, starter, solution, hints, explain,
            harness=""):
    return dict(id=f"revisit-{day}", title=title, minutes=minutes, skill=skill,
                prompt=dedent(prompt).strip(), cases=cases,
                starter=dedent(starter).strip() + "\n",
                solution=dedent(solution).strip() + "\n",
                hints=hints, explain=explain, harness=dedent(harness).strip())


def camera_cases():
    for label, angle, change in [
        ("Cross zero", 4, -9), ("Exactly down", 5, -35), ("Exactly up", -10, 70),
        ("Over the top", 50, 11), ("Below the bottom", -20, -11),
        ("Legal zero", -30, 30), ("Already low", -30, -1),
        ("Full sweep", 60, -90), ("Hold position", 60, 0), ("Long upward move", -29, 100),
    ]:
        accepted = -30 - angle <= change <= 60 - angle
        yield label, line(angle, change), line(angle + change, angle + change if accepted else angle,
                                                int(accepted))


def fare_cases():
    for label, price, credit, seats in [
        ("Exact fare", 4, 12, 3), ("Short by one", 4, 11, 3),
        ("Short on group fare", 5, 14, 3), ("One passenger", 9, 20, 1), ("Zero credit", 4, 0, 2),
        ("Empty group", 7, 80, 0), ("Full car", 10, 100, 10),
        ("Affordable group", 3, 25, 7), ("Large request", 9, 10, 10),
        ("One unit each", 1, 9, 10), ("Zero cost", 1, 0, 0),
    ]:
        remaining = credit - price * seats
        yield label, line(price, credit, seats), line(int(remaining >= 0),
                                                      credit if remaining < 0 else remaining)


def sensor_cases():
    for label, data in [
        ("No readings", ""), ("Whitespace only", " \t\n"), ("First invalid", "-21"), ("Flicker", "12 41 -2"),
        ("Real zero", "0"), ("Both limits", "-20 40"),
        ("Keep last good reading", "12 41 -23 0"), ("All invalid", "-21 -22 99"),
        ("Consecutive good readings", "17 2 3"), ("Mixed whitespace", "3\n-100\t-1 87"),
        ("Largest stream", "40 41 " * 50),
    ]:
        values = list(map(int, data.split()))
        report = []
        for end in range(1, len(values) + 1):
            valid = [x for x in values[:end] if -20 <= x <= 40]
            report.append(line(valid[-1] if valid else 0, end - len(valid)))
        yield label, data, "".join(report) + line(len(values), sum(values))


def relay_cases():
    for label, target, start, steps in [
        ("No laps", 4, 2, []), ("Wait then cross", 6, 4, [0, 3, -5]), ("Exact finish", 10, 3, [1, 6]),
        ("Overshoot", 9, 7, [4]), ("Wait at start", 6, 3, [0, 0, 3, 2]),
        ("Lose ground", 9, 6, [-2, 4, 2]), ("Never finish", 10, 3, [4, -3, 5]),
        ("First crossing counts", 6, 4, [2, -4, 6]), ("Long rally", 100, 0, [1] * 100),
        ("No lower limit", 1, 0, [-7, 7, 1]), ("Last possible turn", 1, 0, [0] * 99 + [1]),
    ]:
        first = next((i for i in range(1, len(steps) + 1)
                      if start + sum(steps[:i]) >= target), 0)
        yield label, line(target, start, *steps), line(start, target, first)


def undo_cases():
    for label, k, edits in [
        ("Workshop example", 2, [12, 8, 9, 7]), ("No edits", 0, []), ("Empty undo", 0, [9, 8]), ("One edit", 1, [14]),
        ("One too many", 3, [1, 2]), ("Negative request", -1, [3, 4]),
        ("Partial history", 2, [1, 2, 3, 4]), ("Whole history", 4, [7, 7, 0, -1]),
        ("Last only", 1, [2, 8, 1]), ("Large request", 99, [10]),
        ("Full buffer", 8, list(range(-4, 4))), ("Outside full buffer", 9, list(range(8))),
    ]:
        if 0 <= k <= len(edits):
            left = len(edits) - k
            expected = line(left, *reversed(edits[left:]))
        else:
            expected = line("OUT")
        yield label, line(k, len(edits), *edits), expected


def ribbon_cases():
    for label, data in [
        ("Two gaps", "AB//x/"), ("Single panel", "abc"), ("Two panels", "a/bbb\n"), ("Empty ends", "/\n"),
        ("Empty middle", "A//x"), ("Trailing gap", "abc/"), ("Leading gap", "/ab\n"),
        ("Both ends", "/abc//def/\n"), ("Unequal widths", "AB/c/defg"),
        ("All empty", "/" * 64), ("Full panel", "a" * 64 + "\n"),
        ("Many seams", "a/" * 32),
    ]:
        pieces = data.rstrip("\n").split("/")
        right = len(data.rstrip("\n"))
        report = []
        for piece in reversed(pieces):
            report.append(line(right - len(piece), len(piece)))
            right -= len(piece) + 1
        yield label, data, "".join(report)


def station_cases():
    for label, staffed, connected in [
        ("Network example", [8, 2, 6, 9], [9, 6, 4]), ("No stations", [], []), ("No network", [0, 5], []), ("No staff", [], [63]),
        ("Disjoint routes", [3, 7], [1, 2]), ("Zero is a station", [0], [0]),
        ("Top label", [62, 63], [63, 12]), ("Ignore outside endpoints", [0, 9, 2], [63, 2, 9]),
        ("Unsorted matches", [11, 53, 4, 2], [53, 2, 1, 11]),
        ("Maximum overlap", list(range(64)), list(reversed(range(64)))),
        ("Interleaved gaps", [1, 3, 5, 7, 9], [4, 3, 1, 8, 7]),
    ]:
        matches = sorted(set(staffed) & set(connected))
        yield label, line(len(staffed), len(connected), *staffed, *connected), line(len(matches), *matches)


RETURNS = [
    revisit(1, "Aim the telescope", 6, "C101.1", """
        The telescope can tilt from −30 to 60 degrees inclusive. Read the current angle
        and a signed adjustment (−100 to 100). If the full adjustment would leave this
        range, the mount stays put. A zero adjustment is legal.

        Print the proposed angle, final angle and an acceptance flag (1 for accepted,
        0 for refused) on one line, separated by spaces. Input `50 11` gives `61 50 0`.
        Write a complete C17 program. The input angle is valid.
    """, list(camera_cases()), r"""
        #include <stdio.h>
        int main(void) {
            int angle, adjustment;
            if (scanf("%d%d", &angle, &adjustment) != 2) return 1;
            /* Print the three values here. */
            return 0;
        }
    """, r"""
        #include <stdio.h>
        int main(void) {
            int angle, adjustment;
            if (scanf("%d%d", &angle, &adjustment) != 2) return 1;
            int proposed = angle + adjustment;
            int accepted = proposed >= -30 && proposed <= 60;
            if (accepted) angle = proposed;
            printf("%d %d %d\n", proposed, angle, accepted);
            return 0;
        }
    """, ["Sketch the permitted interval. Some negative angles belong inside it.",
          "Keep the proposal separate from the old angle. Which one survives a refusal?"],
        "A failed move still has a proposed endpoint. Check that endpoint against both limits before changing the mount."),
    revisit(2, "Pay for the whole cable car", 7, "C101.6", """
        A fare card pays for the whole group or remains untouched. Each passenger costs
        1–10 credits. The card has 0–100 credits. The group has 0–10 passengers.
        An empty group costs zero and succeeds.

        The starter bills one passenger. Fix `affordable(price, credit, seats)` to return 1 or 0, then have
        `remaining(price, credit, seats)` call it to return the balance after the attempt.
        All parameters and results are ints. Print nothing. Try input `4 11 3` gives
        `0 11` and `4 12 3` gives `1 0`.
    """, list(fare_cases()), """
        int affordable(int price, int credit, int seats) {
            return credit >= price && seats > 0;
        }

        int remaining(int price, int credit, int seats) {
            if (affordable(price, credit, seats)) return credit - price;
            return credit;
        }
    """, """
        int affordable(int price, int credit, int seats) {
            return price * seats <= credit;
        }

        int remaining(int price, int credit, int seats) {
            if (affordable(price, credit, seats)) return credit - price * seats;
            return credit;
        }
    """, ["Find a balance that could buy one ticket but cannot pay for the group.",
          "Decide whether the total price fits. A caller needs the returned balance even on a refusal."],
        "The decision and resulting balance answer different questions. A balance of zero can mean an exact purchase or a refusal on an empty card.",
        harness=r"""
            #include <stdio.h>
            int main(void) {
                int price, credit, seats;
                if (scanf("%d%d%d", &price, &credit, &seats) != 3) return 1;
                printf("%d %d\n", affordable(price, credit, seats), remaining(price, credit, seats));
                return 0;
            }
        """),
    revisit(3, "The weather station blinks", 9, "C101.8", """
        Read up to 100 integer temperatures (−100 to 100) until EOF. The display starts at
        zero. A measurement in [−20,40] replaces the display. Otherwise the display freezes
        and the bad-reading count rises by one.

        After each reading print the display and cumulative bad-reading count. Finally print
        the number of readings and raw sum of all readings, including bad ones.
        Separate each pair with one space. For `12 41 -2` print
        ```text
        12 0
        12 1
        -2 1
        3 51
        ```
    """, list(sensor_cases()), r"""
        #include <stdio.h>
        int main(void) {
            /* Read measurements. Print a pair per reading and the summary. */
            return 0;
        }
    """, r"""
        #include <stdio.h>
        int main(void) {
            int shown = 0, bad = 0, n = 0, total = 0, reading;
            while (scanf("%d", &reading) == 1) {
                ++n;
                total += reading;
                if (reading >= -20 && reading <= 40) shown = reading;
                else ++bad;
                printf("%d %d\n", shown, bad);
            }
            printf("%d %d\n", n, total);
            return 0;
        }
    """, ["Trace two consecutive bad readings after one good one.",
          "Separate the display from the incoming value. Count every successful read, even when the display freezes."],
        "A reading replaces the display only when valid. The count and raw sum update on every measurement. The final line belongs after the loop, including on an empty stream."),
    revisit(4, "Cross the finish line", 7, "C101.8", """
        A board game starts with a target (1–100) and an initial score from zero to
        one below the target. Read this header, then up to 100 signed score changes
        (−100 to 100) through EOF. Scores can become negative.

        Turns start at 1. Zero changes count. Print the starting score, target and first
        turn that reaches or exceeds the target, separated by spaces. Print 0 for the
        turn if it never happens. For `6 4 0 3 -5` print `4 6 2`.
    """, list(relay_cases()), """
        #include <stdio.h>
        int main(void) {
            /* Read the setup and find the first winning turn. */
            return 0;
        }
    """, r"""
        #include <stdio.h>
        int main(void) {
            int target, start, delta;
            if (scanf("%d%d", &target, &start) != 2) return 1;
            int score = start, turn = 0, first = 0;
            while (scanf("%d", &delta) == 1) {
                ++turn;
                score += delta;
                if (score >= target) {
                    first = turn;
                    break;
                }
            }
            printf("%d %d %d\n", start, target, first);
            return 0;
        }
    """, ["Keep the starting score in a separate box. Neither number in the header is a turn.",
          "One successful crossing settles the result forever. Overshooting counts too."],
        "Zero labels no turn because the first change has index one. Preserve that first answer even if later changes bring the score below the target."),
    revisit(5, "Undo the last edits", 8, "C102.2", """
        Read an undo count k (−100 to 100), a history length n (0–8), then n integer
        edit IDs (−999 to 999) in chronological order. Store the history in eight slots.
        Reject k outside [0,n] by printing only OUT.

        Otherwise print how many edits remain, then the k undone IDs from newest to oldest.
        Use one line with spaces. For `2 4 12 8 9 7` print `2 7 9`. For `0 0` print `0`.
    """, list(undo_cases()), """
        #include <stdio.h>
        int main(void) {
            /* Validate the undo request against the recorded history. */
            return 0;
        }
    """, r"""
        #include <stdio.h>
        int main(void) {
            int k, n, edits[8];
            if (scanf("%d%d", &k, &n) != 2) return 1;
            for (int i = 0; i < n; ++i)
                if (scanf("%d", &edits[i]) != 1) return 1;
            if (k < 0 || k > n) {
                printf("OUT\n");
                return 0;
            }
            printf("%d", n - k);
            for (int i = n; i > n - k; --i) printf(" %d", edits[i-1]);
            putchar('\n');
            return 0;
        }
    """, ["Draw a line between the edits that stay and the edits that go.",
          "The first removed ID is at index n−1. Stop after the ID at index n−k."],
        "The recorded length determines how much history exists. Undoing zero edits visits no indices, while undoing everything reaches index zero exactly once."),
    revisit(6, "Read the ribbon from the far end", 10, "C102.3", """
        One ribbon is described by 1–64 ASCII letters and slashes with an optional
        final newline. Each slash separates two panels. Empty panels count.
        Report the panels from right to left using their original zero-based start
        and length, one space-separated pair per line. Exclude the newline.

        For `AB//x/` print
        ```text
        6 0
        4 1
        3 0
        0 2
        ```
    """, list(ribbon_cases()), """
        #include <stdio.h>
        int main(void) {
            /* Preserve original coordinates when reversing the report. */
            return 0;
        }
    """, r"""
        #include <stdio.h>
        int main(void) {
            int start[65], width[65], panels = 0;
            int c, here = 0, left = 0;
            while ((c = getchar()) != EOF && c != '\n') {
                if (c == '/') {
                    start[panels] = left;
                    width[panels] = here - left;
                    ++panels;
                    left = here + 1;
                }
                ++here;
            }
            start[panels] = left;
            width[panels] = here - left;
            ++panels;
            for (int i = panels; i > 0; --i)
                printf("%d %d\n", start[i-1], width[i-1]);
            return 0;
        }
    """, ["Mark the gaps around each slash. An empty panel occupies one gap.",
          "Record positions left to right. Reverse the order of the saved pairs for printing."],
        "With 64 separators there are 65 panels. Close the final one even when its start equals the end of the input. Only the report order changes."),
    revisit(7, "Which stations can accept a train?", 10, "L101.6", """
        A railway dispatcher needs stations that are both staffed and connected.
        Read counts n and m (0–64), then n staffed station IDs and m connected IDs.
        IDs range from 0 to 63, appear in any order and are distinct within each list.

        Print the number of eligible stations followed by every eligible ID in ascending
        order, on one line with spaces. Print only 0 if none qualify.
        Input `4 3 8 2 6 9 9 6 4` gives `2 6 9`.
    """, list(station_cases()), """
        #include <stdio.h>
        int main(void) {
            /* Report only stations that satisfy both requirements. */
            return 0;
        }
    """, r"""
        #include <stdio.h>
        int main(void) {
            int staffed[64] = {0}, connected[64] = {0};
            int n, m, id, count = 0;
            if (scanf("%d%d", &n, &m) != 2) return 1;
            for (int i = 0; i < n; ++i) {
                if (scanf("%d", &id) != 1) return 1;
                staffed[id] = 1;
            }
            for (int i = 0; i < m; ++i) {
                if (scanf("%d", &id) != 1) return 1;
                connected[id] = 1;
                if (staffed[id]) ++count;
            }
            printf("%d", count);
            for (int i = 0; i < 64; ++i)
                if (staffed[i] && connected[i]) printf(" %d", i);
            putchar('\n');
            return 0;
        }
    """, ["Separate a station's label from its position on a list.",
          "Give each possible ID a box in each list. Walk the boxes in numerical order."],
        "Eligibility is the intersection of two sets, just like online CPUs and a thread's allowed mask. Scanning the ID range gives sorted results without needing a sorting algorithm."),
]
