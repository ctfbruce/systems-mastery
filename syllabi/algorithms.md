# Algorithms and interview practice

Start in C with arrays small enough to draw. Learn each data structure by implementing it once. Keep the checked version for later problems. When an interview supplies containers, practise using those too. Every arrow below connects a prompt to a way to judge the answer. Hide that side of the page on your first attempt.

For each new technique, solve one example with support, one relative from a blank file and one unseen variation without a topic label. Keep a simple, independently written checker. A fast answer owes you a proof of correctness, a time bound and a peak memory estimate including recursion. Use checked arithmetic or small exact inputs before moving to large or modular counts.

## A101 · Scans and invariants

**Requires** C102

**Goal** Decide what information survives when the previous byte disappears.

- **Trace a loop** — Mark every change of value in a byte array. → An empty array has no changes and a zero byte is data.
- **Running state** — Find the first maximum and last minimum. → Explain why one comparison allows equality and the other does not.
- **Longest run** — Find the earliest longest constant stretch. → For [7,7,2,2,2,7] return start 2 and length 3.
- **Loop invariant** — State what the current run and the best completed run mean before each step. → Show the final run is considered even without a delimiter.
- **In-place compaction** — Keep the first occurrence in each adjacent group. → Prove the writer can never overtake unread input.
- **Operation counts** — Compare restarting from every index with scanning once. → Count equality tests for 8 and 16 identical bytes.

**Challenge** Process the same stream split at any byte. Compare against every binary string through length eight, including ties and empty chunks.

**Return** Find the longest strictly increasing contiguous run. Construct an example that distinguishes it from a subsequence.

## A102 · Complexity and proof

**Requires** A101, C104

**Goal** Reject an unsuitable strategy before spending an hour implementing it.

- **Bounds and growth** — Budget storage for a million records and a pairwise table. → Include bytes per cell and determine which fits 64 MiB.
- **Summations** — Count distinct pairs in triangular loops and iterations in a loop that doubles. → Derive the count before instrumenting the code.
- **Amortised cost** — Append to a simulated array that doubles when full. → Total copied elements across n appends stay below 2n.
- **Invariants and termination** — Compute the greatest common divisor by remainders. → Show the common divisors survive and the second nonnegative argument decreases.
- **Bit sets** — Represent 32 flags in an unsigned word. → Cross-check union, intersection and membership against a Boolean array including bit 31.
- **Exhaustive checkers** — Generate all fixed-length strings over three symbols. → Visit each once and report the smallest counterexample to a deliberately mistaken tie rule.

**Challenge** Review three solutions with the same output and different costs. Choose one under two input limits and identify an input that makes the others expensive.

**Return** The array now grows by a fixed number of slots. Derive the revised total copying cost.

## A103 · Prefixes and difference arrays

**Requires** A101, C103

**Goal** Reuse the work shared by overlapping intervals.

- **Half-open intervals** — Express a slice using its two boundaries. → Empty, full and adjacent intervals concatenate correctly.
- **Prefix totals** — Answer range sums from a table of length n+1. → Every interval on a small signed array agrees with a fresh loop.
- **Difference arrays** — Apply many seat reservations over spans of stops. → Two endpoint edits per booking reproduce direct updates, including the final stop.
- **Prefix and suffix** — Return the product of all other entries without division. → Test zero, two zeros and a singleton within an exact arithmetic bound.
- **Two-dimensional prefixes** — Price a rectangular patch on a grid. → Explain the double-subtracted corner with a 2 by 2 example.
- **Algebraic limits** — Try to recover an interval minimum from two prefix minima. → Exhibit two arrays with the same prefix minima and different interior answers.

**Challenge** Combine a batch of rectangular increments with later sum queries. Validate every rectangle on tiny grids, then bound the work per update and query.

**Return** Switch to one dimension and interleave range-sum queries with point additions. Repeat with range additions. Save both traces for A118 and measure the cost of rebuilding.

## A104 · Two pointers and windows

**Requires** A103

**Goal** Explain why a boundary can move past a candidate forever.

- **Opposite ends** — Find two positions totalling a target in a sorted array. → Discard a complete row or column of candidate pairs at every step.
- **Duplicate groups** — Count all index pairs reaching the target. → Four identical matching values produce six pairs.
- **Fixed windows** — Find the busiest k consecutive samples. → Handle k equal to the input length and reject invalid widths explicitly.
- **Variable windows** — Find the longest nonnegative burst within a budget. → Charge each endpoint movement to one element, including zero-cost entries.
- **Frequency windows** — Find the shortest byte slice covering a multiset. → Repeated requirements count separately, and an empty requirement takes zero bytes.
- **Exactly k** — Count subarrays with exactly k distinct byte values using two upper bounds. → Compare every k including zero with enumeration.

**Challenge** Explain why a refund breaks the nonnegative budget rule. Save a minimal counterexample and the exhaustive answer for A128.

**Return** Receive the bytes incrementally. State exactly what must be retained to report the answer and what extra storage returns the actual slice.

## A105 · Sorting and selection

**Requires** A102, C107

**Goal** Choose an ordering method using structure, workspace and stability.

- **Insertion sort** — Sort a nearly ordered record list. → Compare movement counts on ordered and reversed input.
- **Stable merge** — Combine timestamped batches without disturbing equal timestamps. → Compare the original sequence numbers on ties.
- **Divide and conquer** — Count inversions during merge sort. → Match pair enumeration and explain the additional count when taking a right item.
- **Three-way partition** — Partition around a pivot with repeated keys. → State four regions after every swap and finish all-equal input in one pass.
- **Order statistics** — Select the kth smallest item using partitioning. → Cross-check with sorting and distinguish expected from worst-case cost.
- **Counting and radix passes** — Sort bounded unsigned IDs by bytes. → Demonstrate why an unstable low-to-high pass can give the wrong order.

**Challenge** Choose a sorter for a log with many repeated keys and a scratch-space limit. Check permutation, order and stability separately.

**Return** Keep only a small ranked prefix. Compare the memory and work with selecting a pivot and sorting the retained side.

## A106 · Binary search and feasibility

**Requires** A103

**Goal** Turn a decision that changes once into a search for its boundary.

- **Lower and upper bounds** — Find both ends of a run in sorted data. → Compare with a scan on absent keys, empty input and all-equal data.
- **Interval contracts** — Derive a midpoint for a half-open interval. → Prove strict shrinkage for one and two candidates without overflowing the index.
- **Search over answers** — Minimise the daily capacity needed to ship ordered parcels in d days. → Show feasibility can only improve as capacity grows.
- **Last feasible value** — Maximise the minimum separation between chosen positions. → Compare small instances with all subsets and prove the placement rule.
- **Broken monotonicity** — Find a minimum in a rotated sorted array. → Explain how duplicates can erase the evidence needed to discard half.
- **Two-array partition** — Select the kth element of two sorted arrays without merging. → Handle a partition at either edge and verify every rank against a merge.

**Challenge** Find the first failure in a version history with an expensive check. Return a clear sentinel if nothing failed and bound total calls.

**Return** A single version can recover and then fail again. Show why your former guarantee is lost.

## A107 · Hashing and counting

**Requires** A103, C107

**Goal** Turn a search into a lookup while keeping the real cost visible.

- **Frequency maps** — Group anagrams over a fixed alphabet. → Verify counts distinguish multiplicity and retain empty words.
- **Hash collisions** — Implement a chained table for sparse integer keys. → Force every key into one bucket and verify equality, removal and cleanup.
- **Open addressing** — Reimplement lookup with tombstones. → Deleting the first colliding key must leave a later one findable.
- **Load factor** — Grow and rehash the table. → Survive a failed allocation with the old contents intact and count probes as density rises.
- **Prefix frequencies** — Count signed subarrays of a target sum. → For three zeros and target zero get six, with no empty intervals counted.
- **Earliest occurrence** — Find the longest balanced binary slice. → Explain why replacing the oldest stored position may shorten a future answer.

**Challenge** Process a stream of additions and cancellations. Compare all prefix counts with an array model and distinguish expected cost from an adversarial worst case.

**Return** The full set of keys is known in advance. Replace hashing with sorted ranks and compare the storage required.

## A108 · Linked structures and caches

**Requires** A107

**Goal** Change links without losing a node or its owner.

- **Sentinels** — Remove every matching node from a list. → An empty list, a matching head and an all-matching list need no invalid access.
- **Reversal** — Reverse a sublist in place. → Reversing the same interval twice restores the precise original node identities.
- **Fast and slow pointers** — Find a cycle entry using constant extra space. → Derive why the second phase reaches the entry, including a self-loop.
- **Stable merge by relinking** — Join two ordered lists without new nodes. → Account for every original address exactly once.
- **Doubly linked splice** — Move a node to the front. → Walk backwards and forwards after each operation and verify inverse links.
- **Recency index** — Combine a hash table and a linked list for an LRU cache. → Match a slow model after every hit, eviction, update and zero-capacity request.

**Challenge** Limit an LRU cache by bytes instead of entry count. Define what happens to an oversized item and check every removal and allocation.

**Return** Expire entries after a deadline independent of recency. Identify which query the current representation cannot answer cheaply.

## A109 · Stacks, queues and deques

**Requires** A104, C107

**Goal** Keep candidates only while they could still win.

- **Nested state** — Check matching delimiters and locate the first error. → Distinguish a premature close from an unclosed opener.
- **Circular queues** — Implement wraparound with an explicit full condition. → Run a capacity-one trace and compare every operation with a list.
- **Two-stack queue** — Transfer only when the output side is empty. → Bound the number of moves per element over any operation sequence.
- **Monotone stack** — Find the next strictly greater latency. → Equal values do not count and unresolved entries get a sentinel.
- **Sliding maximum** — Keep indices in a monotone deque. → Explain expiration and dominance separately and match all window widths.
- **Histogram boundaries** — Find the largest rectangle under a histogram. → Handle a flat plateau and justify the width when popping a bar.

**Challenge** Find the largest all-free rectangle on a Boolean grid by reusing the histogram routine. Compare with every rectangle on small grids.

**Return** Give each histogram bar a different width. Explain which arithmetic now needs prefix sums.

## A110 · Heaps and event sweeps

**Requires** A105

**Goal** Decide when the next answer matters more than a complete ordering.

- **Heap operations** — Build a binary min-heap from an array. → Check parents after each update and explain the linear bottom-up construction.
- **Bounded selection** — Retain the largest k readings online. → Match a sorted reference at each prefix using at most k saved readings.
- **Multiway merge** — Merge ordered streams with one candidate per stream. → Preserve ties by source and account for empty streams.
- **Two heaps** — Maintain the lower median. → Check the size difference and order between halves after every insertion.
- **Endpoint ordering** — Compute peak occupancy for half-open bookings. → Adjacent bookings can reuse one room, and empty bookings occupy none.
- **Lazy deletion** — Cancel future jobs in a priority queue. → Skip stale entries after rescheduling and explain when dead storage must be reclaimed.

**Challenge** Assign rooms, reuse freed IDs and prove your number of rooms equals peak occupancy. Test endpoints with simultaneous arrivals and departures.

**Return** Two streams can stall. State what extra progress information a merger needs before emitting a record.

## A111 · Recursion and backtracking

**Requires** A102, C103

**Goal** Draw the search tree, prove every branch is legal and restore the state on return.

- **Call frames** — Trace a recursive sum and a divide-and-conquer maximum. → Distinguish total calls from maximum simultaneous frames.
- **Subsets** — Enumerate decisions to take or skip each item. → Produce exactly 2^n subsets of n labelled items including the empty one.
- **Permutations** — Generate distinct arrangements of repeated letters. → AAB gives three outputs without filtering a duplicate list afterwards.
- **Choose and undo** — Place queens while tracking occupied columns and diagonals. → Recover the original board and find both four-row solutions.
- **Constraint ordering** — Fill a small Latin square by choosing the most constrained empty cell. → Match a row-order solver and compare visited nodes.
- **Branch and bound** — Assign jobs to identical workers to minimise makespan. → Validate each pruning rule against exhaustive small instances.

**Challenge** Produce the worker assignment as well as the best time. Log the unpruned, symmetry-reduced and bounded search on the same jobs.

**Return** Workers have different speeds. Give a counterexample to removing a former symmetry.

## A112 · Trees and ordered sets

**Requires** A111, C107

**Goal** Derive what a child must tell its parent.

- **Traversal order** — Emit preorder, inorder and postorder for an asymmetric tree. → Reproduce one traversal iteratively on a chain.
- **Search-tree invariant** — Validate a search tree with distinct keys. → Detect a descendant that satisfies its parent but violates an ancestor's bound.
- **Subtree summary** — Return height and diameter in edges. → Include a longest path that avoids the root and compare with all pairs.
- **Lowest common ancestor** — Answer a pair query and handle a missing node. → Test ancestor pairs, identical nodes and equal labels on different nodes.
- **Rotations** — Implement a rotation and maintain subtree sizes. → Inorder sequence is unchanged and the median by rank stays correct.
- **AVL insertion** — Repair all four imbalance patterns using single or double rotations. → Check every node’s height difference is at most one and verify ranks after each sorted or shuffled insertion.
- **Repeated ancestry queries** — Precompute powers of the parent relation. → Compare every small jump with repeated parent steps and bound storage.

**Challenge** Serialize and rebuild an ordered binary tree including absent children. Reject incomplete and surplus tokens and free partial trees on failure.

**Return** The tree no longer fits on the call stack. Replace recursive traversal with explicit frames and measure peak auxiliary space.

## A113 · Graph traversal and ordering

**Requires** A109, A111

**Goal** Model the state before deciding what counts as a visit.

- **Graph representations** — Build adjacency lists from directed and undirected edges. → Count stored endpoints including parallel edges and isolated vertices.
- **Breadth-first search** — Recover a shortest path across a blocked grid. → Validate adjacent steps and compare length with repeated relaxation.
- **Multi-source search** — Mark the first arrival from any depot. → Match the minimum of separate searches even on an isolated island.
- **Depth-first search** — Separate active vertices from completed ones. → Return a concrete directed cycle or demonstrate that none exists.
- **Topological sorting** — Schedule dependencies by remaining incoming counts. → Check every edge against the output and identify unprocessed vertices.
- **Expanded state** — Allow one wall crossing in a maze. → Construct a grid where remembering only the cell loses the shortest feasible path.

**Challenge** Output either a legal build order or a closed dependency loop. An independent verifier should need no knowledge of your traversal.

**Return** A door opens only on even steps. Decide whether waiting is legal and encode that rule in the graph.

## A114 · Connectivity and network design

**Requires** A113, A105

**Goal** Recognise which connectivity information survives an update.

- **Disjoint sets** — Support link and connected queries with union by size and path compression. → Compare every prefix with a fresh graph search.
- **Spanning trees** — Minimise cable cost by taking light edges that join components. → Verify tiny instances by enumerating trees and justify the cut argument.
- **Bridges** — Track discovery time and the earliest reachable ancestor. → Compare with removing each edge, including a pair of parallel edges.
- **Strong components** — Collapse mutually reachable vertices. → Check pairwise reachability on a tiny directed graph and prove the quotient is acyclic.
- **Offline deletions** — Reverse a list of one-time edge removals to obtain insertions. → Compare every historical answer with rebuilding connectivity.

**Challenge** Audit a proposed network for minimum cost and single-edge points of failure. Give a graph where the cheapest spanning tree omits useful redundancy.

**Return** Requests interleave insertions and removals. Explain why simply reversing the trace no longer suffices.

## A115 · Shortest paths and flows

**Requires** A110, A113

**Goal** Choose the weakest assumptions under which a route can be finalised.

- **Zero-one lengths** — Route free and paid links with a deque. → Compare distances with a heap implementation, including zero-cost cycles.
- **Dijkstra's algorithm** — Use a heap on nonnegative links. → Skip stale entries and justify the first finalisation of a vertex.
- **Negative edges** — Relax edges in rounds and detect reachable negative cycles. → Show a case where a negative edge invalidates early finalisation.
- **All-pairs paths** — Allow one more intermediate vertex per round. → Match repeated single-source searches and keep unreachable values separate.
- **Bipartite matching** — Assign jobs to qualified workers via augmenting paths. → Demonstrate a greedy choice that blocks a full assignment.
- **Residual networks** — Push flow, cancel previous choices and recover a cut. → Validate conservation and equality between total flow and cut capacity.

**Challenge** Route up to k edge-disjoint unit shipments. Return the actual paths and a cut proving when the requested count is impossible.

**Return** Give each intermediate station unit capacity and remove the link limit. Transform the graph and test the interpretation of the endpoints.

## A116 · Greedy choices

**Requires** A110

**Goal** Find the proof that makes a local choice safe, or find the counterexample.

- **Exchange proof** — Maximise the number of nonoverlapping bookings by finish time. → Exchange the first choice of an optimum and preserve the rest.
- **Counterexample search** — Try earliest start and shortest duration instead. → Produce a small failing input for each rule with an exhaustive checker.
- **Interval coverage** — Cover a target interval with as few segments as possible. → Prove the farthest reachable endpoint never falls behind an alternative.
- **Optimal merging** — Join weighted files with minimum cumulative work. → Check tiny cases by enumerating merge trees and justify the first pair.
- **Deadline scheduling** — Maximise the number of jobs completed before individual deadlines. → Compare replacing the longest chosen job with exhaustive sets.
- **Where greed fails** — Attach rewards to bookings. → One long booking can outweigh two short ones. Save the instance for A120.

**Challenge** Write a one-page argument for a proposed greedy rule. Include an exchange step, the assumptions it consumes and the smallest input that breaks a tempting alternative.

**Return** Insert a setup delay depending on the previous job. Decide what additional state a solver would need.

## A117 · Strings and pattern matching

**Requires** A107, A113

**Goal** Reuse a partial match across mismatches and packet boundaries.

- **Trie paths** — Store words and count prefixes. → Test repeated insertions and a word that is also another word's prefix.
- **Prefix function** — Compute the longest proper border at each position. → Verify the table against direct prefix and suffix comparisons.
- **KMP streaming** — Match a pattern across chunks. → Find three overlapping copies of AAA in AAAAA for every split.
- **Z algorithm** — Compute prefix match lengths from each offset. → Compare with direct matching and explain the known interval.
- **Rolling hashes** — Update a fingerprint as a window moves. → Force collisions with a tiny modulus and verify bytes before promising an exact answer.
- **Multi-pattern matching** — Add failure links to a trie. → Report suffix matches as well as the longest matched word and account for output cost.

**Challenge** Search a binary log for a set of markers, including embedded zero bytes, with chunk boundaries chosen after the implementation is frozen.

**Return** A marker may occur inside another. Produce both start positions and stable pattern IDs without buffering the whole stream.

## A118 · Dynamic range queries

**Requires** A106, A111, C107

**Goal** Trade update work, query work and storage explicitly.

- **Rank compression** — Map sparse signed coordinates to dense indices. → Preserve ordering and ties while showing why rank differences are not distances.
- **Fenwick tree** — Support point additions and prefix sums. → Draw the range owned by each slot and replay A103's mixed trace.
- **Segment tree** — Maintain range minima with point replacements. → Include empty ranges, negative values and non-power-of-two lengths.
- **Associativity** — Store a summary for the best nonempty subarray. → Compare all three-part parenthesisations and all-negative inputs.
- **Lazy propagation** — Combine interval additions and sums. → Match a flat array after nested, overlapping and disjoint updates.
- **Order statistics** — Find the kth live item by cumulative frequency. → Require nonnegative frequencies and reject out-of-range ranks.

**Challenge** Implement room reservations with range additions and maximum occupancy. Reject a booking that would exceed capacity without changing any previous answer.

**Return** Queries ask about historical versions. Sketch which nodes a point replacement would copy and bound memory per version.

## A119 · Dynamic programming foundations

**Requires** A111, A103

**Goal** Derive several implementations of one recurrence and explain why they agree.

- **Fixed-step recurrences** — Count the ways to reach step n from 0 with jumps of 1 or 3. → For n from 0 to 5 get 1, 1, 1, 2, 3, 4. Explain why the empty route counts.
- **State and sufficiency** — Draw every route to step 6. Circle calls asking the same remaining question. → Two histories at the same step permit identical continuations.
- **Top-down recursion and memoization** — Cache the recursive answer per step. → Each reachable state expands once. A computed zero remains distinguishable from an unseen state.
- **Bottom-up tabulation** — Fill the table in dependency order with negative indices treated as unreachable. → Every entry agrees with the memoized solver on small n.
- **Rolling array** — For jumps of 1 or 3, replace the path-count table with three slots. Preserve the count at every step, starting at step 0. → Trace the overwrites at steps 3 and 4 and read both predecessors before storing.
- **Objective changes** — Give each landing a toll and minimise total cost. → Separate an unreachable state from a valid zero cost and compare to enumeration.
- **Path reconstruction** — Store one predecessor per optimal landing. → Replay legal steps, verify the toll and explain what the rolling version discarded.

**Challenge** Some steps are closed. Compute reachability, number of routes and minimum cost as three separate questions. Exhaust all closures of the intermediate steps through n=9 and check the endpoints explicitly.

**Return** Forbid two consecutive long jumps. Give two histories ending at the same step that now need different answers. Repair the state before writing code.

## A120 · 1D DP and decisions

**Requires** A119, A106, A105

**Goal** Express a decision in terms of the smaller prefix that remains compatible with it.

- **Take or skip** — Select nonadjacent rewards with an empty choice allowed. → All-negative input gives zero, and a huge middle value beats two small ends.
- **Circular boundary** — The first and last rewards are adjacent. → Split on an endpoint and handle one item without discarding it twice.
- **Decode counts** — Count partitions into decimal codes 1 through 26 with no leading zero. → 10 has one interpretation, 100 has none and 111 has three.
- **Weighted scheduling** — Sort positive-duration half-open jobs by finish time. Search the earlier jobs for the last compatible predecessor. → Compare selected jobs with exhaustive subsets, allowing touching endpoints.
- **Finite-state DP** — Maximise trading gain with a one-day cooldown after each sale. → Trace held, sold and free states and exclude unfinished positions.
- **Counting optima** — Count optimal subsets of labelled jobs. → Compare total reward and multiplicity on tied examples without counting the same decision twice.

**Challenge** Plan bookings with cleanup time after every job. Return the maximum net reward, one valid schedule and the number of optimal schedules. Prove the running time.

**Return** Cleanup depends on the ordered pair of consecutive job types. Find the first incorrect predecessor choice and redesign the state.

## A121 · Budgets and knapsack

**Requires** A119

**Goal** Decide exactly what one table update is allowed to reuse.

- **Subset sum** — Decide if each target is attainable with a bag of labelled positive integers. → Match all subsets including the empty choice for target zero.
- **Zero-one knapsack** — Maximise reward within capacity using each item once. → One weight-two item at capacity four must not be selected twice.
- **Unbounded supply** — Allow repeated purchases. → Explain the reversed capacity traversal and reject zero-cost positive-reward items as unbounded.
- **Combinations versus orders** — Count ways to pay 4 using 1 and 2. → Obtain three multisets and five ordered sequences by changing loop order.
- **Bounded multiplicities** — Use binary grouping for limited identical items when maximising value. → Compare each stock count through seven against enumeration. Explain why counting representations needs care.
- **Pseudo-polynomial time** — Switch to minimum weight by reward when the capacity is enormous. → Compare both dimensions on identical items and justify the memory choice.

**Challenge** Pack a rescue kit with a weight limit and at most one item per category. Return a legal packing. Ensure two attractive items from one category can never be combined by an in-place update.

**Return** A second independent budget appears. Track nondominated combinations and build a case showing the frontier can grow.

## A122 · Grids and sequence alignment

**Requires** A119

**Goal** Recognise two independent progress coordinates and justify a safe table order.

- **Grid paths** — Count monotone routes around blocked cells. → Check blocked endpoints, a single row and a free 3 by 3 grid with six paths.
- **Cost grids** — Recover a cheapest right/down route with signed cell costs. → Verify the path sum and explain why the acyclic order permits negative costs.
- **Longest common subsequence** — Match two event logs while allowing gaps. → ABC and AC have a common subsequence of length two. Return its indices in both.
- **Edit distance** — Price insert, delete and replace operations. → Replaying the returned edits transforms the first sequence into the second at the stated cost.
- **Rolling rows** — Compute edit cost with space linear in the shorter input. → Draw where the old diagonal lives and match all short strings.
- **Interleaving strings** — Test whether a third stream preserves the order of two sources. → Give a failing greedy choice with repeated symbols and verify against all interleavings.

**Challenge** Align logs with a different penalty for opening and extending a gap. Derive separate states, define boundary costs and validate a returned alignment against an exhaustive search on tiny logs.

**Return** Recover a longest common subsequence under a linear auxiliary-space limit using a forward and backward split. Compare its length to the full table.

## A123 · Subsequences and chains

**Requires** A119, A106, A105

**Goal** Separate the best answer ending at an index from the best answer seen anywhere.

- **Quadratic LIS** — Compute the longest strictly increasing subsequence ending at each element. → Save predecessors and compare every prefix with subset enumeration.
- **Minimum tails** — Keep the smallest possible final value for each length. → Prove replacement preserves future extensions and show the tail array need not itself be a subsequence.
- **Strict versus nondecreasing** — Choose the correct search boundary. → On four equal values the two lengths are one and four.
- **Counting chains** — Count the optimal index sequences. → For [1,2,2,3] return length three and count two.
- **Two-dimensional nesting** — Nest cards only when both dimensions strictly increase. → Use the right order within equal first coordinates and prove it rules out illegal pairs.
- **Bitonic patterns** — Combine rising and falling chains at a peak. → Specify whether empty sides are legal and count the peak just once.

**Challenge** Recover actual nested card IDs in O(n log n) time. Verify every strict inequality and compare length with a quadratic oracle on tied dimensions.

**Return** Each card has a reward. Show why one minimal tail per length can lose the best weighted chain.

## A124 · Intervals and games

**Requires** A120, A122

**Goal** Choose an operation that separates two independent subproblems.

- **Interval order** — Fill states by increasing length. → Identify base cases for empty and singleton ranges and justify every shorter lookup.
- **Matrix chains** — Choose a multiplication order. → Dimensions 10,30,5,60 cost 4500 scalar multiplications in the better order. Return the parentheses.
- **Cut costs** — Minimise the sum of current segment lengths when making required cuts. → Compare every permutation for up to seven distinct interior cuts.
- **Last operation** — Remove weighted tokens, scoring the product of a token and its current neighbours with boundary weights one. → Show why choosing the final removal fixes both boundaries.
- **Palindrome decisions** — Minimise insertions to form a palindrome. → Rebuild a palindrome containing the original sequence and check its length.
- **Optimal opponents** — Take one endpoint per turn and maximise the final score difference. → Derive the sign change and verify with minimax even on negative values.

**Challenge** A player may take one or two consecutive items from either end. Return a strategy against optimal play and verify every reachable position on small boards.

**Return** Each player may pass once. Explain why interval length alone no longer orders all dependencies.

## A125 · DAGs, trees and rerooting

**Requires** A119, A112, A113

**Goal** Decide which information must cross each directed edge of a computation.

- **DAG paths** — Compute a longest weighted route from a specified source. → Exclude unreachable nodes even with negative weights and reject cycles.
- **Subtree states** — Select a maximum-weight independent set on a tree. → Compare forced-in and forced-out states against subsets of small trees.
- **Tree matching** — Maximise disjoint edges using a flag for whether the parent edge is taken. → Verify every chosen endpoint is used at most once.
- **Rerooting** — Sum unweighted distances from every possible root. → Moving into a subtree of size s changes the sum by n−2s. Check with repeated searches.
- **Excluding one child** — Send a summary from parent to child without including that child's contribution. → Use prefix and suffix aggregates to avoid quadratic work on a star.

**Challenge** Find the sum of weighted distances to all demand points for every potential depot on a tree. Derive the edge adjustment, then verify each depot against a slow search.

**Return** Replace sum with maximum. Explain why the previous subtraction no longer works and keep enough information to remove one branch.

## A126 · Subsets and frontier states

**Requires** A121, A113

**Goal** Spend exponential work on the genuinely small dimension.

- **Masks and submasks** — Enumerate occupied subsets of a chosen mask. → Include zero exactly once and derive the 3^n total for all mask and submask pairs.
- **Assignment DP** — Assign one worker per job using the mask population as a job index. → Match all permutations and eliminate the redundant dimension.
- **Travelling routes** — Visit each site once and return home. → Track the last site as well as the mask and verify the tour, including missing links.
- **Subset partition** — Split a small team into groups of minimum penalty. → Anchor the first unassigned member and avoid counting permutations of groups.
- **Profile DP** — Tile a narrow board with dominoes, carrying occupied cells across columns. → Compare with backtracking and reject unfinished cells at the last boundary.
- **State budgets** — Estimate bytes and transitions before allocating. → Account for two layers, parent storage and bit width before choosing n.

**Challenge** Count tilings of a board with obstacles. Process the narrower direction as the mask width. Compare rotated boards and all obstacle layouts on tiny dimensions.

**Return** Label each tile orientation with a cost. Compute minimum cost and number of optimal tilings while keeping unreachable states distinct.

## A127 · Digit DP and constrained strings

**Requires** A119, A117

**Goal** Count a huge range without constructing every object in it.

- **Tight prefixes** — Count integers from zero through a bound one digit at a time. → Check bounds 0, 9, 10, 99 and 100 against enumeration.
- **Leading zeros** — Forbid equal adjacent digits in the ordinary decimal representation. → Explain how padding treats the number 7 and decide how zero is represented.
- **Remainder state** — Count numbers divisible by k with a digit-sum condition. → Derive the transition before checking small k and all bounds below 500.
- **Automaton state** — Exclude a forbidden digit pattern using prefix matches. → Verify overlapping occurrences and patterns beginning with zero.
- **Inclusive ranges** — Subtract prefix answers for [L,R]. → Define the negative-bound result and test singletons and L=0.
- **Unranking** — Recover the kth qualifying number using counts of continuations. → Compare every rank in a small interval with a sorted list and reject invalid ranks.

**Challenge** Count qualifying numbers from zero through a small upper bound exactly, with a forbidden substring and a modular constraint. Then select rank k (starting at 1) from zero through a 100-digit bound. Use a digit array and branch counts capped at k. Explain why subtracting two separately capped prefix counts fails for an arbitrary interval and how a two-bound state would fix it.

**Return** Count valid fixed-length access codes where leading zeros are meaningful. Identify which state can disappear.

## A128 · Optimising hard recurrences

**Requires** A118, A123, A109

**Goal** Discover which repeated search dominates the recurrence and replace it without changing the legal choices.

- **Signed windows revisited** — Solve A104's longest affordable signed burst with ordered prefix sums and earliest positions. → Match the saved counterexample, then reach O(n log n).
- **Dominance deque** — Find the shortest nonempty subarray reaching a positive target with signed inputs. → Justify both front and back removals and prove linear total work.
- **Bounded jumps** — Maximise score with jumps of 1 through k positions, starting at the first and ending at the last. → Replace an O(nk) transition with a deque and test all-negative scores.
- **Weighted chains** — Combine coordinate compression with prefix maxima. → Batch equal coordinates where required and verify against a quadratic recurrence.
- **Partition optimisation** — Minimise the sum of squared segment sums over exactly k nonempty consecutive groups of nonnegative inputs. → Derive a monotone split argument using the four-point inequality before narrowing the search.
- **Invalid optimisation** — Allow signed weights in that partition problem. → Find a violating quadruple and separate a broken proof from a demonstrated wrong answer.

**Challenge** Implement the quadratic-per-layer partition oracle, then divide-and-conquer optimisation with a documented tie rule. Compare all states on small inputs, count candidate splits and return actual cut positions.

**Return** Put a hard cap on segment length. Re-derive the feasible candidate interval or fall back to the oracle and state what remains unproved.

## A129 · Mixed hard problems

**Requires** A115, A116, A124

**Goal** Decide which techniques actually compose when the problem stops naming them.

- **Timed routes** — Find the cheapest route subject to a maximum number of edges. → Show how a single distance per vertex can discard a feasible continuation.
- **Resource assignment** — Minimise the worst travel time in a complete worker-to-job matching. → Verify a feasible assignment and show the next lower candidate cannot work.
- **Two travellers** — Collect cell rewards once across two simultaneous right/down paths. → Eliminate a coordinate using equal elapsed steps and check by enumerating path pairs.
- **Budgeted scheduling** — Choose at most k nonoverlapping rewarded jobs. → Return the jobs and compare with all subsets on small cases.
- **Online event order** — Reconstruct a globally ordered stream from sources with bounded lateness. → Define a safe release rule, stable tie order and behaviour when the lateness promise fails.

**Challenge** Given an unfamiliar problem, deliver a working small-input solver, a counterexample to the tempting faster method and a justified large-input implementation. Change one constraint mid-session and preserve a runnable version.

**Return** Swap the objective of minimising the worst assignment cost for minimising total cost. Demonstrate a case where the two optimal assignments disagree.

## A130 · Blind interview rounds

**Requires** A129, A127, A128

**Goal** Solve an unseen prompt with no tag, hint, solution or generated assistance visible.

- **Clarify the contract** — Ask about empty input, bounds, duplicates, tie order and required output. → Resolve a concrete example where two plausible readings differ.
- **Choose a strategy** — Explain a simple solution and the exact work worth avoiding. → State what each retained state means before coding.
- **Implement under time** — Start from an empty function in a 45-minute round. → Complete the implementation and supply a deliberately awkward test before the deadline.
- **Hard combination** — Take 70 minutes on an unseen composite problem. → Defend complexity, memory and correctness, then respond to a changed constraint.
- **Systems variant** — Spend 60 minutes on a streaming problem with a byte limit. → Count retained state, handle end-of-stream and demonstrate an adversarial input.
- **Postmortem** — Classify the first failure as modelling, proof, implementation, debugging or time. → Write a short repair task targeting that failure alone.

**Challenge** Use six unseen prompts, two of each round type, across different days. A pass needs correct independent checks, a defensible bound and a self-designed edge case. Aim for five of six with at least one in each format.

**Return** A month later repeat with fresh prompts. Carry forward only the mistake category. Keep a separate bank of hidden cases and reserve first attempts for measurement.
