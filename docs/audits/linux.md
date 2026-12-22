# Linux and kernel internals curriculum audit

**A beginner can start with Bash and learn kernel concepts in the first weeks of C.** The [37 lectures](../../lectures/linux/README.md) can take a learner to strong intermediate Linux programming. The later labs demand advanced work in kernel debugging, driver development and performance diagnosis. A learner who completes only the automated checks will have practised much narrower tasks. The biggest gap is getting from a correct model to a repeatable experiment on a running system.

## How to interleave the material

1. **Start L101–102 alongside C101–102.** Begin with the Bash exercises `two-words` and `private-streams`. Counting arguments after passing an empty string and a literal `*` gives immediate feedback. Save the full CPU topology and affinity report for a second pass. Even [L101](../../lectures/linux/L101.md) asks beginners to combine pipelines, missing tools and a restricted child process in one script.
2. **Keep the [seven kernel units](../../guided/kernel.py) inside early C.** Run K101–103 after C101–103 respectively, K104 and K105 after C104, then K106 and K107 after C105 and C106. K102 lets a learner trace two descriptors sharing one position using arrays. Revisit that prediction in [L106](../../lectures/linux/L106.md) after L105 and C113. Here the learner can check real descriptors, read the kernel source and explain why two readers diverge after log rotation.
3. **Bring the C prerequisites into view.** L103–104 list only earlier Linux lectures, yet both [editor tasks](../../practice_labs/linux.py) require C array parameters and permission masks. Teach the access decision on paper after L102. Schedule the code after C104 and provide a prepared multi-user guest for the live test. Ask why an editor can replace a file it cannot append to.
4. **Pair processes with concurrency.** Follow C111 with L105, then C113 with L106–109. Use L107’s launch failures before attempting the L113 boot lab. Pair C117–118 with L111–112, then revisit K103 in L117 after L114 and L116. Bring a graph traversal example from A113 to L118. Its lecture draws a two-lock inversion, while its grader asks for the first cycle of any length.

## Where a working lab matters most

[**L113**](../../lectures/linux/L113.md) asks for matching kernel symbols, a static init, a diskless QEMU boot and diagnosis of two broken archives. Its C check selects among rows of three flags. The small command-line guest cannot supply that build environment. Provide a versioned build VM, a known-good boot recording and one faulty archive first. Ask learners to distinguish an absent helper from an absent ELF interpreter using archive contents and program headers before rebuilding the kernel.

[**L131**](../../lectures/linux/L131.md) offers a useful pattern for other chapters. A partial copy leaves one byte queued even after shutdown. The editor checks the cursor and readiness bits. Separate KUnit, two-client and teardown trials test the actual driver. Record each result independently, including which experiments remain unrun.

[**L137**](../../lectures/linux/L137.md) asks learners to explain how a 93 ms sync can include 81 ms of runnable delay and just 8 ms of observed storage service. Its grader measures the union of supplied intervals. Rehearse sorting and merging spans after A105. Then use C123 and the storage, networking, service and resource-control chapters to stage the independent incident. Require a replayable request, a reversible intervention and a repeat measurement that preserves the durability guarantee.

## Verification

The lecture verifier passed structure and links for 37 lectures and 260 mapped skills, plus its ordinary-user probes. All 35 guided kernel solutions and 41 Linux lecture exercise solutions passed the runner. All 74 nonempty starters failed. These checks exclude the privileged guest labs and independent projects.
