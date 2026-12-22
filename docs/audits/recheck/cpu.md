# Optional CPU course · Recheck

**Aim for level 13 as the first independent milestone.** A beginner can reach the first gate directly from the CPU course. Building the first complete processor takes a larger step. The learner must connect earlier modules, trace a loop through memory and explain why a faulting load leaves the destination register unchanged.

## Finding the right work

The six chapters now have their own navigation and progress counts. I checked all 54 Skill map links against the first file specified for each level. In a temporary profile a whole-level pass raised the CPU count to one while the main course still recommended C101. Revising the file removed current credit and retained the earlier result in history.

The [recommended order](../../../progression_plan.py) places gates after S102, clocked components after S108, the first processor after S109 and the five-stage pipeline after S111. Direct entry skips those preparation cues. If a learner stalls at level 7, try the two-slot queue in S108 first. Then draw the four-slot version and predict what leaves when a full queue accepts another word on the same edge.

The biggest early jump comes at level 9. S109's teaching machine has 16-bit instructions and 32-bit registers. This core starts with 32-bit instructions and 64-bit registers. Open **Building a core → Before level 09 · Trace a branch** to practise the new PC rule. The browser test checked feedback for the taken target, fall-through and wrong base address. This optional exercise leaves level progress unchanged.

Two obstacles from the [first audit](../cpu.md) are resolved. Level 14 now exposes the pipeline records and helper ports beside the editor. At 40, **Build order** interleaves five helpers with 17 checks of the combined queue. After the first two helpers, a learner can test admission before tackling memory transfers. The advanced question is why cancelling a load can leave its slot unavailable until a late reply arrives.

## What the grader caught

I tried small alternate designs with the original simulator and grader in temporary profiles.

- At level 1, replacing XOR with OR failed on two high inputs. Direct Boolean expressions passed both cases without using NAND gates. Ask the learner to derive the NAND circuit separately.
- At level 7, a queue with its own counters passed all three cases. Refusing a simultaneous exchange when full failed exactly one. Ignoring a flush failed a different one. These runs used reference prerequisites and awarded no level credit.

These checks give useful feedback on behavior. Circuit structure, physical timing and independent design decisions need further evidence. Keep the results for the early cores. The Linux checkpoint at 32 uses a different pipeline.

## Scope and remaining gaps

[Search](../../../web/cpu.js) now opens an exact file or selects a named quick case. Add the part ID to distinguish duplicate case names. Clearing the search restores the saved destination. The [browser test](../../../tests/cpu.cjs) and 21 CPU unit tests passed. A separate walkthrough checked search links for 91 files, 292 quick cases and seven extended cases. Only levels 1 and 7 were graded during this review.

Some advanced quick cases still require external tools or boot images. The editor explains how to download individual edits. A single export preserving the file layout would make larger builds easier to reproduce. Level 54 quick checks inspect source selection and sample records. The boot on simulated hardware at 32 and the final host and guest boots remain unverified here.
