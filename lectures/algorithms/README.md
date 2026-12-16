# Algorithms · The lecture shelf

A lecture is a set of encounters with one idea. There is no prize for reading a chapter in one sitting. Stop at the first prediction, draw a tiny instance and try to break your own explanation. Close the page before the blank-file build. Use C17 by default. Pseudocode describes a contract, leaving storage, cleanup, overflow checks and tests in your hands.

**New here?** Start with the [C path](../../syllabi/c.md) through C102 and [A101](A101.md). If you already know recursion, [A119](A119.md) is a good way to sample the style. The [syllabus](../../syllabi/algorithms.md) is the authoritative prerequisite graph. [Practice notes](../../labs/algorithms.md) use an older numbering scheme.

**Bring your own evidence.** Keep four marks for each skill. A good prediction earns recall credit. A working program checked against a simple independent oracle earns implementation credit. A minimal failing input and an explanation of its first wrong step earn diagnosis credit. Solving a changed problem without directions earns transfer credit. A hint makes the attempt assisted. Time starts when you see the prompt and ends at a checked answer. Write down interruptions separately. Rerun a fresh variation on another day. A quick guess with no argument stays unverified.

**Cold rounds.** Ask a partner to lift a cold prompt out of context, or shuffle several old prompts with the headings hidden. Use the times as suggested practice limits. Give yourself a separate attempt to fix an error afterwards. For the full interview format see [A130](A130.md). It includes six separate first-attempt prompts. Keep the examiner’s booklet closed until the clock stops.

**Example checks.** From this directory, run `python3 -B check.py` with Python 3.10+ and GCC. For a quick check use `python3 -B check.py A119`. The script checks links, numbered skill coverage and selected worked examples in each chapter. It compiles the three C17 examples directly from their Markdown and compares several algorithms against small independent oracles. The exercises use these as illustrations. They still need your own implementations, tests and explanation. To regenerate this index after edits, run `python3 -B index.py`.

## Contents

Status here describes authored Markdown. The live course and its automated grading are separate. Skills are numbered in [map](../../skill-map.html) order.

| Topic | Requires | Skills | Lecture |
|---|---|---|---|
| A101 · Scans and invariants | C102 | 6 | [The printer has eaten the paper](A101.md) |
| A102 · Complexity and proof | A101, C104 | 6 | [Cancel the meeting before it starts](A102.md) |
| A103 · Prefixes and difference arrays | A101, C103 | 6 | [Put the numbers in the cracks](A103.md) |
| A104 · Two pointers and windows | A103 | 6 | [Permission to forget](A104.md) |
| A105 · Sorting and selection | A102, C107 | 6 | [Two clocks strike twelve](A105.md) |
| A106 · Binary search and feasibility | A103 | 6 | [The test that costs an afternoon](A106.md) |
| A107 · Hashing and counting | A103, C107 | 6 | [Check the name on the envelope](A107.md) |
| A108 · Linked structures and caches | A107 | 6 | [Save the bridge before you saw it off](A108.md) |
| A109 · Stacks, queues and deques | A104, C107 | 6 | [Who is still waiting?](A109.md) |
| A110 · Heaps and event sweeps | A105 | 6 | [Release the earliest train](A110.md) |
| A111 · Recursion and backtracking | A102, C103 | 6 | [Borrow a chessboard, give it back](A111.md) |
| A112 · Trees and ordered sets | A111, C107 | 7 | [The answer might live downstairs](A112.md) |
| A113 · Graph traversal and ordering | A109, A111 | 6 | [The guard has already been here](A113.md) |
| A114 · Connectivity and network design | A113, A105 | 5 | [Can we afford to lose one cable?](A114.md) |
| A115 · Shortest paths and flows | A110, A113 | 6 | [I paid for the first ticket already](A115.md) |
| A116 · Greedy choices | A110 | 6 | [The booking you can sign in ink](A116.md) |
| A117 · Strings and pattern matching | A107, A113 | 6 | [The radio cuts out after ABABA](A117.md) |
| A118 · Dynamic range queries | A106, A111, C107 | 6 | [The meter keeps changing](A118.md) |
| A119 · Dynamic programming foundations | A111, A103 | 7 | [When may you forget the past?](A119.md) |
| A120 · 1D DP and decisions | A119, A106, A105 | 6 | [The last booking has an excellent alibi](A120.md) |
| A121 · Budgets and knapsack | A119 | 6 | [How did you pack the same boot twice?](A121.md) |
| A122 · Grids and sequence alignment | A119 | 6 | [Two recordings of the same thunderstorm](A122.md) |
| A123 · Subsequences and chains | A119, A106, A105 | 6 | [A perfectly sorted answer that never happened](A123.md) |
| A124 · Intervals and games | A120, A122 | 6 | [The last biscuit on the plate](A124.md) |
| A125 · DAGs, trees and rerooting | A119, A112, A113 | 5 | [Move the depot one street over](A125.md) |
| A126 · Subsets and frontier states | A121, A113 | 6 | [The part of yesterday that sticks out](A126.md) |
| A127 · Digit DP and constrained strings | A119, A117 | 6 | [The ten-thousandth ticket](A127.md) |
| A128 · Optimising hard recurrences | A118, A123, A109 | 6 | [We threw the winner away](A128.md) |
| A129 · Mixed hard problems | A115, A116, A124 | 5 | [Five clients, no chapter labels](A129.md) |
| A130 · Blind interview rounds | A129, A127, A128 | 6 | [The room with no chapter labels](A130.md) |

## Skill crosswalk

### [A101 · Scans and invariants](A101.md)

- A101.1 · Trace a loop
- A101.2 · Running state
- A101.3 · Longest run
- A101.4 · Loop invariant
- A101.5 · In-place compaction
- A101.6 · Operation counts

### [A102 · Complexity and proof](A102.md)

- A102.1 · Bounds and growth
- A102.2 · Summations
- A102.3 · Amortised cost
- A102.4 · Invariants and termination
- A102.5 · Bit sets
- A102.6 · Exhaustive checkers

### [A103 · Prefixes and difference arrays](A103.md)

- A103.1 · Half-open intervals
- A103.2 · Prefix totals
- A103.3 · Difference arrays
- A103.4 · Prefix and suffix
- A103.5 · Two-dimensional prefixes
- A103.6 · Algebraic limits

### [A104 · Two pointers and windows](A104.md)

- A104.1 · Opposite ends
- A104.2 · Duplicate groups
- A104.3 · Fixed windows
- A104.4 · Variable windows
- A104.5 · Frequency windows
- A104.6 · Exactly k

### [A105 · Sorting and selection](A105.md)

- A105.1 · Insertion sort
- A105.2 · Stable merge
- A105.3 · Divide and conquer
- A105.4 · Three-way partition
- A105.5 · Order statistics
- A105.6 · Counting and radix passes

### [A106 · Binary search and feasibility](A106.md)

- A106.1 · Lower and upper bounds
- A106.2 · Interval contracts
- A106.3 · Search over answers
- A106.4 · Last feasible value
- A106.5 · Broken monotonicity
- A106.6 · Two-array partition

### [A107 · Hashing and counting](A107.md)

- A107.1 · Frequency maps
- A107.2 · Hash collisions
- A107.3 · Open addressing
- A107.4 · Load factor
- A107.5 · Prefix frequencies
- A107.6 · Earliest occurrence

### [A108 · Linked structures and caches](A108.md)

- A108.1 · Sentinels
- A108.2 · Reversal
- A108.3 · Fast and slow pointers
- A108.4 · Stable merge by relinking
- A108.5 · Doubly linked splice
- A108.6 · Recency index

### [A109 · Stacks, queues and deques](A109.md)

- A109.1 · Nested state
- A109.2 · Circular queues
- A109.3 · Two-stack queue
- A109.4 · Monotone stack
- A109.5 · Sliding maximum
- A109.6 · Histogram boundaries

### [A110 · Heaps and event sweeps](A110.md)

- A110.1 · Heap operations
- A110.2 · Bounded selection
- A110.3 · Multiway merge
- A110.4 · Two heaps
- A110.5 · Endpoint ordering
- A110.6 · Lazy deletion

### [A111 · Recursion and backtracking](A111.md)

- A111.1 · Call frames
- A111.2 · Subsets
- A111.3 · Permutations
- A111.4 · Choose and undo
- A111.5 · Constraint ordering
- A111.6 · Branch and bound

### [A112 · Trees and ordered sets](A112.md)

- A112.1 · Traversal order
- A112.2 · Search-tree invariant
- A112.3 · Subtree summary
- A112.4 · Lowest common ancestor
- A112.5 · Rotations
- A112.6 · AVL insertion
- A112.7 · Repeated ancestry queries

### [A113 · Graph traversal and ordering](A113.md)

- A113.1 · Graph representations
- A113.2 · Breadth-first search
- A113.3 · Multi-source search
- A113.4 · Depth-first search
- A113.5 · Topological sorting
- A113.6 · Expanded state

### [A114 · Connectivity and network design](A114.md)

- A114.1 · Disjoint sets
- A114.2 · Spanning trees
- A114.3 · Bridges
- A114.4 · Strong components
- A114.5 · Offline deletions

### [A115 · Shortest paths and flows](A115.md)

- A115.1 · Zero-one lengths
- A115.2 · Dijkstra's algorithm
- A115.3 · Negative edges
- A115.4 · All-pairs paths
- A115.5 · Bipartite matching
- A115.6 · Residual networks

### [A116 · Greedy choices](A116.md)

- A116.1 · Exchange proof
- A116.2 · Counterexample search
- A116.3 · Interval coverage
- A116.4 · Optimal merging
- A116.5 · Deadline scheduling
- A116.6 · Where greed fails

### [A117 · Strings and pattern matching](A117.md)

- A117.1 · Trie paths
- A117.2 · Prefix function
- A117.3 · KMP streaming
- A117.4 · Z algorithm
- A117.5 · Rolling hashes
- A117.6 · Multi-pattern matching

### [A118 · Dynamic range queries](A118.md)

- A118.1 · Rank compression
- A118.2 · Fenwick tree
- A118.3 · Segment tree
- A118.4 · Associativity
- A118.5 · Lazy propagation
- A118.6 · Order statistics

### [A119 · Dynamic programming foundations](A119.md)

- A119.1 · Fixed-step recurrences
- A119.2 · State and sufficiency
- A119.3 · Top-down recursion and memoization
- A119.4 · Bottom-up tabulation
- A119.5 · Rolling array
- A119.6 · Objective changes
- A119.7 · Path reconstruction

### [A120 · 1D DP and decisions](A120.md)

- A120.1 · Take or skip
- A120.2 · Circular boundary
- A120.3 · Decode counts
- A120.4 · Weighted scheduling
- A120.5 · Finite-state DP
- A120.6 · Counting optima

### [A121 · Budgets and knapsack](A121.md)

- A121.1 · Subset sum
- A121.2 · Zero-one knapsack
- A121.3 · Unbounded supply
- A121.4 · Combinations versus orders
- A121.5 · Bounded multiplicities
- A121.6 · Pseudo-polynomial time

### [A122 · Grids and sequence alignment](A122.md)

- A122.1 · Grid paths
- A122.2 · Cost grids
- A122.3 · Longest common subsequence
- A122.4 · Edit distance
- A122.5 · Rolling rows
- A122.6 · Interleaving strings

### [A123 · Subsequences and chains](A123.md)

- A123.1 · Quadratic LIS
- A123.2 · Minimum tails
- A123.3 · Strict versus nondecreasing
- A123.4 · Counting chains
- A123.5 · Two-dimensional nesting
- A123.6 · Bitonic patterns

### [A124 · Intervals and games](A124.md)

- A124.1 · Interval order
- A124.2 · Matrix chains
- A124.3 · Cut costs
- A124.4 · Last operation
- A124.5 · Palindrome decisions
- A124.6 · Optimal opponents

### [A125 · DAGs, trees and rerooting](A125.md)

- A125.1 · DAG paths
- A125.2 · Subtree states
- A125.3 · Tree matching
- A125.4 · Rerooting
- A125.5 · Excluding one child

### [A126 · Subsets and frontier states](A126.md)

- A126.1 · Masks and submasks
- A126.2 · Assignment DP
- A126.3 · Travelling routes
- A126.4 · Subset partition
- A126.5 · Profile DP
- A126.6 · State budgets

### [A127 · Digit DP and constrained strings](A127.md)

- A127.1 · Tight prefixes
- A127.2 · Leading zeros
- A127.3 · Remainder state
- A127.4 · Automaton state
- A127.5 · Inclusive ranges
- A127.6 · Unranking

### [A128 · Optimising hard recurrences](A128.md)

- A128.1 · Signed windows revisited
- A128.2 · Dominance deque
- A128.3 · Bounded jumps
- A128.4 · Weighted chains
- A128.5 · Partition optimisation
- A128.6 · Invalid optimisation

### [A129 · Mixed hard problems](A129.md)

- A129.1 · Timed routes
- A129.2 · Resource assignment
- A129.3 · Two travellers
- A129.4 · Budgeted scheduling
- A129.5 · Online event order

### [A130 · Blind interview rounds](A130.md)

- A130.1 · Clarify the contract
- A130.2 · Choose a strategy
- A130.3 · Implement under time
- A130.4 · Hard combination
- A130.5 · Systems variant
- A130.6 · Postmortem
