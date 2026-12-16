# Hardware and systems programming

> Supplementary lab notes for the [full syllabus](../syllabi/hardware.md). Two-digit labels and time estimates apply to this practice collection. Use the three-digit topics in the [skill map](../skill-map.html) for the current route.

Start H01 in the first month. Come back for H02 once you can follow a pointer in C. Each unit lists its entry skills. The Linux track follows requests inside the kernel. Here you write the programs that make those requests and investigate what the machine does next.

The final challenge uses the C track's event processor. Along the way you'll draw a map of your machine, build a stopwatch you can defend, write a matrix kernel, and catch a benchmark quietly dropping the slowest events. Keep the useful pieces in one C project. On each delayed return, tackle the changed problem from the prompt alone. If you get stuck, shrink it to a trace you can draw, revisit one hint and try again on fresh input.

For every timed challenge, predict a result, freeze a correct baseline, change one thing and keep the raw samples. Record build flags, inputs, placement and units. Check the output again after tuning. A well-controlled surprise earns full credit. To claim a win, reproduce it on fresh inputs and report the cost. If [performance counters are restricted](https://docs.kernel.org/admin-guide/perf-security.html), use disassembly, elapsed time and application counts. Leave unobserved hardware events unknown. No board, administrator access or CPU simulator is required.

## H01 · Which two CPUs would you pick?

**7 hours** · Start immediately. Finish the C portion after C01.

Draw the packages, physical cores, hardware threads and shared caches visible to Linux. Start with `lscpu -e`, then inspect two CPUs under [the Linux topology directory](https://docs.kernel.org/admin-guide/cputopology.html). Compare `topology/thread_siblings_list` and each cache's `level`, `type` and `shared_cpu_list` under `cache/index*`. Which resources could two workers share?

Write a C function that takes two logical IDs and two facts you looked up, whether they share a core and whether they share the last cache. Classify the pair. Try this miniature machine if the host hides its topology. CPUs 0 and 4 share a core, 2 and 6 share another, and all four share one last-level cache.

**Pass when** you classify (0,0) as one logical CPU, (0,4) as siblings and (0,2) as different cores sharing a last-level cache. Flag missing data. Hand your candidate pairs to L01 for an affinity check and save usable pairs for H09.

**On return** redraw the map with a sibling offline and gaps in the CPU numbers.

## H02 · Follow one price through the processor

**10 hours** · Requires H01 and C03.

Write a function returning the first index where an unsigned price reaches a threshold, or the length if none does. Build a caller in a separate file. Inspect the executable with `objdump -d` or the compiler's assembly output. Find the arguments, return value, loads, comparisons and loop exit. Sketch registers and stack across one call using your machine's calling convention.

Compare unoptimised and optimised builds. Predict what happens to a helper function when its body becomes visible to the compiler.

**Pass when** both builds match a hand trace for empty input, equality, a final hit and a miss. Annotate one iteration with effective addresses and explain how many prices each load reads.

**On return** change prices to signed deltas and locate the first comparison whose meaning changes.

## H03 · Would you believe your stopwatch?

**12 hours** · Requires H02 and C05.

Build a C harness around H02 with a monotonic clock, seeded input generation, warm-up, batched calls, a checked result and CSV output. Allocate and print outside the timed region. Try timing an unused result first. Inspect the binary to see whether the compiler left you anything to measure.

Measure an empty batch, double the work, alternate the order of two implementations, and plot eleven paired samples. Separate startup cost from steady work.

**Pass when** a deliberately wrong implementation fails validation, the timed loop survives optimisation, a second run reproduces the input, and you can recover the reported median in nanoseconds per query from the CSV. Explain whether noise could reverse your ranking.

**On return** investigate a suspicious speedup where every query finds the first element.

## H04 · How many additions can overlap?

**12 hours** · Requires H03 and C06.

Build an unsigned 64-bit reduction with one, two, four and eight independent accumulators. Draw the dependency arrows between consecutive instructions in the hot loop. Which work could an out-of-order core start while an older operation is unfinished? Separate dependency latency, throughput, issue limits and retirement.

Minimise time per element for a small hot input. Hold total work constant. Inspect vectorisation and unrolling before crediting a gain to instruction-level parallelism. Where counters work, calculate retired instructions per cycle and explain why that number alone cannot pick a winner.

**Pass when** every version agrees modulo 2⁶⁴ for lengths 0 through 65 and random larger lengths. Defend your choice using both the emitted loop and repeated measurements.

**On return** repeat with an input larger than the last cache. Predict which bottleneck might move.

## H05 · Where did those nanoseconds go?

**16 hours** · Requires H04 and C06.

Build a random permutation as one closed chain of array indices. Chase it one dependent load at a time. Sweep working sets across reported cache sizes within a modest memory budget. Compare a sequential chain and several independent chains. Plot nanoseconds per visited index against bytes touched.

Explore cache lines, sets, associativity, prefetching, address translation and memory-level parallelism. Hold the number of touched lines fixed while spreading them over more pages. Vary offsets within pages to check for cache set conflicts.

**Pass when** a separate validator proves every index occurs once per lap, each run does equal work, and your plot labels one observation, two plausible causes and a control that separates them. A bend in a curve alone cannot identify a TLB size.

**On return** explain why adding one element of row padding might change a column scan.

## H06 · Can you beat binary search?

**14 hours** · Requires H05 and C07.

Implement lower bound on sorted unsigned prices. Minimise median time per query under a fixed memory limit. Compare a conventional branch with a conditional selection and inspect the actual instructions. Investigate prediction, speculative work, dependent loads and locality. Keep the same query multiset when changing its order.

### A complete practice sequence

1. **Predict on paper.** For prices `[2, 4, 4, 9]`, queries `[0, 2, 3, 4, 8, 9, 10]` must yield `[0, 0, 1, 1, 3, 3, 4]`. Draw the remaining interval after each comparison for 4.
2. **Make it correct.** Write a linear oracle. Compare every query from 0 through 4 on every sorted array of length 0 through 7 with values from 0 through 3. Add the largest unsigned value. Print the smallest mismatch and both endpoints.
3. **If stuck**, ask which side can still contain the first equal price. Then mark the search interval `[lo, hi)`. Everything below `lo` is smaller than the query. Everything from `hi` onwards is at least the query. If a one-element case hangs, check that each step strictly shrinks the interval. Trace it, close the notes and reimplement.
4. **Race the versions.** Use sorted and shuffled queries against both small and large tables. Check every answer outside timing. Look for a conditional jump in the hot loop. If both versions compile identically, report that finding and change the experiment.
5. **Build a predictor you can see.** Outside timing, log the comparison outcomes. Simulate a counter starting at 1, predicting true at 2 or higher. Increment on true and decrement on false, stopping at 3 and 0. For true, true, false, true it misses twice. Compare its predictions on the two query orders.

**Pass when** you can justify termination, pass the oracle, and explain why faster sorted queries alone cannot reveal the processor's predictor design.

**On return** find the first strictly greater price, including the largest representable query. No adding one to the query.

## H07 · Profile a live data path

**16 hours** · Requires H06 and C08.

Feed C04's nine-byte records to the C08 library. Count events by channel and by units band using H06's lower bound on sorted band ceilings. Add an overflow band. Draw the byte layout and mark which stages read each field.

Profile a fixed replay with sampling where available. Otherwise time batches by stage and count operations. Estimate the best possible end-to-end gain from eliminating the most expensive stage. Optimise one stage, then measure the entire replay including conversion costs.

**Pass when** both builds match a linear reference histogram, malformed and truncated records have defined outcomes, and your prediction accounts for the fraction of time untouched by the change. Explain any gap between summed stage times and whole-program time.

**On return** switch from evenly distributed channels to one very busy channel and reassess the bottleneck.

## H08 · Make a matrix fit the machine

**22 hours** · Requires H07 and C10.

Implement dense matrix multiplication in C. Start with a readable triple loop. Interchange loops, block the working set into tiles, then expose independent lanes to the compiler. Inspect vectorisation diagnostics and assembly. Draw the lane arithmetic and the cleanup work for an incomplete tile. Keep a portable path when SIMD is unavailable.

Minimise runtime under a scratch-space cap. Estimate bytes in the active tiles and useful arithmetic per byte. Tune on square matrices, freeze your choices, then try tall and thin ones. Include packing costs.

**Pass when** all outputs match a scalar oracle on small exactly representable integer-valued inputs, including odd dimensions and partial tiles. Report throughput, scratch bytes and your least favourable result. Account for every edge element.

**On return** reuse packed data across several products and find when the preparation pays for itself.

## H09 · Two counters, one cache line

**16 hours** · Requires H08, C11 and L01.

Use two C threads and atomic counters. Compare one shared counter, separate counters on one cache line and counters on separate lines. Keep the atomic operation, iteration count and start barrier fixed. Verify actual addresses. Repeat on the available H01 pairs. If confined to one CPU, analyse a worked two-core ownership trace separately.

Draw a simplified MESI trace for two writers taking turns. Relate invalidations to [false sharing](https://docs.kernel.org/kernel-hacking/false-sharing.html). Then publish a payload using release and acquire operations and draw the ordering argument for the reader. Ask a harder question. If the reader always sees the right bytes, have you established that the two L1 caches use MESI? Sketch a different implementation that could give you the same result.

**Pass when** every count reconciles, the payload has a valid synchronisation argument, and you can explain what timing establishes about contention and what remains unknown about the host's coherence protocol.

**On return** diagnose padding that increased memory use without separating the hot fields.

## H10 · Get every message across

**20 hours** · Requires H09, C09 and C11.

Reuse C09's [pipe](https://man7.org/linux/man-pages/man7/pipe.7.html) between two processes and C11's bounded ring between two threads. Add a third transport using a local stream socket pair. Draw where a message waits in each design. Instrument short transfers, blocked time and queue occupancy. How would you locate the first stall if the writer stopped making progress?

Compare batches of one and many records within each design. Keep payload and validation identical. Run the pipe between threads too, to separate transport effects from the switch between processes and threads.

**Pass when** a million numbered messages arrive exactly once in order, tiny rings wrap repeatedly, truncated byte streams are rejected, and all implementations shut down under a timeout. Justify the ring's publication and reuse ordering independently of the stress test.

**On return** stop the consumer early and guarantee bounded shutdown for the sender.

## H11 · Catch the missing slow requests

**18 hours** · Requires H10 and C11.

Drive the queue with a predetermined arrival schedule. Record scheduled arrival, actual submission, service start and completion. With timestamps of 10, 13, 18 and 20 microseconds, generator lateness is 3, queue delay is 5, service time is 2 and total latency is 10. Inject a known consumer pause. Compare a sender that waits for replies with one whose schedule keeps advancing. Which arrivals vanished from the first histogram?

Minimise p99 scheduled-to-completion latency at fixed offered load. Vary batching and waiting strategy. Track CPU time, backlog, throughput and rejected work. Keep individual timestamps for a small validation run.

**Pass when** a hand-sorted example agrees with your percentile convention, every scheduled event is accounted for, and the pause is visible in the delay breakdown or explicit rejection counts. Report variation across runs and the number of observations in the tail.

**On return** repeat with bursts at the same average rate and defend a queue capacity.

## H12 · Defend your event processor under load

**25 hours** · Requires H11 and C12.

Freeze the C12 executable and oracle. Keep its nine-byte little-endian records, pipe, bounded two-thread pipeline and preallocated buffers. Channels 0–63 begin at zero. Apply additions and removals in arrival order. Reject unknown channels and balances outside 0–65535. A useful trap is a channel receiving +65535, +1, −1. Its final balance must be 65534 with one rejection. Why would summing a batch first break this?

Take a trace with an unexplained tail spike. Use H11's timeline to locate the delay. Predict the effect of two competing changes, such as moving queue indices onto separate lines or capping the time spent filling a batch. Minimise p99 scheduled-to-completion latency at fixed input rate and memory budget. Freeze your build before replaying a second trace with a different channel mix and burst pattern. Compare CPU time and backlog with the original.

**Pass when** all 64 balances and rejection counts reconcile exactly, a diagnostic replay can locate the first divergent event, and another person could reproduce your measurements from one command. Defend your diagnosis from a blank page. Trace one event from bytes to cache lines, thread handoff and final output.

**On return** halve the memory budget. Redesign one component, predict the trade-off and repeat the defence without notes.
