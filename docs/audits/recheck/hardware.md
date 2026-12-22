# Hardware and systems programming · Recheck

**A beginner following the combined route can work toward strong intermediate systems programming.** The best evidence of advanced work would be a measured, independently tested simulation or service. The grades alone establish a narrower set of skills. This review tested exercises in temporary profiles and did not measure student outcomes.

## The path into harder work

The [recommended order](../../../progression_plan.py) addresses several jumps in the [first audit](../hardware.md). H102 asks learners to classify two CPU records after practising C input and shell commands. H101’s packed adder follows C104’s masks. H105’s timing experiment follows separate compilation and assembly reading.

[H107](../../../lectures/hardware/H107.md) remains a large step. The exercise computes completion times with unlimited issue bandwidth. The chapter asks learners to handle finite resources and discard work after a fault. Start with C114’s four queue slots. Let a younger instruction finish while an older load waits, then make the load fault. Compare every committed register with H103’s interpreter before adding more hardware.

## What changed in H112

In the first audit a scalar dot product passed all 28 cases. Version 2 rejected it even though it returned the correct example sum of 17. Calling the supplied multiplication function and ignoring its results also failed. The [driver](../../../practice_labs/vector_dot.py) changes one packed product at a time and checks the effect on the sum.

I found a second error that passed all 28 cases in version 2. A loop rounded five inputs up to eight and counted three extra products from zero-filled storage. Version 3 varies the padding. That loop now returns 35 and gets the message “Stop before index 5.” [Regression tests](../../../tests/test_vector_dot.py) cover empty and maximum-length inputs too.

Reverse traversal and adding individual packed lanes into a scalar both passed 28/28. The grade establishes use of the packed results on those inputs. A stray read that never affects the sum can escape detection. Inspect the emitted instructions and measure the complete loop before claiming SIMD speedup.

## Evidence beyond the score

All 27 recommended reference solutions passed 281 checks. All 194 skills have an automatic activity, 56 carry implementation credit and only H103 and H116 have graded delayed variations.

A shifting array passed all 13 H120 cases. That demonstrates FIFO order. Ask separately when each thread can reuse a ring slot.

- [H119](../../../lectures/hardware/H119.md) caught a grid update that treated the previous row’s last cell as a left neighbour. Compare every cell on a fresh grid before timing seven paired runs.
- [H127](../../../lectures/hardware/H127.md) caught a parser that kept processing after a sequence gap. Replay the parser through loopback, stall the worker and account for every reply and queued byte at a fixed request rate.
