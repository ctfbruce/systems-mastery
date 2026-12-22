# C programming from first edit to independent build

**A complete beginner can start here.** The first task changes a number and immediately shows how many tasks are ready to run. The strongest part of the course is the repeated question about failure. If the last byte is wrong, the allocation fails or a worker stops, what must remain unchanged?

The main risk is mistaking a successful edit for the ability to write the surrounding program. Of the [123 guided C steps](../../guided/), 23 are mini-projects. In 87 of the remaining 100, the worked answer changes or moves just one line of the starter. Even late in the course, learners need to choose the harder work themselves.

## How to use the sequence

| Stage | A useful test before moving on |
|---|---|
| C101–C103 | Alternate the editor with the [first chapter](../../lectures/c/C101.md). It explains why `main` disappears when the checker supplies a caller. After the four-byte recorder, write the field splitter from an empty file. Preserve the final empty field in `,A,,B,`. Then parse two numbers and leave **both** outputs unchanged if the last digit fails. The [C103 tests](../../lectures/c/checks/C103.c) try every decimal value from 0 through 65,536. |
| C104–C108 | Decode the nine-byte event, distinguish text from binary data and check sizes before multiplying. In [C107](../../lectures/c/C107.md), predict what survives a failed resize. In C108, force allocation of the third row to fail and account for the first two. |
| C109–C116 | Explain an unaligned read, choose an error policy and reproduce the first wrong write. Run the actual [C111 build and GDB exercise](../../lectures/c/C111.md). Continue through independent tests, files, containers and callbacks. Finish by resuming a partial write without duplicating its prefix. |
| C117–C123 | Implement a blocking mailbox and justify both directions of atomic publication. Set a storage budget, ship a library, measure a layout change and reproduce the relay defect. In [C123](../../lectures/c/C123.md) the guided consumer gets a working producer and queue. Build both programs yourself and compare the sequential and threaded transcripts with the [pipeline checker](../../lectures/c/check_pipeline.py). Demonstrate shutdown with a blocked worker separately. |

Keep the 35 early kernel exercises as C models. Start Linux shell work (L101), hardware basics (H101) or SystemVerilog (S101) alongside C. Add algorithm scans after C102 and instruction decoding after C104 and H101. Tackle real syscall tracing after C111 and L101, then descriptor sharing after C113 and L102. Pair A107 hashing with C114 once A103 and C107 are complete.

## Where the grading needs work

In a fresh profile I submitted the 23 guided C project answers. All 23 topics already counted as studied. I then ran all 23 chapter checks and the C111 linking exercise successfully. Three changes would make that progress easier to interpret.

1. **Reduce the largest jumps.** C114 moves from a circular queue to hash table deletion. Add a collision exercise. C117 moves from four lines receiving a message under an assumed lock to a real mailbox. Practise one blocking read first. All 23 chapter checks currently offer the same hint and 25-minute estimate. Tailor both.
2. **Check the reasoning behind atomics.** Replacing release with relaxed ordering still passed all seven cases across guided steps C118.3 and C118.5. Both drivers run sequentially. Ask learners to trace an unsafe overwrite and justify the ordering separately.
3. **Test unfamiliar work later.** Only C107 has a changed problem tied directly to its chapter check for delayed grading. Add unseen variants for parsing, partial writes and shutdown.

**Expected level.** Guided completion supports reading and modifying small C components. A learner who independently rebuilds the event processor, diagnoses failures and defends the memory and timing evidence can plausibly tackle substantial junior systems work under review. Production concurrency and kernel development need further experience.
