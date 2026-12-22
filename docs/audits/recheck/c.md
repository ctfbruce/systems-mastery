# C programming · Recheck

**A beginner can start with a one-line change and progress to writing systems components from a blank file.** The strongest evidence comes a week later when the problem changes. An independent build revisits a familiar contract. Passing either task establishes a narrower skill than designing an entire service.

## Where the difficulty changes

The [first audit](../c.md) found that 87 of 100 exercises outside the mini-projects needed only a single line changed or moved to match the worked answer. Repeating that comparison gave **52 of 100**. The [56 expanded starters](../../../guided/c_support.py) cover 42 exercises and 14 mini-projects. By C104 the learner writes the decoder body, including the decision to leave the output untouched after invalid input.

- **Medium, improved.** C101 now explains who calls the function. C102 explains caller-owned arrays and unsigned indices. C103 suggests an order for its five functions. The jump from seven minutes on a sample-rate parser to a 45-minute parser build is still steep. Test one number first, then reject `A,07,12X` without changing either output.
- **Medium, improved.** The C114 build now opens with a prediction. Insert 2, 7 and 12, delete 2, then find and update 12. Stopping at the deleted slot loses the key. This warm-up is ungraded.

## What changed in the checks

| Severity and status | Result from independent submissions |
|---|---|
| Medium, fixed · C101 | A strict lower bound failed on `fits(0, 0, 1)`. The diagnostic now reports the actual and expected result without printing the answer expression. |
| Medium, fixed · C111 | Compiling both sources straight into an executable failed. Producing separate objects and linking them passed. Debugger proficiency needs a separate demonstration. |
| High, fixed · C117 | A shutdown that signalled only one sleeper originally passed. The [new check](../../../guided/mailbox_build.py) parks two readers or two writers. It rejected the stranded-worker variants in 16 runs each. Broadcasting and relaying the wakeup both passed 80 runs each. |
| High, fixed on the main route · C118 | Relaxed publication failed in steps 3 and 5. The [independent ring](../../../guided/ring_build.py) rejected both weak publication and weak acquisition. An implementation that copied locally before returning the slot passed. The old assisted bench still accepted weak publication. |

## What a pass means

I ran all 123 guided answers, 23 [builds](../../../guided/builds.py) and 23 changed answers with isolated profiles. All passed. All 56 expanded starters and 23 changed starters ran and failed their checks. The 23 mini-projects alone opened topics for exploration but left the route at the C101 build, with zero transfer credit.

After seven simulated days all 23 previously unseen blind problems earned transfer credit on successful unassisted submission. An early look or a hint on the changed task prevented that credit. Correcting a failed attempt in the same blind draft still earned it. This measures independent problem solving with feedback. It cannot establish first-try accuracy or how often beginners succeed.

**C123 follow-up.** The original exercise supplied both workers. The [revised build](../../../guided/pipeline_build.py) requires the ledger, producer and consumer. The grader provides a single shared slot, thread creation and input decoding. It tests five stages including cancellation with the producer waiting for data or for space. The reference passed 12 consecutive runs. Implementations that dropped the final record, drained after cancellation or forgot prior balances each failed.

**Open for advanced assessment.** C118’s changed task checks a stable ring snapshot. C123’s changed task checks sequential shutdown. Ask the learner to justify both handoffs and compare their own complete programs with the [pipeline checker](../../../lectures/c/check_pipeline.py). Race freedom, performance and production readiness need separate evidence.
