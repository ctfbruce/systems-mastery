"""Days 1–4. Every scored program has an independent expected transcript."""

from textwrap import dedent


def clean(text):
    return dedent(text).strip()


def recall(question, choices, answer, explain):
    return dict(question=question, choices=choices, answer=answer, explain=explain)


def task(slug, title, skill, block, minutes, *, theory, prompt, hints, explain, **exercise):
    kind = "quiz" if "choices" in exercise else "code"
    if kind == "code":
        for field in ("starter", "solution", "harness"):
            source = clean(exercise.get(field, ""))
            exercise[field] = source + "\n" if source else ""
    return dict(id=slug, title=title, skill=f"C101.{skill}", block=block, minutes=minutes,
                kind=kind, theory=clean(theory), prompt=clean(prompt), hints=hints,
                explain=clean(explain), **exercise)


def inputs(rows):
    """Each row names one behaviour and the integers on standard input."""
    return [(label, " ".join(map(str, args)) + "\n", str(expected) + "\n")
            for label, args, expected in rows]


# Test the decision independently of main. The labels make failures actionable.
BOUNDARIES = [
    ("Whole group fits", (20, 30, 100)),
    ("Only part would fit", (70, 40, 100)),
    ("Exactly full", (74, 26, 100)),
    ("Exactly empty", (17, -17, 100)),
    ("One below zero", (17, -18, 100)),
    ("One above capacity", (99, 2, 100)),
    ("Departure from full", (100, -1, 100)),
    ("Still full", (100, 0, 100)),
    ("Still empty", (0, 0, 100)),
    ("Small venue fills", (0, 1, 1)),
    ("Small venue rejects", (1, 1, 1)),
    ("Small venue empties", (1, -1, 1)),
    ("Pass the actual capacity", (16, 2, 17)),
    ("Nonzero lower boundary", (25, -24, 25)),
    ("Very large party", (0, 100, 3)),
    ("Too many leaving", (2, -100, 3)),
]


def fits(count, delta, limit):
    # Test headroom and available occupants separately from the C proposal rule.
    return delta <= limit - count if delta >= 0 else -delta <= count


DAY1 = dict(
    day=1,
    title="The stadium opens",
    goal="Build a scoreboard that admits a whole group or leaves the count untouched.",
    tasks=[
        task(
            "first-score", "Light up the board", 1, 1, 25,
            theory=r"""
            ## A number in a sentence

            Imagine the stadium has just opened. The sign needs one fact from your program. How many seats are occupied? Let's practise with a smaller sign first.

            ```c
            #include <stdio.h>

            int main(void) {
                int gate = 3;
                printf("Gate %d\n", gate);
                return 0;
            }
            ```

            Read this from the middle out. `int gate = 3;` creates a named integer and gives it an initial value. `printf` writes to standard output, the stream the checker reads. The `%d` in the quoted text is a slot for an `int`. The `\n` ends the line. Keep both characters inside the quotes.

            The braces enclose the body of `main`, where your program starts. `void` here means it takes no arguments. `return 0;` reports success to the caller. It prints nothing. The first line brings in the declaration of `printf` so the compiler can check your call.

            The text between `/*` and `*/` in the starter is a comment. Replace the entire comment with your statements. End each one with a semicolon. Anything you leave inside those markers is invisible to the compiler.

            ## From source to a running program

            A compiler translates the text you write into an executable. The checker handles that step. You can also open a terminal in the folder containing your `main.c` and do it yourself.

            ```text
            cc -std=c17 -Wall -Wextra -Wpedantic -Werror main.c -o score
            ./score
            ```

            The first command selects C17, treats warnings as errors and names the executable `score`. The second runs it from the current directory. Changing the source requires a new compile.
            """,
            prompt=r"""
            Complete the starter so it prints exactly one line.

            ```text
            Occupied seats = 0
            ```

            Create an integer named `occupied` and print its value with `%d`. Before submitting, predict what changing the initializer to 17 would do. Try it, then put it back. The check sees your output. The variable and the experiment are your own code review.
            """,
            starter=r"""
            #include <stdio.h>

            int main(void) {
                /* Put your two statements here. */
                return 0;
            }
            """,
            solution=r"""
            #include <stdio.h>

            int main(void) {
                int occupied = 0;
                printf("Occupied seats = %d\n", occupied);
                return 0;
            }
            """,
            cases=[("Empty stadium", "", "Occupied seats = 0\n")],
            hints=[
                "Copy the shape of the gate example. Rename the variable everywhere you use it.",
                r'The first argument to printf should be "Occupied seats = %d\n". Add a comma and the integer variable before closing the call.'
            ],
            explain=r"""
            The variable holds the number. The format string describes its appearance. Connecting the two lets you change the number without editing the sign. If you printed a literal zero, replace it with `%d` and pass `occupied` as the second argument. A checker seeing a single output cannot tell those programs apart yet.
            """,
        ),
        task(
            "first-diagnostic", "The compiler is pointing where?", 2, 1, 20,
            theory=r"""
            ## Read the first complaint first

            A semicolon ends a statement. Parentheses group a calculation or enclose a function's arguments. Braces group statements. These jobs are different.

            ```c
            int free_seats = 100 - 35;
            printf("%d\n", free_seats);
            ```

            Suppose the semicolon after `35` disappears. The compiler might point at `printf` because that is where it first discovers the previous statement cannot continue. Look a few characters back. A pile of complaints can come from one missing token.

            A second sort of mistake survives compilation. `100 + 35` is legal arithmetic. It's a strange answer to the question of how many seats remain after 35 people enter.
            """,
            prompt=r"""
            Run the starter unchanged. Find the first syntax error and repair it. Run again. There is also a mistake in the calculation. The stadium holds 100 and 35 seats are occupied. Print the number of free seats as one integer on a line. Keep the two named variables in the computation.

            Finish by explaining why the compiler could catch one mistake while the example caught the other.
            """,
            starter=r"""
            #include <stdio.h>

            int main(void) {
                int capacity = 100;
                int occupied = 35;
                int free_seats = capacity + occupied;
                printf("%d\n", free_seats;
                return 0;
            }
            """,
            solution=r"""
            #include <stdio.h>

            int main(void) {
                int capacity = 100;
                int occupied = 35;
                int free_seats = capacity - occupied;
                printf("%d\n", free_seats);
                return 0;
            }
            """,
            cases=[("Available seats", "", "65\n")],
            hints=[
                "Pair every opening parenthesis with a closing one. What did the compiler encounter while still reading the arguments?",
                "An arrival uses seats. If occupancy rises by one, free space should fall by one."
            ],
            explain=r"""
            The semicolon arrived while the call was still open. Add `)` before it. With a syntactically valid program you can now test the rule `free + occupied == capacity`. Getting 135 free seats violates it. Subtraction gives 65, and the two parts add back to 100.
            """,
        ),
        task(
            "two-counts", "Try a change without committing it", 3, 1, 30,
            theory=r"""
            ## Make time visible

            A tour guide asks to bring in 12 people. Before saying yes, you need to know how full the stadium would be. Give that possible future its own variable.

            ```text
            current     94 ──────────────── 94
                            + 12
            proposed                      106
            ```

            In C, `int proposed = current + change;` evaluates the right side and stores the answer in a new object. Writing `current = current + change;` overwrites the old count immediately. The single equals sign is an assignment. It means “store this value here.”

            ## Your program now reads numbers

            The checker will supply two decimal integers, for example `94 12`. The starter handles this using `scanf`. Each `%d` asks for one integer. `&current` supplies the location in which to write that number. We'll draw those locations when we get to pointers. A successful pair of conversions returns 2. The operator `!=` means “is different from”. If the read gives any other result, the `if` block exits with status 1 before using missing data.

            A departure is a negative change. With `94 -12`, adding the change gives 82. This one rule handles arrivals and departures.

            ## Print two numbers together

            ```c
            int gate = 3;
            int row = 8;
            printf("%d %d\n", gate, row);
            ```

            This prints `3 8`. The first slot gets the first integer after the format string. The second slot gets the next integer. The space between the slots is printed too. Notice how `scanf` needs a destination like `&gate` to write into, while `printf` needs the value `gate` to display.
            """,
            prompt=r"""
            Input consists of `current` from 0 through 100 and `change` from −100 through 100. Print two space-separated integers on one line, the original count and the proposed count. Show the raw proposal even if it is impossible. We will decide whether to accept it in the next block.

            ```text
            Input      94 12
            Output     94 106
            ```

            Predict the output for `0 -1` and `100 0` on paper before running.
            """,
            starter=r"""
            #include <stdio.h>

            int main(void) {
                int current;
                int change;
                if (scanf("%d %d", &current, &change) != 2) {
                    return 1;
                }
                /* Keep current intact. Compute the proposal and print both. */
                return 0;
            }
            """,
            solution=r"""
            #include <stdio.h>

            int main(void) {
                int current;
                int change;
                if (scanf("%d %d", &current, &change) != 2) {
                    return 1;
                }
                int proposed = current + change;
                printf("%d %d\n", current, proposed);
                return 0;
            }
            """,
            cases=inputs([
                ("Over the limit", (94, 12), "94 106"),
                ("Below zero", (0, -1), "0 -1"),
                ("No change", (100, 0), "100 100"),
                ("Arrival", (15, 9), "15 24"),
                ("Departure", (82, -45), "82 37"),
                ("Largest proposal", (100, 100), "100 200"),
                ("Smallest proposal", (0, -100), "0 -100"),
            ]),
            hints=[
                "Use a third integer. Add the two inputs, even if the second one is negative.",
                r'Two %d slots in "%d %d\n" need two integer arguments after the format string. Put the original value first.'
            ],
            explain=r"""
            The single calculation `current + change` does all the arithmetic we need. Look at `0 -1`. The original value survives alongside a proposal of −1. Having both values available will make rejection delightfully uneventful.
            """,
        ),
        task(
            "whole-parties", "No splitting the school trip", 4, 2, 15,
            theory=r"""
            ## A decision with consequences

            Capacity is 100. A party comes as a whole group. We either let everybody in or leave everybody outside. Apply the same rule to departures. Asking 40 people to leave when only 12 are present is a rejected request.

            ```text
            old count + change = proposal
                                ├─ within [0, 100] → use proposal
                                └─ outside         → keep old count, count a rejection
            ```

            Both endpoints count as inside. A zero change is legal. Sketch columns for the old count, change, proposal, accepted count and cumulative refusals. Always start the next row from the last accepted count.
            """,
            prompt="Start at zero. Work through +70, +40 and −20. Think about the forty unhappy people outside the gate.",
            question="Which three counts appear on the board, and how many requests were refused?",
            choices=[
                "70, 100, 80 with one refusal",
                "70, 70, 50 with one refusal",
                "70, 110, 90 with no refusals",
                "70, 70, 70 with two refusals",
            ],
            answer=1,
            hints=[
                "Only 30 seats remain after the first party. How many members of the second party may enter?",
                "If a party is turned away, carry the previous count to the next row."
            ],
            explain=r"""
            ```text
            old     change     proposed     accepted     refusals
              0       +70          70           70           0
             70       +40         110           70           1
             70       −20          50           50           1
            ```

            Stopping at 100 would let 30 of the 40 in, violating the agreement. A value can be within the allowed range and still be the wrong value. Keep this case for testing your program.
            """,
        ),
        task(
            "admit-one", "Teach the gate to say no", 4, 2, 35,
            theory=r"""
            ## One branch, two ways to fail

            The test in an `if` chooses which block runs. A zero condition is false. A nonzero one is true. Comparisons like `x < 0` or `x >= 10` produce 1 when true and 0 otherwise.

            ```c
            if (temperature < 0 || temperature > 8) {
                alarms = alarms + 1;
            } else {
                last_safe = temperature;
            }
            ```

            The operator `||` means “or”. Either violation raises the alarm. Its companion `&&` means “and”. The safe condition is `temperature >= 0 && temperature <= 8`. Writing `0 <= temperature <= 8` in C compares the result of the first comparison, a zero or one, with 8. That test always succeeds.

            Choose whether to describe the accepted case first or the rejected case first. Read your code aloud. Which branch owns the only write to the count?
            """,
            prompt=r"""
            Read one pair `current change` with the same bounds as before. Accept the whole change if the resulting count lies between 0 and 100 inclusive. Otherwise keep the old count. Print the resulting count followed by a space and a rejection flag, 1 for refused or 0 for accepted.

            ```text
            Input      70 40
            Output     70 1

            Input      70 30
            Output     100 0
            ```

            Each case starts a fresh program. Include a check in your thinking for a zero change and a departure from an empty stadium.
            """,
            starter=r"""
            #include <stdio.h>

            int main(void) {
                int current;
                int change;
                if (scanf("%d %d", &current, &change) != 2) {
                    return 1;
                }
                /* Save the proposal. Choose what to update. Print the result. */
                return 0;
            }
            """,
            solution=r"""
            #include <stdio.h>

            int main(void) {
                int current;
                int change;
                if (scanf("%d %d", &current, &change) != 2) {
                    return 1;
                }
                int proposed = current + change;
                int rejected = 0;
                if (proposed < 0 || proposed > 100) {
                    rejected = 1;
                } else {
                    current = proposed;
                }
                printf("%d %d\n", current, rejected);
                return 0;
            }
            """,
            cases=inputs([(label, (n, d), f"{n + d} 0" if fits(n, d, c) else f"{n} 1")
                          for label, (n, d, c) in BOUNDARIES if c == 100]),
            hints=[
                "Start with a rejection flag of zero. Store a new count only inside the accepted branch.",
                "A number is outside the stadium's range if it is below 0 OR above 100. Test the proposal, including both sides."
            ],
            explain=r"""
            Both branches have one job. A refusal sets the flag, leaving the original count alone. Acceptance stores the proposal, leaving the flag at zero. A change of zero explains why comparing the old and new counts is insufficient. They can be equal on success too.
            """,
        ),
        task(
            "free-rows", "Where can a class of eight sit?", 5, 2, 25,
            theory=r"""
            ## Division keeps two pieces of information

            Suppose the staff can rearrange the free seats into groups of eight. With 19 free seats they can make two complete groups and have three seats left.

            ```text
            [oooooooo] [oooooooo] [ooo]
                 2 × 8             + 3   = 19
            ```

            For nonnegative integers, division by a positive integer gives the whole quotient. The remainder operator `%` gives the unused part. So `19 / 8` is 2 and `19 % 8` is 3. The percent sign inside the string `"%d"` belongs to the printing language. Outside quotes, between two integers, it's arithmetic.

            Use a second check besides the example. Recombining the pieces must recover the original free count, and the remainder must fit in less than one whole group.
            """,
            prompt=r"""
            Read one occupied count in [0, 100]. Of the 100 seats, how many groups of eight fit in the remaining space? Print the number of full groups and then the number of spare seats, separated by one space.

            ```text
            Input      50
            Output     6 2
            ```

            On paper, give one example with seven spare seats and another with no spare seats. Explain why the group count changes at the boundary.
            """,
            starter=r"""
            #include <stdio.h>

            int main(void) {
                int occupied;
                if (scanf("%d", &occupied) != 1) {
                    return 1;
                }
                /* Compute from the number of free seats. */
                return 0;
            }
            """,
            solution=r"""
            #include <stdio.h>

            int main(void) {
                int occupied;
                if (scanf("%d", &occupied) != 1) {
                    return 1;
                }
                int free_seats = 100 - occupied;
                printf("%d %d\n", free_seats / 8, free_seats % 8);
                return 0;
            }
            """,
            cases=inputs([(f"{n} occupied", (n,), "%d %d" % divmod(100 - n, 8))
                          for n in (50, 100, 93, 92, 91, 0, 7, 63, 84)]),
            hints=[
                "The input tells you how many seats you have already used. First subtract that number from capacity.",
                "The quotient counts full groups and the remainder counts seats. Print both in that order."
            ],
            explain=r"""
            Name the quantity you intend to divide. Computing `100 - occupied` once prevents one expression accidentally using occupied seats and the other using free seats. Check the transition from 93 to 92 occupied. The answer changes from `0 7` to `1 0`.
            """,
        ),
    ],
    review=[
        recall("Which line writes the integer n to standard output?",
               ['printf("n");', 'printf("%d", n);', 'return n;', 'printf("%d", &n);'],
               1, "The %d conversion expects an integer. Returning n sends a status to the caller."),
        recall("A counter starts at 6. A program computes int next = count + 5; What does count now hold?",
               ["11", "5", "6", "It has no value"], 2,
               "Only next was initialized. The source object is still 6."),
        recall("At 96 of 100 seats, requests +5 then −4 arrive. What remains if groups cannot split?",
               ["92", "96", "97", "100"], 0,
               "The first request leaves 96 unchanged. The departure then takes four away."),
        recall("How many groups of 6 fit into 23 seats, and how many seats remain?",
               ["4 and 1", "3 and 4", "4 and 5", "3 and 5"], 3,
               "Three whole groups use 18 seats. Five remain, fewer than one group."),
    ],
)



DAY2 = dict(
    day=2,
    title="Who makes the decision?",
    goal="Separate a reusable rule from the code that changes state and reports what happened.",
    tasks=[
        task(
            "copy-or-change", "The number that refused to move", 6, 1, 15,
            theory=r"""
            ## The caller gets to choose

            A function is a named calculation. In `int twice(int x)`, the first `int` tells the caller what type comes back. The declaration inside the parentheses creates a local parameter. C gives it a copy of the argument's value for this call.

            ```c
            int twice(int x) {
                x = x + x;
                return x;
            }
            ```

            Draw two boxes. Label the caller's box `n` and the function's box `x`. Copy the number from the first into the second when the call begins. On return, hand the result back and erase the second box. The caller can put the result in a different variable, overwrite the original variable or ignore it.

            This is why ordinary integer arguments make good inputs to a decision function. You can ask the question without changing the state under discussion.
            """,
            prompt=r"""
            Trace the three statements below, in order. Draw a fresh box for `x` on each call.

            ```c
            int n = 7;
            int a = twice(n);
            int b = twice(n + 1);
            ```
            """,
            question="Which values do n, a and b hold at the end?",
            choices=["7, 14, 16", "14, 14, 30", "16, 14, 16", "8, 14, 16"],
            answer=0,
            hints=[
                "Which named variable appears on the left of each assignment in the caller?",
                "The first call changes its own x. The second receives the value of n + 1."
            ],
            explain="""
            The first call doubles a copy of 7, so `a` gets 14. The second doubles 8, so `b` gets 16. Neither statement assigns to `n`. To make the change persist you could write `n = twice(n);` in the caller.
            """,
        ),
        task(
            "gate-policy", "One rule for every venue", 6, 1, 35,
            theory=r"""
            ## A question that returns an integer

            A function can answer a yes-or-no question by returning a comparison directly.

            ```c
            int is_weekend(int day) {
                return day == 6 || day == 7;
            }
            ```

            The double equals sign `==` asks whether two values are equal. Unlike assignment, the comparison leaves the variable alone. A logical expression using `&&` or `||` returns exactly 0 or 1.

            Our gate will receive three facts. It knows nothing of the keyboard, the display or the tally of refusals. A caller can try a hypothetical change and throw away the answer. That makes testing cheap and makes the same rule useful to many callers.

            ```text
            count, change, capacity  →  can_apply  →  0 or 1
            ```

            Inventory the edges before coding. Does the venue permit its last seat to be filled? Can the very last spectator leave? What about a request changing nothing?
            """,
            prompt=r"""
            Write only `int can_apply(int count, int change, int capacity)`. The checker supplies `main` and prints your return value. Print nothing in the function. Do not add a second `main`.

            Capacity is 1–100, the count is already legal and change is −100 through 100. Return 1 if applying the change leaves a count from 0 through capacity inclusive. Return 0 otherwise.

            ```text
            count   change   capacity   result
               8        2        10        1
               8        3        10        0
               8       -9        10        0
            ```

            The starter is almost right. Find a counterexample before repairing it.
            """,
            starter=r"""
            int can_apply(int count, int change, int capacity) {
                int proposed = count + change;
                return proposed >= 0 && proposed < capacity;
            }
            """,
            solution=r"""
            int can_apply(int count, int change, int capacity) {
                int proposed = count + change;
                return proposed >= 0 && proposed <= capacity;
            }
            """,
            harness=r"""
            #include <stdio.h>
            int main(void) {
                int n, d, c;
                if (scanf("%d %d %d", &n, &d, &c) != 3) {
                    return 1;
                }
                printf("%d\n", can_apply(n, d, c));
                return 0;
            }
            """,
            cases=inputs([(label, values, int(fits(*values))) for label, values in BOUNDARIES]),
            hints=[
                "Try a venue with one empty seat and an arriving party of one.",
                "Both endpoints belong to the legal interval. Which comparison in the starter excludes one?"
            ],
            explain="""
            A proposal equal to the capacity should succeed. Changing `<` to `<=` fixes both the arrival that fills the venue and a zero request in a full venue. The combined comparison returns exactly the required 0 or 1. A capacity argument saves us from copying this rule for every stadium.
            """,
        ),
        task(
            "commit-count", "Ask first, commit second", 6, 1, 25,
            theory=r"""
            ## Two distinct jobs

            Calling a function in an `if` evaluates the function, then tests its returned value. An early `return` ends the current function immediately. The caller resumes where it made the call.

            ```c
            int shipping_fee(int day) {
                if (is_weekend(day)) {
                    return 5;
                }
                return 2;
            }
            ```

            You already wrote a decision function. Put it before the new function so the compiler sees its declaration before the call. Try tracing the execution as one arrow down into the helper and one back up. There are three values worth naming here, the original count, the proposed count and the answer from `can_apply`.
            """,
            prompt="""
            Reuse your `can_apply` implementation. Add `int after_request(int count, int change, int capacity)`. Return the resulting occupancy on acceptance and the original count on refusal. Use the same input bounds as before.

            Submit both functions. The checker calls both and prints two values, the acceptance flag followed by the resulting count. For `6 -9 8` expect `0 6`. For `6 -6 8` expect `1 0`. No printing or `main` is needed in your source.

            Review your work. The test for legal bounds should live in just one function.
            """,
            starter="""
            /* Rebuild can_apply above the new function. */

            int after_request(int count, int change, int capacity) {
                /* Ask can_apply before returning a new count. */
            }
            """,
            solution="""
            int can_apply(int count, int change, int capacity) {
                int proposed = count + change;
                return proposed >= 0 && proposed <= capacity;
            }

            int after_request(int count, int change, int capacity) {
                if (can_apply(count, change, capacity)) {
                    return count + change;
                }
                return count;
            }
            """,
            harness=r"""
            #include <stdio.h>
            int main(void) {
                int n, d, c;
                if (scanf("%d %d %d", &n, &d, &c) != 3) {
                    return 1;
                }
                int ok = can_apply(n, d, c);
                int after = after_request(n, d, c);
                printf("%d %d\n", ok, after);
                return 0;
            }
            """,
            cases=inputs([(label, (n, d, c), f"1 {n+d}" if fits(n, d, c) else f"0 {n}")
                          for label, (n, d, c) in BOUNDARIES]),
            hints=[
                "A helper answering yes returns 1, even when the new occupancy is 0. Keep the two answers separate.",
                "If can_apply returns true, return count + change. On the remaining path the original value is still available."
            ],
            explain="""
            The acceptance flag and the new count answer different questions. Starting at 6, an accepted zero change and a rejected departure of 9 both leave 6. Only the flag tells them apart. A caller that needs both pieces of information can use that flag to decide which update to perform.
            """,
        ),
        task(
            "guard-order", "Which check gets to go first?", 7, 2, 15,
            theory=r"""
            ## A lazy operator can save your program

            Suppose the sign must tell us whether people divide evenly among open gates. For a positive gate count, `people % gates == 0` answers the question. If no gates are open, the service should answer no. Taking the remainder with divisor zero has undefined behaviour in C. A crash is only one possible symptom.

            The left side of `&&` runs first. If it is false, the overall result is already false and the right side is skipped. For `||`, the right side is skipped when the left side is true.

            ```text
            left operand         right operand
            false && ...    →    skipped
            true  && ...    →    evaluated
            true  || ...    →    skipped
            false || ...    →    evaluated
            ```

            You can therefore guard a calculation by making the left side establish its precondition. Trace any questionable example on paper.
            """,
            prompt="The number of people is nonnegative. The gate count can be zero. The answer must be false whenever there are no open gates.",
            question="Which expression is safe and returns the requested answer on every allowed input?",
            choices=[
                "people % gates == 0 && gates > 0",
                "gates > 0 || people % gates == 0",
                "gates > 0 && people % gates == 0",
                "gates == 0 || people % gates == 0"
            ],
            answer=2,
            hints=[
                "Substitute zero for gates. Which alternatives attempt a remainder operation anyway?",
                "Skipping unsafe work is half the contract. The no-gates case must also return false."
            ],
            explain="""
            Put `gates > 0` to the left of `&&`. With no gates, it gives false and suppresses the remainder operation. The expression starting `gates == 0 ||` is also safe, but it gives true in the closed case.
            """,
        ),
        task(
            "crew-size", "Staff the entrances", 7, 2, 25,
            theory=r"""
            ## A useful answer for every input

            Divide 11 people across 4 gates. Three gates receive 3 people each and one receives 2. The longest line has 3. Equal groups are easy. With any leftovers at all, at least one gate must receive one extra person.

            ```text
            people 11   gates 4   base 2   remaining 3
            gate A     xxx
            gate B     xxx
            gate C     xxx
            gate D     xx
            ```

            This time the result is a count, so reserve a value outside its normal range to mean that no gate is open. An early return handles that case before arithmetic begins. Notice why zero is a poor choice for an error value. An empty venue with open gates has a legitimate longest line of zero.
            """,
            prompt="""
            Implement `int longest_line(int people, int gates)`. Distribute people as evenly as possible. Return the length of the longest line, or −1 if no gate is open, even when nobody is waiting. Inputs range from 0 through 100. The checker supplies `main`.

            Ask yourself which single request distinguishes always adding one from adding one only when needed.
            """,
            starter="""
            int longest_line(int people, int gates) {
                /* Handle closed gates first, then divide. */
            }
            """,
            solution="""
            int longest_line(int people, int gates) {
                if (gates == 0) {
                    return -1;
                }
                int base = people / gates;
                if (people % gates != 0) {
                    return base + 1;
                }
                return base;
            }
            """,
            harness=r"""
            #include <stdio.h>
            int main(void) {
                int people, gates;
                if (scanf("%d %d", &people, &gates) != 2) {
                    return 1;
                }
                printf("%d\n", longest_line(people, gates));
                return 0;
            }
            """,
            cases=inputs([(f"{n} people at {g} gates", (n,g), (n+g-1)//g if g else -1)
                          for n,g in [(11,4),(8,4),(1,5),(0,4),(7,0),(0,0),
                                      (100,1),(100,99),(100,100),(99,3),(7,2)]]),
            hints=[
                "Return immediately if the gate count is zero. Only the remaining path is allowed to divide.",
                "Integer division gives the base line length. A nonzero remainder makes the longest line one person longer."
            ],
            explain="""
            Four gates can serve eight people in equal groups of two, so an unconditional extra person is wrong. With nine people, one gate needs three. The early return proves that every division has a nonzero divisor, even if the caller made no prior check.
            """,
        ),
        task(
            "two-parties", "Two groups, one gatekeeper", 6, 2, 35,
            theory=r"""
            ## When calls have an order

            Store the result of a completed request before asking the next question. Each call gets a copy of the count as it stands at that instant.

            ```text
            initial  →  first decision  →  current  →  second decision  →  final
            ```

            A local variable belongs to the block where it is declared. Put values that must survive both decisions in the outer block. A variable declared inside the first `if` would cease to exist at its closing brace.

            There is a little trap here. The count after a refusal can also be the count after an accepted request for zero people. Record refusals at the moment you make the decision. Always pass the same capacity, but update the count between requests.
            """,
            prompt=r"""
            Complete the program. The input contains capacity (1–100), initial count (legal), then two signed requests (−100 to 100). Use your `can_apply` helper twice. Print the final count and number of refused requests. No loops are needed.

            ```text
            Input      10 8 3 -4
            Output     4 1

            Input      10 8 -4 3
            Output     7 0
            ```

            Use these two cases to explain why adding both changes before checking either one destroys information.
            """,
            starter=r"""
            #include <stdio.h>

            /* Define can_apply here. */

            int main(void) {
                int capacity, count, first, second;
                if (scanf("%d %d %d %d", &capacity, &count, &first, &second) != 4) {
                    return 1;
                }
                /* Take requests in order, remembering the number refused. */
                return 0;
            }
            """,
            solution=r"""
            #include <stdio.h>

            int can_apply(int count, int change, int capacity) {
                int proposed = count + change;
                return proposed >= 0 && proposed <= capacity;
            }

            int main(void) {
                int capacity, count, first, second;
                if (scanf("%d %d %d %d", &capacity, &count, &first, &second) != 4) {
                    return 1;
                }
                int refused = 0;
                if (can_apply(count, first, capacity)) {
                    count = count + first;
                } else {
                    refused = refused + 1;
                }
                if (can_apply(count, second, capacity)) {
                    count = count + second;
                } else {
                    refused = refused + 1;
                }
                printf("%d %d\n", count, refused);
                return 0;
            }
            """,
            cases=inputs([
                ("Refused then accepted", (10,8,3,-4), "4 1"),
                ("Same sum, different order", (10,8,-4,3), "7 0"),
                ("Both refused", (2,1,2,-2), "1 2"),
                ("First fills venue", (5,0,5,1), "5 1"),
                ("No movement", (5,0,0,0), "0 0"),
                ("Capacity one", (1,1,-1,1), "1 0"),
                ("Second depends on first", (8,6,2,-7), "1 0"),
                ("Two departures", (80,10,-6,-5), "4 1"),
                ("Exact limits", (100,0,100,-100), "0 0"),
            ]),
            hints=[
                "Keep a single count and a single refusal tally in main. The helper itself never prints anything.",
                "If the first call succeeds, add first to count. Otherwise increment the tally. Ask the second question using the resulting count."
            ],
            explain="""
            The first example rejects +3 before letting four people leave. Reversing the order creates space and lets both requests succeed. Both sequences sum to −1. A sum cannot tell us whether a request was refused.

            Notice how closely the two conditional blocks resemble one another. Tomorrow we will keep exactly one copy of that logic, no matter how many requests arrive.
            """,
        ),
    ],
    review=[
        recall("A function receives a copy of x and assigns 9 to its parameter. The caller ignores the return. Its original x held 2. What does it hold now?",
               ["9", "2", "0", "Both values"], 1, "Ordinary integer arguments are copied. Nothing wrote to the caller's x."),
        recall("A capacity-12 room has 10 occupants. Which two changes are both legal from that original state?",
               ["+2 and −10", "+3 and −10", "+2 and −11", "+12 and 0"], 0, "The proposed counts 12 and 0 are both legal endpoints."),
        recall("What does a zero request do in a full room?",
               ["Counts as a refusal", "Frees one seat", "Succeeds with unchanged count", "Closes the room"], 2, "The proposal equals capacity, which is a legal count."),
        recall("For d = 0, which expression safely returns true without evaluating the remainder?",
               ["d != 0 && 5 % d == 0", "5 % d == 0 || d == 0", "d == 0 && 5 % d == 0", "d == 0 || 5 % d == 0"],
               3, "The left side of OR is already true. The right side is skipped."),
    ],
)


# Inputs remain inside the small ranges guaranteed in the first lessons. Keep
# the C runner's traces short enough to diagnose by eye.
STREAMS = [
    ("Empty stream", ""),
    ("Whitespace only", " \t \n"),
    ("One zero", "0\n"),
    ("Missing final newline", "12"),
    ("Both limits", "100 -100\n"),
    ("Hold the old count", "70 40 -20\n"),
    ("Separated by whitespace", "  7\n\n+6\t-3  \n"),
    ("Departures first", "-30 -10 1 -1"),
    ("Consecutive refusals", "95 10 7 -95\n"),
    ("Zeros while full", "100 0 0 -100 0"),
    ("Late recovery", "99 2 1 1 -50 60 50 -100"),
    ("Peak before last step", "30 10 -10 20 35 -8"),
    ("Repeated requests", "21 21 21 21 21 -21"),
]


def total_output(data):
    changes = list(map(int, data.split()))
    return f"{len(changes)} {sum(changes)}\n"


def simulate(data, initial=0, capacity=100):
    count, refused, peak = initial, 0, initial
    for change in map(int, data.split()):
        if fits(count, change, capacity):
            count += change
        else:
            refused += 1
        peak = max(peak, count)
        yield count, refused, peak


def log_output(data):
    return "".join(f"{count} {rejected}\n" for count, rejected, _ in simulate(data))


def closing_output(data):
    n, r, high = list(simulate(data))[-1] if data.strip() else (0, 0, 0)
    return f"{n} {r} {high}\n"


DAY3 = dict(
    day=3,
    title="One event at a time",
    goal="Process a stream once, keep only the state you need and explain exactly why the loop stops.",
    tasks=[
        task(
            "read-or-stop", "What arrives after the last number?", 8, 1, 15,
            theory=r"""
            ## The input has a life of its own

            The checker feeds characters to standard input and closes the stream. A conversion like `scanf("%d", &x)` skips whitespace and attempts to read a signed decimal integer. Two different answers come back.

            - The value stored in `x` is the integer supplied by the user.
            - The return value from `scanf` tells us how many assignments succeeded. For this one conversion, 1 means a new integer is ready.

            At end-of-input before a conversion, `scanf` returns the special negative value `EOF`. An ordinary matching failure, such as seeing a letter where a digit was expected, returns 0. Neither case supplies a fresh integer. The exercises today supply valid integers, whitespace or an empty stream.

            ```c
            int x;
            while (scanf("%d", &x) == 1) {
                printf("%d\n", x);
            }
            ```

            Each lap begins by testing the condition. Only a successful read gets into the body. The loop's closing brace sends execution back to the condition. An empty stream skips the body completely. If you are typing in a Linux terminal, press Ctrl-D on an empty line to signal end of input. A newline alone lets another integer follow.
            """,
            prompt="Trace the loop in the lesson on the three numbers `8 0 -3` followed by end-of-input. Write the conversion result separately from the integer it reads on every lap.",
            question="What does it print, one number per line?",
            choices=["Only 8", "8, 0, −3, −3", "8, 0, −3", "8, 0, −3, EOF"],
            answer=2,
            hints=[
                "Reading the integer zero can still be a successful conversion.",
                "After −3 the next read cannot assign a new integer. The body runs only after a return value of 1."
            ],
            explain=r"""
            ```text
            return      fresh value    prints
               1              8           8
               1              0           0
               1             -3          -3
              EOF             —           —
            ```

            A common trap is `while (scanf(...))`. C treats any nonzero result as true, including the negative end marker. That version can run forever. Test for the exact number of conversions you need.
            """,
        ),
        task(
            "stream-total", "Count the requests", 8, 1, 25,
            theory=r"""
            ## Make a promise at the top of a loop

            After k successful reads, what must your variables mean? That's your loop invariant. For this warm-up, let `n` count the integers already consumed and `total` represent their sum. Think of both as answers to a question about the part you've seen so far.

            ```text
            already consumed       unread
            8   0                  −3
            n = 2, total = 8
            ```

            An empty prefix contains no integers and sums to zero. That tells you how to initialise the variables. Each successful read extends the prefix by exactly one element. That tells you what to update. When no read succeeds, the prefix is the entire stream. That tells you where to print.

            Declaring a variable inside a loop creates it anew each time that declaration runs. A running total needs a longer lifetime.
            """,
            prompt=r"""
            Read 0–100 integers in the range −100 through 100. Count every request and add every value without applying any capacity rule. Print the number of requests and their sum once, separated by a space. Empty input gives `0 0`.

            ```text
            Input      70 40 -20
            Output     3 90
            ```

            Include a zero request and a final number with no trailing newline in your hand tests.
            """,
            starter=r"""
            #include <stdio.h>

            int main(void) {
                int change;
                /* Initialise the running answers. */
                while (scanf("%d", &change) == 1) {
                    /* Extend the prefix. */
                }
                /* Print one summary here. */
                return 0;
            }
            """,
            solution=r"""
            #include <stdio.h>

            int main(void) {
                int n = 0;
                int total = 0;
                int change;
                while (scanf("%d", &change) == 1) {
                    n = n + 1;
                    total = total + change;
                }
                printf("%d %d\n", n, total);
                return 0;
            }
            """,
            cases=[(name, data, total_output(data)) for name, data in STREAMS + [
                ("One hundred changes", "100 " * 100),
                ("One hundred departures", "-100 " * 100),
            ]],
            hints=[
                "A successful conversion always adds one to the number of requests, even if the value adds nothing to the sum.",
                "Initialize two integers to zero before the loop. Update them inside and print them after the closing brace."
            ],
            explain="""
            Each successful read increments the number of requests once and adds the signed value once. That preserves our promise for the enlarged prefix. The final print sits outside the loop, so empty input still produces a valid summary. The magnitude of the sum stays at most 10,000 under the given contract.
            """,
        ),
        task(
            "gate-log", "A decision for every line", 8, 1, 35,
            theory=r"""
            ## Keep what affects the next decision

            The list `70 40 -20` sums to 90. The stadium contains 50. Where did the other forty people go? Your program must process the sequence in order to answer that question.

            ```text
               fresh change
                    ↓
            decision with current count
              ├── allowed → update count
              └── refused → increase refusal tally
                    ↓
            emit both values and read again
            ```

            This time a trace is the product. Print one line **inside** the loop, after deciding. The two variables live outside the loop. Yesterday's helper can be used as often as you like. Recreate it now from the contract and compare with yesterday's code only after your first attempt.
            """,
            prompt=r"""
            The venue starts empty and holds 100. Read up to 100 signed changes in [−100, 100] until input ends. Keep every legal result including both endpoints. On refusal leave the count unchanged and add one to the running refusal count.

            Print occupancy and cumulative refusals after **every request**, including refusals. Empty input prints nothing. There is no final summary.

            ```text
            Input
            70 40 -20

            Output
            70 0
            70 1
            50 1
            ```

            Use a single rule for both arrivals and departures. Trace the first row where the test report and your output differ.
            """,
            starter=r"""
            #include <stdio.h>

            /* Recreate your decision helper here. */

            int main(void) {
                int change;
                while (scanf("%d", &change) == 1) {
                    /* Decide, update and report. */
                }
                return 0;
            }
            """,
            solution=r"""
            #include <stdio.h>

            int can_apply(int count, int change, int capacity) {
                int proposed = count + change;
                return proposed >= 0 && proposed <= capacity;
            }

            int main(void) {
                int count = 0;
                int refused = 0;
                int change;
                while (scanf("%d", &change) == 1) {
                    if (can_apply(count, change, 100)) {
                        count = count + change;
                    } else {
                        refused = refused + 1;
                    }
                    printf("%d %d\n", count, refused);
                }
                return 0;
            }
            """,
            cases=[(name, data, log_output(data)) for name, data in STREAMS],
            hints=[
                "A single refusal changes exactly one of the two persistent counters. Which one?",
                "Make one if/else inside the loop, then print both counters from a single statement shared by the branches."
            ],
            explain="""
            The input routine offers a fresh change each lap. The helper says whether the change fits. At the shared print, the count covers every accepted request so far and the tally covers every rejection so far. A rejected row still produces output. A failed read never reaches the print.
            """,
        ),
        task(
            "early-divergence", "Two wrongs hide in one total", 4, 2, 15,
            theory="""
            ## Start where the programs disagree

            A final number can be suspiciously convincing. Compare a correct gate against a broken gate that clips each proposed count to the range 0–100. If a proposal exceeds 100, the broken gate sets the count to 100. If it goes below zero, the gate sets the count to zero. Both gates record a refusal when the proposal is out of range.

            When debugging, compare identical input prefixes and look for the first difference. Later changes can accidentally hide it. The smallest prefix that exposes the difference is a regression test you can keep.
            """,
            prompt="Start from zero and trace `90 20 -100` on both gates. Then try `90 20 -100 -90`. Focus on the occupancy after each request.",
            question="Which is the shortest prefix that proves the clipping gate wrong?",
            choices=["90", "90 20", "90 20 -100", "The final count alone always exposes the bug"],
            answer=1,
            hints=[
                "Stop at the first request where only part of the group would fit.",
                "After the second request one board reads 90 and the other 100. Which groups did they admit?"
            ],
            explain="""
            The first two counts are 90, 90 on the correct gate and 90, 100 on the broken gate. Continuing through −100 and −90 leaves both occupancies at zero. The first disagreement is the best place to start a fix. Comparing only the last count discards that evidence.
            """,
        ),
        task(
            "broken-tally", "A mysteriously short memory", 8, 2, 25,
            theory=r"""
            ## Debug one state transition

            A teammate's report never shows more than one refusal. It handles empty input correctly and a single rejected party correctly too. Those tests exercise initialisation and one update. They never ask whether the result of an update survives the next read.

            Try `-1 -1` first. On paper, annotate every assignment to `refused` with its value after that statement. A line of C inside the loop may be executed many times even if the line occurs only once in the source.
            """,
            prompt="""
            Repair the starter with the smallest clear edit. The same venue, limits and input bounds apply. Print one final line with occupancy and the **total** refusals. Empty input prints `0 0`. For `7 -8 1 100` the answer is `8 2`.

            Predict what the starter prints for `-1 5` before changing it. Keep one test that proves your fix works across an accepted request.
            """,
            starter=r"""
            #include <stdio.h>

            int main(void) {
                int count = 0;
                int refused = 0;
                int change;
                while (scanf("%d", &change) == 1) {
                    refused = 0;
                    int proposed = count + change;
                    if (proposed < 0 || proposed > 100) {
                        refused = refused + 1;
                    } else {
                        count = proposed;
                    }
                }
                printf("%d %d\n", count, refused);
                return 0;
            }
            """,
            solution=r"""
            #include <stdio.h>

            int main(void) {
                int count = 0;
                int refused = 0;
                int change;
                while (scanf("%d", &change) == 1) {
                    int proposed = count + change;
                    if (proposed < 0 || proposed > 100) {
                        refused = refused + 1;
                    } else {
                        count = proposed;
                    }
                }
                printf("%d %d\n", count, refused);
                return 0;
            }
            """,
            cases=[(name, data, closing_output(data).rsplit(" ", 1)[0] + "\n")
                   for name, data in [("Refuse twice", "-1 -1"), ("Then accept", "-1 5"),
                                      ("Separated failures", "7 -8 1 100")] + STREAMS],
            hints=[
                "At the start of the second lap, how many refusals should the program remember?",
                "The variable is initialized before reading anything. Find the assignment inside the loop that undoes all its progress."
            ],
            explain="""
            Delete `refused = 0;` inside the loop. The variable is initialised once before the loop. The extra assignment clears the history on every successful read. For `-1 5` the original program prints `5 0` and the repaired version prints `5 1`.
            """,
        ),
        task(
            "peak-report", "What was the busiest moment?", 8, 2, 35,
            theory="""
            ## A statistic can have a memory of its own

            Imagine the scoreboard is reset at closing time. You still want to know how full the stadium ever got. Keeping every intermediate count would work, but one additional integer can remember the largest accepted count.

            Write down what each variable must mean at the end of every lap. The current count answers how many people are here. The tally counts rejected requests. The new statistic answers how many were here at the busiest moment so far.

            A request for 100 people when there are 15 inside proposes 115. At no point were there actually 115 people inside. A statistic built from proposals can give an impossible answer even while the final count is accurate.
            """,
            prompt=r"""
            Write a complete C program. Start at zero with capacity 100. Read 0–100 changes in [−100, 100]. Apply the whole-group rule. Print one line with the final occupancy, number of refusals and highest actual occupancy, separated by spaces. Include the opening count as a candidate peak.

            ```text
            Input      30 20 60 -50
            Output     0 1 50
            ```

            Use a fixed number of integers. Before submission, explain what your program reports on empty input, repeated visits to the same peak and a last-minute refusal.
            """,
            starter="#include <stdio.h>\n",
            solution=r"""
            #include <stdio.h>

            int main(void) {
                int count = 0;
                int refused = 0;
                int peak = 0;
                int change;
                while (scanf("%d", &change) == 1) {
                    int proposed = count + change;
                    if (proposed < 0 || proposed > 100) {
                        refused = refused + 1;
                    } else {
                        count = proposed;
                        if (count > peak) {
                            peak = count;
                        }
                    }
                }
                printf("%d %d %d\n", count, refused, peak);
                return 0;
            }
            """,
            cases=[(name, data, closing_output(data)) for name, data in STREAMS + [
                ("Peak below proposal", "30 20 60 -50"), ("Repeated peak", "6 -4 4 -1"),
                ("Refusal at closing", "20 30 90"), ("All rejected", "-2 -1 -9"),
            ]],
            hints=[
                "Initialise the peak to the opening count. It can stay the same or grow, never fall.",
                "Once a change is accepted, compare the new count to the old peak. Only a larger count replaces it.",
                r'Use while (scanf("%d", &change) == 1) to drive the update. The report belongs after the loop.'
            ],
            explain="""
            The peak starts at zero and only changes when a higher count has actually been reached. A refusal cannot create a new peak. The loop retains three numbers and throws away every processed request. Doubling the input length doubles the approximate work but leaves the number of stored counters unchanged.
            """,
        ),
    ],
    review=[
        recall("An input token is 0. What does scanf with one successful decimal conversion return?",
               ["0", "1", "EOF", "The character code for zero"], 1,
               "One assignment succeeded. The stored value is zero."),
        recall("How many times does a loop guarded by scanf returning exactly 1 run on an empty file?",
               ["Once", "Twice", "It must loop forever", "Zero times"], 3,
               "The first read cannot produce a value, so the condition is already false."),
        recall("At capacity 100, start empty and process 10, 95, −9. Which is the actual peak?",
               ["10", "95", "100", "105"], 0,
               "The second change would create 105 occupants. It is rejected, so the peak remains 10."),
        recall("Which state survives every lap if you need one final total?",
               ["A fresh zero inside the loop", "The scanf return code alone", "A running sum initialized before the loop", "Only the last input value"],
               2, "The old sum is the starting point for every new update."),
    ],
)


TRIPS = [
    ("No requests", 11, 4, []),
    ("Full at departure", 7, 7, [1, -2, 3, 2]),
    ("Underflow", 8, 3, [-4, 5]),
    ("Nonzero start", 9, 6, [-2, 4, 2, -8]),
    ("Room for one", 1, 0, [1, 1, -1, -1, 1]),
    ("Success at both bounds", 26, 8, [18, -26]),
    ("No movement", 4, 4, [0, 0, 0]),
    ("First and last refused", 30, 9, [22, -1, -9]),
    ("All refused", 6, 4, [3, 4, -5, 100]),
    ("Last refused", 9, 0, [1, 3, -4, -1]),
    ("Large bus", 100, 5, [95, -99, 100, -1]),
    ("Same count, many stops", 3, 1, [1, -1] * 50),
    ("Alternating edge cases", 11, 1, [10, 1, -12, -11, -1] * 20),
]


def trip_cases(report):
    cases = []
    for label, capacity, start, changes in TRIPS:
        data = " ".join(map(str, changes))
        rows = list(simulate(data, start, capacity))
        final, refused, _ = rows[-1] if rows else (start, 0, start)
        first = next((i for i, (_, r, _) in enumerate(rows, 1) if r), 0)
        visits = sum(n == capacity for n, _, _ in rows)
        answer = {
            "final": str(final),
            "first": str(first),
            "bus": f"{final} {refused} {visits}",
        }[report]
        cases.append((label, f"{capacity} {start}\n{data}\n", answer + "\n"))
    return cases


DAY4 = dict(
    day=4,
    title="The last bus",
    goal="Turn a new specification into a working C program from a blank file, then defend it with counterexamples.",
    tasks=[
        task(
            "route-header", "Which numbers are requests?", 8, 1, 15,
            theory=r"""
            ## Numbers have roles

            The driver hands you this record.

            ```text
            12 5
            3 -2 8
            ```

            The first two numbers describe the bus. It holds 12 and already has 5 passengers. Only the last three numbers are changes. These first two values are a header. Read them exactly once before entering the loop.

            ```c
            int capacity, count;
            if (scanf("%d %d", &capacity, &count) != 2) {
                return 1;
            }
            ```

            Two conversions must succeed before you may use both values. After that, switch to a one-number read for every request. Spaces and newlines both separate numbers here. The position of a number in the stream gives it its role.

            Keep the same whole-group policy as the stadium. Both bus limits, empty and full, are legal. Every destination has a potentially different capacity.
            """,
            prompt="Trace the bus record `12 5 3 -2 8`. The header gives capacity and initial occupancy, in that order. Apply only the three subsequent requests. Write your ledger before choosing.",
            question="What are the final passenger count and the number of refusals?",
            choices=["9 and 1", "12 and 0", "6 and 1", "14 and 0"],
            answer=2,
            hints=[
                "Start with 5 people. The bus holds 12. Do not process either of those numbers as a request.",
                "The first two changes give 8 and then 6. Can a whole group of eight board now?"
            ],
            explain="""
            The bus leaves with 5. The next two counts are 8 and 6. A party of eight would make 14, so the count stays at 6 and the refusal tally reaches 1. The header never represents a stop.
            """,
        ),
        task(
            "retire-the-constant", "A stadium in disguise", 6, 1, 25,
            theory="""
            ## Same code, new policy

            A machine cannot tell that `100` means capacity to one programmer and a maximum allowed input to another. Both numbers happen to be 100 in yesterday's program. Today they can differ.

            Follow the value that represents the bus size. Start at the read in `main`, circle each point where it should travel and end at the comparison that decides whether a group fits. The decision helper needs the real bus size each time.

            Try a tiny example. Would a bus with two seats allow three people to board? A test with a large bus can let an old stadium rule slip through.
            """,
            prompt=r"""
            Fix the starter. The declared capacity is 1–100. The initial count is legal. There are 0–100 following changes in [−100, 100]. Each group must fit in full. Print **only** the final passenger count.

            ```text
            Input      2 1 2
            Output     1
            ```

            Keep the function boundary. Write down an input for which the old program coincidentally succeeds and one where it fails.
            """,
            starter=r"""
            #include <stdio.h>

            int can_apply(int count, int change, int capacity) {
                int proposed = count + change;
                return proposed >= 0 && proposed <= capacity;
            }

            int main(void) {
                int capacity, count, change;
                if (scanf("%d %d", &capacity, &count) != 2) {
                    return 1;
                }
                while (scanf("%d", &change) == 1) {
                    if (can_apply(count, change, 100)) {
                        count = count + change;
                    }
                }
                printf("%d\n", count);
                return 0;
            }
            """,
            solution=r"""
            #include <stdio.h>

            int can_apply(int count, int change, int capacity) {
                int proposed = count + change;
                return proposed >= 0 && proposed <= capacity;
            }

            int main(void) {
                int capacity, count, change;
                if (scanf("%d %d", &capacity, &count) != 2) {
                    return 1;
                }
                while (scanf("%d", &change) == 1) {
                    if (can_apply(count, change, capacity)) {
                        count = count + change;
                    }
                }
                printf("%d\n", count);
                return 0;
            }
            """,
            cases=trip_cases("final"),
            hints=[
                "Does the number scanned into capacity ever reach the decision?",
                "Read the third argument at the call site. The helper already accepts the right parameter."
            ],
            explain="""
            The helper's parameter receives a copy of whatever its caller supplies. It shares a spelling with a variable in `main` but has no special connection to it. Passing the value read from the header fixes the policy for all buses. A 100-seat bus would have hidden the mistake.
            """,
        ),
        task(
            "first-refusal", "Find the first bad stop", 8, 1, 35,
            theory=r"""
            ## Once is enough

            The driver now wants the stop number of the first refused change. Count stops from one. Returning zero can mean “none” because zero cannot name a real stop.

            Think of the first refusal as a latch. It begins empty. One event fills it. Later events must leave it alone.

            ```text
            stop         1       2        3
            result       OK      refused  refused
            first        0       2        2
            ```

            There are two sound designs. You can keep reading with a guarded assignment, or leave the loop immediately when the answer is known. The statement `break;` exits the nearest surrounding loop and continues after it. Leaving early is safe here because each run gets one independent trip and no later input has to be consumed. A service sharing a stream with the next trip would need a different contract.
            """,
            prompt="""
            Use the same input format and bounds as the previous task. Each request after the header is a stop, including zero changes. Print the **first** refused stop number, counting from one. Print 0 for a trip with no refusals or no stops.

            For `12 5 3 -2 8` the answer is 3. For `2 1 0 2 -2` the answer is 2.

            Rebuild the decision logic in a helper. After the checks pass, identify the line where your program becomes certain of the answer.
            """,
            starter=r"""
            #include <stdio.h>

            /* Put your decision helper here. */

            int main(void) {
                int capacity, count, change;
                if (scanf("%d %d", &capacity, &count) != 2) {
                    return 1;
                }
                /* Decide how to represent a trip with no refusal. */
                while (scanf("%d", &change) == 1) {
                    /* Process one stop. */
                }
                return 0;
            }
            """,
            solution=r"""
            #include <stdio.h>

            int can_apply(int count, int change, int capacity) {
                int proposed = count + change;
                return proposed >= 0 && proposed <= capacity;
            }

            int main(void) {
                int capacity, count, change;
                if (scanf("%d %d", &capacity, &count) != 2) {
                    return 1;
                }
                int stop = 0;
                int first = 0;
                while (scanf("%d", &change) == 1) {
                    stop = stop + 1;
                    if (!can_apply(count, change, capacity)) {
                        first = stop;
                        break;
                    }
                    count = count + change;
                }
                printf("%d\n", first);
                return 0;
            }
            """,
            cases=trip_cases("first") + [("Zero counts as a stop", "2 1 0 2 -2\n", "2\n")],
            hints=[
                "The header counts as zero stops. Increase your stop counter immediately after a successful change read.",
                "If the decision says no, save the current stop and break. Only the accepted path changes the count.",
            ],
            explain="""
            The condition `!can_apply(...)` means the helper answered no. The exclamation mark reverses true and false. All earlier stops have been accepted, so the first failure ends the search. If the loop ends naturally, the initial zero is still correct. Your upcoming report needs all stops, so the same early exit would lose required information there.
            """,
        ),
        task(
            "last-bus", "Closing report from a blank file", 8, 2, 55,
            theory="""
            ## Your turn at the controls

            Close earlier solutions. Work from an empty file. Aim for a complete first attempt in 35 minutes, then reserve 20 minutes for testing and revision. Use the hints if necessary and mark the skill for another unaided attempt.

            Before coding, make a ledger with a column for each quantity you want to report. Design one tiny trip where starting full matters and another where a refused request leaves the bus full. Predict every row.

            Once your program passes, read it as tomorrow's maintainer. Can someone find the whole-group rule in one place? Which variables survive an iteration? Which function prints the result? Save a small test that would catch a seemingly innocent change of order.
            """,
            prompt=r"""
            Write a complete C17 program. Read a capacity from 1 through 100 and a valid initial passenger count. Then read 0–100 signed changes, each in [−100, 100], until end-of-input. All input is valid and separated by whitespace.

            Every request is a stop. Accept it in full when the resulting count is between zero and capacity inclusive. Otherwise refuse it and preserve the old count. A change of zero succeeds.

            After the final stop, print three space-separated integers on one line.

            - Final passenger count.
            - Total refused requests.
            - Stops that ended with the bus full, including refused requests or zero changes that left it full. The opening state alone is never a stop.

            ```text
            Input
            5 2
            3 1 -2 2 0

            Output
            5 1 4
            ```

            Put the decision in a separate function. The checker verifies behaviour. You own the design review.
            """,
            starter="",
            solution=r"""
            #include <stdio.h>

            int can_apply(int count, int change, int capacity) {
                int proposed = count + change;
                return proposed >= 0 && proposed <= capacity;
            }

            int main(void) {
                int capacity, count;
                if (scanf("%d %d", &capacity, &count) != 2) {
                    return 1;
                }
                int refused = 0;
                int full_stops = 0;
                int change;
                while (scanf("%d", &change) == 1) {
                    if (can_apply(count, change, capacity)) {
                        count = count + change;
                    } else {
                        refused = refused + 1;
                    }
                    if (count == capacity) {
                        full_stops = full_stops + 1;
                    }
                }
                printf("%d %d %d\n", count, refused, full_stops);
                return 0;
            }
            """,
            cases=trip_cases("bus") + [
                ("Opening full is no stop", "7 7\n", "7 0 0\n"),
                ("Repeatedly full", "5 2\n3 1 -2 2 0\n", "5 1 4\n"),
                ("Clipping changes the future", "100 0 90 20 -100 -90\n", "0 2 0\n"),
                ("Just one change", "4 1 3", "4 0 1\n"),
                ("Unusual whitespace", " 3\t2\n 1\n-2\t1\n2", "2 1 1\n"),
            ],
            hints=[
                "Draw a row for each request. Write the accepted count before deciding whether that row is full.",
                "Count a full stop after both branches rejoin, even when the request was refused. Do not test the opening count before the loop.",
                r'Read the header once with scanf("%d %d", &capacity, &count). Then use while (scanf("%d", &change) == 1). Print exactly one summary after the loop.'
            ],
            explain=r"""
            ```text
            stop     change     actual     refused so far     full stops
            start                  2               0                 0
             1          3          5               0                 1
             2          1          5               1                 2
             3         -2          3               1                 2
             4          2          5               1                 3
             5          0          5               1                 4
            ```

            The first branch chooses whether to accept the request. A second, independent test counts every full outcome. An `else if` attached to the first branch would miss one kind of outcome. The initial count contributes nothing to full stops until the first request.
            """,
        ),
        task(
            "test-the-driver", "Catch a convincing wrong program", 4, 2, 20,
            theory="""
            ## Test the distinction

            Imagine another implementation that updates its “full stops” counter only after a successful request. Every other rule is identical to yours. Many trips give both programs the same output.

            A useful test makes the two implementations disagree. First identify a state where the missing update matters. Then make the shortest possible trip that reaches it. A tiny failing test belongs next to the program in your collection.
            """,
            prompt="Each choice is a complete trip in the closing report format. Capacity and initial count appear first. Predict the outputs of both implementations before answering. Finish by explaining the difference to an imaginary teammate in two sentences.",
            question="Which trip exposes the program that forgets to count a refused stop when the bus stays full?",
            choices=["8 8", "8 7 1", "8 7 2", "8 8 1"],
            answer=3,
            hints=[
                "You need both a refusal and a full bus after that refusal.",
                "A refusal cannot make a partly filled bus full. Try starting full and boarding one more passenger."
            ],
            explain=r"""
            The trip `8 8 1` produces `8 1 1`. The broken version prints `8 1 0`. A full opening with no stops is irrelevant. The trip `8 7 1` succeeds and `8 7 2` ends with one seat still empty.

            Keep that distinguishing input. Next time, make up a fresh problem with two independent limits and decide when the pair of changes should be committed.
            """,
        ),
    ],
    review=[
        recall("A header contains two integer fields. How many successful assignments must scanf report before both are ready?",
               ["0", "1", "2", "Any nonnegative result"], 2,
               "A result of 1 can leave the second variable untouched. Check the exact count."),
        recall("Trip 4 4 1 0 −2 uses the closing report format. How many stops end full?",
               ["Two", "One", "Three", "Zero"], 0,
               "The refusal and zero change both end at four. The opening state is excluded."),
        recall("Stop numbers start at 1. Why can 0 represent no refusal?",
               ["Because C clears all variables automatically", "Because zero is outside the valid stop numbers", "Because there is always at least one stop"],
               1, "A sentinel needs to be distinguishable from every valid answer."),
        recall("A search finds its first refused request and immediately exits the loop. Which new report would make this premature?",
               ["Whether any refusal occurred", "The first refusal index", "The total refusals over the trip", "The count just before the first refusal"], 2,
               "The first refusal settles the search, but later requests can still change the total."),
    ],
)

DAYS = [DAY1, DAY2, DAY3, DAY4]
