# Hardware and systems programming

Build C programs that expose how your machine works. The Linux path follows requests inside the kernel. Here you own the caller, the data layout, the measurement and the engineering decision. Start with a paper model when hardware or counters are unavailable. Label simulated results, measured facts and inferences separately. Keep a correct baseline and repeat every claimed improvement on fresh inputs.

## H101 · Bits, gates and state

**Requires** none

**Goal** Trace a calculation from a bit pattern to a clocked register.

- **Boolean composition** — Build an XOR from NAND gates and a selector from AND, OR and NOT. → Exhaust all four XOR inputs and eight selector inputs.
- **Signed representations** — Interpret 11110110 as unsigned and as eight-bit two's complement. → Obtain 246 and −10 from the same wires.
- **Full adder** — Draw a one-bit sum and carry using two half adders. → All eight rows satisfy sum plus twice carry equals the input total.
- **Overflow** — Trace four-bit 7 + 1 and 15 + 1. → Separate signed overflow on the first from unsigned carry on the second.
- **Clocked updates** — Swap two registers using a simultaneous next-state table. → Starting at 3 and 5 gives 5 and 3 after one edge.
- **Timing budget** — Add 1 ns clock-to-output, 6 ns logic and 1 ns setup in a zero-skew model. → An 8 ns period just meets setup, with hold still unchecked.
- **Finite state machines** — Draw a detector for overlapping 101 patterns. → The stream 10101 pulses at positions 3 and 5.

**Challenge** Design a four-bit accumulator with load, add, hold and synchronous clear. Give clear priority and trace simultaneous requests, wraparound and two consecutive holds.

**Return** Pipeline the addition into two stages and identify which feedback dependencies prevent accepting a fresh dependent sum every cycle.

## H102 · Map a real machine

**Requires** C101

**Goal** Pick two workers' candidate CPUs from observed sharing relationships.

- **CPU identity** — Compare the logical CPU, core and package fields of four rows from `lscpu -e`. → Repeated core IDs in different packages stay distinct.
- **Sibling sets** — Draw the [Linux topology](https://docs.kernel.org/admin-guide/cputopology.html) for sibling groups {0,4} and {2,6}. → Four visible threads occupy two reported cores.
- **Cache sharing** — Read level, type, size and shared CPU lists for each cache index. → Count a shared cache once and keep instruction and data caches separate.
- **Allowed placement** — Intersect those groups with allowed CPUs {0,2,4}. → Pick 0 and 4 for siblings, 0 and 2 for separate cores.
- **Pair classification** — Write a C function given two IDs and known core and cache relationships. → Distinguish identical, sibling, shared-cache, separate-cache and unknown cases.
- **Observation limits** — Redraw the map from a guest with missing package metadata. → Each unknown field remains explicitly unresolved.

**Challenge** Produce a one-page machine map with two proposed placements and the raw observations supporting each. If the host lacks a pairing, show that case on the fixture.

**Return** Remap after CPU 0 goes offline. Preserve identifiers even when the first visible CPU is 2.

## H103 · Instruction sets and datapaths

**Requires** H101, C104

**Goal** Implement a small instruction interpreter in C and trace architectural state after each instruction.

- **Instruction fields** — Define a 16-bit teaching encoding with a four-bit opcode, two three-bit register fields and six immediate bits. → Round-trip every legal field combination.
- **Immediate extension** — Decode six-bit signed offsets without relying on signed shifts. → Patterns 31, 32 and 63 mean 31, −32 and −1.
- **Register file** — Model eight 32-bit registers with register zero fixed at zero. → Writes to zero disappear and aliased source and destination read the old value.
- **Load and store** — Assemble little-endian words from a bounded byte array. → Bytes 78 56 34 12 in hexadecimal yield 0x12345678 and a truncated word faults.
- **Branch targets** — Define two-byte instructions with branch offsets in instructions relative to the next PC. → At byte 12 an offset of −2 targets byte 10.
- **Precise faults** — Validate all address bytes before changing memory or registers. → A failing final store leaves the entire previous state intact and reports the faulting PC.
- **ISA comparison** — Match the interpreter's arithmetic, load and branch to one host disassembly. → Identify an architectural difference and one common data dependency.

**Challenge** Sum five words with a counted loop and compare every committed PC and destination against a hand trace. Ask for a sixth word just past the memory bound and verify the fault leaves the five-word sum unchanged.

**Return** Add an indirect call and return, then trace a nested call that must preserve a return address.

## H104 · Assembly and calling conventions

**Requires** H103, C111

**Goal** Recover a C function's behaviour from machine code and call a small assembly routine correctly.

- **Effective addresses** — Annotate the instructions for indexed access to a record field. → Hand-computed offsets agree with the debugger for three indices.
- **Argument passing** — Compile a function with enough integer arguments to spill past the host ABI's argument registers. → Locate the first stack argument at entry.
- **Register preservation** — Write a leaf assembly routine that returns an unsigned sum. → C callers receive the right result and all required callee-saved registers survive.
- **Stack frames** — Trace a nested call with a local array whose address escapes. → Mark the return location, alignment and live storage at both calls.
- **Optimised code** — Compare separate compilation with inlining enabled. → Identify any vanished call and follow its result into the caller.
- **Relocations** — Compare an object file and linked executable for a call across files. → Resolve the external symbol or explain where dynamic resolution remains.
- **Unfamiliar disassembly** — Derive pseudocode for a loop with a conditional exit. → Match its outputs on empty, singleton and boundary inputs.

**Challenge** Implement the index of the first unsigned value at least a threshold in C and host assembly. Match both on random arrays, equality and misses, returning the length on failure.

**Return** Change to signed 16-bit samples. Locate the extension and comparison decisions that must change.

## H105 · Build a trustworthy benchmark

**Requires** H102, C107

**Goal** Decide whether a speed difference survives correctness checks, measurement overhead and ordinary noise.

- **Reference workload** — Generate seeded arrays and a simple C oracle. → A one-element error fails before any scores are accepted.
- **Elapsed time** — Batch calls between monotonic timestamps and measure an empty batch. → Convert 3 ms over 60,000 queries into 50 ns per query.
- **Dead work** — Compare unused outputs with a checked result consumed after timing. → Verify that every intended query contributes to the result.
- **Warm-up effects** — Separate allocation, first touch and steady traversal. → Report cold and warm costs individually.
- **Order bias** — Alternate baseline and candidate across eleven paired trials. → Recover the median paired difference and spread from saved samples.
- **Placement and drift** — Record allowed CPUs, placement, build flags and run order. → Identify a run-order trend or bound the visible drift.
- **Transfer test** — Freeze the chosen parameters and change the seed and working set. → A reported improvement lists any cases where the ranking reverses.

**Challenge** Compare two C array scans doing identical useful work. Deliver raw timings, a checksum, a reproducible command and a justified winner or inconclusive result.

**Return** Unpick a benchmark that includes allocation for only one implementation. Repair the comparison and explain which question each timing answers.

## H106 · Pipeline hazards and throughput

**Requires** H103

**Goal** Predict cycle counts from a pipeline's explicit forwarding, stall and flush rules.

- **Pipeline occupancy** — Draw fetch, decode, execute, memory and writeback for six independent operations. → An ideal single-issue run fills and drains in ten cycles.
- **Data forwarding** — Mark availability and consumption edges for consecutive additions. → An execute-to-execute bypass carries the newest result.
- **Load-use delay** — Make a load available at the end of memory and its consumer require data at execute entry. → One bubble resolves consecutive dependent instructions.
- **Structural hazards** — Replace separate instruction and data ports with one port. → Mark every fetch that loses to a memory operation.
- **Backpressure** — Hold memory busy for three extra cycles. → Older work drains and each stalled store takes effect once.
- **Control recovery** — Resolve a taken branch at the end of execute with sequential fetch. → Squash the two younger instructions occupying fetch and decode.
- **Latency versus rate** — Compare a four-cycle pipelined multiplier accepting one operand pair per cycle with a non-overlapped unit. → Four independent results finish after seven versus sixteen cycles.

**Challenge** Write a C trace scheduler for a short loop. Match a hand table cycle by cycle, then reschedule independent work to cover a load delay without changing final registers or the sequence of observable I/O. Mark which retirement entries moved.

**Return** Add a multicycle divide and a single writeback port. Resolve simultaneous completions without dropping a result.

## H107 · Out-of-order execution

**Requires** H106

**Goal** Explain how younger operations can finish first while architectural updates stay precise.

- **Dependence graph** — Draw read-after-write, write-after-read and write-after-write edges. → Separate true dependencies from register-name conflicts.
- **Physical renaming** — Assign fresh destinations while reading old source mappings. → Two writes to the same logical register have distinct tags and consumers see the right version.
- **Issue selection** — Schedule the two oldest ready operations subject to functional-unit availability. → An independent add passes a blocked multiply consumer.
- **Wakeup and bypass** — Trace a ready tag and its matching operand value separately. → A dependent operation never consumes an unavailable result.
- **Reorder buffer** — Model two retirements per tick and a stalled head. → Younger completions wait, then retire together when permitted.
- **Precise recovery** — Inject a fault behind an older slow load. → Only the prefix before the fault becomes visible and younger physical registers become reclaimable.
- **Memory dependence** — Track an older unresolved store and a younger load. → An alias triggers replay or waiting, while an independent address preserves the load.
- **Instruction-level parallelism** — Compare one, two and four independent unsigned accumulator chains in C. → All agree modulo 2⁶⁴ and the dependency diagrams predict different critical paths.

**Challenge** Extend the trace scheduler with a bounded reorder buffer and free list. Compare retired updates with the interpreter on a blocked head, register reuse and fault recovery.

**Return** Permit a killed operation to reply late. Show that a reused slot cannot receive its stale result.

## H108 · Branch prediction and speculation

**Requires** H107, H105, A106

**Goal** Separate a predictor's behaviour in a model from evidence about the host CPU.

- **Direction prediction** — Implement a saturating counter from 0 to 3, initially 1, predicting taken at 2 or above. → Taken, taken, skipped, taken produces two misses.
- **History patterns** — Compare that predictor with one indexed by the previous outcome. → Tabulate cold and steady misses separately on alternating and grouped outcomes.
- **Target prediction** — Model a small branch target table and force two addresses into one slot. → Distinguish a wrong target from a wrong direction.
- **Return prediction** — Trace three nested calls through a depth-two return stack. → Identify the first return whose original prediction is no longer stored.
- **Wrong-path work** — Mispredict a branch over a store in the scheduler. → Squashed arithmetic leaves no committed destination and the store never reaches memory.
- **Branchless search** — Implement lower bound with a branch and a conditional selection. → Both match a linear oracle on every sorted array of length up to seven over values 0 through 3.
- **Host controls** — Compare shuffled and sorted versions of identical queries on small and large tables. → Inspect assembly and distinguish changes in locality from evidence of prediction.

**Challenge** Minimise time per search with fixed storage. Report model misses, actual instructions and timing separately, and state an alternative explanation for the largest observed difference.

**Return** Find the first strictly greater value, including the largest possible unsigned query. Repeat with a strongly skewed query distribution.

## H109 · Cache geometry and locality

**Requires** H101, H105

**Goal** Explain the cost of a memory access using both an explicit cache model and a controlled C experiment.

- **Address fields** — Split a byte address for a 32 KiB, eight-way cache with 64-byte lines. → Six bits select a byte, six select one of 64 sets and the rest form the tag.
- **Replacement** — Simulate two-way least-recently-used replacement for same-set accesses A, B, A, C, B. → Four misses occur and B is evicted first.
- **Miss classification** — Compare against a fully associative cache of equal capacity and track first visits. → Label compulsory, capacity and conflict misses in the trace.
- **Write traffic** — Trace dirty evictions under write-back and write-allocate. → Two stores to a cold line followed by eviction incur one fill and one writeback in the model.
- **Dependent loads** — Build a shuffled cycle of array indices and sweep working set sizes. → Each lap visits every index exactly once and reports nanoseconds per access.
- **Prefetch and overlap** — Compare sequential, shuffled and four independent chains for equal visit counts. → Separate predictable order from the number of outstanding dependencies.
- **Cache-aware layout** — Compare row scans, column scans and padded rows. → Identical sums accompany separate counts of useful bytes and modelled line transfers.

**Challenge** Implement a blocked transpose for rectangular matrices. Tune on squares, validate odd dimensions against a scalar reference and explain one surprising timing with a competing hypothesis.

**Return** Process a matrix view with a nonzero starting offset and a stride larger than its logical width. Preserve guard elements around the view.

## H110 · Translation and page locality

**Requires** H109

**Goal** Distinguish translation misses, page faults and cache misses in a memory-intensive application.

- **Page arithmetic** — Divide an address into a virtual page and a 4 KiB offset. → Address 0x12345 yields page 0x12 and offset 0x345.
- **Page walks** — Traverse a three-level teaching table with nine index bits per level. → A valid 4 KiB mapping resolves in three table reads on a cold walk.
- **Access checks** — Map two virtual pages to one frame with different write permissions. → Both read the same bytes and only the writable mapping permits a simulated store.
- **TLB reach** — Simulate 32 fully associative 4 KiB translations with LRU replacement. → A repeated 33-page cycle misses throughout while 32 pages fit after warm-up.
- **First touch** — Compare a first write per page with a second pass over a private allocation. → Report process fault deltas independently of elapsed time.
- **Page versus set conflicts** — Hold touched cache lines fixed and vary pages and offsets independently. → Identify a result compatible with set conflicts and what evidence would separate it from translation pressure.
- **Large mappings** — Compare the model's translation footprint for 4 KiB and 2 MiB pages. → A suitably aligned 8 MiB region needs 2,048 versus four entries.

**Challenge** Diagnose a slow sparse table lookup using a page trace, a line trace and a warm replay. State what remains unresolved if hardware translation counters are unavailable.

**Return** Pack sparse hot entries into fewer pages without changing external handles. Check lookup equivalence and include indirection costs.

## H111 · Profiling and bottleneck diagnosis

**Requires** H104, H105

**Goal** Choose the next optimisation using measured time, work and a falsifiable explanation.

- **Scope selection** — Match process, thread and timed-region boundaries before comparing counts. → Setup and teardown are either included in both versions or in neither.
- **Counter arithmetic** — Compute IPC and branch misses per thousand instructions from 6 million instructions, 4 million cycles and 3,000 misses. → Obtain 1.5 IPC and 0.5 misses per thousand instructions.
- **Event availability** — Inspect [counter permissions](https://docs.kernel.org/admin-guide/perf-security.html), scheduling and multiplexing. → Unsupported events remain unknown and a stage-timing fallback still covers every record.
- **Sampling profiles** — Attribute samples to callers and callees or instrument batches when sampling is unavailable. → Distinguish self time from inclusive cost without double counting.
- **Off-CPU time** — Compare elapsed and thread CPU time on a scan with a deliberate sleep. → Separate the missing wall time from useful CPU work.
- **Amdahl's law** — Halve the cost of a stage accounting for 60% of runtime. → Predict 70% of original time and compare with a complete replay.
- **Observer effects** — Compare clean, instrumented and sampled builds on the same trace. → Quantify the profiling overhead or bound it by the trial spread.

**Challenge** Profile a C decode, classify and aggregate pipeline. Commit to a prediction before changing one stage, then reconcile the observed whole-program gain with the model.

**Return** Reopen the diagnosis after a workload shift moves traffic onto one hot key. Explain any disagreement between time per record and IPC.

## H112 · SIMD programming

**Requires** H109, H104

**Goal** Turn scalar loops into vector kernels while preserving every boundary and aliasing contract.

- **Lane mapping** — Draw one 256-bit operation on 32-bit elements. → Eight lanes cover 24 elements in three full vectors.
- **Dependence analysis** — Compare independent elementwise additions with an in-place prefix sum. → Mark the loop-carried dependency that blocks direct lane-wise execution.
- **Automatic vectorisation** — Read optimisation reports and disassembly for a contiguous array loop. → Locate the vector body, any runtime checks and scalar cleanup.
- **Explicit vectors** — Implement a vector unsigned sum using supported intrinsics or portable grouped lanes. → Match scalar arithmetic on wraparound cases and identify whether SIMD instructions actually ran.
- **Remainders** — Exercise lengths from zero through twice the vector width plus one. → Every element contributes once and surrounding canaries stay intact.
- **Alignment and aliases** — Test legal offset pointers and specify permitted overlap. → A disjoint fast path runs only where its preconditions hold.
- **Horizontal reduction** — Compare one and several independent vector accumulators. → Reconcile every lane and include the final reduction in the timing.

**Challenge** Implement a byte classifier that counts four categories. Minimise time per byte against a scalar baseline while checking all 256 values, odd lengths and offset buffers.

**Return** Preserve the index of the first matching byte in addition to counts. Compare rare and common matches without changing the answer.

## H113 · Floating-point accuracy

**Requires** H101, C104

**Goal** Set an explicit numerical error budget before speeding up a computation.

- **Representation** — Inspect a binary32 value through a byte copy on a compatible host or a bit-field fixture. → Decode 0x3f800000 as positive one.
- **Precision limits** — Round 16,777,217 to binary32 using nearest-even. → Obtain 16,777,216 and explain the spacing at that magnitude.
- **Cancellation** — Evaluate a near-equal difference and a mathematically equivalent reformulation. → Compare absolute error to a higher-precision or exact reference.
- **Accumulation order** — Force binary32 rounding after every addition of 2²⁴, 1 and −2²⁴. → Left-to-right gives zero while cancelling the large pair first gives one.
- **Stable summation** — Implement pairwise and compensated reductions. → Measure error on mixed magnitudes, alternating signs and uniformly positive inputs.
- **Exceptional inputs** — Define handling of zero, signed zero, infinities and NaNs. → A non-finite mismatch cannot slip through a tolerance check.
- **Reproducibility** — Compare explicit fused multiply-add with separately rounded operations. → Record rounding assumptions and provide one input where results agree and one where they differ.

**Challenge** Compute the variance of small fluctuations around a large mean. Compare a naive formula with a centred or online algorithm against a reference with known variance and state the accepted error.

**Return** Split the data into unequal chunks and merge summaries. Explain why a simple average of per-chunk variances fails.

## H114 · High-performance numerical kernels

**Requires** H112, H113, H111, C108

**Goal** Tune dense numerical work by reasoning about reuse, bandwidth, instruction throughput and accuracy.

- **Matrix indexing** — Write a scalar matrix product with explicit dimensions and leading strides. → Rectangular, zero-inner-dimension and padded cases agree with hand calculations.
- **Loop ordering** — Compare two legal permutations of the three loops. → Mark contiguous accesses and repeated loads for each operand.
- **Cache tiling** — Budget three 32 by 32 double-precision tiles. → Their nominal data footprint is 24 KiB before padding and other live data.
- **Packing** — Pack a strided panel into contiguous temporary storage. → Report packing, compute and total time for one use and repeated use.
- **Register blocking** — Accumulate a small output rectangle using independent vector registers. → Inspect generated code for spills and handle incomplete edges.
- **Roofline reasoning** — Use 20 GB/s bandwidth and two useful operations per byte. → The bandwidth ceiling is 40 GFLOP/s, further limited by compute capacity.
- **Validation and tuning** — Freeze tile sizes before trying tall, thin and awkward dimensions. → Compare error, scratch bytes and useful operations per second across all shapes.

**Challenge** Optimise matrix multiplication under a fixed scratch budget. Compare with the scalar baseline and a local library if present, matching thread count, precision and packing scope.

**Return** Move to a sparse matrix-vector product. Count index traffic, row imbalance and indirect accesses before choosing a representation.

## H115 · NUMA and memory bandwidth

**Requires** H110, C117

**Goal** Determine whether worker placement, page placement or traffic volume limits scaling.

- **Node discovery** — Map allowed CPUs to memory nodes and distances. → Distinguish a single-node host from a two-node fixture with asymmetric access costs.
- **First-touch placement** — Compare serial and parallel initialisation of fresh writable buffers. → Check observed residency through [NUMA maps](https://man7.org/linux/man-pages/man7/numa.7.html) where exposed.
- **Local and remote access** — Hold the worker fixed while changing the location of its data in a measured or modelled table. → Each result identifies both CPU node and memory node.
- **Useful bandwidth** — Time a double-precision copy and triad. → Count 16 and 24 useful bytes per element respectively and distinguish extra physical traffic.
- **Saturation** — Sweep worker counts with disjoint arrays and constant aggregate work. → Plot total bandwidth and marginal benefit of the next worker.
- **Partitioning** — Give each worker local input and combine small summaries. → Compare transferred bytes and final totals against a shared-input baseline.
- **Placement uncertainty** — Check residency before and after a run. → Flag migrations or unavailable evidence instead of assigning an unsupported remote-access penalty.

**Challenge** Diagnose a bandwidth plateau with placement, size and worker-count controls. On a one-node host, pair the local measurement with a labelled two-node cost model.

**Return** Introduce one hot shard. Choose between moving work and replicating read-only data under a strict memory cap.

## H116 · Coherence and contention

**Requires** H109, C118

**Goal** Explain communication at cache-line granularity and isolate false sharing in race-free C code.

- **Single-writer invariant** — Trace a simplified MESI model with two cores reading a cold line. → The first exclusive reader becomes shared when the second reads.
- **Ownership transfers** — Alternate writes to two words in that shared line. → Each writer acquires exclusive write permission and invalidates the other cached copy.
- **Dirty eviction** — Evict a modified line in the model. → The next reader receives its latest value and the dirty data is accounted for.
- **True versus false sharing** — Use C's `atomic_fetch_add` to increment one shared counter, distinct counters in one line and separated counters. → Two workers doing N increments each always total 2N.
- **Layout verification** — Compute actual line numbers from addresses and the reported line size. → Verify that the intended [false sharing](https://docs.kernel.org/kernel-hacking/false-sharing.html) experiment really uses one line.
- **Placement control** — Repeat on sibling threads and separate cores where available. → Hold atomic operation, iteration count, synchronised start and alignment fixed.
- **Protocol inference** — Compare timing with the predicted ownership trace. → State which observation supports a contention hypothesis and which protocol details remain unknown.

**Challenge** Repair a per-thread histogram that scales poorly despite disjoint counters. Compare padding with private histograms plus reduction, including memory and merge costs.

**Return** Replace the second writer with a reader. Predict how ownership traffic changes and test the smallest layout fix.

## H117 · Memory ordering and publication

**Requires** H116, H106

**Goal** Justify concurrent code with language-level ordering and relate it to plausible hardware executions.

- **Program order** — Draw source order, compiler output and model execution separately for two independent stores. → Label which order the source actually requires other threads to observe.
- **Store buffers** — Simulate two cores storing to one variable each and reading the other before either store drains. → Both loads can return zero in this model.
- **Sequential consistency** — Enumerate interleavings of that experiment with sequentially consistent atomics only. → A cycle in the required ordering excludes the double-zero result.
- **Release and acquire** — Publish a single immutable payload behind a flag. → Draw the happens-before chain when the acquire reads the release.
- **Relaxed counters** — Count independent completed units with relaxed atomics and join workers. → The exact final total is justified without using that counter to publish a separate payload.
- **Read-modify-write** — Contrast an atomic increment with separate atomic load and store steps. → Give a legal interleaving that loses an increment only in the split version.
- **Litmus evidence** — Run bounded race-free C experiments and retain outcome histograms. → Separate observed outcomes from outcomes forbidden by the chosen model.

**Challenge** Implement a reusable one-slot mailbox. Prove both payload publication and safe overwrite, then delay each peer in turn and verify a long numbered stream.

**Return** Add a shutdown request while the mailbox is full. State whether the last message drains and show the transition that enforces it.

## H118 · Parallel decomposition

**Requires** H115, H116

**Goal** Divide a computation among workers without losing correctness, locality or visibility into scaling costs.

- **Static partitioning** — Divide 17 elements among four workers with a balanced remainder policy. → Block sizes are 5, 4, 4 and 4 with no overlap.
- **Dynamic scheduling** — Add a shared chunk allocator for irregular tasks. → A per-task ledger proves every index was claimed once.
- **Thread pools** — Reuse workers across jobs with explicit startup and stop states. → Repeated empty jobs and shutdown with pending work follow the documented policy.
- **Parallel reduction** — Merge worker-local counters in a fixed tree. → Odd worker counts and empty partitions produce exact totals.
- **Load imbalance** — Record arrival times at a barrier and useful work per worker. → Distinguish waiting for the slowest partition from actual compute cost.
- **Strong scaling** — Hold total work fixed while changing worker count. → A 12 s baseline and 4 s on four workers give speedup 3 and efficiency 75%.
- **Weak scaling** — Hold work per worker fixed and increase total input. → Report elapsed time and aggregate throughput alongside memory growth.

**Challenge** Parallelise a skewed record classifier. Compare static blocks, cyclic assignment and dynamic chunks at the same input size, including serial setup and final reduction.

**Return** Add a single expensive key that must preserve input order. Recover parallelism elsewhere and check per-key sequence numbers.

## H119 · Make a heat simulation scale

**Requires** H114, H118

**Goal** Minimise time for a fixed number of heat-diffusion steps while preserving numerical accuracy and a strict storage budget.

- **Five-point stencil** — Surround the active grid with a fixed zero border one cell thick. Compute each new value as four times its old value plus its four direct neighbours, all divided by eight. → A central pulse of 8 on a zero 7 by 7 grid leaves 4 at the centre, 1 at each neighbour and zero elsewhere after one step.
- **Time-step isolation** — Read one double-precision grid and write the other, then exchange their roles. → Zero steps return the original grid, one and two steps select different buffers, and neither border ever changes.
- **Parallel row ownership** — Split 17 rows among four workers and synchronise completion before reading the next step. → A 5, 4, 4, 4 split updates every cell once per step, even when the worker owning the pulse pauses immediately before the barrier.
- **Vectorised interiors** — Vectorise across columns with separate input and output storage. Verify the emitted instructions and account for leftover lanes. → Active widths one below, equal to and one above the vector width match a scalar reference and preserve padding sentinels.
- **Numerical checks** — Seed the interior with values in [0, 8] and compare every cell against a separate serial implementation after 1, 2 and 50 steps. → Reject non-finite values, any result outside [0, 8] and maximum absolute error above 10⁻¹².
- **Memory placement** — Compare serial initialisation with workers first touching their own rows in both grids. Keep input values and worker placement fixed. → Record residency where available, label any single-node result and separate initialisation time from update time.
- **Scaling diagnosis** — Measure useful cell updates per second, per-worker barrier wait and speedup over the same one-worker kernel. → A 513 by 769 interior over 50 steps accounts for exactly 19,724,850 updates. Exclude borders and padding from the count.

**Challenge** Tune row blocking, worker count and stride on a 512 by 768 interior, then freeze your choices for 513 by 769. Use at most two padded grids and 64 KiB of additional application scratch space, excluding the separate validation run. Allocate before timing. Report seven paired trials against one worker, exact storage, worst error and evidence for the first scaling limit or why the limit remains uncertain.

**Return** Allow only two worker barriers per four steps. Design a tile that computes two steps locally using an expanded halo. Charge redundant work and temporary storage to the budget, then verify odd final steps and pulses at partition boundaries.

## H120 · Bounded queues and lock-free progress

**Requires** H117

**Goal** Build a bounded single-producer, single-consumer ring and defend its ordering, capacity and progress guarantees.

- **Capacity convention** — Use one empty slot in a four-slot ring. → Three inserts succeed, the fourth reports full and the oldest record remains intact.
- **Wraparound** — Exercise an awkward capacity with alternating batches. → Head and tail stay in range over many complete laps.
- **Publication edge** — Write the payload before releasing the producer cursor. → A consumer acquiring the new cursor reads a fully initialised object.
- **Reuse edge** — Release the consumer cursor only after the last payload read. → A slow consumer's slot remains protected until that edge.
- **Progress terms** — Distinguish wait-free, lock-free and blocking progress for a bounded try operation and a loop waiting for space. → State required atomic guarantees and what happens if the peer stops.
- **Cache traffic** — Separate frequently written cursors and cache conservative peer positions. → Refresh before reporting full or empty and compare line traffic in the model.
- **Batching** — Publish several completed records with one cursor update. → Partial batches flush at end of stream and their added delay is measurable.
- **Stress oracle** — Transfer one million numbered payloads through tiny rings with delayed peers. → Detect the first missing, duplicate, corrupted or reordered record.

**Challenge** Compare the ring with a mutex queue under bursty and steady load. Match usable capacity, shutdown semantics and offered rate, then report throughput, CPU time and latency.

**Return** Add a second producer on paper. Give a concrete collision in the original design and redesign with one ring per producer and a fair merge rule.

## H121 · Locks, contention and safe reclamation

**Requires** H117

**Goal** Select a synchronisation design using safety, liveness, object lifetime and contention evidence.

- **Mutex invariants** — Transfer units between accounts under a documented critical section. → Totals remain constant and no account goes negative.
- **Lock ordering** — Draw a wait-for cycle for opposite transfers, then impose a common ordering. → The revised graph is acyclic and self-transfers take no duplicate lock.
- **Condition variables** — Express a wait as a guarded predicate covering both work and shutdown. → An early signal or extra wakeup cannot consume a nonexistent item.
- **Compare-and-exchange** — Implement a bounded reservation that retries from the observed value. → Successful grants never exceed capacity and retry counts are recorded.
- **ABA and lifetimes** — Trace a node leaving, being reused and returning to the same address in a paper stack. → Identify why comparing only the address permits a stale decision.
- **Reader protection** — Implement immutable snapshots with protected reference acquisition under a mutex. → A delayed reader keeps its snapshot alive after replacement.
- **Sharding** — Compare a global lock and fixed shards across uniform and skewed keys. → Measure hold time, contention, fairness and memory cost.

**Challenge** Build a concurrent lookup table with replacement and deletion. Check short histories against a sequential reference respecting real-time precedence and account for every allocation at shutdown.

**Return** Add a consistent whole-table snapshot while writers run. Explain where the snapshot takes effect and bound the extra storage or blocking.

## H122 · Process I/O and IPC

**Requires** C116, L107

**Goal** Build a reliable streaming path across process boundaries and diagnose stalls from application evidence.

- **Descriptor ownership** — Draw both ends of a [pipe](https://man7.org/linux/man-pages/man7/pipe.7.html) before and after creating a child. → Close unused endpoints and predict which remaining writer delays EOF.
- **Short transfers** — Feed a scripted I/O adapter partial success, interruption and temporary unavailability. → Resume from the first untransferred byte with no duplication.
- **Framing** — Reassemble fixed nine-byte records across arbitrary reads. → Every split point works, several records can arrive together and a final fragment is rejected.
- **Backpressure** — Pause a consumer and cap pending bytes. → Upstream production slows or reports an explicit limit while memory stays bounded.
- **Full-duplex IPC** — Exchange requests and replies over a local stream socket pair. → Both sides handle peer shutdown and outstanding replies deterministically.
- **Scatter and gather** — Send a header and payload with vectored I/O. → A short write ending inside either segment resumes at the correct offset.
- **Process cleanup** — Stop a child early and propagate its outcome. → The parent observes the failure, reaps the child and releases its descriptors.

**Challenge** Replay one numbered feed through a pipe and a local socket pair. Compare calls per record, useful throughput and shutdown behaviour under the same framing and batching rules.

**Return** Replace fixed records with length-prefixed frames. Reject lengths beyond the memory budget before allocating and test a header split across three reads.

## H123 · A working network service

**Requires** H122

**Goal** Serve a binary request protocol over local TCP and contrast it with a datagram feed.

- **Wire contract** — Define a version, request ID, payload length and response status in an explicit byte order. → Independently written byte fixtures match the encoder exactly.
- **Connection lifecycle** — Bind a C server to loopback on an ephemeral port and connect a local client. → Exchange a request, close cleanly and repeat without leaking descriptors.
- **Stream parsing** — Accumulate bytes until a complete frame is available. → One-byte reads and several requests in one read produce identical replies.
- **Half-close handling** — Let a client finish sending while still expecting replies. → All accepted replies drain before the server closes its side.
- **Timeouts** — Use an absolute deadline for a partially received request. → A client sending intermittent bytes cannot extend the deadline indefinitely.
- **Datagram semantics** — Send numbered UDP records on loopback and inject reordered, duplicate and missing sequence numbers in the generator. → Report gaps and duplicates separately from truncated datagrams.
- **Connection costs** — Compare one request per connection with a reused connection. → Report setup, request and teardown time separately on the same payload.

**Challenge** Implement a loopback service that updates bounded per-channel counters and returns the new value or an error. Compare every reply and final balance with a sequential client-side oracle.

**Return** Allow retries with a fixed-size request-ID cache. Demonstrate exactly which duplicates the service can suppress and define behaviour after eviction.

## H124 · Event loops and overload

**Requires** H123, C114

**Goal** Keep a many-client server responsive with nonblocking I/O, bounded queues and fair scheduling.

- **Connection state machines** — Represent incomplete input, queued output, deadlines and closing explicitly. → A trace can stop after any byte and resume without losing parser state.
- **Readiness** — Start with `poll` and port to level-triggered [epoll](https://man7.org/linux/man-pages/man7/epoll.7.html). → Both servers reproduce the same scripted transcript.
- **Partial writes** — Retain an output cursor and request writable events only while bytes remain. → A slow reader sees complete replies and an idle server avoids continuous wakeups.
- **Edge triggering** — Use nonblocking operations and drain until temporary unavailability or explicitly queue unfinished work. → An unread suffix progresses even with no further socket arrivals.
- **Fairness budgets** — Bound each client's work per loop turn and reschedule active peers. → A continuously busy client cannot starve a second ready connection.
- **Watermarks** — Pause intake above a high watermark and resume below a lower one. → The maximum queued bytes stay inside the stated cap including one in-flight frame.
- **Descriptor reuse** — Give connection objects a generation or independent lifetime. → A delayed completion cannot write to a new client using a recycled descriptor number.
- **Deadline management** — Maintain a timer heap and discard cancelled entries safely. → A disconnected client's old timeout leaves later connections untouched.

**Challenge** Serve a busy sender, a slow reader, a stalled partial frame and a periodic probe together. Verify transcripts, memory limits, timeout behaviour and progress for the probe under a fixed load trace.

**Return** Offload expensive requests to workers while preserving response order per connection. Bound completed replies waiting for a slow earlier request.

## H125 · NIC queues and DMA

**Requires** H123, H110, H120

**Goal** Trace a packet from a device-owned buffer to application code and reason about queue placement and loss.

- **Address domains** — Draw CPU virtual, physical and [device DMA addresses](https://docs.kernel.org/core-api/dma-api-howto.html) for a buffer in an explicit mapping fixture. → Trace both CPU and device views to the same storage without assuming equal addresses.
- **Descriptor ownership** — Build a C model with free, posted, completed and application-held buffers. → Every transition preserves the total buffer count and disallows double use.
- **Ordering boundaries** — Mark payload visibility, descriptor publication and completion in a device trace. → Distinguish device-specific synchronisation from the C thread handoff.
- **Ring exhaustion** — Feed six arrivals to four posted descriptors with no refill. → The model records four completions and two drops, then resumes after recycling.
- **Flow steering** — Map synthetic flow hashes through a [receive queue table](https://www.kernel.org/doc/html/latest/networking/scaling.html). → Identical flows keep their queue under a fixed table and one large flow can skew packet counts.
- **Interrupt moderation** — Compare immediate notification with a packet threshold plus a timer in the model. → Report notification count and added waiting time for sparse and bursty arrivals.
- **Buffer lifetime** — Compare copying payloads with retaining leased buffers until processing finishes. → Record bytes copied, peak live buffers and the first exhaustion point.
- **Evidence boundaries** — Compare loopback socket measurements with a labelled physical receive-path diagram. → Identify NIC and DMA stages that loopback never exercised.

**Challenge** Replay a burst trace through the descriptor model and socket receiver. Reconcile arrivals, simulated device drops, application rejections, outstanding buffers and delivered sequences in separate ledgers.

**Return** Halve available receive buffers and add a slow worker. Tune recycling and batching while preserving per-flow order.

## H126 · Tail latency and load generation

**Requires** H111, H120, H124

**Goal** Measure time from scheduled arrival through completion, including work a slow system might otherwise hide.

- **Timestamp boundaries** — Log scheduled arrival, admission, service start and completion. → Times 10, 13, 18 and 20 give generator delay 3, queue delay 5, service 2 and total 10.
- **Open and closed loops** — Inject a consumer pause under fixed scheduled arrivals and under reply-driven submission. → Count arrivals omitted by the reply-driven generator during the pause.
- **Percentile arithmetic** — Implement nearest-rank percentiles on sorted integer durations. → For values 1 through 100, p50 is 50 and p99 is 99.
- **Histogram precision** — Compare a bounded histogram with exact samples. → Every estimated percentile falls in the bin containing the exact ranked value.
- **Conservation of work** — Track offered, admitted, rejected, completed and pending requests. → The final ledger reconciles even during overload and shutdown.
- **Capacity knee** — Sweep the offered rate while keeping the workload mix fixed. → Locate the first tested rate with sustained queue growth or report that no such point appeared.
- **Latency decomposition** — Trace the slowest events back to service, scheduling and queueing evidence. → Each diagnosis includes one alternate cause and a distinguishing control.
- **Tail uncertainty** — Repeat runs and count samples beyond each reported quantile. → Report per-run spread and combine raw samples or compatible histograms before computing a pooled percentile.

**Challenge** Minimise p99 at a fixed offered rate and memory limit. Compare batch size, maximum batch age and worker placement one at a time. Retain all failures and report CPU time alongside useful throughput.

**Return** Keep average rate unchanged while concentrating arrivals into bursts. Redesign the admission policy and show which requests pay the cost.

## H127 · Engineer a low-latency feed handler

**Requires** H125, H126, H118

**Goal** Deliver a correct, reproducible C service and defend its performance under a workload you have never seen.

- **Deterministic oracle** — Decode nine-byte little-endian events with a 32-bit sequence, 16-bit channel, one-byte kind and 16-bit units. → Channels 0–63 start at zero and every accepted update keeps its balance within 0–65535.
- **Ordered acceptance** — Treat kind 1 as add and 2 as remove, rejecting unknown channels, kinds and out-of-range balances. → Adding 65535, adding one and removing one leaves 65534 with one rejection.
- **Feed integrity** — Require contiguous sequence numbers for the scored stream and distinguish transport gaps from business rejections. → An injected gap stops application before any later event mutates state.
- **Hot-path storage** — Reserve processing buffers in advance and bound per-connection and worker queues. → Record peak live bytes and show no unplanned steady-state allocations.
- **Work placement** — Compare a single event loop with a bounded worker pipeline under identical input and validation. → Every reply preserves arrival order and final balances agree exactly.
- **Bottleneck removal** — Predict the effect of changing one layout, queue or scheduling choice. → Compare the measured change with the prediction and retain an ablation restoring the original choice.
- **Blind replay** — Freeze the binary before replaying a different channel skew and burst pattern. → Report throughput, p50, p99, worst delay, processor time, backlog and errors for both traces.
- **Independent defence** — Draw one record's full journey from a socket through cache lines and thread handoffs to the reply. → Locate the first divergence in a faulty replay and propose a discriminating follow-up experiment.

**Challenge** Deliver one command that reproduces the baseline, candidate and correctness comparison on loopback. Win on p99 only at equal offered rate, with zero missing replies, matching rejections, bounded memory and no growing backlog. Explain any inconclusive result.

**Return** Halve the memory ceiling and add a read-only snapshot client. Preserve ordered updates and identify the exact instant represented by each snapshot.
