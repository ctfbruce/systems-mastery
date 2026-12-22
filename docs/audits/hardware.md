# Hardware and systems programming · H101–H127

A beginner can start [H101](../../lectures/hardware/H101.md) today with two cards. Copy 3 and 5 simultaneously, then repeat one assignment at a time. The missing 3 gives the learner a reason to understand clock edges. That idea returns in [H119](../../lectures/hardware/H119.md), where overwriting a grid during a heat simulation lets a pulse travel too far in one tick. Reusing an idea in a genuinely different problem is a strength of this course.

The [27 lectures](../../lectures/hardware/README.md) can support strong intermediate systems programming and some advanced project work. The main obstacle is the distance between a short graded exercise and the independent build that follows it.

## A route through the hard parts

1. **Begin on paper, then cross into code.** Pair H101 with S101–S103 for gates and registers. H101 lists no prerequisite, but its graded full adder asks for a C function operating on packed bits. Revisit it after C104 covers masks and shifts. Start H102’s two-worker placement puzzle after C101 and save the table-processing labs for C102.

2. **Build one processor in pieces.** After C104, try H103’s instruction-field exercise. Use the smaller arithmetic loop in S109 when ready for clocked code. In [One step, no half-written stores](../../lectures/hardware/H103.md), add HALT and arithmetic before memory and faults. Add separate checks for each milestone so a bad store can be debugged independently of a branch. Keep the interpreter to compare every completed instruction in H106–H107. Before H107’s full build, practise C114’s circular queue and supply a four-slot reorder buffer to fill in. The existing dependency exercise assumes unlimited issue bandwidth.

3. **Start measurement in parallel.** After H102 and C107, do [H105](../../lectures/hardware/H105.md) and keep its timing harness. Its separate compilation and disassembly steps need a worked command and annotated listing until C111 and H104. Pair H108 with A106’s binary search. Follow H109’s cache trace into H110’s page trace. For numerical work, interleave H113’s precision puzzle, H111’s profiling and H112’s vector loops before H114’s matrix kernel.

4. **Join the concurrency and service work gradually.** Learn C117–C118 before H115–H116’s measured experiments. Use [H116](../../lectures/hardware/H116.md) to predict the difference between grouped and alternating writes, then repeat with actual threads. After H106 and H116, build H117’s mailbox before H120’s ring. H118’s worker pool supports both final projects. The service branch can begin separately after C116 and L107. Pair L108 with H122 for short writes and readiness.

## What the grades establish

All 194 skills have an automatically scored activity. **56 skills carry implementation credit.** The [additional skill bank](../../skill_checks/) contains 22 C exercises, 86 typed responses and 47 quizzes for this discipline. A scalar implementation ignoring vector width passed all 28 [H112 dot-product cases](../../practice_labs/hardware.py) in this audit. The prompt correctly limits the check to numerical results. Ask for the generated instructions before crediting vectorisation. H120 checks sequential queue order. A concurrent version still needs an argument for safe publication and reuse.

## Make the final projects count

Label protocol changes before asking learners to reuse code. H123’s graded framing task uses a big-endian length while its [service](../../lectures/hardware/H123.md) uses a little-endian header. C123 allows duplicate sequences, [H127.1](../../skill_checks/hardware.py) starts at 1 and [H127](../../lectures/hardware/H127.md) starts at 0. Give learners one byte trace and have them predict the first different decision.

Keep two separate demonstrations. For H119, compare every cell against a serial reference on an unfamiliar grid and report seven paired timing trials. For H127, take the graded in-memory parser through loopback, a stalled worker and a fresh workload. Require matching replies, bounded storage and comparable offered rates before accepting a claim about tail latency.
