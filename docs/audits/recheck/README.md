# Curriculum recheck

## Changes since the recheck · 22 December 2026

The updated route has **394 lessons**. All 128 lectures lead to at least one unseen assessment after seven days. There are 129 of these assessments because L106 has two. The seven introductory kernel models remain preparation for the full Linux chapters.

| Track | What changed | What still needs human review |
|---|---|---|
| C | Write a function in exercise two and a whole program in exercise five. Seventeen additional exercises cover the difficult handoffs. Finish with a complete binary event processor in an empty editor. | Explain ownership, cancellation and the queue bound. Check for races beyond the exercised schedules. |
| Linux | Eight labs connect early decisions to real calls and to boot logs, device removal and replay after rollback. All 37 chapters have delayed practice. | Reproduce failures on a running guest and defend a proposed fix. |
| Hardware | Four additional labs cover retirement after a fault, vector code and timings, physical ring slots and overload. All 27 chapters have delayed practice. | Generate and inspect the learner’s own assembly and reproduce the timing result under controlled conditions. |
| Algorithms | Eight extra labs and 30 delayed problems. A106 and A119 now reject the slow solutions identified below. All six timed rounds have executable graders. Rounds three and five preserve the original solution and add a requirement. | Defend the algorithm, storage calculation and tests beyond finite input checks. |
| SystemVerilog | All 11 builds reject the preceding project’s unchanged implementation on the same ports. Five additional exercises include synthesized XOR depth and producing stimulus and verdicts for 12 devices. | Establish physical timing, investigate additional fault models and justify the architecture. |

The [full replay](../../../tests/course_replay.py) exercised each recommendation, submitted reference code to the real graders and advanced a disposable profile by seven days. All **523 submissions** passed. The first 394 recorded 109 assisted and 285 unassisted outcomes. All 129 unseen submissions earned transfer credit. [Browser checks](../../../tests/depth.cjs) covered optional predictions, personal performance measurements, the changed timed contract and circuit timing. The [status page](../../status.md) lists current counts and verification details.

## Original findings before these changes

The individual reports below preserve the observations that led to this work.

**The course now asks for independent work in every C and SystemVerilog unit.** A beginner starts by editing a working example, then takes responsibility for a function or circuit block. After the supported project the learner gets a specification and a blank editor or just the module ports. Seven days after passing that build, Review offers a different problem. The final step tests whether the learner can apply the idea again without help.

The [CPU course](http://127.0.0.1:8731/#cpu) has its own navigation, six chapters and 54 levels on the [map](http://127.0.0.1:8731/#map). The 352 core lessons remain available without the companion files. Passing CPU levels updates a separate record.

| Recheck | What the revised work demonstrates | What to check separately |
|---|---|---|
| [C](c.md) | Building components from scratch, including two communicating threads, cancellation and orderly shutdown. | Defend the synchronization, implement the I/O and measure the whole program under load. |
| [Linux](linux.md) | Connecting small kernel models to shell work, file descriptors, processes and scheduling. | Diagnose a real failed boot and demonstrate a driver or tracing investigation in a guest. |
| [Hardware and systems](hardware.md) | Reasoning about data paths, caches, vector operations and experimental controls. | Show the generated instructions and reproduce the measured effect on a second input. |
| [Algorithms](algorithms.md) | Correctness under adversarial examples and, in selected tasks, a measured limit on extra work. | Explain the invariant and establish the time and space bounds independently. |
| [SystemVerilog](systemverilog.md) | Designing synchronous circuits, executing unfamiliar programs and checking faulty replies. | Write an independent testbench and establish the synthesized design’s timing. |
| [CPU](cpu.md) | Building from gates toward a complete processor. Level 13 is a useful first milestone. | Keep evidence from each core. Later boots can rely on a different implementation. |
| [Course order](interleaving.md) | Following prerequisites across 135 units, resuming work and returning to changed tasks. | Observe where actual learners need hints, give up or return unaided a week later. |

## How we checked

Reviewers revisited the [original findings](../README.md) with temporary profiles, reference implementations and deliberately flawed submissions. The route replay covered 352 lessons and 34 delayed C and SystemVerilog assessments with a simulated clock. An early preview or a hint prevents independent credit on the changed problem. A learner can still test, debug and resume the same blind draft.

The final pass retested both the expanded C123 worker exercise and the S109 processor through their delayed assessments. Browser checks opened every core lesson at phone width, verified all 54 CPU map links, and exercised the CPU editor with valid and faulty submissions. The full set of CPU simulations and external boot suites remains unverified.

The evidence supports a route to strong intermediate work and selected advanced projects. The reviews tested the software and the assignments. They cannot predict completion rates, time to mastery or hiring outcomes without observations from real learners.
