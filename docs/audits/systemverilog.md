# SystemVerilog curriculum audit

## What a beginner can achieve

**A beginner can plausibly reach intermediate skill in synchronous digital design** by predicting outputs, investigating mismatches and rebuilding the larger circuits unaided. [S101–S111](../../syllabi/systemverilog.md) starts with one connection and explains the syntax without assuming programming experience. Completing every guided edit demonstrates much less. The learner encounters advanced topics such as forwarding and verification, but independent advanced design remains untested. This audit evaluates course content and grading. It excludes the optional CPU64 course and does not measure learner outcomes.

## What the checks establish

I ran all 66 starters and reference solutions through the [Icarus grader](../../hdl_runner.py). Every starter compiled and failed a functional check. Every solution passed, across 9,551 input rows. A row represents one input combination or one clock cycle. For stateful circuits the result covers only the sequences exercised.

The 55 smaller exercises and 11 mini-projects each target one implementation skill. In 42 of 66 exercises, the reference replaces exactly one nonblank, non-comment line. Even the last four projects change just four, three, three and four lines respectively. That makes errors easy to isolate while leaving much of the architecture in place.

I submitted the [UART project](../../lectures/systemverilog/S105.md) both ways in a temporary profile. A guided pass marked S105 studied and recorded assisted implementation. Starting from scratch hid the starter and a hint-free pass recorded unassisted implementation. Both attempts used the same specification and tests. All eleven return variations are journal exercises. None currently provides an automatically graded test of transfer to an unfamiliar problem.

## Where to connect the disciplines

- **S101–S103.** The first wire leads to an adder and a four-bit arithmetic logic unit. The latter checks all 1,024 binary input combinations. S103 samples a register before and after a clock edge so a direct wire cannot masquerade as storage. Pair these with H101 for timing and C104 for bit fields.
- **S104–S106.** Trace a stalled transfer, then capture a byte and transmit it one bit per clock. S105 supplies most of the state machine. Ask learners to draw its transitions before editing it. In S106, changing a stalled byte from 9 to 7 on acceptance sets both the transfer and fault flags. Compare this with C112’s tests of decisions and side effects. Clarify S106.2 in the syllabus. A request with exactly one bit set activates the check even when the grant is zero.
- **S107–S108.** Finish the carry grouping exercises alongside the generated incrementer. Revisit the S104 handshake before switching to queues. Compare C114’s ring with a full two-slot FIFO that removes A and accepts C simultaneously. Predict why B must become the front.
- **S109–S111.** Run the same countdown in the H103 C interpreter and compare each program counter and write. S109 implements ADDI, ADD, BNZ and HALT. In S110, a stall must preserve an older result while suppressing the write. Compare its two-stage arithmetic pipeline with H106 for load hazards. S111 checks a delayed predictor update. The final reply can fail after coverage reaches 100%. Revisit this distinction with H108 after H105, H107 and A106.

## Changes with the highest value

1. **Test reuse and instruction decoding directly.** I passed S107.6 with two fixed-width additions and no parameterized component (512/512). A five-state countdown with no instruction decoder or register file passed S109.6 (200/200). Instantiate the learner’s incrementer at unseen widths and feed the processor several external programs with different register assignments.
2. **Grade a changed task after a delay.** Start with S105’s parity bit, S108’s circular queue and S111’s two-cycle replies. Supply the ports and timing contract. Require learners to choose the state and write the logic.
3. **Assess verification and implementation separately.** The [standalone testbench](../../lectures/systemverilog/S111.md) is optional. Ask learners to write their own stimulus, catch an injected fault and accept a correct device. Then synthesize one design, inspect inferred storage and explain its longest timing path. The current simulator checks behavior without measuring hardware timing.
