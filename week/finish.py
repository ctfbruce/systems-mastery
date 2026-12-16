"""Week one, sessions 5–7. Linux observations describe the app's own environment."""

from pathlib import Path

_CPU = Path("/sys/devices/system/cpu")


def _ids(spec):
    """Decode the comma-separated, inclusive ranges in Linux CPU list files."""
    result = set()
    for part in spec.strip().split(","):
        left, dash, right = part.partition("-")
        lo, hi = int(left), int(right) if dash else int(left)
        if not 0 <= lo <= hi < 1_000_000:
            raise ValueError("Invalid CPU range")
        result.update(range(lo, hi + 1))
    return sorted(result)


def _snapshot():
    # Record only reads. In particular never change the learner's affinity.
    try:
        online_text = (_CPU / "online").read_text().strip()
        online = _ids(online_text)
        status = Path("/proc/self/status").read_text().splitlines()
        allowed_text = next(row.split()[1] for row in status if row.startswith("Cpus_allowed_list:"))
        allowed = _ids(allowed_text)
        if not allowed or not set(allowed).issubset(online):
            raise ValueError("No consistent CPU snapshot")
        mask = ("Live snapshot of the app process", online_text, allowed_text)
    except (IndexError, StopIteration, ValueError, OSError):
        online = []
        mask = ("Example snapshot. The live CPU lists were unavailable", "0-3,6-9", "1,6-8")

    try:
        rows = []
        for cpu in online[:24]:
            base = _CPU / f"cpu{cpu}" / "topology"
            pkg = int((base / "physical_package_id").read_text())
            core = int((base / "core_id").read_text())
            siblings = _ids((base / "thread_siblings_list").read_text())
            if min(pkg, core) < 0 or cpu not in siblings:
                raise ValueError("Incomplete topology")
            rows.append((cpu, pkg, core, siblings))
        if len(rows) < 2:
            raise ValueError("Need two distinct logical CPUs for the comparison")
        # Avoid presenting a guessed relationship on unusual or changing hosts.
        for a, pkg, core, siblings in rows:
            for b, other_pkg, other_core, _ in rows:
                if ((pkg, core) == (other_pkg, other_core)) != (b in siblings):
                    raise ValueError("Ambiguous package/core labels")
        source = "Live sysfs snapshot"
        if len(online) > len(rows):
            source += " · first 24 online CPUs only"
    except (OSError, ValueError):
        rows = [(0, 0, 3, [0, 4]), (2, 1, 3, [2, 6]),
                (4, 0, 3, [0, 4]), (6, 1, 3, [2, 6])]
        source = "Example topology · two unambiguous live rows unavailable"
    return source, rows, mask


_SOURCE, _ROWS, _MASK = _snapshot()


def _topology_quiz():
    table = "\n".join(f"{cpu:>4} {socket:>7} {core:>5}" for cpu, socket, core, _ in _ROWS)
    n = len(_ROWS)
    cores = len({(socket, core) for _, socket, core, _ in _ROWS})
    # Each wrong pair differs even when each core exposes just one CPU.
    guesses = [(n - 1, cores), (n, cores + 1), (n, cores), (n + 1, cores)]
    return dict(
        id="count-the-rows", kind="quiz", block=2, minutes=35,
        title="Count CPUs without double counting", skill="H102.1",
        theory="""## One machine, three labels

A logical CPU is a place where Linux can schedule a thread. A core is the execution hardware. Some cores expose two or more hardware threads, so two logical CPUs can share a core. A package can contain many cores.

```text
Package 0                 Package 1
  Core 3                    Core 3
    CPU 0   CPU 4             CPU 2   CPU 6
```

This miniature machine has four logical CPUs and two labelled cores. The number 3 appears twice because a core number can be local to a package. For this exercise count distinct pairs of package and core labels. In a VM, those labels describe what the guest sees. They cannot tell you how many real chips are in the building.

## Ask Linux

Open Terminal. The shell is the program waiting for your command. Type this line and press Enter. Leave out any prompt characters.

```text
lscpu -e=CPU,SOCKET,CORE,ONLINE --physical
```

The first word names a program. The rest choose columns and request hardware labels. Ignore offline rows. For this exercise SOCKET corresponds to our package label. If the command is unavailable, use the captured rows below.""",
        prompt=f"""Make two tallies on paper. Give each row one vote for a logical CPU. Give a pair of package and core labels a vote only on its first appearance. Circle a repeated pair or note that there is none.

**{_SOURCE}**

```text
 CPU PACKAGE  CORE
{table}
```

Compare with your terminal. If the lists differ, record which IDs changed. Answer for the displayed rows alone.""",
        question="How many logical CPUs and distinct (package, core) pairs are shown?",
        choices=[f"{logical} logical CPUs, {count} distinct pairs" for logical, count in guesses],
        answer=2,
        hints=[
            "Count rows first. A CPU number is a label. There can be gaps in the numbering.",
            "Cross out duplicates only in the last two columns taken together.",
        ],
        explain=f"""There are {n} CPU rows. Keeping only the first appearance of each package/core pair leaves {cores} pairs. One logical CPU can belong to just one of those pairs in this table. Tomorrow you'll check that grouping with another kernel export.

A useful control is to permute the rows. Neither count should change.""",
    )


def _siblings_quiz():
    cpu, pkg, core, sibs = _ROWS[0]
    # Prefer a genuine sibling. A machine without SMT still has a valid task.
    other = next((r for r in _ROWS[1:] if r[0] in sibs), _ROWS[1])
    peer, pkg2, core2, sibs2 = other
    same = peer in sibs
    verdict = ("They share the reported core." if same else "They belong to different reported cores.")
    def labels(values):
        return ", ".join(map(str, values))

    return dict(
        id="sibling-test", kind="quiz", block=2, minutes=35,
        title="Two numbers, one core?", skill="H102.2",
        theory="""## Look for each CPU in the other's list

On Linux, sysfs presents kernel information as files. Reading one is a question to the kernel. The program `cat` prints a file's contents in your terminal.

For each logical CPU, `thread_siblings_list` identifies the hardware threads on the same reported core, including itself. Linux often compresses consecutive IDs. A list `2-4,8` means 2, 3, 4 and 8. The upper endpoint **is included** here, unlike the half-open C fields you just drew.

```text
Logical CPU   Sibling list
     3           3,11
     5           5,13
    11           3,11
```

CPUs 3 and 11 share a core in that example. Consecutive numbering would have been a poor way to guess.""",
        prompt=f"""Read both paths below in your terminal when the IDs exist on your machine. Compare membership in each direction. Then check the package/core pairs. If you have only one CPU or an example fixture, use the printed data for any unavailable row.

```text
cat /sys/devices/system/cpu/cpu{cpu}/topology/thread_siblings_list
cat /sys/devices/system/cpu/cpu{peer}/topology/thread_siblings_list
```

**{_SOURCE}** with ranges expanded

```text
CPU {cpu}   package {pkg}   core {core}   siblings {{{labels(sibs)}}}
CPU {peer}   package {pkg2}   core {core2}   siblings {{{labels(sibs2)}}}
```

Sketch the two placements. Which facts still need measurement before choosing the faster pair of workers?""",
        question=f"What can you establish about CPU {cpu} and CPU {peer} from these two rows?",
        choices=[
            "They are two names for a single logical CPU.",
            "They are distinct logical CPUs on one reported core.",
            "These IDs guarantee the same runtime on any program.",
            "They are distinct logical CPUs on different reported cores.",
        ],
        answer=1 if same else 3,
        hints=[
            f"Look for {peer} in the first list. Is {cpu} also in the second list?",
            "Two different logical IDs can share one core. Membership in the same sibling set settles this example.",
        ],
        explain=f"""{verdict} CPU {peer} {'appears' if same else 'does not appear'} in the sibling list for CPU {cpu}. The package/core labels agree with the membership test.

This tells you about placement. A claim about runtime would need a fixed workload, a comparison placement and repeated timings. A guest's labels also need not match the host.""",
    )


def _affinity_quiz():
    source, online, allowed = _MASK
    n = len(_ids(online))
    m = len(_ids(allowed))
    return dict(
        id="allowed-list", kind="quiz", block=1, minutes=25,
        title="Which CPUs can take my work?", skill="L101.6",
        theory="""## Three different questions

Yesterday we asked which hardware threads share a core. Today the operating system gets a vote.

- **Online** means Linux currently has the logical CPU up.
- **Allowed** means this particular thread is permitted to run on that CPU.
- **Running** means a thread is actually executing there at an instant.

A thread with access to eight CPUs can still execute on only one at once. An affinity mask is a set of permitted IDs. A CPU time quota is a separate budget and cannot be read off that mask.

## Compare two views

```text
cat /sys/devices/system/cpu/online
grep '^Cpus_allowed_list:' /proc/self/status
```

The second command asks `grep` to print the line beginning with the quoted name. The caret means “beginning of line”. The shell's single quotes pass the pattern through unchanged. The kernel resolves `self` for the reader, so the second file describes grep. A new command normally inherits the launching thread's affinity.

A terminal, a web service and its test runner can have different masks. This is why you record the observer alongside each result.""",
        prompt=f"""Record the two terminal results, then compare them with this capture. Count a range such as 4–6 as three IDs. Mark any online ID missing from the allowed list. If there are none, state that explicitly.

**{source}**

```text
online              {online}
Cpus_allowed_list   {allowed}
```

Answer from the capture, even if your own terminal differs.""",
        question="How many online logical CPUs and how many allowed placements does this capture report?",
        choices=[f"{n} online, {m} allowed", f"{n + 1} online, {m} allowed",
                 f"{n} online, {m - 1} allowed", f"{n + 1} online, {m + 1} allowed"],
        answer=0,
        hints=[
            "Count each comma-separated piece. A number by itself adds one.",
            "A range a–b contributes b minus a plus one. Count the two lines separately.",
        ],
        explain=f"""The online pieces sum to {n}, and the allowed pieces sum to {m}. {'The lists agree in this snapshot. A more restricted child could see a different mask on the same system.' if n == m else 'The allowed set excludes some online CPUs. That can be intentional placement policy.'}

If your process context differs from the app's, keep both observations. One output alone cannot establish what every other thread may use.""",
    )


def _child_quiz():
    first = _ids(_MASK[2])[0]
    return dict(
        id="one-worker", kind="quiz", block=2, minutes=25,
        title="Shrink one worker's world", skill="L101.6",
        theory="""## Change one thing

`taskset -c ID command` launches just that command with the specified CPU list. Pick an ID that is already allowed. You need no administrator rights for this local exercise. Never target an existing process.

Sketch three rows before you run anything. Predict which row should change. A good experiment also checks what should stay the same.

```text
shell
 ├─ grep              before
 ├─ taskset → grep    one chosen CPU
 └─ grep              after
```

Each grep reports its own mask. A child inheriting a restricted mask does not shrink the shell's mask in return.""",
        prompt=f"""In your terminal, run the first line. Check that CPU {first} is allowed there. If necessary replace {first} in the second line with the first ID from your terminal's own list.

```text
grep '^Cpus_allowed_list:' /proc/self/status
taskset -c {first} grep '^Cpus_allowed_list:' /proc/self/status
grep '^Cpus_allowed_list:' /proc/self/status
```

If taskset is unavailable, the call is denied or the mask already has only one member, use the exercise fixture and record that you worked from it. Compare before and after. Check the system's online list separately.""",
        question="On a stable fixture with online CPUs 0–7 and an initial mask of 1,3,6, which three lists do you expect if the middle command successfully selects CPU 3?",
        choices=[
            "1,3,6 then 3 then 3",
            "0–7 then 3 then 0–7",
            "1,3,6 then 3 then 1,3,6",
            "1,3,6 then 1,3,6 then 1,3,6",
        ],
        answer=2,
        hints=[
            "The three readers are separate commands launched by the same shell.",
            "Only the middle reader is launched by taskset. Consider what the last reader inherits.",
        ],
        explain="""The fixture gives 1,3,6 then 3 then 1,3,6. The first and last readers inherit the shell's unchanged mask. The middle one has precisely one allowed placement. The system's online list stays 0–7.

Save your three real outputs if available. Label any fixture result separately. This experiment answers a placement question and makes no claim about achieved CPU time.""",
    )


# Tiny oracles keep the examples and the tests on the same contract.
_RECORDS = [
    ("First message", "A,07,120"),
    ("No delimiter", "HELLO"),
    ("A single digit", "0"),
    ("One comma", "1,2"),
    ("Unequal lengths", "abcd,Z,123,GG"),
    ("Repeated values", "9,9,9,9,9"),
    ("Last byte at the limit", "A" * 64),
    ("One byte after a long field", "Z" * 62 + ",7"),
    ("First and last", "3," + "Z" * 60 + ",8"),
    ("Many short fields", "k," * 31 + "x"),
]


def _first_case(label, text):
    first = text.partition(",")[0]
    return label, text + "\n", f"{len(first)} {text.count(',')}\n"


def _field_case(label, text):
    parts = text.split(",")
    rows = []
    start = 0
    for part in parts:
        rows.append(f"{start} {len(part)}\n")
        start += len(part) + 1
    return label, text + "\n", "".join(rows)


def _review(question, choices, answer, explain):
    return dict(question=question, choices=choices, answer=answer, explain=explain)


_DAY5 = dict(
    day=5, title="Give every byte an index",
    goal="Use an index only inside its valid range, then distinguish logical CPU labels from counts.",
    tasks=[
        dict(
            id="byte-map", kind="quiz", block=1, minutes=15,
            title="Where does the message end?", skill="C102.1",
            theory=r"""## A row of boxes

You already know how to name one integer. An array gives a row of objects of the same type one name. Write `int seats[4] = {21, 16, 8, 4};`. Then `seats[0]` is 21 and `seats[3]` is 4. The index counts how far you moved from the beginning. At the beginning you moved zero places.

A `char` occupies one C byte. This week every character in our input is one ASCII byte. The initializer below creates a C string, including a final zero byte.

```c
char line[12] = "A,07,120";
```

```text
index   0   1   2   3   4   5   6   7   8   9  10  11
byte    A   ,   0   7   ,   1   2   0  NUL  ·   ·   ·
        |-------- 8 data bytes -------|  |  |--spare--|
                                      end marker
```

The two printed zeros are the digit `'0'`. The marker `'\0'` is the zero byte. The remaining three slots in this initialised array are also zero-filled, but they are outside the message.

A length describes useful data. A capacity describes space you own. On this machine `sizeof line` gives 12, the storage occupied by this array. For ordinary text, the string length counts bytes before the first zero. It is 8 here.""",
            prompt=r"""Draw the boxes for a fresh message. Mark both commas and the first zero byte. Name the last index you could read from the array, then the last index that actually belongs to the message.

```c
char s[9] = "B,3,0";
```

A legal array access can still give a wrong answer. Reading an index outside the whole array has undefined behaviour in C, so never try to learn its value by experiment.""",
            question="What are s[4], the index of the first NUL and the array capacity, in order?",
            choices=["The digit zero, 4, 5", "NUL, 5, 9", "The digit zero, 5, 9", "The digit zero, 6, 9"],
            answer=2,
            hints=[
                "Count commas as characters, too. Start labelling at zero.",
                "The end marker comes immediately after the data. The declaration fixes the storage.",
            ],
            explain=r"""Index 4 stores the last digit `'0'`. Index 5 is the first zero byte. The nine slots run from 0 through 8. A loop reading this message must stop before 5.

Try the same drawing with `char line[] = "OK";`. Without an explicit capacity the compiler makes space for O, K and the terminator, giving three bytes.""",
        ),
        dict(
            id="safe-lookup", kind="code", block=1, minutes=25,
            title="Do we own that byte?", skill="C102.2",
            theory=r"""## Decide before indexing

Here's a familiar admission rule in a new costume. A position belongs to the message when it lies at or above zero and strictly below its length. The notation `[0, n)` includes 0 and excludes n. This is a half-open interval.

```c
char word[] = "DOG";
int i = 1;
if (i >= 0 && i < 3) {
    printf("%c\n", word[i]);
}
```

`%c` prints one character, so the example prints O. The expression `a && b` is true only when both operands are true. If the first is false, C skips the second. Test the index before the first read. Checking after you fetch the byte is too late.

In the starter the first two lines of `main` read one integer. The `&` lets `scanf` store the result in a variable. Keep this recipe for now.""",
            prompt=r"""Read a single integer position from −100 through 100. The message is the fixed ASCII string `A,07,120`, held in a 12-byte array. Print the character at that position on its own line if the position belongs to the eight data bytes. Otherwise print `OUT`.

- Input `1` gives `,`.
- Input `7` gives `0`.
- Input `8` gives `OUT`.

Use the array and one indexed read. Avoid a branch for every possible position. After passing, draw your guard on the row of boxes.""",
            starter=r'''#include <stdio.h>

int main(void) {
    int index;
    if (scanf("%d", &index) != 1) return 1;
    char line[12] = "A,07,120";
    /* Check the position before reading the character. */
    return 0;
}
''',
            solution=r'''#include <stdio.h>

int main(void) {
    int index;
    if (scanf("%d", &index) != 1) return 1;
    char line[12] = "A,07,120";
    const int length = 8;
    if (index >= 0 && index < length) {
        printf("%c\n", line[index]);
    } else {
        printf("OUT\n");
    }
    return 0;
}
''',
            cases=[(f"Lookup {i}", f"{i}\n", ("A,07,120"[i] if 0 <= i < 8 else "OUT") + "\n")
                   for i in (1, 7, 8, -1, 0, 2, 3, 4, 5, 6, 11, 12, -100, 100)],
            hints=[
                "Mark the two values immediately outside the allowed interval. They are −1 and 8.",
                "Use one if with a lower and an upper test joined by &&. Read line[index] inside the accepted branch.",
                r'Use printf("%c\n", line[index]) for a valid position. The other branch prints the three letters OUT.',
            ],
            explain="""The lower bound prevents a negative offset. The upper bound excludes both the end marker and spare storage. A comparison with the array's capacity alone would let index 8 through. Keep the length next to its meaning. The keyword `const` tells the compiler we do not intend to change it.

A fresh test for yourself is to change the record and length together while leaving the guard alone.""",
        ),
        dict(
            id="rewind", kind="code", block=1, minutes=35,
            title="Rewind a row of readings", skill="C102.1",
            theory=r"""## Saving values for later

A stream remembers nothing for you. To print its previous values in reverse order, store them as they arrive. Here is how to load three integers into an array.

```c
int sample[3];
for (int i = 0; i < 3; i++) {
    if (scanf("%d", &sample[i]) != 1) return 1;
}
```

Read the loop header from left to right. Initialise i once. Before each trip test `i < 3`. After the body, `i++` adds one. The expression `&sample[i]` names the destination for this read in exactly the way `&change` named a single variable yesterday.

Trace 14, −2, 9. Immediately after the second read only positions 0 and 1 are usable. An uninitialised automatic array does not come with a row of reliable zeros. An empty sequence needs no array reads at all.

Where yesterday’s while loop let the input decide when to stop, a for loop helps when you already know the number of trips. A descending loop can subtract one using `i--`. Use a signed `int` for today's small index. Before the code, make a list of the positions you need for n equal to 0, 1 and 3.""",
            prompt="""The first integer n is between 0 and 8 inclusive. Exactly n readings follow, each between −999 and 999. Read them into a fixed array of eight integers. Print the readings in reverse order, **one per line**, then print `END` on its own line. No prompts.

```text
Input
3 14 -2 9

Output
9
-2
14
END
```

For input `0` print only `END`. After the tests pass, explain what prevents an access to position −1 and what prevents a load from an unwritten slot.""",
            starter=r'''#include <stdio.h>

int main(void) {
    int n;
    if (scanf("%d", &n) != 1) return 1;
    /* Reserve space, load n readings, then walk them backwards. */
    printf("END\n");
    return 0;
}
''',
            solution=r'''#include <stdio.h>

int main(void) {
    int n;
    if (scanf("%d", &n) != 1) return 1;
    int sample[8];
    for (int i = 0; i < n; i++) {
        if (scanf("%d", &sample[i]) != 1) return 1;
    }
    for (int i = n - 1; i >= 0; i--) {
        printf("%d\n", sample[i]);
    }
    printf("END\n");
    return 0;
}
''',
            cases=[
                (f"Replay {len(values)} readings", " ".join(map(str, [len(values), *values])) + "\n",
                 "".join(f"{value}\n" for value in reversed(values)) + "END\n")
                for values in ([14, -2, 9], [], [0], [12, 14], [1, 0, 1, 0], [9, 9, 0, -1, 10],
                               [-999, 999, 0, 8, 6, 23], [33, 11, 33, 22, 77, 99, 55], list(range(-4, 4)))
            ],
            hints=[
                "Use two loops. The first stores each new value. The second reads only those positions.",
                "With n values the last written index is n − 1. For n = 0 that is already negative.",
                "Start the second loop at int i = n - 1, run while i >= 0, then decrement i. Use %d to print the value in the slot.",
            ],
            explain="""After the load loop, exactly the first n slots contain readings. The output loop walks the same slots backwards. For zero readings its first comparison is false. A test like i > 0 would lose the first value. Starting at n would read unwritten or unowned memory.

Try a different loop shape on paper. Start with n unprinted items. While that count is positive, subtract one and use the new count as the index.""",
        ),
        dict(
            id="comma-scout", kind="code", block=2, minutes=40,
            title="Find the first boundary", skill="C102.3",
            theory=r"""## A character can be a boundary

Scan a message once and keep two facts. How many commas have we seen? Where did the first one occur? Only one of those facts should change at the second comma.

```text
offset   0 1 2 3 4 5 6 7
byte     A , 0 7 , 1 2 0
           ^     ^
           first second
```

The first field starts at 0 and ends just before the first comma. Its length is the comma's index. Without any comma the end boundary is n.

The supplied reader loads one line. Two pieces of notation matter. In `(ch = getchar())` the call stores its result in ch, and the expression has that same value. The outer comparison can test it immediately. In `ch != EOF`, the two symbols `!=` mean “is different from”.

`getchar()` returns the next byte as an integer, or the distinct value `EOF` when the input ends or a read fails. The fixture promises valid input. The loop stops on the newline `'\n'` or EOF. It guards capacity before each write. `(char)ch` converts the known ASCII value to a character.

No terminator has been stored. You already have the payload length n. Reading until a zero byte here would be a bug.""",
            prompt=r"""Input is one line of 0–64 ASCII letters, digits and commas. A final newline is optional and is outside the message. Print two decimal numbers separated by one space. First the length of the first field, then the total number of commas.

- `A,07,120` gives `1 2`.
- `HELLO` gives `5 0`.
- `,Z` gives `0 1`.

Keep the provided reader. Scan its n bytes once. Look for the character literal `','`. Use `==` for a comparison. If your first field keeps growing, trace the state before and after the second comma.""",
            starter=r'''#include <stdio.h>

int main(void) {
    char line[64];
    int n = 0;
    int ch;
    while ((ch = getchar()) != EOF && ch != '\n') {
        if (n == 64) return 1;
        line[n] = (char)ch;
        n++;
    }
    /* Scan the first n bytes. Print the length and the comma count. */
    return 0;
}
''',
            solution=r'''#include <stdio.h>

int main(void) {
    char line[64];
    int n = 0;
    int ch;
    while ((ch = getchar()) != EOF && ch != '\n') {
        if (n == 64) return 1;
        line[n] = (char)ch;
        n++;
    }
    int first = n;
    int commas = 0;
    for (int i = 0; i < n; i++) {
        if (line[i] == ',') {
            if (commas == 0) first = i;
            commas++;
        }
    }
    printf("%d %d\n", first, commas);
    return 0;
}
''',
            cases=[_first_case(*case) for case in _RECORDS + [
                ("Empty first field", ",Z"), ("Empty line", ""), ("Only separators", "," * 64),
                ("Final separator", "ABC,"), ("Adjacent commas", "A,,,Z"),
            ]] + [("No final newline", "AB,7", "2 1\n"), ("No bytes at all", "", "0 0\n")],
            hints=[
                "What length should survive if the loop never sees a comma? Set that answer before entering the loop.",
                "Just before a comma, a count of zero tells you that this is the first one.",
                "Set first to n and commas to 0. At a comma, save i only if commas is still zero. Then increase commas.",
            ],
            explain="""The first boundary starts at n. It moves once at the first comma. Every comma adds one to the count, including adjacent ones. The counter also answers whether we already saved a position, so we can avoid an extra flag.

The scan needs constant additional storage. A follow-up is to perform it as the reader loads bytes. Which task from today genuinely needed to keep all its values?""",
        ),
        _topology_quiz(),
    ],
    review=[
        _review("The string `CAT` initialises a character array with no explicit size. How many slots does it get?",
                ["2", "3", "4", "The compiler chooses at random"], 2,
                "The three letters are followed by a zero byte."),
        _review("A reading buffer has capacity 12, with the first three readings valid. Which is the last valid index?",
                ["2", "3", "11", "12"], 0, "The useful prefix starts at zero and stops before three."),
        _review("A fixed-size message contains the three bytes X, Y and Z. No terminator was stored. How do you visit it safely?",
                ["Continue until a zero byte", "Visit indices 0, 1, 2", "Read index 3 to check the boundary"], 1,
                "The length is sufficient. Index three is outside this three-byte message."),
        _review("Rows carry (package, core) labels (0,3), (0,3), (1,3). How many distinct pairs?",
                ["One", "Three", "Unknown", "Two"], 3,
                "There are two distinct pairs. A local core label can repeat across packages."),
    ],
)


def _pair_case(label, first, second, verdict):
    return label, " ".join(map(str, first + second)) + "\n", verdict + "\n"


_DAY6 = dict(
    day=6, title="What counts as the same thing?",
    goal="Describe fields without copying them and test whether two logical CPUs share a reported core.",
    tasks=[
        dict(
            id="field-trace", kind="quiz", block=1, minutes=20,
            title="Draw the gaps", skill="C102.3",
            theory="""## The gap after the last byte

A common mistake is to label only the bytes. Try labelling the gaps too. There are nine boundaries around eight bytes.

```text
boundary  0   1   2   3   4   5   6   7   8
          | A | , | 0 | 7 | , | 1 | 2 | 0 |
field     [---)   [-------)   [-----------)
```

A slice [start, end) begins at start and stops just before end. The middle slice [2, 4) contains bytes 2 and 3. Its length is 4 − 2 = 2. It includes both digits of 07, including the leading zero.

A field can travel around your program as two small numbers while its text stays in the original array. The pair (2, 2) means start 2 and length 2. With that convention a field ending at n is legal even though reading byte n would be a mistake.

## Check the arithmetic

For any three nonempty fields the sum of their lengths plus the two separating commas must give the original byte count. This catches a dropped byte. It can miss a field that starts in the wrong place, so check the actual slices as well.""",
            prompt="""Draw all nine boundaries around `xy,Q,789`. Write the three half-open ranges. Convert them to pairs of start and length, then point to each field's first and final byte. The commas do not belong to any field.""",
            question="Which three pairs describe xy,Q,789 in (start, length) form?",
            choices=[
                "(0,2)  (3,1)  (5,3)",
                "(0,2)  (3,4)  (5,8)",
                "(0,2)  (2,1)  (4,3)",
                "(1,2)  (4,1)  (6,3)",
            ],
            answer=0,
            hints=[
                "A field after a comma starts one byte beyond that comma's position.",
                "Each number on the right must count bytes in that field. Subtract its start from its end.",
            ],
            explain="""The ranges are [0, 2), [3, 4) and [5, 8). Subtract left from right to obtain lengths 2, 1 and 3. Their sum is six. Put the two commas back and the whole record has eight bytes. The last data index is 7.""",
        ),
        dict(
            id="field-boundaries", kind="code", block=1, minutes=55,
            title="Split a record without copying", skill="C102.3",
            theory=r"""## Turn yesterday's scanner into a parser

Yesterday a single saved offset was enough. Now there can be many pairs. Keep two parallel arrays, one for starts and one for lengths. Use a shared field count. At any moment a count of k means that entries 0 through k−1 in both arrays describe completed fields.

```text
message     B B , 4 , 1 9
index       0 1 2 3 4 5 6
at comma 2  first field begins at 0 and ends at 2
at comma 4  next field begins at 3 and ends at 4
at end 7    last field begins at 5 and ends at 7
```

That final field matters. Think of n as a closing boundary supplied for free. You can handle it after your loop, or loop over all n+1 boundaries. In the second design exploit short-circuit evaluation. For `a || b`, C skips b when a is true. So `i == n || line[i] == ','` does not inspect `line[n]` at the final boundary.

## Store and inspect

With `int starts[32];` and `int lengths[32];`, the two entries at index k belong together. Store both before incrementing the field count. Print with `printf("%d %d\n", starts[k], lengths[k]);`.

The input limit here guarantees at most 32 nonempty fields. Can you prove it by drawing the shortest possible record with 33? Empty fields and overflow handling get their own exercises next week.""",
            prompt="""Read one line of 1–64 ASCII letters, digits and separating commas. There is at least one field and all fields are nonempty. The final newline is optional. The reader from yesterday is included.

Return **one line per field** in input order. Print its zero-based start and length as two integers separated by a space. Preserve the original bytes. Store the pairs first and print them in a separate loop.

```text
Input
A,07,120

Output
0 1
2 2
5 3
```

The grader checks the printed pairs. For your design check, show that the scanner never writes to the input, and that your count always lies between 0 and 32. Use a diagram of the case with just one field to defend the final boundary.""",
            starter=r'''#include <stdio.h>

int main(void) {
    char line[64];
    int n = 0;
    int ch;
    while ((ch = getchar()) != EOF && ch != '\n') {
        if (n == 64) return 1;
        line[n] = (char)ch;
        n++;
    }
    /* Store (start, length) for each field. Then print the pairs. */
    return 0;
}
''',
            solution=r'''#include <stdio.h>

int main(void) {
    char line[64];
    int n = 0;
    int ch;
    while ((ch = getchar()) != EOF && ch != '\n') {
        if (n == 64) return 1;
        line[n] = (char)ch;
        n++;
    }

    int starts[32], lengths[32];
    int count = 0;
    int start = 0;
    for (int i = 0; i <= n; i++) {
        if (i == n || line[i] == ',') {
            if (count == 32) return 1;
            starts[count] = start;
            lengths[count] = i - start;
            count++;
            start = i + 1;
        }
    }
    for (int k = 0; k < count; k++) {
        printf("%d %d\n", starts[k], lengths[k]);
    }
    return 0;
}
''',
            cases=[_field_case(*case) for case in _RECORDS + [
                ("Three fields from the drawing", "BB,4,19"),
                ("Leading zero survives", "00071,K,Z9"),
                ("All 32 slots", "k," * 31 + "ab"),
            ]] + [("Without newline", "A,02,3", "0 1\n2 2\n5 1\n")],
            hints=[
                "Start the first field at zero. What value of i ends that field? Where must the next one begin?",
                "At each boundary, save start and i − start in the current result slot. Increase count. The next field starts at i + 1.",
                "Include the boundary at n. Test i == n first in the || expression to avoid reading past the last byte. Print count saved pairs in a second loop.",
            ],
            explain="""At a comma or the end, bytes from start up to but excluding i form precisely one field. The two output arrays change together. On the last boundary we never read past the array. The unused final value of start is just an integer.

Thirty-three nonempty fields require 33 data bytes and 32 separators, at least 65 bytes. The contract therefore makes 32 slots enough. A guard before storing keeps the implementation safe if that contract is later loosened. Adjacent commas change this bound dramatically. As an optional paper exercise, trace `,A,,B,`. When two boundaries meet, i equals start. Subtracting them produces a zero length. The final empty field starts at 6, just past the payload, and needs no array read there.""",
        ),
        _siblings_quiz(),
        dict(
            id="pair-kind", kind="code", block=2, minutes=40,
            title="Choose a pair of workers", skill="H102.5",
            theory=r"""## Give your topology rules an executable form

A scheduler's CPU ID, a package number and a local core number are different quantities. The two rows below label distinct cores even though their local core numbers agree.

```text
CPU    PACKAGE    CORE
  4          0       2
 11          1       2
```

Missing values cause another trap. Reporting −1 for two unknown packages gives you a pair of equal integers and no evidence of a shared package. Write down the evidence each verdict needs before coding.

The main function in the starter reads six integers. `scanf` returns the number of successful conversions, so comparing it with six checks the whole record. You write a function by value. For example, a function with return type `int` can return a small code such as 0, 1, 2 or 3. Keep printing in the caller.

We will add cache-sharing decisions later. For this exercise the input model states that package and core together identify one core when both are known.""",
            prompt="""Read two records from the same snapshot, written as six integers `cpuA packageA coreA cpuB packageB coreB`. CPU IDs are nonnegative. Package and core labels may each be −1 for unknown. Other values are from 0 through 9999.

Print one word, using the first applicable rule below.

- `SAME` when the two CPU IDs are identical.
- `APART` when both packages are known and different, even with missing core labels.
- `UNKNOWN` when any topology label is missing after those checks.
- `SIBLINGS` when both package and core labels match.
- `APART` otherwise.

For `4 0 2 11 1 2` print `APART`. For `4 0 2 9 0 2` print `SIBLINGS`. After passing, try the two rows from your own machine on paper. Explain which missing facts could change the result.""",
            starter=r'''#include <stdio.h>

/* Write a decision function above main. */

int main(void) {
    int a, pa, ca, b, pb, cb;
    if (scanf("%d%d%d%d%d%d", &a, &pa, &ca, &b, &pb, &cb) != 6) return 1;
    /* Call your function and print its verdict. */
    return 0;
}
''',
            solution=r'''#include <stdio.h>

/* 0 same CPU, 1 distinct cores, 2 insufficient labels, 3 siblings. */
int classify(int a, int pa, int ca, int b, int pb, int cb) {
    if (a == b) return 0;
    if (pa >= 0 && pb >= 0 && pa != pb) return 1;
    if (pa < 0 || pb < 0 || ca < 0 || cb < 0) return 2;
    if (ca == cb) return 3;
    return 1;
}

int main(void) {
    int a, pa, ca, b, pb, cb;
    if (scanf("%d%d%d%d%d%d", &a, &pa, &ca, &b, &pb, &cb) != 6) return 1;
    int kind = classify(a, pa, ca, b, pb, cb);
    if (kind == 0) printf("SAME\n");
    else if (kind == 1) printf("APART\n");
    else if (kind == 2) printf("UNKNOWN\n");
    else printf("SIBLINGS\n");
    return 0;
}
''',
            cases=[
                _pair_case("Local number repeats", (4, 0, 2), (11, 1, 2), "APART"),
                _pair_case("One reported core", (4, 0, 2), (9, 0, 2), "SIBLINGS"),
                _pair_case("One ID", (4, 0, 2), (4, 0, 2), "SAME"),
                _pair_case("One ID with gaps in metadata", (6, -1, -1), (6, -1, -1), "SAME"),
                _pair_case("Two unknown labels", (17, -1, 5), (23, -1, 5), "UNKNOWN"),
                _pair_case("Different packages settle it", (0, 2, -1), (5, 3, -1), "APART"),
                _pair_case("One core hidden", (0, 0, 0), (42, 0, -1), "UNKNOWN"),
                _pair_case("One package hidden", (72, -1, 0), (5, 3, 0), "UNKNOWN"),
                _pair_case("Both core labels hidden", (2, 0, -1), (3, 0, -1), "UNKNOWN"),
                _pair_case("One package, two cores", (42, 9, 1), (50, 9, 2), "APART"),
                _pair_case("IDs far apart", (9999, 0, 0), (0, 0, 0), "SIBLINGS"),
            ],
            hints=[
                "Write four example pairs on paper. Decide the answer before trying to combine Boolean tests.",
                "Test identity first, then the case where both package numbers are known and different. Missing labels matter only after those two cases.",
                "After missing labels have been ruled out, the packages must already be equal. Only one comparison between core IDs remains.",
            ],
            explain="""The order of the guards removes uncertainty one piece at a time. If both package labels are available and different, we already know the answer. A broad missing-data check placed earlier would throw that information away. On the final branch we have two known, distinct IDs with complete labels in one package.

The numeric codes are internal to our first version. Later we will replace them with named alternatives to make the caller easier to read.""",
        ),
    ],
    review=[
        _review("In A,004,Z which pair describes the second field as (start, length)?",
                ["(2,5)", "(1,3)", "(2,3)", "(3,3)"], 2,
                "The commas are at 1 and 5. The second field spans positions 2, 3 and 4."),
        _review("A line contains n bytes. Which test protects line[i] when i reaches n? Assume i starts at zero and never exceeds n.",
                ["line[i] == ',' || i == n", "i == n || line[i] == ','", "i <= n && line[i] == ','"], 1,
                "The left side of || is true at n, so C skips the access on the right."),
        _review("The sibling list for logical CPU 1 is 1,9. Which placement puts two workers on the same reported core?",
                ["1 and 2", "0 and 1", "1 and 9"], 2,
                "A sibling list identifies the logical CPUs on one reported core."),
        _review("Two distinct logical CPUs both report package 0, core −1. The model uses −1 for missing metadata. What follows?",
                ["A shared core", "Different cores", "They are one logical CPU", "The core relationship is unknown"], 3,
                "The package alone cannot establish which local cores the two CPUs use."),
    ],
)


def _mask_case(label, online, allowed):
    # Input lists have distinct elements within each list but arbitrary order.
    values = [len(online), len(allowed), *online, *allowed]
    common = sorted(set(online) & set(allowed))
    first = common[0] if common else -1
    return label, " ".join(map(str, values)) + "\n", f"{len(common)} {first}\n"


def _ferry_case(label, people_cap, bike_cap, changes):
    rows = [f"{people_cap} {bike_cap}"]
    used = (0, 0)
    rejected = 0
    for dp, db in changes:
        rows.append(f"{dp} {db}")
        candidate = (used[0] + dp, used[1] + db)
        if all(0 <= value <= cap for value, cap in zip(candidate, (people_cap, bike_cap))):
            used = candidate
        else:
            rejected += 1
    return label, "\n".join(rows) + "\n", f"{used[0]} {used[1]} {rejected}\n"


_DAY7 = dict(
    day=7, title="The machine you actually get",
    goal="Distinguish topology from affinity, then apply the week's C skills to an unfamiliar two-limit problem.",
    tasks=[
        _affinity_quiz(),
        dict(
            id="sparse-mask", kind="code", block=1, minutes=50,
            title="Find a legal placement", skill="L101.6",
            theory=r"""## What a mask means

Suppose a launcher asks for a set of CPUs. Some might be offline. Which requests could the online list accommodate? Combine the sets before you decide.

```text
CPU ID       0  1  2  3  4  5  6  7
online       1  0  1  1  0  0  1  0
requested    0  0  1  0  0  1  1  0
both         0  0  1  0  0  0  1  0
```

A mask can be represented as an array indexed by CPU ID. Put a 1 at the ID to mean membership. In C the declaration `int seen[64] = {0};` sets the entire array to zero. Reading ID 42 means updating slot 42, even when 42 is the first thing you read.

The diagram has seven as the largest possible label. You will use 63. Our teaching model intersects two sets. Real Linux can impose additional restrictions such as a control group's CPU set. The previous quiz measured the effective result. This exercise models a requested set before the kernel decides.""",
            prompt="""Write a small C program. The first two integers n and m are the numbers of online and requested CPU IDs. Read n online IDs followed by m requested IDs. Counts lie in 0–64. Each ID lies in 0–63. IDs are distinct within each list and may arrive in any order. You receive individual integers, never compressed ranges.

Print the number of IDs in both lists, then the smallest such ID, separated by a space. If the intersection is empty print `0 -1`. These are fixture inputs. Your C program should not read the host.

```text
Input
4 3
0 2 3 6
6 5 2

Output
2 2
```

After passing, repeat with two lists you invented. Explain why the first matching input might be the wrong choice for the smallest legal ID.""",
            starter=r'''#include <stdio.h>

int main(void) {
    int n, m;
    if (scanf("%d%d", &n, &m) != 2) return 1;
    /* Read the two lists. Count common IDs and find the smallest one. */
    return 0;
}
''',
            solution=r'''#include <stdio.h>

int main(void) {
    int n, m;
    if (scanf("%d%d", &n, &m) != 2) return 1;
    int online[64] = {0};
    int wanted[64] = {0};
    for (int i = 0; i < n; i++) {
        int cpu;
        if (scanf("%d", &cpu) != 1) return 1;
        online[cpu] = 1;
    }
    for (int i = 0; i < m; i++) {
        int cpu;
        if (scanf("%d", &cpu) != 1) return 1;
        wanted[cpu] = 1;
    }
    int count = 0;
    int first = -1;
    for (int cpu = 0; cpu < 64; cpu++) {
        if (online[cpu] && wanted[cpu]) {
            if (count == 0) first = cpu;
            count++;
        }
    }
    printf("%d %d\n", count, first);
    return 0;
}
''',
            cases=[
                _mask_case("Two matches in reverse order", [0, 2, 3, 6], [6, 5, 2]),
                _mask_case("No shared label", [3, 8, 11], [12, 4, 10]),
                _mask_case("Empty lists", [], []),
                _mask_case("No requests", [3, 9], []),
                _mask_case("No online rows", [], [3, 9]),
                _mask_case("Only CPU zero", [0], [0]),
                _mask_case("Highest label", [63], [63]),
                _mask_case("Sparse labels", [63, 8, 2, 41], [57, 3, 2, 63]),
                _mask_case("Zero comes last", [0, 31, 4], [4, 31, 0]),
                _mask_case("Every slot", list(reversed(range(64))), list(range(64))),
                _mask_case("Even and odd", list(range(0, 64, 2)), list(range(1, 64, 2))),
                _mask_case("Two strides", list(range(1, 64, 3)), list(range(3, 64, 5))),
            ],
            hints=[
                "Give every possible ID a slot in each of two zero-initialised arrays.",
                "Read the first n integers into an online mask. For an ID x, mark online[x] = 1. Repeat for the requested mask.",
                "Scan slots 0 through 63 in order. At a slot marked in both masks, save its index on the first match and increment your counter on every match.",
            ],
            explain="""The fixed-size arrays separate input order from the label space. A scan in increasing ID order visits every potential candidate exactly once. The first success in that scan is therefore the minimum. Starting first at −1 covers an empty result because negative IDs are outside the contract.

A valid alternative marks only the online set, then checks requests as they arrive. In that design track a running minimum. Distinct requested IDs matter if you count this way.""",
        ),
        _child_quiz(),
        dict(
            id="ferry", kind="code", block=2, minutes=50,
            title="The last ferry", skill="C101.4",
            theory="""## Final independent round

Close your earlier code. Start from a blank C17 file. Use a pencil, the compiler and your own test cases. For a first independent attempt, leave the hints and worked solution closed. If you need help, use it, then plan a different unaided attempt later.

Take five minutes for a hand trace. Give yourself thirty minutes to implement, ten to challenge your code and five to explain it. The clock is a target. A correct solution is worth finishing even if you need longer.

Leave a brief note after your attempt. What must always be true after each request? Which tiny test would catch a solution that looked plausible but broke that promise?""",
            prompt="""At the dock there are two limits. A ferry can carry up to P people and B bicycles. It starts empty. A request is a pair of signed changes to the on-board counts. A positive change adds, a negative one removes, and a zero leaves that count unchanged. The two quantities are independent. Mixed signs are legal.

Accept a request only when **both** resulting counts are between zero and their respective limits, including both endpoints. Otherwise reject it once and leave both counts unchanged. Process requests in the order received.

The first input line contains P and B, each from 0 through 100. Then come 0 to 1,000 requests, one complete pair of integers per line until end of input. Each change is from −100 through 100. All input is well formed.

Print three decimal integers separated by spaces on a single line. Give the final people count, the final bicycle count and the number of rejected requests. Print nothing else.

```text
Input
5 2
3 1
2 2
-1 1
3 -2

Output
5 0 1
```

Once you pass, test two requests that give different results when reversed. Explain why combining the requests before processing them changes the problem.""",
            starter="",
            solution=r'''#include <stdio.h>

int fits(int count, int limit) {
    return count >= 0 && count <= limit;
}

int main(void) {
    int people_limit, bike_limit;
    if (scanf("%d%d", &people_limit, &bike_limit) != 2) return 1;

    int people = 0;
    int bikes = 0;
    int rejected = 0;
    int dp, db;
    while (scanf("%d%d", &dp, &db) == 2) {
        int next_people = people + dp;
        int next_bikes = bikes + db;
        if (fits(next_people, people_limit) && fits(next_bikes, bike_limit)) {
            people = next_people;
            bikes = next_bikes;
        } else {
            rejected++;
        }
    }
    printf("%d %d %d\n", people, bikes, rejected);
    return 0;
}
''',
            cases=[
                _ferry_case("Dockside example", 5, 2, [(3, 1), (2, 2), (-1, 1), (3, -2)]),
                _ferry_case("No requests", 5, 2, []),
                _ferry_case("Exactly full", 8, 3, [(8, 3)]),
                _ferry_case("Back to empty", 10, 4, [(10, 4), (-10, -4)]),
                _ferry_case("Too many bicycles", 8, 2, [(3, 1), (1, 2)]),
                _ferry_case("Too many people", 3, 9, [(3, 2), (1, 1)]),
                _ferry_case("Both fail together", 5, 2, [(6, 3)]),
                _ferry_case("Reject a bicycle removal", 20, 9, [(2, 2), (3, -3)]),
                _ferry_case("Reject a passenger removal", 6, 6, [(1, 1), (-2, 4)]),
                _ferry_case("Mixed directions", 8, 10, [(3, 4), (-3, 5), (3, -7)]),
                _ferry_case("Zero capacity", 0, 0, [(0, 0), (-1, -1), (1, 1), (0, 0)]),
                _ferry_case("Bicycles only", 0, 8, [(0, 3), (1, 1), (0, 5)]),
                _ferry_case("People only", 9, 0, [(3, 0), (5, 0), (-1, 1)]),
                _ferry_case("Order A", 5, 4, [(-1, 0), (1, 1)]),
                _ferry_case("Order B", 5, 4, [(1, 1), (-1, 0)]),
                _ferry_case("Limits of the input domain", 100, 100, [(100, 100), (0, 0), (-100, 0), (100, -100)]),
                _ferry_case("Many refusals", 12, 5, [(15, 1), (1, 7), (-10, 10), (1, 0)] * 20),
                _ferry_case("All requests count", 0, 0, [(1, 1)] * 1000),
            ],
            hints=[
                "Trace the example. After the second request, how many passengers are actually on the ferry?",
                "Read both limits once. Use a loop that continues while scanf successfully converts two changes. Write both proposed counts on paper before you decide.",
                "Make one joint decision. If both candidates fit, replace both counts. In the single other branch increment only the rejection count. Print the three totals after the loop.",
            ],
            explain="""In the example, (3,1) fits. The next proposal is (5,3), exceeding the bicycle limit, so the actual state remains (3,1). Then (2,2) and (5,0) both fit. Exactly one request failed.

The invariant is stronger than staying within the limits. After each input the counts reflect precisely the accepted pairs in order, and the tally counts each rejected pair once. One branch commits both changes and the other commits neither. The initial zero state satisfies the rule, and either branch preserves it.

Try limits 5 and 4 with requests (−1,0) then (1,1). Reversing those requests changes both the final people count and the rejection count. The input sums are identical.""",
        ),
    ],
    review=[
        _review("Which IDs does the Linux CPU list 1,4-6,9 contain?",
                ["1, 4, 6, 9", "1, 4, 5, 6, 9", "1, 2, 3, 4, 5, 6, 9"], 1,
                "The range 4–6 includes 4, 5 and 6. Singletons add 1 and 9."),
        _review("Which claim follows from a thread's allowed mask 2,6?",
                ["It executes on two CPUs simultaneously.", "The CPUs must be siblings.", "It may be scheduled on CPU 2 or CPU 6."], 2,
                "The mask describes eligible placements. It cannot establish core sharing or concurrent execution."),
        _review("A cargo bay holds 4 of 5 crates and 1 of 2 carts. A joint request adds 2 crates and removes 1 cart. What remains if requests are indivisible?",
                ["4 crates, 1 cart", "4 crates, 0 carts", "5 crates, 0 carts"], 0,
                "The crate limit fails, so the cart removal must also be rejected."),
        _review("Online IDs are 1,4,6,9. A launcher requests 9,3,6. In the two-mask model what is the lowest common ID?",
                ["3", "4", "6", "9"], 2,
                "Both 6 and 9 are shared. The first input encountered need not be the minimum."),
    ],
)


DAYS = [_DAY5, _DAY6, _DAY7]
