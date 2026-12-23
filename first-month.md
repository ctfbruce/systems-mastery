# Your first month

**Start with the scoreboard.** Keep just one unfinished task on your desk. When you finish it, read the next row. The numbers are practice days, so a day spent repairing a gap moves everything else along by one. There's no catch-up weekend.

Open the [skill map](skill-map.html) for each three-digit topic. The [CPU affinity probe](labs/linux.md#l01--how-many-cpus-do-you-get) is available for days 20 and 27. These 28 sessions sample the first topics. Leave unfinished skills available for later practice. Run `./mastery` for the first seven sessions with lessons, hints, working files and grading. The remaining sessions are study plans. Each row gives you a destination and a way to check it. Use the [daily routine](docs/guide.md#the-original-first-week) for review and breaks.

## Day one up close

A stadium has 100 seats. A group can enter only if **everyone** in the group fits. What should the board say if 70 people arrive, another 40 try to enter, and then 20 leave? A surprising number of plausible programs put 80 people in the stadium.

1. **Predict on paper.** Draw three rows with the old count, requested change, proposed count and accepted count. Work out the rejection count separately.
2. **First block.** Start the scoreboard in `main.c`. Print an initial count, change it and predict the printout. Repair a compiler diagnostic. Compute the old count and the proposed count separately.
3. **Second block.** Decide whether one group fits. Try each change with the previous accepted count. Work out how many complete rows of eight remain available. Save input loops and reusable functions for later.
4. **Check.** The scores should be 70, 70, 50 with one rejection. A program that changes the second score to 100 has silently split a group. Invent a smaller example that exposes the same error.

<details>
<summary>If you're stuck, open just the first hint</summary>

Give the proposed count a name of its own. Which of your two variables is allowed to change even on a rejection?

<details>
<summary>One more hint</summary>

Start with a single arrival. If the proposed count is inside both limits, make it the new count. Otherwise increase only the rejection tally. Trace one accepted arrival and one rejected arrival before adding departures.

</details>
</details>

## Week 1 · Make the computer keep a promise

| Day | Work | Finish when you can… |
|---|---|---|
| 1 | C101 · The scoreboard | Explain the rejected group and reproduce the trace. |
| 2 | C101 · Turn a decision into a function | Test arrival at capacity, departure at zero and no change. Draw what the caller knows after the call. |
| 3 | C101 · Repeat the decision in a loop | Read signed changes one at a time until input ends. An empty list works. Two rejected groups in a row leave the count alone. |
| 4 | C101 · A different venue | Rebuild with a different capacity from a blank file. Predict an unseen trace and compile without warnings. |
| 5 | C102 + H102 · Give each thing a number | Mark the byte positions in `A,07,120`. Find two logical CPU numbers on the machine. Explain what each number labels. |
| 6 | C102 + H102 · What counts as the same thing? | Find the start and length of each field. Decide whether the two CPUs belong to one physical core, with evidence. |
| 7 | L101 + C101 · Placement and the last ferry | Compare online and permitted CPU IDs. Write an independent two-limit ferry program that keeps both counts intact after a refusal. |

## Week 2 · Write something that survives a nasty input

| Day | Work | Finish when you can… |
|---|---|---|
| 8 | C102 · A field of length zero | Split `,A,,B,` into five fields without changing the input. Show where the last field starts. |
| 9 | C102 · Full means full | Accept exactly as many fields as the output holds. Reject one more without touching the next byte. |
| 10 | C102 + L101 · Count things you can’t see | Count all byte values in a file, including zero. Find where Linux displays your current CPU mask. |
| 11 | C102 + H102 · Are the totals enough? | Catch a histogram with two bins swapped even though the sum is right. Find which CPUs share a reported data cache. |
| 12 | A101 · The longest run | Find the earliest longest run of equal bytes by trying each start. For `[7,7,2,2,2,7]` report start 2 and length 3. |
| 13 | C103 · Which number changed? | Write two functions, one that changes a local copy and one that changes the caller’s integer. Draw where each value lives. |
| 14 | C103 + H102 + L101 · Explain an address | Walk a byte array by pointer and by index. In one joint systems exercise, label a pair of CPU IDs with shared resources and permission to run. |

## Week 3 · Debug your mental model

| Day | Work | Finish when you can… |
|---|---|---|
| 15 | C103 · Three digits with no terminator | Read exactly three supplied bytes. Mark the last address you are allowed to read. |
| 16 | C103 · The largest channel | Reject `65536` before arithmetic exceeds the limit. Explain what happens with a thousand leading zeros. |
| 17 | C103 · Leave no trace on failure | Parse `123X` with lengths 3 and 4. The second call must preserve the caller’s sentinel. |
| 18 | C103 · Reuse your work | Combine the splitter and parser on several lines. Locate the first bad field. Predict which output objects were changed. |
| 19 | A101 · Can you look at each byte just once? | Match the simple version on short arrays and explain your rule for ties and a run that reaches the end. |
| 20 | L101 · Take CPUs away from one program | Predict and check the CPU list of a child launched with narrower affinity. Use a supplied mask example if already restricted. |
| 21 | C104 + H102 · Labels versus representation | Sketch a nine-byte record. Finish the CPU-pair classifier and try two different CPU numbers on one physical core, real or on paper. |

## Week 4 · The first useful library component

| Day | Work | Finish when you can… |
|---|---|---|
| 22 | C104 · A number in four boxes | Decode `04 03 02 01` as little-endian 16909060. Explain where each byte ends up and how to keep shifts unsigned. |
| 23 | C104 · Beware the gap | Compare field offsets in a C structure with the wire layout. Decode the same bytes starting at two different alignments. |
| 24 | C104 · Write the other direction | Encode by hand, then in C. Show why a successful round trip alone could miss a bug shared by both functions. |
| 25 | C104 · Make it fail usefully | Try each truncated input length and invalid event kinds. Identify the first failing field or missing byte. |
| 26 | C104 + H102 · Swap the order | Decode a fresh fixture without notes. Redraw your CPU map with one sibling offline and IDs that skip numbers. |
| 27 | L101 + H102 · Pick two workers | Print allowed IDs from C. Select one pair or explain why there is no pair. Defend what the evidence says about sharing and scheduling. |
| 28 | A101 + H102 · Two surprises | Solve a changed run problem without seeing its category. Explain how two programs could both report a single available CPU and yet run on different cores. |

### Where the hours go

| Week | C | Linux | Hardware | Algorithms | Total |
|---|---:|---:|---:|---:|---:|
| 1 | 14 | 1h 40m | 1h 50m | 0 | 17.5 |
| 2 | 12 | 1.5 | 1.5 | 2.5 | 17.5 |
| 3 | 11 | 2.5 | 1.5 | 2.5 | 17.5 |
| 4 | 12 | 2 | 1.5 | 2 | 17.5 |
| **Total** | **49** | **7h 40m** | **6h 20m** | **7** | **70** |

These are focused hours. Short daily reviews and breaks sit outside this table. On a mixed day, give the bigger task the first block. Treat H102 and L101 together as one investigation when they appear on the same day.

**Keep four pieces of evidence.** A tested C line parser and binary codec, a diagram of a caller and its output parameter, a CPU map annotated with permitted placements, and two versions of the run finder that agree on small inputs. Rebuild a small missing piece from memory before reopening its source.

If pointer ownership still feels slippery, spend the next session diagramming a caller and callee and writing a second parser. Heap allocation can wait. If your return tasks are going well, try C105. When does the text you see on screen describe only part of the data in a buffer?
