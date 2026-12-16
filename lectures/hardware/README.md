# Hardware and systems programming · The lecture shelf

Start at [H101](H101.md) with two index cards. Try [H116](H116.md) if you already know C atomics and want a taste of a later lab. These 27 authored chapters cover the 194 subskills of the [hardware syllabus](../../syllabi/hardware.md). The app includes selected executable checkpoints. Timing studies, concurrency arguments and live service work still need your own evidence. Use [the skill map](../../skill-map.html) for the wider route and [the supplementary labs](../../labs/hardware.md) for longer projects.

## One way through a lecture

1. **Predict first.** Stop at the opening puzzle, make a drawing and write the number or observation that would surprise you. Use a fixture when your machine hides a fact.
2. **Build from a blank file.** Implement a small C17 oracle first, then the candidate. Start small. Check boundaries, bad inputs and deliberate mistakes in test fixtures. Try the first hint before opening the worked answer.
3. **Defend the result.** Save the compiler flags, fixture or seed, machine, placement and raw observations. Name the simplifying assumptions in your model, a competing explanation on the host and a control to separate them. A well-explained null result passes.
4. **Keep it sharp.** On a later day take the surprise prompt with the title hidden. Record elapsed time, correctness and whether you used help. Attempt the changed problem without notes on a fresh input. Keep separate marks for recall, implementation, diagnosis and transfer. A fast guess still needs a defence.

## Keep your good tools

- H103's interpreter checks H106 and H107. H108 tests what a wrong guess can change.
- H102 and H105 give later experiments a map and a stopwatch. H109, H110 and H116 give addresses several different meanings.
- H112–H115 feed the numerical work. H118's worker pool drives H119's heat solver.
- H117's publication proof becomes H120's ring. H122's byte cursor becomes H123's parser. H124–H126 give you the machinery to defend H127 under load.

Use small bounded allocations, cap tests with a deadline and run network tasks only on your own loopback endpoints. No board, kernel build or administrator privileges are needed. H104's worked assembly targets x86-64 System V. H116's C layout uses 64-byte model lines and eight-byte lock-free atomics.

## Know what you have proved

| Milestone | First reproducible check | Still open after it passes |
|---|---|---|
| H103 → H106 → H107 | Pass **One step, no half-written stores**. Reuse your interpreter to compare every retired PC, write and fault while independently delaying the memory reply. | The interpreter grade checks one instruction at a time. Compare the scheduler separately, including squashes and late completions. |
| H109 → H116 → H117 | Count cache lines for a fixed address trace, draw ownership transitions, then test the two publication edges of the mailbox. | Address arithmetic cannot establish a protocol or rule out every bad interleaving. Keep the proof beside the stress log. |
| H112 → H119 | Preserve a scalar kernel, compare every output including border cells, then alter one placement or loop choice. | An assembly listing can establish which instructions were emitted. A timed, validated workload is needed for any performance claim. |
| H122 → H127 | Pass **Preserve the valid prefix**. Save the parser, the first bad input and the expected reply bytes. Replay the same bytes through your loopback server. | The editor checks stream state in memory. The full pipeline, storage bound and latency comparison are separate milestones. |

If you have only one sitting, finish a single check and keep a runnable command. When you return, change one constraint **before** looking up the previous solution. A good record of a failed hypothesis is worth far more than a graph of one lucky run.

## Coverage

Every row has a lecture, practical, delayed variation and timed cold question. Skills follow the syllabus order. A topic can take several sittings.

| Lecture | Bring | Subskills |
|---|---|---|
| [H101 · Bits, gates and state](H101.md) | none | Boolean composition · Signed representations · Full adder · Overflow · Clocked updates · Timing budget · Finite state machines |
| [H102 · Map a real machine](H102.md) | C101 | CPU identity · Sibling sets · Cache sharing · Allowed placement · Pair classification · Observation limits |
| [H103 · Instruction sets and datapaths](H103.md) | H101, C104 | Instruction fields · Immediate extension · Register file · Load and store · Branch targets · Precise faults · ISA comparison |
| [H104 · Assembly and calling conventions](H104.md) | H103, C111 | Effective addresses · Argument passing · Register preservation · Stack frames · Optimised code · Relocations · Unfamiliar disassembly |
| [H105 · Build a trustworthy benchmark](H105.md) | H102, C107 | Reference workload · Elapsed time · Dead work · Warm-up effects · Order bias · Placement and drift · Transfer test |
| [H106 · Pipeline hazards and throughput](H106.md) | H103 | Pipeline occupancy · Data forwarding · Load-use delay · Structural hazards · Backpressure · Control recovery · Latency versus rate |
| [H107 · Out-of-order execution](H107.md) | H106 | Dependence graph · Physical renaming · Issue selection · Wakeup and bypass · Reorder buffer · Precise recovery · Memory dependence · Instruction-level parallelism |
| [H108 · Branch prediction and speculation](H108.md) | H107, H105, A106 | Direction prediction · History patterns · Target prediction · Return prediction · Wrong-path work · Branchless search · Host controls |
| [H109 · Cache geometry and locality](H109.md) | H101, H105 | Address fields · Replacement · Miss classification · Write traffic · Dependent loads · Prefetch and overlap · Cache-aware layout |
| [H110 · Translation and page locality](H110.md) | H109 | Page arithmetic · Page walks · Access checks · TLB reach · First touch · Page versus set conflicts · Large mappings |
| [H111 · Profiling and bottleneck diagnosis](H111.md) | H104, H105 | Scope selection · Counter arithmetic · Event availability · Sampling profiles · Off-CPU time · Amdahl's law · Observer effects |
| [H112 · SIMD programming](H112.md) | H109, H104 | Lane mapping · Dependence analysis · Automatic vectorisation · Explicit vectors · Remainders · Alignment and aliases · Horizontal reduction |
| [H113 · Floating-point accuracy](H113.md) | H101, C104 | Representation · Precision limits · Cancellation · Accumulation order · Stable summation · Exceptional inputs · Reproducibility |
| [H114 · High-performance numerical kernels](H114.md) | H112, H113, H111, C108 | Matrix indexing · Loop ordering · Cache tiling · Packing · Register blocking · Roofline reasoning · Validation and tuning |
| [H115 · NUMA and memory bandwidth](H115.md) | H110, C117 | Node discovery · First-touch placement · Local and remote access · Useful bandwidth · Saturation · Partitioning · Placement uncertainty |
| [H116 · Coherence and contention](H116.md) | H109, C118 | Single-writer invariant · Ownership transfers · Dirty eviction · True versus false sharing · Layout verification · Placement control · Protocol inference |
| [H117 · Memory ordering and publication](H117.md) | H116, H106 | Program order · Store buffers · Sequential consistency · Release and acquire · Relaxed counters · Read-modify-write · Litmus evidence |
| [H118 · Parallel decomposition](H118.md) | H115, H116 | Static partitioning · Dynamic scheduling · Thread pools · Parallel reduction · Load imbalance · Strong scaling · Weak scaling |
| [H119 · Make a heat simulation scale](H119.md) | H114, H118 | Five-point stencil · Time-step isolation · Parallel row ownership · Vectorised interiors · Numerical checks · Memory placement · Scaling diagnosis |
| [H120 · Bounded queues and lock-free progress](H120.md) | H117 | Capacity convention · Wraparound · Publication edge · Reuse edge · Progress terms · Cache traffic · Batching · Stress oracle |
| [H121 · Locks, contention and safe reclamation](H121.md) | H117 | Mutex invariants · Lock ordering · Condition variables · Compare-and-exchange · ABA and lifetimes · Reader protection · Sharding |
| [H122 · Process I/O and IPC](H122.md) | C116, L107 | Descriptor ownership · Short transfers · Framing · Backpressure · Full-duplex IPC · Scatter and gather · Process cleanup |
| [H123 · A working network service](H123.md) | H122 | Wire contract · Connection lifecycle · Stream parsing · Half-close handling · Timeouts · Datagram semantics · Connection costs |
| [H124 · Event loops and overload](H124.md) | H123, C114 | Connection state machines · Readiness · Partial writes · Edge triggering · Fairness budgets · Watermarks · Descriptor reuse · Deadline management |
| [H125 · NIC queues and DMA](H125.md) | H123, H110, H120 | Address domains · Descriptor ownership · Ordering boundaries · Ring exhaustion · Flow steering · Interrupt moderation · Buffer lifetime · Evidence boundaries |
| [H126 · Tail latency and load generation](H126.md) | H111, H120, H124 | Timestamp boundaries · Open and closed loops · Percentile arithmetic · Histogram precision · Conservation of work · Capacity knee · Latency decomposition · Tail uncertainty |
| [H127 · Engineer a low-latency feed handler](H127.md) | H125, H126, H118 | Deterministic oracle · Ordered acceptance · Feed integrity · Hot-path storage · Work placement · Bottleneck removal · Blind replay · Independent defence |

## Author checks

Run `python3 check_examples.py` from this folder with Python 3 and a C17 compiler on Linux. The script checks the chapter index, internal lecture links and selected worked examples. It builds the embedded C fragments in a temporary directory and exercises tiny deterministic cases, including the three two-thread counter layouts, ring wraparound and, on x86-64 Linux, the assembly scan. Its H116 layout assumes eight-byte lock-free atomics and 64-byte alignment. There are no host benchmarks in this check. Learner implementations, timing claims and the final service need their own evaluation.
