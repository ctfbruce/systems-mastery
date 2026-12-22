# Algorithms curriculum audit

**A beginner can reach intermediate problem solving here with a parallel C course.** The later material reaches advanced interview difficulty. The main gap is practice choosing and defending an approach without the lecture heading, a supplied function or a worked example. This review covers the current lessons, exercise catalogue and two grading experiments. It does not measure learner outcomes.

## Where the teaching works

[A101](../../lectures/algorithms/A101.md) gives two input histories with the same best run and last byte. Appending the same two bytes changes the correct answers differently. The learner has a concrete reason to track the current run before learning the term *invariant*. The chapter then tests the idea against empty input, ties and a run ending at the last byte.

[A119](../../lectures/algorithms/A119.md) builds dynamic programming from enumerating routes, measuring repeated calls, caching results and finally keeping three live values. The grader caps function calls at `8(n+1)`. That catches repeated recursion while leaving loop costs unmeasured. [A120](../../lectures/algorithms/A120.md) goes further. The learner must return an optimal schedule, its score and the number of optimal choices. The checker validates the submitted schedule and accepts different correct schedules.

## How to interleave the work

1. **Start A101 after C102.** Trace the scan immediately. Before the first function exercise, show how C103’s array parameters work. The starter already expects a read-only input array and a separate output array. Leave the chapter’s 4,097 packet-split comparisons for a return visit after the exhaustive checker in A102.
2. **Alternate prefix sums and cost analysis.** A103 follows A101 and C103. Its ledger can sum 64 changes of a billion each, exceeding a signed 32-bit integer. Introduce C106’s integer-width checks before coding it. A102 follows A101 and C104. After A103 use A104 windows and A106 binary search to practise explaining why discarded candidates stay irrelevant.
3. **Reuse the C work.** Follow C107 ownership with sorting, hashing and queues. Review C108 pointer updates before A108’s cache. Pair A109 queues and A111 recursion with A113 graph traversal. Once A111 and A103 are secure, start A119 alongside graphs.
4. **Split A115 into separate builds.** It spans shortest paths, negative cycles, matching and flow. The Dijkstra check asks for two numbers on three vertices. Add a blank-file implementation using the A110 heap, compare it with exhaustive three-vertex paths, then move to matching. Reuse C115 callbacks before the final streaming rounds.

## What a pass establishes

The [syllabus](../../syllabi/algorithms.md) has 30 lectures and 179 skills. All 179 have an automatic check. Only 87 carry explicit implementation credit in graded exercises. The catalogue includes 88 C problems, 75 short responses and 17 quizzes under Algorithms. Individual problems can cover several skills.

Even a check named after a technique can test a narrower operation. A101.5 asks for in-place compaction in the lecture. Its checked function reads a separate input array and writes results to an output array. Add a version that modifies the original array, then ask why the write index cannot overtake unread data.

I ran two deliberately slower correct solutions through [the grader](../../runner.py). Rescanning each interval passed all six A103 ledger cases. Enumerating all start/end pairs passed all 14 A130 replay-buffer cases. Neither result establishes the intended time bound. Add counted array accesses or an operation budget where efficiency is the objective.

[The six A130 rounds](../../lectures/algorithms/A130.md) are timed, self-assessed journals. Prepare the A105 sort and A110 heap before starting. [Round 06](../../lectures/algorithms/rounds/06.md) requires a streaming merger that handles callback failures within 32 KiB. Keep the code and tests at the deadline. Ask a reviewer to check a fresh case, the invariant and the memory calculation.

The app currently offers just three delayed Algorithms variants, in A106, A119 and A120. Reserve each until at least a week after passing its original. Add equivalent unseen variants for graphs and streaming before treating course completion as evidence of independent advanced ability.
