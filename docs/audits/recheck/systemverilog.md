# SystemVerilog · Recheck

**A beginner can plausibly reach strong intermediate skill in synchronous circuit design.** The clearest evidence is an unaided solution to a changed problem a week later. The course introduces advanced verification and pipeline design. The grades leave open whether a learner can test a system independently or meet a hardware timing target. This review tested the course in temporary profiles. It did not measure learner outcomes.

## How much work is independent?

The path has 32 Guided and 34 Supported steps. [S101](../../../lectures/systemverilog/S101.md) explains one connection and a truth table. By S105 the learner supplies most of a serial transmitter’s state transitions. In S108 they must preserve queue order when a full queue accepts and removes a byte together.

**S109 follow-up.** Three changed lines used to finish the supported processor. The [new starter](../../../guided/sv_support.py) supplies decoding, register storage, reset and readouts. The learner writes the instruction execution logic. A worked branch explains why an offset of −3 at byte 6 goes to byte 2 when taken. The independent build provides only ports. The revised starter compiled, reset correctly and then showed a visible mismatch. The reference, independent build and blind follow-up passed.

Each of the [11 Builds](../../../guided/builds.py) repeats its project’s specification and tests. Passing the supported S105 project made the route recommend its Build. Using a hint on the Build still completed the unit, with assistance recorded. All eleven passes scheduled [changed problems](../../../guided/sv_returns.py) seven days later. Ten fresh blind passes without hints earned transfer credit. The S111 variation completed with a hint earned none. Report those results separately from route completion.

## What the simulator caught

I ran all 88 reference solutions and starters through [Icarus](../../../hdl_runner.py). Every solution passed. Every starter compiled and failed a functional check. The suite exercised 25,925 input combinations or clock cycles, including repeated Build cases, plus 1,902 separate helper checks.

- **S107 · Fixed.** Two independent additions masked a helper broken only at widths 3 and 6. Direct tests now reject it on the first three-bit input. Correct separate arithmetic and a working helper still pass. Inspect the wiring to confirm reuse.
- **S109 · Fixed.** A hardwired countdown failed at cycle 17. A decoder writing only registers 1 and 2 failed at cycle 27. An independently written processor passed all 282 cycles.
- **S110 · Low risk.** A stale operand failed at cycle 6. Deferring register reads until the write completed passed all 209 cycles. Ask learners to show the forwarding path if that implementation matters.
- **S111 · Fixed.** A checker that ignored errors after full coverage passed 220/220. The revised variation catches it at cycle 15 of 230.

**Highest priority for advanced work.** Grade the [standalone testbench](../../../lectures/systemverilog/S111.md). Have learners generate requests, accept a correct device and expose a faulty one. Then synthesize a circuit and explain its longest timing path.
