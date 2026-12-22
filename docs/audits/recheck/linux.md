# Linux and kernel internals · Recheck

**A beginner can now follow a coherent route to intermediate Linux programming.** The clearest example runs from predicting which byte a duplicate descriptor will read to handling interrupted reads on real files. Advanced kernel work still depends on a separate lab and a review of what the learner observed.

## What changed since the [first audit](../linux.md)

The [recommended order](../../../progression_plan.py) now starts Linux with a Bash quoting exercise. A learner can try an empty string and a literal asterisk before investigating CPU affinity. C104 precedes the permission masks in L103–104, process launch in L107 precedes boot diagnosis in L113, and graph traversal in A113 prepares learners for the lock cycles in L118.

The [seven early models](../../../guided/kernel.py) introduce dispatch, descriptors, scheduling, page allocation, address translation, interrupts and executable loading alongside C101–106. K102 asks what happens when two descriptors share an offset. L106 returns to that question with a private file, a duplicate and a separate open. Passing all 35 model exercises left every full Linux chapter open.

## Grading findings

| Severity | Original result | Recheck |
|---|---|---|
| High, fixed · L106 | Seeking, reading and restoring a shared offset passed 8/8 in both `fd-bookmarks` and `changed-l106`. A separate close before `dup2` passed 6/6 in `fd-rebind`. | All three fail on version 2. The drivers observe the offset during the call and flag an explicit close of the target. The record reader also faces an interrupted read, short reads and an error after two bytes. |
| Medium, fixed · L117 | Allowing dispatch directly from sleep passed 10/10 delayed cases. | The 14 cases now reject each of the eight illegal combinations of worker state and event when allowed individually. |
| Low, fixed · L131 | The supplied empty functions failed compilation. | The starter now runs and shows a difference on a live versus closed empty queue. |

**High, still open for advanced assessment.** The [guest projects](../../../lectures/linux/README.md) require independent evidence. L113 grades three flags per candidate. Ask for a matching kernel build and a failed boot log. L131 grades queue state. Observe a blocked reader during device removal. L137 grades the union of trace intervals. Replay a slow request before and after a reversible change, then verify durability.

**Medium, still open for retention.** Four delayed problems follow just three chapter checks, L103, L106 and L117. Add a changed trace from a later chapter, such as device completion after cancellation.

## Verification

In temporary profiles I checked all 37 theory-to-editor links. All 80 reference solutions passed across 560 cases. All 78 nonempty starters ran and failed their checks. Two exercises start blank.

After seven simulated days, blind submissions of the four changed problems earned transfer credit. A day-six submission and a hinted day-seven submission earned none. Saved version-one drafts retained their original grading. A new L106 review now requires a pass on version 2 of `fd-bookmarks`.

`python3 -B -m unittest tests.test_linux_observations tests.test_systems_contracts tests.test_c_returns` passed all 11 tests. `python3 -B lectures/linux/verify.py --probes` passed local checks and the 260 skill mappings. The descriptor checks observe the instrumented calls. Concurrent access and privileged guest experiments remain unverified.
