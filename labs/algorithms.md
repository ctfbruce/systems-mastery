# Algorithms from a blank page

> Supplementary lab notes for the [full syllabus](../syllabi/algorithms.md). Two-digit labels and time estimates apply to this practice collection. Use the three-digit topics in the [skill map](../skill-map.html) for the current route.

A machine emits one byte per event. Your job is to spot the longest stretch where it keeps sending the same byte. Easy? Now the stream never ends, you can keep only a few integers and a run can straddle two packets. Which parts of your first solution survive?

Start after [C02](c.md). Use C throughout. At first the inputs fit in fixed arrays and you can print the answer from `main`. Later, build your own containers once, test them, then use them as tools unless implementing the container is the task.

## What a session looks like

Use a 75-minute block for one new problem or a focused repair. Hard problems may take several blocks. Begin with untimed reasoning. Start the interview clock in A12.

1. Restate the contract. Pick a tiny case, an awkward case and an input too large for the obvious solution.
2. Make the obvious solution work on small cases. Keep it as an independent checker. Name the work it repeats.
3. Draw the state you intend to retain. Write one sentence explaining what must remain true after each step. That sentence is your **invariant**.
4. Implement the improved version. Compare both answers, shrink the first disagreement by removing input elements, then explain the fix. Count operations and extra storage, including the call stack.
5. Change one constraint. Predict which line or proof breaks before touching the code.

If ten minutes pass without a new idea, reveal a small counterexample. Next reveal a state diagram, then one invariant, then pseudocode. The planned exercises will include a worked answer after a genuine attempt. Close it, reconstruct the decision you missed and solve a different instance from scratch later. Mark that first attempt as coached.

For each unit, follow the anchor problem with a sibling problem and an unlabelled variant mixed with older material. The **Return** prompts below are examples for practice. Keep separate prompts unseen for assessments.

## A01 · Learn to see a scan

**7 hours · After C02.** Practise indexing, ties, empty input and the difference between a linear and a quadratic number of comparisons.

**Build.** In up to 256 channel bytes, find the longest contiguous run of equal bytes. Print its zero-based start and length. Choose the earliest start on ties. Empty input gives `(0,0)`. A zero byte is ordinary data.

| Input | Answer | What it catches |
|---|---|---|
| `[7,7,2,2,2,7]` | `(2,3)` | Counting every occurrence of a byte |
| `[1,1,9,9]` | `(0,2)` | Replacing an equally good answer |
| `[5,0,0]` | `(1,2)` | Forgetting a run at the end |
| `[8]` | `(0,1)` | Reading a neighbour that does not exist |

**First sitting.** Mark every possible starting index. From each, walk right until the byte changes or the input ends. Count the comparisons on eight identical bytes. What work did you do twice?

**Second sitting.** Cover the input with a sheet of paper. Reveal one byte at a time. Find a way to answer without looking back beyond the previous byte.

<details>
<summary>Hint 1 · Try a smaller question</summary>

If you had to report only the run ending at the newly revealed byte, what would you need from the previous step?

<details>
<summary>Hint 2 · Two different answers</summary>

Draw two boxes. One holds the current run and one holds the best run anywhere in the visible prefix. Which box can get shorter? When can a tie change the other box?

</details>
</details>

**Pass.** Compare the two programs on the table and on every binary string up to length eight. A practice driver can supply these inputs. Explain why each new byte needs only constant work. Double the length of an all-equal input and compare the operation counts.

**Return.** Find the longest strictly increasing run. Give an example where the longest increasing subsequence would give the wrong answer.

## A02 · Ranges, windows and two pointers

**11 hours · After A01 and C03.** Use half-open ranges, prefix sums and monotonic movement. Draw the boundary immediately after the last element.

**Build.** Answer many range-total queries on a fixed array of nonnegative packet sizes. Next find the longest contiguous burst whose total fits a byte budget. Finally count pairs of distinct positions with a target sum in a sorted array of distinct values.

**Pass.** Match enumeration on short arrays. Handle zeros, budget zero and an oversized packet. Prove a discarded left boundary can never help a later window. Count how often each pointer advances.

**Return.** A refund can be negative. Find the smallest input that defeats your burst algorithm. You will revisit this in A11.

## A03 · Order and binary search

**13 hours · After A02 and C04.** Learn stable merging, comparison costs, binary search and the boundary between false and true in a monotone predicate.

**Build.** Sort timestamped records while preserving arrival order on ties. Find the first record at or after a deadline. Then find the smallest per-day capacity that ships an ordered list of indivisible parcels in at most a given number of days.

**Pass.** Compare sorting with a slow insertion sort and searches with a scan. Test all-equal keys, absent keys and a deadline after every record. Explain why a feasible capacity stays feasible when enlarged. Use a safe midpoint.

**Return.** Find the last acceptable setting when the predicate changes in the opposite direction. Trace an interval containing two candidates.

## A04 · Hashing and linked structures

**15 hours · After A03 and C05.** Learn collisions, load factor, ownership and constant-time list splicing. Distinguish expected cost from a worst-case guarantee.

**Build.** Find the nearest repeated device ID in a log with sparse identifiers. Implement a chained hash table. Separately reverse a linked list and remove a named node. Combine a table and a doubly linked list to keep the last `k` distinct devices in recency order.

**Pass.** Compare every update with an array model. Force all keys into one bucket. Check capacity zero, removing the head, repeated hits, eviction and destruction. Draw which structure owns each allocation.

**Return.** A hit no longer refreshes recency. Predict the first eviction that differs, then change the implementation.

## A05 · Choosing what comes out next

**15 hours · After A04.** Implement a stack, circular queue, deque and binary heap. Learn amortized cost by charging each removal to an earlier insertion.

**Build.** For each latency sample find the next strictly larger sample. Report the maximum over each window of width `k`. Then merge several ordered streams by keeping one candidate per nonempty stream.

**Pass.** Compare with nested loops and a full sort. Test equal values, empty streams, wraparound and expired maxima. Explain when an index can be forgotten forever. Bound merge cost in terms of both streams and records.

**Return.** Report the largest `k` values seen so far under a fixed memory budget. Decide which value should sit at the root.

## A06 · Recursion and trees

**15 hours · After A05 and C06.** Follow stack frames, separate preorder from postorder and derive a subtree summary.

**Build.** Compute the height of a routing tree and the longest simple path between any two nodes, measured in edges. Validate a binary search tree with distinct keys. Replace one recursive traversal with an explicit stack.

**Pass.** Compare path lengths with a search from every node on small trees. Include a longest path that avoids the root. Catch a key that satisfies its parent's ordering but violates an ancestor's bound. Estimate stack use on a chain.

**Return.** Edges now have nonnegative weights. Explain what a parent needs from each child and what can stay local.

## A07 · Graphs and dependency failures

**20 hours · After A06.** Build adjacency lists. Practise breadth-first and depth-first traversal, component labels, topological ordering and disjoint sets.

**Build.** Find a shortest route across a grid with blocked cells. Schedule a build from dependency pairs or return a concrete cycle. Then maintain connectivity as undirected links arrive.

**Pass.** Verify every route step and compare distances on tiny grids with repeated edge relaxation. Validate every prerequisite against the proposed order. A reported cycle must close using real edges. Compare component queries after each insertion with a fresh traversal.

**Return.** You may enter one blocked cell on your way to the exit. Every step still costs one move. Exhibit a grid where marking only the cell as visited loses a possible route. Redesign the state.

## A08 · When a greedy choice is safe

**19 hours · After A07.** Practise exchange arguments, edge relaxation and the conditions under which a tentative distance can be finalized.

**Build.** Select the maximum number of nonoverlapping bookings for one machine. Give a counterexample to choosing the shortest booking first. Then implement Dijkstra's algorithm using A05's heap to route traffic over links with nonnegative delays.

**Pass.** Check bookings against all subsets of tiny inputs and routes against repeated relaxation. Include equal endpoints, zero-delay links, stale heap entries and unreachable nodes. Explain the proof for each choice.

**Return.** Bookings now have different rewards. Break your earlier rule on three bookings. Save that input for A10.

## A09 · Search, undo and pruning

**14 hours · After A08.** Explore subsets, permutations, duplicate choices and bounds. Learn exactly which state must be restored on return.

**Build.** Assign small jobs to identical workers to minimize the time when the last worker finishes. Start by enumerating assignments. Remove equivalent choices, try larger jobs earlier and prune branches that cannot improve the best answer.

**Pass.** Keep the exhaustive version for small cases. Count visited nodes after each change. Explain why each discarded branch is safe. Check the full worker state before and after recursion.

**Return.** Workers now run at different speeds. Which apparent symmetries disappear?

## A10 · Dynamic programming and reconstruction

**23 hours · After A09.** Define a state in plain language, derive transitions, prove a valid evaluation order and recover a witness.

**Build.** Solve a one-use packing problem. Revisit rewarded bookings using A03's searches. Finally align two short event logs with insertion, deletion and substitution costs. Progress from recursive enumeration to memoization to tables.

**Pass.** Compare with exhaustive answers on small inputs. Replay the chosen bookings or edits to check the reported score. Show how changing the direction of a one-dimensional update can accidentally allow reuse.

**Return.** Under a memory cap, report only the minimum edit cost. Explain which information you lose by retaining just two rows.

## A11 · Hard problems under changed constraints

**22 hours · After A10 and C07.** Combine tools when familiar assumptions disappear. Budget memory in bytes and derive the cost of an entire sequence of operations.

**Build.** Recover A02's longest affordable burst with signed adjustments. Then find the shortest nonempty burst reaching a positive target. For a separate problem, support point corrections and range totals in a live ledger. Compare rebuilding prefix sums with maintaining a Fenwick tree.

**Pass.** Match exhaustive scans on short signed inputs. Defend every discarded candidate. Aim for at most `O(n log n)` for the first burst task and linear time for the second. Mix updates and queries against a plain ledger. Report both operation counts and storage.

**Return.** New adjustments arrive online. You must answer after every arrival. Identify any step that used future values, then redesign it or explain why your method already works online.

## A12 · Interviews without topic labels

**26 hours · After A11.** Practise choosing the method, communicating trade-offs, coding under time pressure and revising a design when the interviewer changes the rules.

Work through coached interviews first. Then reserve six unseen rounds across several days. Mix familiar-looking problems that need different methods, unfamiliar combinations and a systems question such as merging feeds when one source can fall behind. Hide titles, difficulty, tags, previous solutions and hints. Use a blank editor, compiler and local tests. The prompt states which container interfaces are provided.

| Round | Time | Evidence |
|---|---:|---|
| Standard implementation | 45 min | Clarify ties and bounds, derive the method, finish working code and test it |
| Hard combination | 70 min | Give a baseline, prove the improvement, implement it and defend one changed constraint |
| Systems variation | 60 min | Meet the input contract and a byte budget, test an adversarial stream and explain failure handling |

**Pass.** Attempt two rounds of each kind. An independent pass requires correct unseen cases, the stated complexity and memory bounds, an explanation of correctness and a meaningful self-designed test. Target five independent passes in six with at least one of each kind. A coached solve earns practice credit. Reassess it on a fresh prompt.

**Return.** Keep one blind round in the weekly rotation. Record whether you got stuck on modelling, proof, implementation, debugging or time. Repair that specific skill with a smaller problem. A month later, face the same underlying decision in a different setting.
