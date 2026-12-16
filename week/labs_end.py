"""Independent builds for days 5–7. Generate bounded fixtures with Python oracles."""
from collections import Counter
from itertools import combinations, groupby
from week.labs import lab


def line(*values):
    return " ".join(map(str, values)) + "\n"


def manifest(n, packets):
    records = dict(reversed(packets))
    duplicates = len(packets) - len(records)
    report = "".join(line(i, records.get(i, "MISSING")) for i in range(n))
    return (f"{len(packets)} deliveries into {n} slots",
            line(n, len(packets)) + "".join(line(*p) for p in packets),
            report + line("DUP", duplicates))


def histogram(label, text):
    bins = Counter(text.encode())
    peak = min(bins, key=lambda b: (-bins[b], b), default=-1)
    return label, text, line(sum(bins.values()), len(bins), peak, bins[peak])


def streak(samples):
    start = 0
    runs = []
    for _, group in groupby(samples):
        length = len(list(group))
        runs.append((start, length))
        start += length
    longest = max(runs, key=lambda pair: pair[1], default=(-1, 0))
    return f"Trace {samples[:8]} ({len(samples)} readings)", line(*samples), line(*longest)


def ring(k, items):
    final = items[-k:]
    return (f"Keep {k} of {len(items)} events", line(k, *items),
            line(len(final), sum(final)) + "".join(line(v) for v in final))


def burst(limit, samples):
    # Enumerate by length then by start. The C answer uses moving boundaries.
    choices = ((i, width) for width in range(1, len(samples)+1)
               for i in range(len(samples)-width+1)
               if sum(samples[i:i+width]) >= limit)
    return (f"Target {limit} in {len(samples)} slots", line(len(samples), limit, *samples),
            line(*next(choices, (-1, 0))))


BYTE_LABS = [
    lab("lab-5-delivery", "Put the parcels back in order", "C102.1", 20,
        theory="""
        ## The first copy wins

        A parcel carries its destination on the label. The third delivery might belong in slot zero. Draw one row of boxes for the contents and one for the question “has this slot arrived yet?”

        ```text
        Delivered (slot 2, value 0), then (slot 0, value 8)
        slot      0   1   2
        arrived   1   0   1
        value     8   ?   0
        ```

        In C, `int seen[32] = {0};` initialises every slot to zero. You can leave the other array uninitialised if you can show why a missing slot is never read. A zero payload is quite a real delivery.""",
        prompt="""
        Read the slot count `n` (1–32), the number of deliveries `m` (0–128), then m pairs of integers. Each pair gives a slot in 0 through n−1 and a value in −999 through 999. Keep the first delivery for each slot. Every later copy adds one to the duplicate count, even with a different value.

        Print one line per slot in increasing order, with the slot followed by its value or `MISSING`. Finish with `DUP` and the count.

        ```text
        Input
        3 4
        2 0
        0 8
        2 7
        2 8

        Output
        0 8
        1 MISSING
        2 0
        DUP 2
        ```

        After passing, design a case that defeats both “last copy wins” and “zero means missing”. Explain why sorting the deliveries by slot could change the answer.""",
        starter=r"""
        #include <stdio.h>
        int main(void) {
            int n, m;
            if (scanf("%d%d", &n, &m) != 2) return 1;
            /* Store each first delivery. Report every slot. */
            return 0;
        }""",
        solution=r"""
        #include <stdio.h>
        int main(void) {
            int n, m, value[32], seen[32] = {0}, duplicates = 0;
            if (scanf("%d%d", &n, &m) != 2) return 1;
            for (int i = 0; i < m; i++) {
                int slot, payload;
                if (scanf("%d%d", &slot, &payload) != 2) return 1;
                if (seen[slot]) {
                    duplicates++;
                } else {
                    seen[slot] = 1;
                    value[slot] = payload;
                }
            }
            for (int i = 0; i < n; i++) {
                if (seen[i]) printf("%d %d\n", i, value[i]);
                else printf("%d MISSING\n", i);
            }
            printf("DUP %d\n", duplicates);
            return 0;
        }""",
        cases=[manifest(n, pairs) for n, pairs in [
            (3, [(2, 0), (0, 8), (2, 7), (2, 8)]), (1, []), (1, [(0, -1)]),
            (2, [(1, 0), (1, 0)]), (4, [(3, -999), (1, 999), (0, 10), (2, 7)]),
            (32, [(31, 3), (1, 11), (0, 0)]), (32, [(31-i%32, i) for i in range(128)]),
            (6, [(3, i) for i in range(128)])]],
        hints=["Reserve one value and one arrival flag per destination.",
               "Ask whether the flag is set before writing. Use a second loop whose bound is the slot count."],
        explain="""Only a first arrival changes the stored value. The number of set flags plus the duplicate count always equals the number of deliveries read. An unstable sort can reorder equal labels and change which parcel counts as first.""",
        repair=["A valuable zero", "Slot 1 receives 0 and later 4. Slot 0 receives nothing. How many duplicates?", "One. Slot 1 owns the zero. Slot 0 remains missing."]),
    lab("lab-5-frequency", "What actually went down the wire?", "C102.6", 20,
        theory=r"""
        ## Look at the bytes

        In this environment a byte has 256 possible values. `getchar()` delivers a value from 0 through 255 as an `int`, or the special negative result `EOF`. Storing it in a `char` before testing for EOF can lose information.

        ```c
        int ch;
        while ((ch = getchar()) != EOF) {
            /* ch can index a table of 256 counters here */
        }
        ```

        The editor sends UTF-8. Typing `é` once sends two bytes, 195 then 169. A newline is also data, with value 10. A zero byte has value 0 and does not end this stream. `int tally[256] = {0};` gives every byte a fresh counter.""",
        prompt=r"""
        Read all of standard input, at most 1,024 bytes. Print four integers on one line. Give the total byte count, the number of distinct byte values, the most frequent byte as a decimal integer and its frequency. Break ties in favour of the smallest byte value. For empty input print `0 0 -1 0`.

        Try `BAAB` with no newline. It gives `4 2 65 2`. Then try `Z` followed by a newline. It gives `2 2 10 1`.

        Before submitting, predict what happens when two codes swap counts. Would checking only the total catch that mistake?""",
        starter="",
        solution=r"""
        #include <stdio.h>
        int main(void) {
            int freq[256] = {0}, count = 0, ch;
            while ((ch = getchar()) != EOF) {
                freq[ch]++;
                count++;
            }
            int kinds = 0, winner = -1, peak = 0;
            for (int b = 0; b < 256; b++) {
                if (freq[b] > 0) kinds++;
                if (freq[b] > peak) {
                    peak = freq[b];
                    winner = b;
                }
            }
            printf("%d %d %d %d\n", count, kinds, winner, peak);
            return 0;
        }""",
        cases=[histogram(label, data) for label, data in [
            ("Tied letters", "BAAB"), ("Only EOF", ""), ("A blank line", "\n"),
            ("Two bytes in one character", "é"), ("Newline wins", "Z\n"),
            ("Embedded NUL", "X\0Y\0"), ("All spaces", "   "),
            ("A late overtake", "AAAAQQQQQ"), ("High byte wins", "éáÁ"),
            ("All ASCII values", "".join(map(chr, range(128)))), ("Full stream", "01"*512)]],
        hints=["Keep the input variable as an int. Count every result except EOF.",
               "Scan counters from byte 0 towards 255. Update the winner only for a strictly higher frequency."],
        explain="""Two passes serve different purposes. The first counts bytes as they arrive. The second visits byte codes in tie-breaking order and counts occupied bins. With an empty stream no bin beats zero, so the initial winner survives.""",
        repair=["Breaking a tie", "The bytes are 90, 10, 90, 10. Which code wins, and which appeared first?", "Both occur twice. Code 10 wins even though 90 appeared first."]),
    lab("lab-5-streak", "Debug a stuck sensor alarm", "A101.3", 15,
        theory="""
        ## What counts as a run?

        A frozen sensor may repeat itself for several ticks. A different reading breaks the streak even if the same old value immediately comes back.

        ```text
        index     0  1  2  3  4  5
        reading   7  7  9  7  7  7
        run       └──┘  ·  └─────┘
        ```

        As a first checker, pick each possible start and count matching neighbours until the value changes. A second approach remembers the start of the run that reaches the latest reading. Its length at index i is `i - start + 1`. What moment guarantees that the last run gets considered?""",
        prompt="""
        Repair the starter. Read 0–512 integers in −100 through 100 until EOF. Print the zero-based start and length of the earliest longest uninterrupted run of equal readings. For no input print `-1 0`. For `7 7 9 7 7 7` print `3 3`.

        Before editing, find two short failing inputs with different causes. Write down what each exposes. Keep one pass and a fixed number of integers. After the fix, hand-check all eight binary sequences of length three.""",
        starter=r"""
        #include <stdio.h>
        int main(void) {
            int i = 0, previous = 0, start = 0, best = -1, length = 0, x;
            while (scanf("%d", &x) == 1) {
                if (x != previous) {
                    if (i - start >= length) {
                        best = start;
                        length = i - start;
                    }
                    start = i;
                }
                previous = x;
                i++;
            }
            printf("%d %d\n", best, length);
            return 0;
        }""",
        solution=r"""
        #include <stdio.h>
        int main(void) {
            int i = 0, previous = 0, start = 0, best = -1, length = 0, x;
            while (scanf("%d", &x) == 1) {
                if (i == 0 || x != previous) start = i;
                int current = i - start + 1;
                if (current > length) {
                    best = start;
                    length = current;
                }
                previous = x;
                i++;
            }
            printf("%d %d\n", best, length);
            return 0;
        }""",
        cases=[streak(v) for v in [[7,7,9,7,7,7], [], [0], [8], [0,0,1], [-1,0,0],
                                   [1,1,2,2,3], [9,8,7,6], [-100]*512, [1,0]*256,
                                   [3,4,4,1,1,5,5,5,8], [100,100,-100,-100]]],
        hints=["Trace one nonzero sample. Which transition will trigger a comparison for that last run?",
               "Compare the growing run on every arrival. A later tie should leave the earlier start intact."],
        explain="""The starter waits for a change to close a run, so a final run disappears. Its equality rule can also replace a winner with a later tie. Comparing after each reading always includes the newest sample and requires no imaginary sentinel value.""",
        repair=["Close the log", "For 3, 8, 8, which group has ended when the final 8 arrives?", "Only the group of threes has ended. Compare the growing pair of eights before EOF."]),
    lab("lab-5-recorder", "A recorder that never runs out of tape", "C102.2", 30,
        theory="""
        ## A tape loop

        There is room for three readings. After every write, move a cursor to the next slot. Walk off the end and you are back at page zero. For a positive capacity k and nonnegative index, `(index + 1) % k` does exactly that.

        ```text
        input so far      slots        next write
        4 8              [4 8 ·]           2
        4 8 3            [4 8 3]           0
        4 8 3 7          [7 8 3]           1
        ```

        The cursor looks the same immediately before your first write and after a full lap. Keep a second fact, the number of live readings. When the tape is full, the next value to overwrite is also the oldest. Where is the oldest value before the tape fills?""",
        prompt="""
        The first integer k (1–16) is the capacity. Up to 2,000 readings (−999 through 999) follow until EOF. Keep the last k. Print the retained count and sum on the first line. Then print each retained value on its own line from oldest to newest. For `3 4 8 3 7` the output is

        ```text
        3 18
        8
        3
        7
        ```

        Use at most 16 reading slots. Do one slot write per arrival. Maintain the sum as readings arrive so it would be available after any tick. Trace two complete wraps at capacity 2 and check the sum immediately after every overwrite. The grader checks the final report.""",
        starter="",
        solution=r"""
        #include <stdio.h>
        int main(void) {
            int k, tape[16], pos = 0, count = 0, sum = 0, x;
            if (scanf("%d", &k) != 1) return 1;
            while (scanf("%d", &x) == 1) {
                if (count == k) sum = sum - tape[pos];
                else count++;
                tape[pos] = x;
                sum = sum + x;
                pos = (pos + 1) % k;
            }
            printf("%d %d\n", count, sum);
            int oldest = 0;
            if (count == k) oldest = pos;
            for (int i = 0; i < count; i++) {
                printf("%d\n", tape[(oldest + i) % k]);
            }
            return 0;
        }""",
        cases=[ring(k,v) for k,v in [(3,[4,8,3,7]),(1,[]),(1,[-1,2,0,7]),(5,[8,-9]),
                                     (3,[2,4,6]),(2,[1,2,3,4]),(5,list(range(-11,10))),
                                     (16,[999]*16),(16,[-999]*17),(3,[10]*1998+[0,-1])]],
        hints=["Subtract the outgoing value before replacing it. Only a full tape has an outgoing value.",
               "Print count items, starting from slot zero if partly filled and from the cursor otherwise."],
        explain="""Every stored sample enters the running sum once and leaves it at overwrite. Before the first wrap all occupied slots form a prefix. After wrapping, adding an offset to the oldest index and taking the remainder recovers chronological order.""",
        repair=["Two boxes", "At capacity two, 1, 5 and 8 arrive. What got erased? What is the first value you should print?", "The 8 replaces 1. The oldest survivor is 5, followed by 8."]),
    lab("lab-5-burst", "Find the shortest traffic burst", "C102.3", 35,
        theory="""
        ## Two moving boundaries

        Suppose a network meter records nonnegative traffic per second. Given a threshold, which short interval makes the alarm ring? Begin by fixing a left boundary, adding one reading at a time and stopping when the sum reaches the threshold. Repeat for every left boundary. This makes a useful slow checker.

        Now trade work for a fact. Adding a reading can only increase the sum or leave it alone. Removing one can only decrease it or leave it alone. Once an interval qualifies, try shortening it from the left. Once it fails, you need more readings on the right. A zero can be surprisingly important here.

        ```text
        readings    0  2  1  4      threshold 5
        whole       └────────┘      sum 7
        smaller        └─────┘      sum 7
        smaller           └──┘      sum 5
        ```""",
        prompt="""
        Read n (0–128), a target (1–12,800) and n readings (0–100). Print the start and length of the shortest contiguous interval whose sum is **at least** the target. Use zero-based positions, earliest start for ties and `-1 0` if impossible.

        For `6 7 2 3 1 2 4 3` print `4 2`. For `2 4 2 1` print `-1 0`.

        Build the slow version first, then rewrite the search so each boundary only advances. Check both against the same inputs. Explain how many steps each boundary can take, and why allowing negative readings would spoil the argument.""",
        starter="",
        solution=r"""
        #include <stdio.h>
        int main(void) {
            int n, target, a[128];
            if (scanf("%d%d", &n, &target) != 2) return 1;
            int left = 0, total = 0, best = -1, length = 0;
            for (int right = 0; right < n; right++) {
                if (scanf("%d", &a[right]) != 1) return 1;
                total = total + a[right];
                while (total >= target) {
                    int size = right - left + 1;
                    if (best == -1 || size < length) {
                        best = left;
                        length = size;
                    }
                    total = total - a[left];
                    left++;
                }
            }
            printf("%d %d\n", best, length);
            return 0;
        }""",
        cases=[burst(k,v) for k,v in [(7,[2,3,1,2,4,3]),(4,[2,1]),(1,[]),(2,[9,6]),
                                     (5,[0,2,1,4]),(3,[0]*128),(3,[1,2,1,2]),(8,[5,2,4,7]),
                                     (7,[3,3,3,3,9]),(11,[0,1,2,3,5]),(12800,[100]*128)]],
        hints=["After adding the newest value, keep shrinking while you still qualify. Record the candidate before subtracting.",
               "A positive target means an empty window cannot qualify. Use a separate no-winner flag or start of −1."],
        explain="""For each removed left edge we already saw a qualifying interval. Extending it could only make it longer. For each failed window, removing more nonnegative values cannot help. Each edge advances at most n times. With target 5 and readings −2, 5, the full sum is too small even though the last reading alone qualifies.""",
        repair=["A free prefix", "The readings are 0, 0, 5. The target is 5. How many times may you remove a leading zero?", "Twice. All three suffixes qualify. The last one has length one."]),
]

def split_case(label, text):
    # One record per newline. Console input may end in an unterminated record.
    rows = text.split("\n")
    if rows[-1] == "":
        rows.pop()
    output = []
    for row in rows:
        parts = row.split(",")
        if len(parts) > 4:
            output.append("FULL\n")
        else:
            output.append(line(len(parts), *(len(p) for p in parts)))
    return label, text, "".join(output)


def escape_case(label, raw):
    # Mask each quoted pair with a single harmless character.
    import re
    decoded = re.sub(r"\\.", "x", raw)
    members = decoded.split(",")
    return label, raw+"\n", line(len(members), *(len(m) for m in members))


def rows_input(rows):
    return line(len(rows)) + "".join(line(*row) for row in rows)


def labels(rows):
    known = Counter((p, c) for _, p, c in rows if p >= 0 and c >= 0)
    totals = [known[p,c] if p >= 0 and c >= 0 else -1 for _, p, c in rows]
    return (f"Core labels for {len(rows)} logical CPUs", rows_input(rows),
            "".join(line(row[0], n) for row, n in zip(rows, totals)))


def caches(rows):
    sizes = {(level, tag, size) for _, level, tag, size in rows}
    if len(sizes) != len({(level, tag) for level, tag, _ in sizes}):
        answer = "CONFLICT\n"
    else:
        answer = line(*(sum(k for n, _, k in sizes if n == level) for level in [1,2,3]))
    return f"Audit {len(rows)} cache observations", rows_input(rows), answer


def placement(rows):
    choices = []
    for a,b in combinations(sorted(rows), 2):
        x,px,cx,gx = a
        y,py,cy,gy = b
        if (px,cx) != (py,cy):
            choices.append((gx != gy, x, y))
    selected = min(choices)[1:] if choices else (-1,-1)
    return f"Select two of {len(rows)} candidates", rows_input(rows), line(*selected)


FIELD_LABS = [
    lab("lab-6-log", "Repair the four-column logger", "C102.5", 20,
        theory=r"""
        ## Keep the next line safe

        A record has one more field than commas, even when every field is empty. A logger has four counters. When a fifth field appears, skip the rest of that record. The next newline is your chance to start fresh.

        ```text
        A,,B,       lengths 1 0 1 0
        ,,,,        five empty fields
        ```

        `int len[4] = {0};` gives you four fresh counters each time the declaration runs. A simple approach is to start each record by reading its first character. EOF here means no record remains. A newline here means one genuinely empty record.""",
        prompt=r"""
        Process at most 64 records of 0–100 letters and commas, each terminated by a newline except possibly the last. For each record print the field count followed by the lengths. If more than four fields occur, print only `FULL` for that record. Output nothing for an empty input stream.

        ```text
        Input
        A,,B,
        ,,,,
        OK

        Output
        4 1 0 1 0
        FULL
        1 2
        ```

        Use four length counters. Find a shortest input on which the starter loses a field. Check for overflow before touching a slot. Verify that the next record is intact after a rejected one.""",
        starter=r"""
        #include <stdio.h>
        int main(void) {
            int ch;
            while ((ch = getchar()) != EOF) {
                int len[4] = {0}, field = 0;
                while (ch != EOF && ch != '\n') {
                    if (ch == ',') {
                        if (field < 3 && len[field] > 0) field++;
                    } else {
                        len[field]++;
                    }
                    ch = getchar();
                }
                printf("%d", field + 1);
                for (int i = 0; i <= field; i++) printf(" %d", len[i]);
                printf("\n");
            }
            return 0;
        }""",
        solution=r"""
        #include <stdio.h>
        int main(void) {
            int ch;
            while ((ch = getchar()) != EOF) {
                int len[4] = {0}, field = 0;
                while (ch != EOF && ch != '\n') {
                    if (ch == ',') field++;
                    else if (field < 4) len[field]++;
                    ch = getchar();
                }
                if (field >= 4) {
                    printf("FULL\n");
                } else {
                    printf("%d", field + 1);
                    for (int i = 0; i <= field; i++) printf(" %d", len[i]);
                    printf("\n");
                }
            }
            return 0;
        }""",
        cases=[split_case(label,v) for label,v in [
            ("Rejected middle line","A,,B,\n,,,,\nOK\n"),("No data",""),("Blank line","\n"),
            ("Empty fields",",\n,,\n,,,\n"),("Partial last record","abc\n,xy,"),
            ("Four then five","A,B,C,D\nA,B,C,D,E"),("Reset after overflow",","*99+"X\n\nZ"),
            ("Long field","M"*100),("Many lines","A,B,,D\n"*64)]],
        hints=["Count all commas. A comma after an empty field counts too.",
               "Continue reading after overflow, suppress writes, and decide what to print at the boundary."],
        explain="""The comma count is the current field index. It can exceed the storage range while we drain a line. The write guard and the final report each check that range. The outer loop consumes the first character exactly once, so a final newline creates no phantom record.""",
        repair=["Draw the gaps","What fields does a line containing just one comma represent?", "Two empty fields. A single separator has two sides."]),
    lab("lab-6-escape", "Let a comma travel as luggage", "C102.3", 25,
        theory=r"""
        ## One byte changes the meaning of the next

        This little file format uses a backslash to quote the next character. A quoted comma contributes one byte of payload. A quoted backslash also contributes one. In C the character literal for a backslash is `'\\'`.

        ```text
        raw          X \ , Y , Z
        counts       1   2 3   1
        field        0 0 0 0 1 1
        ```

        Keep a flag that says whether the next byte is quoted. Test it before interpreting special punctuation. Two consecutive backslashes cancel the quoting effect on the following comma. A check of only the previous byte misses that case.""",
        prompt=r"""
        Read one record of 0–64 letters, commas and backslashes, with an optional final newline. Each backslash that starts a quote has another byte after it. An unquoted comma closes a field. Preserve empty fields. Print the number of fields and their decoded lengths on one line.

        ```text
        X\,Y,Z     gives 2 3 1
        X\\,Y      gives 2 2 1
        \,         gives 1 1
        ```

        Empty input means one empty record here, giving `1 0`. Prove the minimum safe array capacity by considering 64 unquoted commas. Then try one, two and three backslashes before the same comma.""",
        starter="",
        solution=r"""
        #include <stdio.h>
        int main(void) {
            int ch, quoted = 0, field = 0, len[65] = {0};
            while ((ch = getchar()) != EOF && ch != '\n') {
                if (quoted) {
                    len[field]++;
                    quoted = 0;
                } else if (ch == '\\') {
                    quoted = 1;
                } else if (ch == ',') {
                    field++;
                } else {
                    len[field]++;
                }
            }
            printf("%d", field + 1);
            for (int i = 0; i <= field; i++) printf(" %d", len[i]);
            printf("\n");
            return 0;
        }""",
        cases=[escape_case(label,v) for label,v in [
            ("Quoted separator",r"X\,Y,Z"),("Literal slash",r"X\\,Y"),("Three",r"A\\\,B"),
            ("Letter quote",r"\A,\B,"),("Empty",""),("Only punctuation",r",\,,\\,"),
            ("Maximum columns",","*64),("All quoted",r"\,"*32),("Normal","abc,WXYZ,K")]]
            + [("EOF closes a quote", r"A\,", "1 2\n")],
        hints=["A quoting backslash consumes no payload space by itself.",
               "On a quoted byte, increment the current length and clear the flag. Skip the delimiter logic that turn."],
        explain="""Each raw byte is exactly one of four things. It is quoted payload, a quote introducer, a separator or ordinary payload. Checking in that order handles pairs of backslashes and arbitrary mixtures of fields.""",
        repair=["Plain punctuation", r"Decode the two raw characters \, as a single field. How many bytes have you received? How many do you keep?", "Two raw bytes arrive. Only the comma contributes to the field length."]),
    lab("lab-6-census", "Who shares this core?", "H102.2", 20,
        theory="""
        ## Count the evidence you have

        A topology table may contain a sample of logical CPUs. Counting matching rows measures how many siblings appear **in this capture**. It cannot establish how many exist outside it.

        Store the CPU ID, package and core in three parallel arrays. A loop can contain another loop. For each row i, let j independently visit every row, including i itself. A match requires agreement on both package and core. If either label is missing, that row cannot establish a match.

        Before coding, copy up to four rows of `lscpu -e=CPU,SOCKET,CORE,ONLINE --physical` to paper if available. Predict how the answers change when you omit one sibling.""",
        prompt="""
        Read n (0–32), then n rows of `cpu package core`. CPU IDs are distinct in 0–1023. Both topology labels are in 0–99 or −1 for missing. For every row in input order print its CPU ID and the number of **fully labelled** rows sharing that package and core, including itself. For an incompletely labelled row print the ID and −1.

        ```text
        Input
        4
        7 0 3
        2 1 3
        1 0 3
        9 0 -1

        Output
        7 2
        2 1
        1 2
        9 -1
        ```

        Verify that permuting rows changes the print order without changing the count for a given ID.""",
        starter="",
        solution=r"""
        #include <stdio.h>
        int main(void) {
            int n, id[32], pkg[32], core[32];
            if (scanf("%d", &n) != 1) return 1;
            for (int i = 0; i < n; i++) {
                if (scanf("%d%d%d", &id[i], &pkg[i], &core[i]) != 3) return 1;
            }
            for (int i = 0; i < n; i++) {
                int total = 0;
                if (pkg[i] == -1 || core[i] == -1) total = -1;
                else {
                    for (int j = 0; j < n; j++) {
                        if (pkg[i] == pkg[j] && core[i] == core[j]) total++;
                    }
                }
                printf("%d %d\n", id[i], total);
            }
            return 0;
        }""",
        cases=[labels(v) for v in [[(7,0,3),(2,1,3),(1,0,3),(9,0,-1)],[],[(0,0,0)],
                                    [(2,-1,4),(3,-1,4),(4,0,4)],[(1023,99,99),(4,99,99)],
                                    [(9,1,-1),(7,1,-1),(4,-1,-1)],
                                    [(i,0,1) for i in range(32)],[(31-i,i%2,i%5) for i in range(32)]]],
        hints=["Index the arrays by row number. CPU ID 1023 can appear in row zero.",
               "Deal with a missing label before searching. Reset the count when moving to the next reference row."],
        explain="""A complete row matches itself, and a partial row cannot match it because at least one label is −1. At most 32 × 32 row comparisons suffice. A count of one is also possible if another thread was left out of the capture.""",
        repair=["Repeated labels","The rows have pairs (0,2), (1,2), (1,2). How many complete matches does each have?", "One, two and two. Core labels only make sense inside their package."]),
    lab("lab-6-cache", "Count a shared cache once", "H102.3", 30,
        theory="""
        ## A dozen doors, how many rooms?

        Linux may show the same shared cache under several CPUs. Try the following read-only command if your system exposes these files. Compare the lists from two CPUs on the same reported core.

        ```sh
        cat /sys/devices/system/cpu/cpu0/cache/index0/{level,type,size,shared_cpu_list}
        ```

        The braces are Bash shorthand for four paths. Index zero names a local entry. Check its level and type. Two equal sizes do not establish a shared cache. In our simplified table someone has already grouped one cache type by sharing set and assigned a small group ID, unique **within a level**.

        A positive size leaves zero free to mean “unseen”. When the same key appears twice, check that the sizes agree before trusting the total.""",
        prompt="""
        Read n (0–128) followed by n rows `cpu level group size`. The CPU is in 0–1023, level 1–3, group 0–31, size 1–65,536 KiB. Print the summed unique sizes for levels 1, 2 and 3. If the same (level, group) ever has two sizes print only `CONFLICT`.

        ```text
        Input
        4
        0 1 0 32
        1 1 1 32
        0 2 0 512
        1 2 0 512

        Output
        64 512 0
        ```

        Design one capture with two genuinely different caches of the same size and one repeated observation. Compare the correct total to a naïve sum of rows.""",
        starter="",
        solution=r"""
        #include <stdio.h>
        int main(void) {
            int n, size[96] = {0}, sum[3] = {0};
            if (scanf("%d", &n) != 1) return 1;
            for (int i = 0; i < n; i++) {
                int cpu, level, group, kib;
                if (scanf("%d%d%d%d", &cpu, &level, &group, &kib) != 4) return 1;
                int key = (level - 1) * 32 + group;
                if (size[key] == 0) {
                    size[key] = kib;
                    sum[level - 1] = sum[level - 1] + kib;
                } else if (size[key] != kib) {
                    printf("CONFLICT\n");
                    return 0;
                }
            }
            printf("%d %d %d\n", sum[0], sum[1], sum[2]);
            return 0;
        }""",
        cases=[caches(v) for v in [[(0,1,0,32),(1,1,1,32),(0,2,0,512),(1,2,0,512)],[],
                                    [(0,1,7,64),(1,2,7,256),(2,3,7,4096)],
                                    [(0,1,0,1),(2,1,0,2)],[(1023,3,31,65536)],
                                    [(i,3,i%32,65536) for i in range(128)],
                                    [(i,2,i%5,512) for i in range(12)]+[(7,2,4,128)],
                                    [(1,1,2,32),(1,1,2,32),(1,1,3,32)]]],
        hints=["Arrange three consecutive blocks of 32 slots. Level 1 begins at slot 0 and level 3 begins at slot 64.",
               "Add the size only at the first observation. A mismatch can end the program immediately."],
        explain="""The composite key ranges from 0 through 95. Each cache contributes at most once. The worst level total is 32 × 65,536 KiB and fits this platform's int. Per-CPU views are useful for placement, but adding those views directly would count doors instead of rooms.""",
        repair=["Three views","Three rows at the same level report group 5 twice at 64 KiB and group 8 once at 64 KiB. Total?", "128 KiB. Equal sizes are allowed for distinct groups."]),
    lab("lab-6-pair", "Pick a pair for the relay", "H102.5", 35,
        theory="""
        ## Name the policy before testing speed

        Two workers exchange buffers. Your policy prefers separate physical cores sharing a last-level cache. That is a hypothesis about locality. A shorter measured runtime requires a comparison under load.

        Each unordered pair needs one examination. Start the second loop at `j = i + 1`. With three rows, the pairs are (0,1), (0,2) and (1,2). Within each pair put the smaller CPU ID first. Compare the pair's preference class first, then the smaller ID, then the larger ID. An early stop on the first legal pair might miss a better one.""",
        prompt="""
        Read n (0–32) followed by rows `cpu package core cache`. All candidates are available. CPU IDs are distinct in 0–1023. Other labels are in 0–99. A core is identified by (package, core). Cache labels are global IDs.

        Choose distinct cores. Prefer a shared cache over different caches. Break ties by the lowest first CPU, then lowest second CPU. Print the IDs in increasing order or `-1 -1` if there is no legal pair.

        ```text
        Input
        4
        9 0 1 6
        7 0 3 6
        2 1 1 8
        5 0 1 6

        Output
        5 7
        ```

        After passing, describe a workload that might prefer different caches. State one measurement that could change your recommendation.""",
        starter="",
        solution=r"""
        #include <stdio.h>
        int main(void) {
            int n, id[32], pkg[32], core[32], cache[32];
            if (scanf("%d", &n) != 1) return 1;
            for (int i = 0; i < n; i++) {
                if (scanf("%d%d%d%d", &id[i], &pkg[i], &core[i], &cache[i]) != 4) return 1;
            }
            int tier = 2, first = -1, second = -1;
            for (int i = 0; i < n; i++) {
                for (int j = i + 1; j < n; j++) {
                    if (pkg[i] != pkg[j] || core[i] != core[j]) {
                        int a = id[i], b = id[j];
                        if (a > b) {
                            int temp = a;
                            a = b;
                            b = temp;
                        }
                        int cost = cache[i] != cache[j];
                        int lower = a < first || (a == first && b < second);
                        if (cost < tier || (cost == tier && lower)) {
                            tier = cost;
                            first = a;
                            second = b;
                        }
                    }
                }
            }
            printf("%d %d\n", first, second);
            return 0;
        }""",
        cases=[placement(v) for v in [[(9,0,1,6),(7,0,3,6),(2,1,1,8),(5,0,1,6)],[],[(5,0,0,0)],
                                       [(7,1,2,3),(3,1,2,3)],[(8,0,2,4),(1,1,2,5)],
                                       [(6,0,1,5),(4,0,3,5),(1,0,2,8)],
                                       [(1,0,2,8),(6,0,1,5),(4,0,3,5)],
                                       [(1,1,1,1),(9,1,2,1),(3,1,3,1)],
                                       [(7,1,1,1),(3,1,2,2),(4,1,3,3)],
                                       [(1023-i,0,i//2,i//4) for i in range(32)]]],
        hints=["Use preference cost zero for a shared cache and one otherwise. An initial best cost of two loses to any legal pair.",
               "When costs tie, compare first IDs. Only if they match compare second IDs. Sort each pair before comparing."],
        explain="""Each unordered pair appears once. Siblings are filtered before assigning a cost. The best legal pair among those already visited survives each comparison. Two independent memory-intensive workers might instead benefit from more aggregate cache capacity. Measure a fixed workload with both placements.""",
        repair=["Order a pair","Pairs (9,4) and (6,4) are equally good. Which wins?", "Write them as (4,9) and (4,6). The first IDs tie, so (4,6) wins."]),
]

def expanded(text):
    cpus = set()
    for part in text.split(","):
        fields = list(map(int,part.split("-")))
        cpus.update(range(fields[0],fields[-1]+1))
    return "Expand "+text[:18], text, line(len(cpus), *sorted(cpus))


def switches(requested, online, events):
    active = set(online)
    report = []
    for cpu, enabled in events:
        if enabled:
            active.add(cpu)
        else:
            active.discard(cpu)
        common = sorted(active.intersection(requested))
        report.append(line(len(common), min(common, default=-1)))
    source = line(len(requested),len(online),len(events)) + line(*requested) + line(*online)
    return f"{len(events)} changes of availability",source+"".join(line(*e) for e in events),"".join(report)


def timing(events):
    pending = {}
    delays = []
    for stamp, ident, event in events:
        if event == 0:
            if ident in pending:
                return "Duplicate wake", rows_input(events), "INVALID\n"
            pending[ident] = stamp
        elif ident in pending:
            delays.append(stamp-pending.pop(ident))
        else:
            return "Unpaired dispatch", rows_input(events), "INVALID\n"
    return (f"Measure {len(delays)} dispatches",rows_input(events),
            line(len(delays),sum(delays),max(delays,default=0),len(pending)))


def rotate(quantum, jobs):
    from collections import deque
    queue = deque(enumerate(jobs))
    clock = 0
    finished = {}
    while queue:
        j, remaining = queue.popleft()
        clock += min(quantum, remaining)
        if remaining <= quantum:
            finished[j] = clock
        else:
            queue.append((j, remaining-quantum))
    return (f"Quantum {quantum}, {len(jobs)} jobs",line(len(jobs),quantum,*jobs),
            "".join(line(j,finished[j],finished[j]-v) for j,v in enumerate(jobs)))


def leases(cpu, mem, records):
    active = {}
    refusals = 0
    def used(axis):
        return sum(request[axis] for request in active.values())
    for ident, c, m in records:
        if c == 0 and m == 0:
            if active.pop(ident,None) is None:
                refusals += 1
        elif ident in active or c+used(0) > cpu or m+used(1) > mem:
            refusals += 1
        else:
            active[ident] = (c,m)
    return (f"{len(records)} requests for {cpu} cores and {mem} pages",
            line(cpu,mem)+rows_input(records),
            line(len(active),cpu-used(0),mem-used(1),refusals))


SYSTEM_LABS = [
    lab("lab-7-ranges", "Read a Linux CPU list", "L101.6", 25,
        theory=r"""
        ## A hyphen is an instruction

        Look at `cat /sys/devices/system/cpu/online` if available. The kernel often saves space by writing an inclusive run as `6-8`. This problem uses a small subset of Linux list syntax and allows repeated entries so you can test a reader.

        For well-formed decimal input, `scanf("%d", &first)` stops at the first character outside the number. On `12-14,20` it reads 12 and leaves the hyphen waiting. `getchar()` takes exactly one character. If it took a hyphen, read the upper endpoint and then fetch the next separator. For a singleton, both endpoints are equal.

        Visit the IDs in each closed interval. A zero-initialised array of flags lets you accept a repeated ID without counting it again.""",
        prompt="""
        Read one nonempty line of up to 64 comma-separated items with no spaces. An item is a decimal ID or an inclusive range with lower endpoint first. IDs lie in 0–63. A trailing newline is optional. Print the number of distinct IDs and the IDs in increasing order on one line.

        `12-14,2,13,0-2` gives `6 0 1 2 12 13 14`.

        Trace the next unread character after every input call. If your own online list fits the contract, try it with **Try input** and check two endpoints manually.""",
        starter="",
        solution=r"""
        #include <stdio.h>
        int main(void) {
            int seen[64] = {0}, count = 0, separator = ',';
            while (separator == ',') {
                int lo;
                if (scanf("%d", &lo) != 1) return 1;
                int hi = lo;
                separator = getchar();
                if (separator == '-') {
                    if (scanf("%d", &hi) != 1) return 1;
                    separator = getchar();
                }
                for (int i = lo; i <= hi; i++) {
                    if (seen[i] == 0) count++;
                    seen[i] = 1;
                }
            }
            printf("%d", count);
            for (int i = 0; i < 64; i++) {
                if (seen[i]) printf(" %d", i);
            }
            printf("\n");
            return 0;
        }""",
        cases=[expanded(t) for t in ["12-14,2,13,0-2","0","63\n","9-12","0-63\n","5,5,5",
                                     "8-8,0,2-3,3-7","10,11,12,20-25","6,8-10,7,0",
                                     ",".join(map(str, range(63,-1,-1)))]],
        hints=["Decide whether to read an upper bound from the character immediately after a decimal number.",
               "Increment the distinct count only if the flag was zero. Print the sorted list in a second pass."],
        explain="""One item consumes a number, possibly a range suffix, and exactly one separator or end marker. Each named ID sets a flag. Scanning flags in order makes the result independent of both input order and overlap.""",
        repair=["A tiny overlap","Expand 2-4,3,8. How many IDs survive?", "Four. They are 2, 3, 4 and 8. The second 3 is already present."]),
    lab("lab-7-hotplug", "Why did CPU 3 never come back?", "H102.4", 15,
        theory="""
        ## Keep the request

        Our launcher has a wish list. A changing machine has an online list. Only IDs in both sets are candidates. This is a decision made by our launcher each time it prepares a new job. Linux can impose other restrictions, including cpusets. Do this entire experiment on the supplied data.

        ```text
        requested       {1,3}       {1,3}       {1,3}
        online          {1,3}       {1}         {1,3}
        candidates      {1,3}       {1}         {1,3}
        ```

        The starter gets the middle column right, then forgets one fact. Find which array changed meaning.""",
        prompt="""
        Repair the launcher. Read r, o, e, then r requested IDs, o initially online IDs and e pairs `id state`. State 1 means online and 0 means offline. Each event sets the named state even if it was already so. Each input list contains distinct IDs. An ID may appear in both. IDs lie in 0–63, list sizes in 0–64 and event count in 0–256.

        After each event print the count of candidates and their smallest ID, or `0 -1` if none. No initial output.

        ```text
        Input
        2 1 3
        1 3
        1
        3 1
        1 0
        1 1

        Output
        2 1
        1 3
        2 1
        ```

        Predict a two-event failure and test it before making your repair.""",
        starter=r"""
        #include <stdio.h>
        int main(void) {
            int r, o, e, id, online[64] = {0}, wanted[64] = {0};
            if (scanf("%d%d%d", &r, &o, &e) != 3) return 1;
            for (int i = 0; i < r; i++) {
                if (scanf("%d", &id) != 1) return 1;
                wanted[id] = 1;
            }
            for (int i = 0; i < o; i++) {
                if (scanf("%d", &id) != 1) return 1;
                online[id] = 1;
            }
            for (int t = 0; t < e; t++) {
                int state;
                if (scanf("%d%d", &id, &state) != 2) return 1;
                online[id] = state;
                int count = 0, first = -1;
                for (int i = 0; i < 64; i++) {
                    wanted[i] = wanted[i] && online[i];
                    if (wanted[i]) {
                        count++;
                        if (first == -1) first = i;
                    }
                }
                printf("%d %d\n", count, first);
            }
            return 0;
        }""",
        solution=r"""
        #include <stdio.h>
        int main(void) {
            int r, o, e, id, online[64] = {0}, wanted[64] = {0};
            if (scanf("%d%d%d", &r, &o, &e) != 3) return 1;
            for (int i = 0; i < r; i++) {
                if (scanf("%d", &id) != 1) return 1;
                wanted[id] = 1;
            }
            for (int i = 0; i < o; i++) {
                if (scanf("%d", &id) != 1) return 1;
                online[id] = 1;
            }
            for (int t = 0; t < e; t++) {
                int state;
                if (scanf("%d%d", &id, &state) != 2) return 1;
                online[id] = state;
                int count = 0, first = -1;
                for (int i = 0; i < 64; i++) {
                    if (wanted[i] && online[i]) {
                        count++;
                        if (first == -1) first = i;
                    }
                }
                printf("%d %d\n", count, first);
            }
            return 0;
        }""",
        cases=[switches(*arg) for arg in [
            ([1,3],[1],[(3,1),(1,0),(1,1)]),([63],[63],[(63,0),(63,1)]),
            ([],[0],[(0,1)]),([0],[],[(0,1),(0,1),(0,0),(0,0)]),([],[],[]),
            ([4,8,2],[4,9],[(9,1),(8,1),(2,1)]),([1,3],[3],[(0,0),(1,1)]),
            (range(64),range(64),[(i%64,(i//64)%2) for i in range(256)])]],
        hints=["An offline CPU can still be wanted. Which assignment makes the wish list shrink forever?",
               "Use both flags in the condition and leave the original request intact."],
        explain="""The event modifies only the online mask. We compute the intersection when reading the two arrays. The previous candidate set is disposable. Keeping it as the new request would make it impossible to recover a temporarily offline CPU.""",
        repair=["Close and reopen","Only ID 4 is requested. It goes offline and returns. What should happen?", "Print 0 -1 and then 1 4. The launcher still wants 4."]),
    lab("lab-7-delay", "Account for time in a run queue", "L117.2", 25,
        theory="""
        ## Eligible is different from executing

        A wake event makes a worker ready. A dispatch gives it CPU time. The interval between them is a waiting time. In this simplified trace each ready period begins with one wake and ends with one dispatch. Real scheduler traces need more event types, especially when execution is preempted.

        ```text
        time      2   3   4   5   6
        worker 7  W ───────────── D
        worker 3      W ─ D
        ```

        One global timestamp would pair worker 7 with the wrong event. Keep a ready flag and a saved timestamp for each ID. An open interval at the end is incomplete. Report it separately.""",
        prompt="""
        Read n (0–256) then n rows of `time id event` in nondecreasing time order. Times are 0–100,000, IDs 0–31. Event 0 means wake and 1 means dispatch. Initially no worker is ready. A wake of an already ready worker or a dispatch without a matching wake invalidates the whole trace. Print only `INVALID` in that case.

        Otherwise print four integers. Give the count of completed waits, their total duration, the longest one (zero if none), and the count of workers still waiting. A zero-duration interval counts.

        ```text
        Input
        5
        2 7 0
        3 3 0
        4 3 1
        6 7 1
        8 0 0

        Output
        2 5 4 1
        ```

        Show how to change the unfinished interval without affecting any of the first three outputs.""",
        starter="",
        solution=r"""
        #include <stdio.h>
        int main(void) {
            int n, ready[32] = {0}, since[32];
            int count = 0, total = 0, peak = 0, open = 0;
            if (scanf("%d", &n) != 1) return 1;
            for (int i = 0; i < n; i++) {
                int t, id, event;
                if (scanf("%d%d%d", &t, &id, &event) != 3) return 1;
                if (ready[id] != event) {
                    printf("INVALID\n");
                    return 0;
                }
                if (event == 0) {
                    since[id] = t;
                    ready[id] = 1;
                    open++;
                } else {
                    int delay = t - since[id];
                    if (delay > peak) peak = delay;
                    total = total + delay;
                    count++;
                    ready[id] = 0;
                    open--;
                }
            }
            printf("%d %d %d %d\n", count, total, peak, open);
            return 0;
        }""",
        cases=[timing(e) for e in [[(2,7,0),(3,3,0),(4,3,1),(6,7,1),(8,0,0)],[],
            [(0,0,0),(0,0,1)],[(1,31,1)],[(1,2,0),(4,2,0)],[(2,5,0),(7,5,1),(8,5,1)],
            [(0,0,0),(5,0,1),(7,0,0),(9,0,1)],[(i,i,0) for i in range(32)],
            [(0,31,0),(100000,31,1)],[(i,0,i%2) for i in range(256)]]],
        hints=["A wake needs a clear flag. A dispatch needs a set flag. A timestamp of zero is legal.",
               "Only a dispatch updates the completed count, total and maximum. A wake increases the open count."],
        explain="""With our event codes the required old ready flag equals the event number. A valid dispatch owns a timestamp from its own ID. Clearing the flag after accounting makes a second dispatch impossible until that ID wakes again. Incomplete waits never enter the total.""",
        repair=["Simultaneous events","A worker wakes at time 0 and runs at time 0. Is that a missing sample?", "It is one complete wait of duration zero. A separate flag distinguishes ready from absent."]),
    lab("lab-7-rounds", "Change the size of a time slice", "A101.4", 30,
        theory="""
        ## One imaginary CPU

        All jobs arrive at time zero, in input order. Each may run for at most q ticks before giving someone else a turn. An unfinished job moves to the back. Completed jobs disappear. Assume switching costs nothing. This round-robin model lets you isolate a scheduling decision. It does not predict Linux's default scheduler.

        Because nobody arrives late, one trip around the queue is a scan in original order, skipping finished jobs. Keep the original demand, remaining demand and completion time in parallel arrays. A job that needed 3 ticks and finished at time 8 spent the other 5 waiting.""",
        prompt="""
        Read the job count n (1–32), positive quantum q (1–100), then n positive service demands (1–100). Simulate until all finish. For each job in original order print its zero-based ID, completion time and total waiting time. A short final slice costs exactly the remaining work.

        ```text
        Input
        3 2
        5 1 3

        Output
        0 9 4
        1 3 2
        2 8 5
        ```

        Trace that schedule with q equal to 1, 2, then 5. Which job gains from shorter turns? Which number stays the same because switching costs zero?""",
        starter="",
        solution=r"""
        #include <stdio.h>
        int main(void) {
            int n, q, need[32], left[32], done[32];
            if (scanf("%d%d", &n, &q) != 2) return 1;
            for (int i = 0; i < n; i++) {
                if (scanf("%d", &need[i]) != 1) return 1;
                left[i] = need[i];
            }
            int remaining = n, clock = 0;
            while (remaining > 0) {
                for (int i = 0; i < n; i++) {
                    if (left[i] > 0) {
                        int slice = q;
                        if (left[i] < q) slice = left[i];
                        left[i] = left[i] - slice;
                        clock = clock + slice;
                        if (left[i] == 0) {
                            done[i] = clock;
                            remaining--;
                        }
                    }
                }
            }
            for (int i = 0; i < n; i++) {
                printf("%d %d %d\n", i, done[i], done[i] - need[i]);
            }
            return 0;
        }""",
        cases=[rotate(q,v) for q,v in [(2,[5,1,3]),(1,[5,1,3]),(5,[5,1,3]),(9,[1]),
                                       (1,[100]),(4,[4,8,4]),(7,[5,23,1,1,99]),
                                       (1,[100]*32),(100,list(range(1,33)))]],
        hints=["Count unfinished jobs. Each pass gives every unfinished job one turn.",
               "Subtract the smaller of q and the remaining demand. Record the updated clock when the remaining demand first reaches zero."],
        explain="""At the start of each pass the unfinished jobs retain their original cyclic order. A completed job gets no more turns. The last finish time equals the total service demand. Smaller turns let the second job finish earlier in the example, without changing that last finish time.""",
        repair=["One short turn","With demands 1 and 3 and quantum 2, when does job 1 begin?", "At time 1. Job 0 uses only one tick of its allowance."]),
    lab("lab-7-leases", "Run a miniature job allocator", "C101.4", 35,
        theory="""
        ## Every successful allocation has an owner

        A lab machine lends cores and memory pages to jobs. Someone needs to remember exactly what to put back. Store one live lease per job ID, with a quantity for each resource. A release names the owner. It must never invent capacity.

        Two equations should hold after every event. Free cores plus all live core allocations equal the original budget. The same equation holds for pages. An unsuccessful request changes only the refusal count.

        Try a slow checker that recomputes the free amounts from every live row after each event. Then maintain just two running counts. Can the two implementations disagree if the final totals happen to match? Compare every prefix to find out.""",
        prompt="""
        Read the initial free cores and pages (0–1,000 each), then the number of requests n (0–512). Each request is `id cores pages`. Job IDs are 0–63 and quantities 0–1,000.

        - Two zero quantities mean release. Return all resources of that active job. Refuse an unknown release.
        - Any other pair requests a new lease. One quantity may be zero. Refuse an already active ID or a request exceeding either remaining budget.
        - After a successful release the same ID may apply again. Every refusal counts once and preserves all leases.

        Print active jobs, free cores, free pages and refusals, in that order.

        ```text
        Input
        4 8
        6
        7 2 5
        3 2 4
        7 1 1
        7 0 0
        7 0 8
        3 0 0

        Output
        1 4 0 3
        ```

        Work from a blank file. After passing, invent a case where accounting for one resource before checking the other makes the next valid job fail.""",
        starter="",
        solution=r"""
        #include <stdio.h>
        int main(void) {
            int cores, pages, n, jobs = 0, refused = 0;
            int used_c[64] = {0}, used_p[64] = {0};
            if (scanf("%d%d%d", &cores, &pages, &n) != 3) return 1;
            for (int i = 0; i < n; i++) {
                int id, c, p;
                if (scanf("%d%d%d", &id, &c, &p) != 3) return 1;
                int live = used_c[id] > 0 || used_p[id] > 0;
                if (c == 0 && p == 0) {
                    if (live) {
                        cores = cores + used_c[id];
                        pages = pages + used_p[id];
                        used_c[id] = 0;
                        used_p[id] = 0;
                        jobs--;
                    } else {
                        refused++;
                    }
                } else if (live || c > cores || p > pages) {
                    refused++;
                } else {
                    used_c[id] = c;
                    used_p[id] = p;
                    cores = cores - c;
                    pages = pages - p;
                    jobs++;
                }
            }
            printf("%d %d %d %d\n", jobs, cores, pages, refused);
            return 0;
        }""",
        cases=[leases(*args) for args in [
            (4,8,[(7,2,5),(3,2,4),(7,1,1),(7,0,0),(7,0,8),(3,0,0)]),
            (0,0,[]),(0,0,[(0,0,0),(1,1,1)]),(2,1,[(5,1,2),(6,2,1)]),
            (1,2,[(0,2,1),(0,1,2)]),(4,4,[(63,0,4),(63,1,0),(63,0,0),(63,4,0)]),
            (3,10,[(1,2,3),(1,1,1),(1,0,0),(1,0,0)]),
            (1000,1000,[(i,5,8) for i in range(64)]),
            (64,0,[(i,1,0) for i in range(64)]+[(i,0,0) for i in range(0,64,2)]),
            (12,23,[(i%64,i%9,i%7) for i in range(512)])]],
        hints=["An active job holds a positive number of at least one resource. Checking the core count alone loses page-only leases.",
               "Separate the release and request paths. Validate the whole request before subtracting either resource. Clear both stored amounts on release."],
        explain="""A pair of zeros uniquely describes an unused slot because the protocol reserves that pair for releases. The job counter changes exactly when a slot switches between empty and live. Restoring stored quantities before clearing a lease preserves both budget equations. Checking each prefix can expose a leak even when a later error cancels it.""",
        repair=["Keep both budgets intact","A machine has 2 cores and 3 pages. Job A asks for 1 and 4. Then B asks for 2 and 3. Which is active?", "Only B. A failed the page check and must leave both cores available."]),
]

LABS = {5: BYTE_LABS, 6: FIELD_LABS, 7: SYSTEM_LABS}
