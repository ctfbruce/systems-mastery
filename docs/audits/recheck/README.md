# Curriculum recheck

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
