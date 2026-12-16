"""Independent C workshops after days 1–3. Cases come from small Python models."""
from calendar import isleap
from datetime import date, timedelta
from itertools import groupby

from week.labs import lab


def _line(values):
    return ' '.join(map(str, values)) + '\n'


def _cases(model, rows):
    for title, *args in rows:
        yield title, _line(args), _line(model(*args))


def _clock(hour, minute, delay):
    arrival = timedelta(hours=hour, minutes=minute + delay)
    h, m = divmod(arrival.seconds // 60, 60)
    return arrival.days, h, m, -m % 15


def _bookings(a, b, c, d):
    first, second = set(range(a, b)), set(range(c, d))
    return len(first & second), 60 - len(first | second)


def _disk(size, offset, length):
    touched = {i // size for i in range(offset, offset + length)}
    if not touched:
        return -1, 0, 0, 0
    start = min(touched)
    return start, len(touched), offset - start * size, (max(touched) + 1) * size - offset - length


def _chips(balance, price, valid, observed):
    enough = balance - price >= 0
    predictions = (valid and enough, valid and balance > price, valid or enough)
    return tuple(int(bool(p) == observed) for p in predictions)


def _place(cpu1, ram1, cpu2, ram2, cores, memory):
    machines = [(cpu1, ram1), (cpu2, ram2)]
    candidates = [(r - memory, c - cores, i) for i, (c, r) in enumerate(machines, 1)
                  if c >= cores and r >= memory]
    winner = min(candidates)[2] if candidates else 0
    if winner:
        cpu, ram = machines[winner - 1]
        machines[winner - 1] = cpu - cores, ram - memory
    return winner, *machines[0], *machines[1]


DAY1 = [
    lab(
        "lab-1-clock", "Rescue the midnight timetable", "C101.5", 15,
        theory="""
        ## Count in one unit

        A train leaves at 13:55. Ten minutes later, the minutes hand says 05. Where did the missing sixty go? They bought an hour.

        A clock with hands is a slightly awkward calculator. A line marked in minutes works beautifully. Multiplication uses * in C. So 2 hours and 7 minutes give 2 * 60 + 7 = 127 minutes. Division buys as many whole hours as possible, and the remainder gives the leftover minutes.

        Draw two dividers on that line at midnight and the next hour. Remember that the arrival may be several days away. Keep the same unit on both sides of every addition.
        """,
        prompt="""
        The station printer has three arithmetic bugs. Use Try input and run the starter with 23 55 10. Trace each line and exhibit a separate test for each bug before repairing it.

        Read departure hour (0–23), minute (0–59) and journey duration (0–4320 minutes). Every day has exactly 1440 minutes. A shuttle leaves at minutes 00, 15, 30 and 45 of every hour. You can catch one at your exact arrival.

        Print four integers on one line, separated by spaces. Give the number of midnights crossed, arrival hour, arrival minute and wait in minutes for a shuttle. Use ordinary integers without leading zeros.

        ```text
        23 55 10  →  1 0 5 10
        10 15 0   →  0 10 15 0
        ```

        After passing, add 1440 to a short journey. Predict which one output may change and check it.
        """,
        starter=r"""
        #include <stdio.h>

        int main(void) {
            int h, m, trip;
            if (scanf("%d %d %d", &h, &m, &trip) != 3) return 1;
            int total = h * 60 + m + trip;
            int days = trip / 1440;
            int hour = total / 60;
            int minute = total % 60;
            int wait = 15 - minute % 15;
            printf("%d %d %d %d\n", days, hour, minute, wait);
            return 0;
        }
        """,
        solution=r"""
        #include <stdio.h>

        int main(void) {
            int h, m, trip;
            if (scanf("%d %d %d", &h, &m, &trip) != 3) return 1;
            int total = h * 60 + m + trip;
            int days = total / 1440;
            int hour = (total % 1440) / 60;
            int minute = total % 60;
            int wait = (15 - minute % 15) % 15;
            printf("%d %d %d %d\n", days, hour, minute, wait);
            return 0;
        }
        """,
        cases=_cases(_clock, [
            ("Already at a shuttle", 10, 15, 0), ("Overnight, short trip", 23, 55, 10),
            ("One whole day", 0, 0, 1440), ("Three days", 23, 59, 4320),
            ("Exactly midnight", 21, 14, 166), ("Just missed it", 3, 45, 1),
            ("Hour carry", 8, 59, 12), ("One minute to go", 22, 2, 12),
            ("More than two midnights", 22, 30, 3021), ("Origin", 0, 0, 0),
        ]),
        hints=["Price the departure itself in minutes since midnight. Divide the total by the length of one day.",
               "The wait should be 0 through 14. When the subtraction gives 15, taking its remainder by 15 gives 0."],
        explain="""
        The trip alone cannot count midnight crossings. Compare a ten-minute trip starting at noon and at 23:55. Taking out full days also puts the hour back in range. The wait calculation folds 15 onto zero once every quarter hour. As a cross-check, recombine days, hours and minutes to recover the original total.
        """,
        repair=["Tiny clock", "A day consists of 12 ticks. Start at tick 10 and move 5. How many days and which tick?",
                "15 ticks from the origin buy one 12-tick day and leave tick 3."],
    ),
    lab(
        "lab-1-room", "The double-booked recording studio", "C101.4", 25,
        theory="""
        ## Count the spaces between marks

        Put seven ticks on a line, numbered 0 through 6. How many minutes are there? Six. The booking [1,4) takes the spaces starting at 1, 2 and 3. Its end is available for the next musician. That convention lets [1,4) and [4,6) meet without an argument.

        A minute belongs to both bookings if both have started and neither has finished. Try drawing a booking entirely inside another one, then interchange the musicians. Can you locate the shared region without deciding who arrived first?
        """,
        prompt="""
        Read four integers a b c d. Each pair describes a booking [a,b) or [c,d) in one 60-minute hour, with 0 ≤ a ≤ b ≤ 60 and 0 ≤ c ≤ d ≤ 60. An empty booking is legal.

        Print two space-separated integers, the number of minutes booked twice and the number completely free.

        ```text
        5 20 10 35  →  10 30
        0 15 15 60  →  0 0
        ```

        Start by drawing all six shapes you can think of, including identical, separated and nested intervals. Solve with a few integer variables. After passing, try reversing the two bookings. Why should the output be unchanged?
        """,
        starter=r"""
        #include <stdio.h>

        int main(void) {
            int a, b, c, d;
            if (scanf("%d %d %d %d", &a, &b, &c, &d) != 4) return 1;
            /* Where can both bookings be active? */
            return 0;
        }
        """,
        solution=r"""
        #include <stdio.h>

        int main(void) {
            int a, b, c, d;
            if (scanf("%d %d %d %d", &a, &b, &c, &d) != 4) return 1;
            int start = a;
            if (c > start) start = c;
            int end = b;
            if (d < end) end = d;
            int twice = end - start;
            if (twice < 0) twice = 0;
            int busy = (b - a) + (d - c) - twice;
            printf("%d %d\n", twice, 60 - busy);
            return 0;
        }
        """,
        cases=_cases(_bookings, [
            ("Crossing", 5, 20, 10, 35), ("Just touching", 0, 15, 15, 60),
            ("Reversed ordering", 10, 35, 5, 20), ("Both empty", 0, 0, 60, 60),
            ("Inside an hour", 21, 35, 0, 60), ("Separated", 20, 26, 2, 15),
            ("Identical", 14, 32, 14, 32), ("Empty inside", 0, 60, 3, 3),
            ("Equal left edges", 5, 10, 5, 21), ("Equal right edges", 10, 31, 21, 31),
            ("Single minute", 2, 11, 10, 30), ("Very busy", 0, 60, 0, 60),
        ]),
        hints=["The shared part starts at the later start and ends at the earlier end. How long is it if the end comes first?",
               "Adding the two durations counts the shared part twice. Remove one copy before computing free time."],
        explain="""
        Start with one endpoint as your candidate and replace it if the other wins. A negative proposed overlap means there is a gap. Using zero there makes the same formula work for all the drawings. One check on the bookkeeping is busy + twice = total duration sold.
        """,
        repair=["Colour six minutes", "Shade [0,4) in red and [2,5) in blue on [0,6). Which minute starts are purple? Which stay white?",
                "2 and 3 are purple. Only 5 stays white. Four red minutes plus three blue cover five different minutes."],
    ),
    lab(
        "lab-1-blocks", "Why did a two-byte read fetch two blocks?", "C101.5", 35,
        theory="""
        ## The cost of a boundary

        Our disk delivers whole blocks. With four bytes per block the addresses line up like this.

        ```text
        block          0        1         2
        address     0 1 2 3 | 4 5 6 7 | 8 9 10 11
        request           x | x
        ```

        A two-byte request starting at 3 touches two blocks. Starting at 4 it fits in one. Division gives the block number and remainder gives the position within that block. Think hard about which address actually belongs to the end of a request. The first address after it can be on a completely different block.
        """,
        prompt="""
        Read block size B (1–128), starting byte s (0–10000) and byte count n (0–10000). Addresses start at zero. The disk is long enough.

        On one line print four integers separated by spaces. Give the first block number, number of blocks fetched, unused bytes before the request in the first block and unused bytes after it in the last block. For zero bytes print -1 0 0 0. Use integer arithmetic only.

        ```text
        4 3 2    →  0 2 3 3
        8 17 7   →  2 1 1 0
        ```

        Write the program from a blank file. Include stdio.h, declare main and read three integers with scanf. Check whether unused bytes plus requested bytes always reconstruct the number of bytes fetched.
        """,
        starter="",
        solution=r"""
        #include <stdio.h>

        int main(void) {
            int size, start, count;
            if (scanf("%d %d %d", &size, &start, &count) != 3) return 1;
            if (count == 0) {
                printf("-1 0 0 0\n");
            } else {
                int last = start + count - 1;
                int first_block = start / size;
                int blocks = last / size - first_block + 1;
                int head = start % size;
                int tail = size - 1 - last % size;
                printf("%d %d %d %d\n", first_block, blocks, head, tail);
            }
            return 0;
        }
        """,
        cases=_cases(_disk, [
            ("Across the line", 4, 3, 2), ("Ends on the edge", 8, 17, 7),
            ("No bytes at origin", 8, 0, 0), ("No bytes elsewhere", 9, 137, 0),
            ("Single byte in middle", 16, 37, 1), ("Exactly one block", 16, 32, 16),
            ("One-byte blocks", 1, 47, 29), ("Odd block size", 7, 29, 52),
            ("Upper limits", 128, 10000, 10000), ("Aligned multiblock", 9, 81, 45),
            ("Last byte alone", 5, 39, 1), ("One byte too many", 4, 0, 5),
        ]),
        hints=["Write down the addresses of three bytes starting at 17. The last one is 19. Handle the empty request separately.",
               "Both the first and last blocks count. For the unused tail, subtract the position of the last byte from the largest position in its block."],
        explain="""
        When there is data, the last included address is start + count − 1. The difference of block numbers counts the boundaries crossed. You fetch one more block than that. Moving an entire request by one block should increment only the first output, a handy experiment for testing your formula.
        """,
        repair=["Pages in a book", "A page holds five lines, numbered from zero across the book. Which pages hold lines 9 and 10?",
                "Line 9 closes page 1. Line 10 opens page 2. Two adjacent lines can require two pages."],
    ),
    lab(
        "lab-1-chips", "Identify the mystery ticket reader", "C101.4", 30,
        theory="""
        ## Work backwards from a trace

        A technician mixed up three ticket readers. Each implements a different rule. Feed a reader a test record and observe one bit, 1 for admitted or 0 for refused. Can you identify the installed rule? A test where all three agree tells you almost nothing.

        In C, == asks whether two integers are equal. The answer is itself an integer, either 1 or 0. You can compare a prediction with an observation and print the result directly. Parentheses are cheap. Use them to show where the prediction ends.
        """,
        prompt="""
        Read four integers. Balance and price are each 0–100. A valid-ticket flag and the observed decision are both 0 or 1. The observation can be faulty.

        - Chip A accepts a valid ticket with balance at least the price.
        - Chip B requires a valid ticket and balance strictly greater than the price.
        - Chip C accepts a valid ticket OR a sufficient balance, including equality.

        Print three space-separated flags A B C. A 1 means that chip could have produced the observation. A 0 rules it out.

        ```text
        5 5 1 1  →  1 0 1
        0 3 1 0  →  1 1 0
        ```

        Now design the smallest set of test records that distinguishes all three readers, assuming reliable observations. Write the sequence of bits each would produce. Use Try input to check every row.
        """,
        starter=r"""
        #include <stdio.h>

        int main(void) {
            int money, price, ticket, observed;
            if (scanf("%d %d %d %d", &money, &price, &ticket, &observed) != 4) return 1;
            /* A previous engineer guessed these rules. Audit every prediction. */
            int a = ticket && money > price;
            int b = ticket || money > price;
            int c = ticket && money >= price;
            printf("%d %d %d\n", a, b, c);
            return 0;
        }
        """,
        solution=r"""
        #include <stdio.h>

        int main(void) {
            int money, price, ticket, observed;
            if (scanf("%d %d %d %d", &money, &price, &ticket, &observed) != 4) return 1;
            int a = ticket && money >= price;
            int b = ticket && money > price;
            int c = ticket || money >= price;
            printf("%d %d %d\n", a == observed, b == observed, c == observed);
            return 0;
        }
        """,
        cases=_cases(_chips, [
            (f"{money} credits, ticket {valid}, observed {seen}", money, 5, valid, seen)
            for money in (4, 5, 6) for valid in (0, 1) for seen in (0, 1)
        ] + [("Free ticket", 0, 0, 1, 0), ("Overpriced", 99, 100, 1, 0),
             ("Small purchase", 2, 1, 1, 1), ("Maximum", 100, 100, 0, 1)]),
        hints=["Try a refusal. The serviceable chips are the ones that also said zero.",
               "First design a test that separates A from B. A second test can separate the pair still tied."],
        explain="""
        Equality with the observed bit is the consistency test for each chip. A triple of zeros reports impossible evidence.

        One binary observation cannot identify one of three chips in every case. Two suffice. Use a valid ticket with exact funds and then an invalid ticket with surplus funds. The predicted sequences are 10 for A, 00 for B and 11 for C. A tiny deliberate experiment can beat a hundred routine checks.
        """,
        repair=["When zero is evidence", "Three sensors would respond 0, 1, 0. The recorded answer was 0. Which sensors are still possible?",
                "The first and third agree. The possibility flags are 1, 0, 1."],
    ),
    lab(
        "lab-1-rack", "Place a job without splitting it", "C101.4", 45,
        theory="""
        ## First qualify, then choose

        A rack advertises six free CPU slots and six free memory units. Splendid. Now suppose one machine owns all the CPU slots and the other owns all the memory. Where can a job requiring one of each possibly run?

        Give each machine a yes-or-no qualification. Only compare quality after qualification. A rule such as “least spare memory, then least spare CPU” works like a dictionary. The second item matters only when the first one ties. In C you can test a tie with == and combine tests using && and ||.

        Read six numbers with six %d conversions and six corresponding addresses. Use separate integers for the two machines. There is no need for a collection yet.
        """,
        prompt="""
        Start with an empty C file. Input is six integers, CPU and memory free on machine 1, CPU and memory free on machine 2, then the CPU and memory required by one job. Capacities are 0–100. Requirements are 1–100.

        Run the whole job on one machine. Among machines that fit both requirements, choose the one with least memory left over. On a tie choose the one with least CPU left over. Break a complete tie in favour of machine 1. If neither fits, select 0 and leave everything alone.

        Print the chosen ID and the four remaining capacities in their input order. Use five space-separated integers on one line.

        ```text
        8 4 3 8 3 4  →  1 5 0 3 8
        2 7 7 2 3 3  →  0 2 7 7 2
        ```

        Before running the checks, give a witness for every tie rule. Then change the order of the two machines in a test. Under what circumstances should the winning physical machine change?
        """,
        starter="",
        solution=r"""
        #include <stdio.h>

        int main(void) {
            int c1, m1, c2, m2, cpu, mem;
            if (scanf("%d %d %d %d %d %d", &c1, &m1, &c2, &m2, &cpu, &mem) != 6) return 1;
            int fits1 = c1 >= cpu && m1 >= mem;
            int fits2 = c2 >= cpu && m2 >= mem;
            int id = 0;
            if (fits1) id = 1;
            if (fits2 && (id == 0 || m2 < m1 || (m2 == m1 && c2 < c1))) {
                id = 2;
            }
            if (id == 1) {
                c1 = c1 - cpu;
                m1 = m1 - mem;
            }
            if (id == 2) {
                c2 = c2 - cpu;
                m2 = m2 - mem;
            }
            printf("%d %d %d %d %d\n", id, c1, m1, c2, m2);
            return 0;
        }
        """,
        cases=_cases(_place, [
            ("Memory beats CPU", 8, 4, 3, 8, 3, 4), ("Cannot combine", 2, 7, 7, 2, 3, 3),
            ("Only machine 2 fits", 0, 4, 4, 8, 4, 4), ("Only machine 1 fits", 8, 8, 1, 2, 2, 1),
            ("Exact tie", 7, 9, 7, 9, 4, 3), ("Spare CPU breaks tie", 5, 6, 4, 6, 2, 1),
            ("Reverse CPU tie", 4, 6, 5, 6, 2, 1), ("Empty rack", 0, 0, 0, 0, 1, 1),
            ("Exact second fit", 6, 5, 4, 5, 4, 5), ("Memory tie impossible", 2, 4, 2, 4, 1, 5),
            ("Scale", 100, 100, 99, 100, 100, 100), ("Second by memory", 4, 6, 9, 5, 4, 4),
        ]),
        hints=["Initialize a winner to 0. A qualifying first machine can take the lead. When should the second replace it?",
               "Subtracting the same request from each machine preserves their ordering. Compare original capacities. Update the winner only after selection."],
        explain="""
        Machine 1 retains every complete tie because the replacement test demands a strict improvement. After selection, charge the job once. Compare total free CPU and memory before and after. Both totals should drop by exactly the request on success and stay constant on refusal. Swapping machine labels changes the winning hardware only when both qualify and both rankings tie.
        """,
        repair=["Filter before ranking", "A job needs 3 CPU and 2 memory. Machines offer (2,2) and (4,6). Is an exact memory fit decisive?",
                "The first has too little CPU. Only the second qualifies. It ends with (1,4)."],
    ),
]


def _check_digit(code, received):
    digits = map(int, f"{code:04}")
    score = sum(w * d for w, d in zip([1, 3, 1, 3], digits))
    return -score % 10, int((score + received) % 10 == 0)


def _bill(used, free, size, rate):
    if size <= 0:
        return -1, -1
    units = len(range(free, used, size))
    return units, rate * units


def _packet(previous, current):
    steps = (current - previous) % 256
    if steps == 128:
        return 0, 128
    if steps > 128:
        return -1, 256 - steps
    return int(steps > 0), steps


def _calendar(year, month, day):
    try:
        valid = date(year, month, day)
    except ValueError:
        return int(isleap(year)), 0
    return int(isleap(year)), (valid - date(year, 1, 1)).days + 1


def _dispatch(*fields):
    jobs = [fields[:3], fields[3:]]
    options = []
    for order in ((0, 1), (1, 0)):
        clock = 0
        for i in order:
            release, duration, deadline = jobs[i]
            clock = max(clock, release)
            for _ in range(duration):
                clock += 1
            if clock > deadline:
                break
        else:
            options.append((clock, order[0] + 1))
    finish, first = min(options, default=(-1, 0))
    return first, finish


DAY2 = [
    lab(
        "lab-2-label", "Fit a check digit to a parcel", "C101.6", 20,
        theory="""
        ## Put a mistake on the scales

        A label carries four decimal digits plus a check digit. Multiplying alternate digits by three makes swapping adjacent unequal digits visible in many cases. A check digit helps catch a copying error. Anyone who knows the rule can make a valid label.

        Division discards trailing digits. Remainder selects the one now on the right. For 3726, the expression (3726 / 100) % 10 picks out 7.

        Our check digit makes the weighted sum a multiple of ten. A remainder of 7 needs 3 more. A remainder of 0 needs no more. C gives a negative or zero remainder when the left operand is negative. Keep your intermediate values nonnegative.
        """,
        prompt="""
        Implement both functions in the starter. No main or printing. Read code as exactly four digits a,b,c,d with implicit leading zeros. Its integer value is 0–9999. Compute a + 3b + c + 3d and return the single digit that brings the sum to a multiple of ten. The second function accepts a candidate digit (0–9) and returns 1 if it is correct, else 0. Reuse the first function.

        The driver reads code and candidate. It prints the correct digit and acceptance flag.

        ```text
        1234 8  →  8 1
        7 3     →  9 0
        ```

        Prove to yourself that every single replaced data digit is detected when the check digit stays fixed. Find a pair of different digits you can swap in adjacent positions without changing the result.
        """,
        starter="""
        int check_digit(int code) {
            return code % 10;
        }

        int matches(int code, int candidate) {
            return code == candidate;
        }
        """,
        solution="""
        int check_digit(int code) {
            int a = code / 1000;
            int b = code / 100 % 10;
            int c = code / 10 % 10;
            int d = code % 10;
            int sum = a + 3*b + c + 3*d;
            return (10 - sum % 10) % 10;
        }

        int matches(int code, int candidate) {
            return check_digit(code) == candidate;
        }
        """,
        harness=r"""
        #include <stdio.h>
        int main(void) {
            int code, digit;
            if (scanf("%d %d", &code, &digit) != 2) return 1;
            printf("%d %d\n", check_digit(code), matches(code, digit));
            return 0;
        }
        """,
        cases=_cases(_check_digit, [
            (f"Label {code:04}, offered {digit}", code, digit)
            for code, digit in [(1234, 8), (7, 3), (7, 9), (0, 0), (0, 3), (9999, 8),
                                (1000, 9), (100, 7), (10, 9), (1, 7), (1500, 4), (5100, 4),
                                (1032, 0), (8673, 5), (404, 6)]
        ]),
        hints=["Trace the labels 0001, 0010, 0100 and 1000. Which positions weigh three?",
               "Compute the remainder of the weighted sum. Subtract it from ten. Wrap the result back into the ten possible digits."],
        explain="""
        The digit function owns the arithmetic. The other function compares the result with the candidate. Changing one digit changes the sum by ±1 through ±9, possibly tripled. No such change is divisible by ten. An adjacent swap changes the sum by twice the digit difference, possibly with a sign change. A difference of five slips through. Try 1600 and 6100.
        """,
        repair=["Round to a multiple", "The scale reads 28. What digit brings it to a multiple of ten? What if the scale reads 30?",
                "2 for 28, 0 for 30. A check digit can never equal ten."],
    ),
    lab(
        "lab-2-invoice", "Audit the backup invoice", "C101.7", 20,
        theory="""
        ## A valid zero bill and a broken plan

        The first few bytes are free. After that a started block costs the price of a full block. Draw marks at the end of the free allowance and then every block width. One byte over the allowance buys exactly one block.

        A block size of zero makes the plan invalid. Check this before doing division, before doing remainder arithmetic and even before handing out a free backup. Return −1 for this error because ordinary prices and block counts are nonnegative. Passing an error code through arithmetic can accidentally turn an error into a plausible bill.
        """,
        prompt="""
        Repair two functions. The driver reads used bytes, free allowance, block size and rate per started billable block. Used and free are 0–10000. Size and rate are 0–100. The largest possible bill fits in the Linux grader's int.

        Return the block count from units and price from invoice. Use units in invoice. For invalid size, return −1 from both functions. A rate of zero is legal. Supply just the functions.

        ```text
        15 8 4 9  →  2 18
        0 8 0 0   →  -1 -1
        ```

        Find a tiny witness for each incorrect decision in the starter. Fix one problem at a time and check the witness again. A crash is a clue, never a required outcome of division by zero.
        """,
        starter="""
        int units(int used, int free_bytes, int size) {
            if (used <= free_bytes) return 0;
            return (used - free_bytes) / size + 1;
        }

        int invoice(int used, int free_bytes, int size, int rate) {
            return units(used, free_bytes, size) * rate;
        }
        """,
        solution="""
        int units(int used, int free_bytes, int size) {
            if (size == 0) return -1;
            if (used <= free_bytes) return 0;
            int billable = used - free_bytes;
            return billable / size + (billable % size != 0);
        }

        int invoice(int used, int free_bytes, int size, int rate) {
            int blocks = units(used, free_bytes, size);
            if (blocks < 0) return -1;
            return blocks * rate;
        }
        """,
        harness=r"""
        #include <stdio.h>
        int main(void) {
            int n, f, size, rate;
            if (scanf("%d%d%d%d", &n, &f, &size, &rate) != 4) return 1;
            printf("%d %d\n", units(n, f, size), invoice(n, f, size, rate));
            return 0;
        }
        """,
        cases=_cases(_bill, [
            ("Exact multiple", 12, 8, 4, 9), ("Partial last block", 15, 8, 4, 9),
            ("Free but invalid", 0, 8, 0, 0), ("Zero rate masks errors", 1, 0, 0, 0),
            ("Paid but invalid", 5, 3, 0, 17), ("One byte", 1, 0, 100, 7),
            ("All free", 120, 500, 32, 5), ("Exact allowance", 4, 4, 1, 9),
            ("Maximum bill", 10000, 0, 1, 100), ("Zero rate", 45, 10, 8, 0),
            ("Just over allowance", 300, 299, 25, 19), ("Large irregular", 9999, 33, 71, 8),
        ]),
        hints=["Ask about the plan before asking about this customer. Only divide when the plan is valid.",
               "The partial block adds one exactly when a remainder exists. Before pricing the count, ask if it carries an error."],
        explain="""
        Check size first, then the free allowance. The remainder comparison evaluates to 0 or 1, precisely the correction to whole-block division. The caller checks the error before multiplying. Otherwise an invalid plan at zero rate would appear to be a perfectly good free backup.
        """,
        repair=["One box too many", "A box fits four cables. How many boxes hold 8 cables? How many hold 9?",
                "Two boxes hold 8 exactly. A ninth cable starts a third box. Buy an extra box only for a nonzero remainder."],
    ),
    lab(
        "lab-2-packet", "Which packet came later?", "C101.6", 35,
        theory="""
        ## A ruler with its ends glued together

        The counter on a tiny sensor ticks 254, 255, 0, 1. Its printed value shrinks just as the next reading arrives. Arithmetic still works if we count steps around a circle.

        On a ring with eight positions, getting from 6 to 1 takes three forward steps. Going backwards takes five. Suppose you know the change was at most four steps. You can infer the direction except for a tie at four. An identical reading reports no movement under that assumption. If the sensor could make many laps, two printed numbers alone could never recover that history.

        In C take a remainder only after bringing the difference into a nonnegative range. Adding one complete turn leaves the destination unchanged.
        """,
        prompt="""
        Read two integers in 0–255, a previous label and a new label on a 256-position ring. Infer the shortest movement. Print direction and distance as two integers. Direction is 1 for forward, −1 for backward and 0 for a tie or no change. Distance is always the shortest nonnegative count of steps.

        ```text
        254 2   →  1 4
        7 135   →  0 128
        0 255   →  -1 1
        ```

        Write the entire program. Give the forward-distance calculation its own integer function. Call it again with the labels exchanged to check the other direction. Before submitting predict what swapping the input should do in every kind of tie.
        """,
        starter="",
        solution=r"""
        #include <stdio.h>

        int forward(int from, int to) {
            return (to - from + 256) % 256;
        }

        int main(void) {
            int old, now;
            if (scanf("%d%d", &old, &now) != 2) return 1;
            int ahead = forward(old, now);
            int behind = forward(now, old);
            int direction = 0;
            int distance = ahead;
            if (ahead < behind) direction = 1;
            if (behind < ahead) {
                direction = -1;
                distance = behind;
            }
            printf("%d %d\n", direction, distance);
            return 0;
        }
        """,
        cases=_cases(_packet, [
            (f"From {a} to {b}", a, b) for a, b in
            [(254, 2), (2, 254), (0, 255), (255, 0), (0, 0), (240, 240), (7, 135), (135, 7),
             (0, 127), (0, 129), (200, 71), (200, 73), (90, 10), (19, 21)]
        ]),
        hints=["Your forward function should return 1 from 255 to 0. Add a whole turn before taking the remainder.",
               "Equal distances can mean zero or half a turn. Preserve the computed distance in both cases."],
        explain="""
        Adding 256 puts every possible signed difference in [1,511]. Its remainder gives the forward distance. For distinct labels the two distances add up to 256. Reversing the arguments exchanges them. The shortest distance stays fixed and the direction changes sign, with zero remaining zero.
        """,
        repair=["Eight places", "Draw 0 through 7 clockwise. Find the shortest move from 1 to 7 and from 1 to 5.",
                "1 to 7 takes two steps backward. 1 to 5 takes four steps either way."],
    ),
    lab(
        "lab-2-calendar", "Teach a logger about February", "C101.7", 40,
        theory="""
        ## Count whole groups first

        A field logger stores the day of the year. On 1 March you need all of January, all of February and one day from March. A year with a leap day changes just one month's length. Give that rule its own function.

        For this lab, the complete-month totals before January through December in an ordinary year are given below. These are offsets from the start of the year.

        0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334.

        An alternative to a table is to use 30 days per previous month, add one for every previous 31-day month, then correct February. Each comparison returns 0 or 1. Draw the two methods for March and November and choose the one you can audit most easily.
        """,
        prompt="""
        Write int leap(int year) and int ordinal(int year, int month, int day). The driver reads year month day and prints the leap-year flag followed by the ordinal. The flag depends on the year alone. Return 0 from ordinal for an invalid date. Otherwise return the day of year, starting at 1.

        Years are 1600–2400. Months may be 0–13 and days 0–32. Legal months are 1–12. January, March, May, July, August, October and December have 31 days, February has 28 or 29, all other legal months have 30.

        A year divisible by 400 is leap. Other centuries are ordinary. Among remaining years, multiples of four are leap. Return 1 or 0 from leap and use it inside ordinal.

        ```text
        1900 2 29  →  0 0
        2000 3 1   →  1 61
        ```

        Show how each of your checks rules out a different invalid record. Then find two valid adjacent dates on opposite sides of June's end and verify that their ordinals differ by one.
        """,
        starter="",
        solution="""
        int leap(int year) {
            return year % 400 == 0 || (year % 4 == 0 && year % 100 != 0);
        }

        int long_month(int m) {
            return m == 1 || m == 3 || m == 5 || m == 7 || m == 8 || m == 10 || m == 12;
        }

        int ordinal(int year, int month, int day) {
            if (month < 1 || month > 12 || day < 1) return 0;
            int feb = 28 + leap(year);
            int length = 30 + long_month(month);
            if (month == 2) length = feb;
            if (day > length) return 0;

            int before = 30 * (month - 1);
            before = before + (month > 1) + (month > 3) + (month > 5);
            before = before + (month > 7) + (month > 8) + (month > 10);
            if (month > 2) before = before - 30 + feb;
            return before + day;
        }
        """,
        harness=r"""
        #include <stdio.h>
        int main(void) {
            int year, month, day;
            if (scanf("%d%d%d", &year, &month, &day) != 3) return 1;
            printf("%d %d\n", leap(year), ordinal(year, month, day));
            return 0;
        }
        """,
        cases=_cases(_calendar, [
            ("Century exception", 1900, 2, 29), ("Century exception's exception", 2000, 3, 1),
            ("Last day of leap year", 2024, 12, 31), ("Ordinary February", 2001, 2, 29),
            ("Leap day", 2024, 2, 29), ("April has 30 days", 1990, 4, 31),
            ("No month zero", 2002, 0, 30), ("No month thirteen", 2099, 13, 2),
            ("No day zero", 1997, 5, 0), ("Day too large", 1800, 7, 32),
            ("September has 30 days", 1850, 9, 31), ("January starts at 1", 2100, 1, 1),
        ] + [(f"Start of month {m}", 2023, m, 1) for m in range(2, 13)]),
        hints=["Reject invalid dates before summing anything. February has 28 + leap(year) days.",
               "Try pricing earlier months at 30 each. Every earlier 31-day month buys one extra day. Remove February's overcharge only if March has started."],
        explain="""
        The function long_month describes one month's length. The comparisons below count only the longer months already finished. December never comes before a legal month, so there are six possible extras. Correcting February in the same units leaves the exact number of preceding days. Adding day gives a one-based ordinal.
        """,
        repair=["A two-month planet", "Months A and B have 5 and 3 days. B gains one day in even years. What ordinal is B4 in years 7 and 8?",
                "B4 is invalid in year 7. In year 8 there are five complete days in A and four more in B, giving 9."],
    ),
    lab(
        "lab-2-dispatch", "Two deadlines, one processor", "C101.6", 45,
        theory="""
        ## Replay both possible futures

        A job can arrive while another is running. To start it you need both a free processor and the job itself. The later of those two times wins. Once a job starts here it runs to completion.

        There are only two orders. A helper can evaluate one order, then evaluate the other from the same starting state using exchanged arguments. For a fixed order, delaying a job cannot make any subsequent finish earlier. So the earliest legal start for each job gives that order its best chance.

        A negative finish time can carry the message “this order failed”. Don't accidentally award the race to −1.
        """,
        prompt="""
        Start from scratch. Read six integers, the release time, duration and deadline for job 1, then the same three for job 2. Release times and deadlines are 0–100. Durations are 1–100. The processor starts free at 0. Each job starts at or after release and must finish at or before its own deadline. It can be idle while waiting for the chosen first job.

        Pick a feasible order with the earliest final finish. Prefer job 1 first on a tie. Print the ID of the first job and the final finish time. If neither order works print 0 -1.

        ```text
        0 4 10  1 2 3   →  2 7
        0 3 3   0 2 2   →  0 -1
        ```

        Write one function to evaluate either order. Draw a time line for an example where deliberately waiting before doing any work is the only feasible choice. Explain why merely sorting the jobs by deadline can also fail.
        """,
        starter="",
        solution=r"""
        #include <stdio.h>

        int finish(int a, int work_a, int due_a, int b, int work_b, int due_b) {
            int time = a + work_a;
            if (time > due_a) return -1;
            if (time < b) time = b;
            time = time + work_b;
            if (time > due_b) return -1;
            return time;
        }

        int main(void) {
            int a, wa, da, b, wb, db;
            if (scanf("%d%d%d%d%d%d", &a, &wa, &da, &b, &wb, &db) != 6) return 1;
            int first = finish(a, wa, da, b, wb, db);
            int second = finish(b, wb, db, a, wa, da);
            if (first >= 0 && (second < 0 || first <= second)) {
                printf("1 %d\n", first);
            } else if (second >= 0) {
                printf("2 %d\n", second);
            } else {
                printf("0 -1\n");
            }
            return 0;
        }
        """,
        cases=_cases(_dispatch, [
            ("Forced idle", 0, 4, 10, 1, 2, 3), ("Cannot overlap", 0, 3, 3, 0, 2, 2),
            ("Tie at zero", 0, 1, 5, 0, 3, 5), ("Identical nonzero arrivals", 5, 1, 10, 5, 1, 10),
            ("Earliest deadline loses", 5, 1, 6, 0, 5, 8), ("Forced first", 3, 2, 5, 0, 6, 12),
            ("Second earliest finish", 8, 1, 20, 1, 3, 19), ("First earliest finish", 4, 2, 30, 7, 2, 30),
            ("Late at release", 7, 1, 7, 0, 3, 100), ("End of range", 99, 1, 100, 0, 99, 99),
            ("Both finish exactly", 1, 2, 3, 3, 1, 4), ("Miss by one", 0, 5, 5, 0, 6, 10),
        ]),
        hints=["Give each simulated order its own clock. Write two deadline checks inside the helper.",
               "Choose job 1 if its order succeeds and the other order either fails or has a finish at least as late."],
        explain="""
        Evaluating one order is enough to write the entire scheduling rule. In the first example, job 2 must start at 1. Starting job 1 immediately blocks it. For the opposite trap, try 5 1 6 and 0 5 8. Waiting for the earlier deadline wastes five usable ticks. Job 2 can occupy those ticks and still leave job 1 punctual.
        """,
        repair=["When can it start?", "The processor becomes free at tick 5. A job arrives at 7 and takes 3 ticks. Can it finish by 10? What if the processor stays busy until 8?",
                "The first finish is 7 + 3 = 10, exactly on time. Starting at 8 gives 11 and misses."],
    ),
]


def _stream(model, rows):
    for title, values in rows:
        text = _line(values) if values else ""
        yield title, text, model(values)
    mixed = rows[0][1]
    yield "Mixed whitespace, final token at EOF", "\t\n".join(map(str, mixed)), model(mixed)
    yield "Only whitespace", "   \n\t", model([])


def _fan(values):
    # A reading inherits the latest decisive sample, or the initial off state.
    states = [0]
    for index in range(len(values)):
        last = next((v for v in reversed(values[:index+1]) if v >= 80 or v <= 65), 0)
        states.append(int(last >= 80))
    return _line([sum(a != b for a, b in zip(states, states[1:])), sum(states), states[-1]])


def _runs(values):
    return "".join(_line([key, len(list(group))]) for key, group in groupby(values))


def _bucket(events):
    # Model a refill one token at a time, before the request.
    tokens = 10
    refusals = 0
    transcript = []
    for elapsed, cost in events:
        for _ in range(elapsed):
            tokens = min(tokens + 2, 10)
        spend = min(cost, tokens)
        if spend == cost:
            tokens -= spend
        else:
            refusals += 1
        transcript.append(_line([tokens, refusals]))
    return "".join(transcript)


def _bucket_cases():
    for name, events in [
        ("Empty log", []), ("First request drains", [(0, 10)]),
        ("Same tick", [(0, 7), (0, 4), (0, 3)]),
        ("Cap before spending", [(5, 8), (0, 3)]),
        ("Refill despite refusal", [(0, 9), (1, 4), (0, 3)]),
        ("Long idle gap", [(0, 10), (100, 10)]),
        ("No overdraft", [(0, 11), (0, 10), (0, 1)]),
        ("Zero-cost after depletion", [(0, 10), (0, 0), (1, 2)]),
        ("Oversized after refill", [(0, 5), (4, 15), (0, 10)]),
        ("Repeated exact refill", [(0, 10)] + [(1, 2)] * 30),
        ("Mixed traffic", [((i * 17) % 5, (i * 7) % 16) for i in range(100)]),
    ]:
        yield name, "".join(_line(e) for e in events), _bucket(events)
    yield "Pairs across whitespace", "  0\n9  1\t4\n0 3", _bucket([(0, 9), (1, 4), (0, 3)])


def _window(values):
    if len(values) < 3:
        return "0 0\n"
    totals = [sum(values[i:i+3]) for i in range(len(values) - 2)]
    highest = max(totals)
    return _line([totals.index(highest) + 1, highest])


def _rise(values):
    # Check every valid earlier/later pair. Minimise (-rise, first, last).
    candidates = [(-(b-a), i+1, j+1) for i, a in enumerate(values)
                  for j, b in enumerate(values) if j > i and b > a]
    cost, start, end = min(candidates, default=(0, 0, 0))
    return _line([start, end, -cost])


DAY3 = [
    lab(
        "lab-3-fan", "Stop the fan from chattering", "C101.8", 20,
        theory="""
        ## An output with a memory

        A chip warms to 80 degrees, starts its fan and cools to 79. If the fan immediately stops, the chip may warm up and repeat the whole performance. You can quiet this machine by giving it different thresholds for starting and stopping. Engineers call this hysteresis.

        In the middle region the temperature alone cannot answer whether the fan should run. The old state supplies the missing bit. Draw two circles for off and on. For each of the three temperature regions, add an arrow from each circle. An arrow that returns to its own circle takes time but causes no switch.
        """,
        prompt="""
        Repair the controller. Read 0–100 integer samples from 0 to 120 until EOF. Start off. At or above 80 turn on. At or below 65 turn off. Between the thresholds keep the previous state.

        Print three space-separated integers on one line. Give the total number of state changes in either direction, the number of samples ending with the fan on, and its final state (0 off or 1 on). Empty input gives 0 0 0.

        ```text
        79 80 79 81 65 70  →  2 3 0
        ```

        Find two histories with the same final temperature and different final states. Then find a history on which the starter chooses the correct state after every sample but still counts changes incorrectly.
        """,
        starter=r"""
        #include <stdio.h>

        int main(void) {
            int t, on = 0, changes = 0, running = 0;
            while (scanf("%d", &t) == 1) {
                on = t >= 80;
                if (on) changes = changes + 1;
                running = running + on;
            }
            printf("%d %d %d\n", changes, running, on);
            return 0;
        }
        """,
        solution=r"""
        #include <stdio.h>

        int main(void) {
            int t, on = 0, changes = 0, running = 0;
            while (scanf("%d", &t) == 1) {
                int previous = on;
                if (t >= 80) on = 1;
                if (t <= 65) on = 0;
                changes = changes + (on != previous);
                running = running + on;
            }
            printf("%d %d %d\n", changes, running, on);
            return 0;
        }
        """,
        cases=_stream(_fan, [
            ("Across both thresholds", [79, 80, 79, 81, 65, 70]),
            ("Cold start", []), ("Stay warm", [80, 79, 66]), ("Never hot", [65, 66, 79]),
            ("Stuck hot", [89] * 4), ("Count both edges", [80, 65]),
            ("Matching endpoints", [80, 80, 65, 65, 80]), ("Switch every sample", [120, 0] * 50),
            ("Long memory", [80] + [77] * 99), ("Cold again", [80, 70, 65, 70]),
        ]),
        hints=["Which assignment should execute in the middle region? Try leaving the state completely alone there.",
               "Save one copy of the old state before the decision. Compare old with new for switches. Add the new state for running samples."],
        explain="""
        Samples 70 and 80 70 end at the same temperature with different fan states. Two readings of 90 produce one switch and two running samples. Counting a transition requires both ends of the arrow. The last sample in a stream needs no special treatment because each sample pays for its own transition.
        """,
        repair=["A sticky lamp", "Press ON twice, touch neither switch, then press OFF. Starting dark, how many actions end in light? How many change the lamp?",
                "Three actions end in light. Only the first and last change it, for two changes."],
    ),
    lab(
        "lab-3-runs", "Compress the sensor wire", "C101.8", 35,
        theory="""
        ## When can you print?

        A sensor often sends the same value many times. If it sends 4, 4, 4, 1, you could write a pair recording three fours. Could you safely print the length after the third reading? Only once the next reading arrives, or the input ends.

        Call each uninterrupted stretch of equal values a run. At the top of your loop every completed run should already have a line of output. One run might still be growing. Store its value and length. Length zero means there is no open run, so you never need to reserve an input value as a special marker.
        """,
        prompt="""
        Write a complete program. The input holds 0–100 integers between −100 and 100 separated by whitespace. Replace each maximal run with one line containing the value and its length, separated by a space. Keep the original order. Empty input produces no output.

        ```text
        input
        0 0 -1 -1 -1 0

        output
        0 2
        -1 3
        0 1
        ```

        Use a fixed number of variables regardless of stream length. Test by expanding the pairs on paper. Then split one input in half. When can you simply concatenate the two compressed outputs? What repair is needed in the remaining case?
        """,
        starter="",
        solution=r"""
        #include <stdio.h>

        int main(void) {
            int value, current = 0, count = 0;
            while (scanf("%d", &value) == 1) {
                if (count > 0 && value != current) {
                    printf("%d %d\n", current, count);
                    count = 0;
                }
                current = value;
                count = count + 1;
            }
            if (count > 0) printf("%d %d\n", current, count);
            return 0;
        }
        """,
        cases=_stream(_runs, [
            ("Zero on both ends", [0, 0, -1, -1, -1, 0]),
            ("No run", []), ("Single zero", [0]), ("A negative first", [-1]),
            ("One long run", [100] * 100), ("Every sample changes", [1, -1] * 50),
            ("Final run matters", [3, 4, 4]), ("Return to first", [10, 3, 10]),
            ("Full range", [-100, -100, 0, 1, 100, 100, 0]),
            ("Each length different", [i for i in range(8) for _ in range(i + 1)]),
        ]),
        hints=["Imagine doing the job with two scraps of paper. When the incoming value differs, write the old pair before overwriting either scrap.",
               "Every sample contributes one to an open run. After the last successful read there may be a pair still waiting to be printed."],
        explain="""
        The unequal sample closes the previous run and becomes the first member of the next one. End of input closes the final run without supplying a new member. Splitting the input requires merging the two boundary runs if both exist and their values match. Add the lengths and keep one value. Every other run survives untouched.
        """,
        repair=["Print on change", "In 9 9 2 2, when can you emit the first pair? What closes the second?",
                "The first 2 proves the run of nines has length two. End of input closes the twos."],
    ),
    lab(
        "lab-3-bucket", "Build a burst limiter", "C101.8", 35,
        theory="""
        ## Bank a little unused capacity

        A service wants to handle short bursts without letting a long quiet spell buy unlimited work. Give it a bucket of tokens, a refill rate and a hard upper limit. Each request pays its cost in tokens. Time can accumulate credit only up to the limit.

        An event contains two integers. Read them together. In a loop guarded by scanf returning 2, one successful lap means one complete event. Here the first number measures time since the preceding event. You don't need to keep an absolute clock.

        Draw three columns, before refill, after refill and after spending. A refused request consumed time just like an accepted one.
        """,
        prompt="""
        Start with ten tokens. Read up to 100 pairs of elapsed ticks (0–100) and cost (0–15) until EOF. Refill two tokens per elapsed tick, stopping at ten. Then spend the full cost if possible. On refusal preserve the refilled balance and count one refusal. A zero cost succeeds.

        Print the remaining tokens and cumulative refusals on one line after every pair. Empty input prints nothing. Implement refill as a separate function so you can explain its input and output bounds.

        ```text
        input
        0 9
        1 4
        0 3

        output
        1 0
        3 1
        0 1
        ```

        Invent a case detecting a limiter that applies the cap after charging. Explain how much traffic you can admit instantly after a day of inactivity.
        """,
        starter=r"""
        #include <stdio.h>

        /* Write refill above main. */
        int main(void) {
            int elapsed, cost;
            while (scanf("%d %d", &elapsed, &cost) == 2) {
                /* Process exactly one pair. */
            }
            return 0;
        }
        """,
        solution=r"""
        #include <stdio.h>

        int refill(int tokens, int elapsed) {
            int proposed = tokens + elapsed * 2;
            if (proposed > 10) return 10;
            return proposed;
        }

        int main(void) {
            int elapsed, cost, tokens = 10, refused = 0;
            while (scanf("%d %d", &elapsed, &cost) == 2) {
                tokens = refill(tokens, elapsed);
                if (cost <= tokens) {
                    tokens = tokens - cost;
                } else {
                    refused = refused + 1;
                }
                printf("%d %d\n", tokens, refused);
            }
            return 0;
        }
        """,
        cases=_bucket_cases(),
        hints=["Keep the balance outside the loop. The function returns the credit available for this request.",
               "Update the balance with the refill unconditionally. Now a refusal changes only the tally. Print after either outcome."],
        explain="""
        An idle full bucket followed by five ticks and a cost of eight leaves two tokens. Capping only after spending would count unused space that never existed. The largest instantaneous burst after any idle period costs ten tokens in total. Zero-cost requests explain why a bound on cost alone gives no bound on the number of requests.
        """,
        repair=["Collect before spending", "Start at two tokens. One tick passes and a job costs five. A second job arrives immediately and costs four. What happens?",
                "The refill gives four. The first job is refused, preserving all four. The second uses exactly four."],
    ),
    lab(
        "lab-3-window", "Find the hottest three ticks", "C101.8", 40,
        theory="""
        ## Three measurements, two memories

        A single spike may disappear before anyone can react. A sustained rise is a different story. We want to examine every group of three consecutive measurements. Neighbouring groups overlap.

        ```text
        readings   7  2  9  1  6
        first      └─────┘
        second        └─────┘
        third            └─────┘
        ```

        When a new value arrives you need only the previous two. After examining this triple, slide your memory along. Trace the order of those assignments. Writing both variables from the freshest sample is a fine way to invent a reading.

        A sum can be negative. Keep track of whether any complete triple has appeared before comparing with your running record.
        """,
        prompt="""
        Read 0–100 signed readings in [−100,100] until EOF. Positions start at one. Find the consecutive triple with largest sum. Prefer the earliest start in a tie. Print its starting position and sum, separated by one space. Fewer than three readings give 0 0.

        ```text
        7 2 9 1 6  →  1 18
        -8 -2 -4 -1  →  2 -7
        ```

        Write a complete single-pass program with a fixed number of integer variables. Test a tie between overlapping triples. Try adding the same small constant to every reading while staying within the bounds. Which answer should remain fixed?
        """,
        starter="",
        solution=r"""
        #include <stdio.h>

        int main(void) {
            int a = 0, b = 0, x, position = 0;
            int first = 0, best = 0;
            while (scanf("%d", &x) == 1) {
                position = position + 1;
                if (position >= 3) {
                    int total = a + b + x;
                    if (first == 0 || total > best) {
                        first = position - 2;
                        best = total;
                    }
                }
                a = b;
                b = x;
            }
            printf("%d %d\n", first, best);
            return 0;
        }
        """,
        cases=_stream(_window, [
            ("Overlapping triples", [7, 2, 9, 1, 6]), ("Negative answers", [-8, -2, -4, -1]),
            ("None", []), ("Only one", [90]), ("Almost", [1, 2]), ("Genuine zero", [3, -1, -2]),
            ("At the end", [-5, -5, -5, -5, 1]), ("Earliest tie", [10, 1, 0, 10]),
            ("Every triple ties", [0] * 100), ("All losses", [-100] * 3),
            ("Left shift matters", [1, 8, 1, 7, 4]), ("Long trace", [i * 37 % 201 - 100 for i in range(100)]),
        ]),
        hints=["Number the newest sample i. A complete triple ends at i only when i reaches 3. Where did that triple begin?",
               "Reserve start 0 to mean no completed triple. Accept the first complete sum even if it is negative. Thereafter only replace a record on strict improvement."],
        explain="""
        Before each read, a and b store the two preceding measurements whenever both exist. The position test prevents the initial placeholders entering an answer. A larger sum replaces the record. Leaving equal sums alone retains the earliest start. Adding k to every input adds 3k to every complete triple, so the ranking stays fixed.
        """,
        repair=["Slide once", "Label readings 5, 1, 4, 3. When 3 arrives, which two old readings does it join? Which start wins?",
                "It joins 1 and 4. The sums are 10 and 8, so start 1 wins."],
    ),
    lab(
        "lab-3-rise", "Catch the largest rise in one pass", "C101.8", 45,
        theory="""
        ## Too many pairs, just enough memory

        A battery monitor records signed readings. An engineer asks how far the reading ever climbed from an earlier sample to a later one. The global maximum might arrive before the minimum. A pair chosen in the wrong time order describes an impossible climb.

        Try enumerating every legal pair for five samples. Group your pairs by their ending position. Within one group the right end is fixed. Which single earlier value makes the difference as large as possible? What must you remember if the same value occurred twice?

        Give yourself a second challenge. Explain why your reasoning still works if tomorrow's file is too large to fit into memory, assuming positions and differences fit in your integer types.
        """,
        prompt="""
        Read 0–100 integers between −100 and 100 until EOF. Positions start at one. Choose positions i earlier than j to maximise reading at j minus reading at i. A rise must be strictly positive. Among equal best rises choose the smallest i, then the smallest j.

        Print i, j and the rise on one line. If no positive rise exists print 0 0 0.

        ```text
        10 2 8 1 7  →  2 3 6
        9 7 7 2     →  0 0 0
        ```

        Start from a blank file. Read once, storing a fixed number of integers. First check your answer against the complete pair list for five samples. Then design a trace that would fail if you replaced the earliest equal minimum.
        """,
        starter="",
        solution=r"""
        #include <stdio.h>

        int main(void) {
            int x, position = 0, low = 0, low_at = 0;
            int best = 0, start = 0, end = 0;
            while (scanf("%d", &x) == 1) {
                position = position + 1;
                if (low_at != 0 && x - low > best) {
                    best = x - low;
                    start = low_at;
                    end = position;
                }
                if (low_at == 0 || x < low) {
                    low = x;
                    low_at = position;
                }
            }
            printf("%d %d %d\n", start, end, best);
            return 0;
        }
        """,
        cases=_stream(_rise, [
            ("Two equally good climbs", [10, 2, 8, 1, 7]), ("Only declines", [9, 7, 7, 2]),
            ("Nothing", []), ("One high reading", [100]), ("Same value", [7] * 100),
            ("Maximum before minimum", [100, -100, -99]), ("Earliest low", [3, 1, 1, 4]),
            ("Earliest high", [3, 1, 4, 4]), ("Last sample wins", [-100, 0, -1, 100]),
            ("All negative", [-40, -60, -55]), ("No adjacent shortcut", [2, 4, 7, 5, 11]),
            ("Long trace", [(83 * i + 13) % 201 - 100 for i in range(100)]),
        ]),
        hints=["For each ending sample the best possible start is the earliest occurrence of the smallest earlier value. Store both its position and value.",
               "Evaluate a climb before admitting the current value as a future low. Replace the low only when strictly smaller, and the best rise only when strictly larger."],
        explain="""
        At each possible end, subtract the least earlier value. Every other earlier sample gives an equal or smaller difference. The index of the running minimum can only stay fixed or move forward. This makes the first maximum rise the one with earliest start and then earliest end, provided equal minima keep their original positions.

        The input 1 1 4 distinguishes replacing equal minima. You should report 1 3 3. The work grows by one small update per reading. At no point do you store the whole trace.
        """,
        repair=["One finish line", "All candidate climbs end at 8. The earlier readings are 5, 3, 3 and 6. Which start wins at this end?",
                "The earliest 3, at position 2, gives the maximum climb of five and wins the tie."],
    ),
]

LABS = {1: DAY1, 2: DAY2, 3: DAY3}
