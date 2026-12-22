# Optional 64-bit RISC-V CPU course

**Aim for level 13 first.** Starting with gates, you build a simulated processor that runs a loop, writes memory and handles a fault. Keep that result alongside your tests of the five-stage pipeline at 14–15. The Linux checkpoint at 32 uses a different, supplied pipeline. A successful boot there says little about whether the earlier designs worked.

This audit compared the web catalogue with all 54 level manifests and reviewed sample lessons, assessment guidance and the browser interface. Sixteen levels include 37 separately graded parts. The catalogue lists 292 quick cases and seven extended cases. The audit did not rerun simulations or boots.

## A route through the course

These are suggested preparation points. The browser lets you explore freely. Levels 32, 42 and 54 each list every preceding level as a dependency.

| Levels | Preparation and a useful test of understanding |
|---|---|
| 1–8 | Start alongside S101–102. Familiarity with bits, bytes and simple Python loops helps. Use S103–108 before the clocked work. Extend the two-slot queue from S108 to four slots. Predict which word leaves and which becomes visible when a full queue accepts a replacement. |
| 9–13 | After S109 and H103, redraw the instruction fields. The teaching machine has 16-bit instructions and 32-bit registers. These RISC-V exercises use 32-bit instructions and 64-bit registers. Trace the first taken branch and explain why a faulting load leaves its destination intact. |
| 14–19 | Revisit S110 and H106. Level 14 supplies forwarding and stall decisions. At 15 you implement them. Explain why the next instruction may have to wait for a load even with forwarding. S111 helps when testing branch prediction at 18. |
| 20–32 | Pair translation and caches with H109–110 and L120. At 32, use C102–105 and L105 to write a console loop. Can a user still erase or submit a line when the buffer fills? |
| 33–42 | Review H107 on out-of-order execution. Track one load from issue to cancellation and explain who owns its late reply. Level 42 introduces RISC-V assembly. H104 provides practice with register conventions on the host. |
| 43–54 | Study coherence and ordering in H116–117, then virtual CPUs in L136. At 49 explain why a repaired page fault retries an instruction while an emulated device write advances past it. Later work adds C process coordination and Python checks of evidence from separate runs. |

## Where learners need more support

**Intermediate work** means connecting modules and diagnosing the first incorrect register update. **Advanced work** means preserving a guarantee across overlapping events. At level 40, cancelling a load can leave three live entries in a four-slot queue with zero slots available. A pending response still names the fourth slot. The learner must design for that distinction across five parts and 17 combined cases.

The editor pairs theory with code, hints and a testbench. Keep the companion course materials nearby. Level 14 refers to separate pipeline record definitions. At 40, the local guide interleaves the parts with checks of the combined queue. Follow that order. Test admission after building the slot bank and oldest selector, then add the other helpers as needed.

## What a pass establishes

**Check level** records a pass for the quick suite with the learner’s own prerequisites. A single case or a run using reference prerequisites is diagnostic. Web edits stay in the learner profile. Transfer edited files to the course checkout before running external checks.

The web course needs a separate checkout and Python 3.11 or newer. Icarus covers quick simulations through 13. Level 14 adds Verilator and C++ build tools. Some quick cases exceed the offline runner’s scope. Level 32 needs QEMU and Linux assets after the native console check. Level 42 adds comparisons against Spike, a RISC-V instruction simulator.

Level 54 quick checks examine source selection and sample records. The course review reports five extended checks passed and leaves the level 32 hardware simulation boot and both final cold boots unverified. Simulation results alone cannot establish physical timing or FPGA fit.
