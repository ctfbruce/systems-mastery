# Systems Mastery · implementation status

22 December 2026

[Open the temporary preview](http://127.0.0.1:8732/) · [First C exercise](http://127.0.0.1:8732/#steps/step-c101-1) · [C & kernel](http://127.0.0.1:8732/#steps/c) · [Kernel labs](http://127.0.0.1:8732/#steps/kernel) · [SystemVerilog](http://127.0.0.1:8732/#steps/sv) · [CPU course](http://127.0.0.1:8732/#cpu) · [Lecture shelf](http://127.0.0.1:8732/#library)

Run `./mastery preview` to start a temporary profile with live model calls disabled. Work clears when the preview stops. For normal use, run `./mastery` and choose **Start coding** or **Continue** on [Today](http://127.0.0.1:8731/).

## Using your existing progress

Open or refresh [Today](http://127.0.0.1:8731/) for normal use. For a future backup, save ongoing work and stop the server with Ctrl+C. Keep your usual profile environment. From the project directory, the following saves a fresh copy and restarts the app.

```sh
./mastery backup "${XDG_DATA_HOME:-$HOME/.local/share}/systems-mastery-backup-$(date +%Y%m%d-%H%M%S)" && ./mastery
```

The additive migration preserves old records. Legacy attempts retain their recorded answers and results. Earlier problem definitions may be unavailable. See the [platform guide](platform.md) for restoration, authoring, interview providers and isolation.

## Delivery

The five disciplines contain **128 lectures and 874 skills**. Every lecture links to a graded exercise. Every skill has at least one automatically scored activity. The seven navigation tabs share one profile, with versioned drafts, adaptive scheduling, eight evidence dimensions, independent practice, timed challenges, interviews and longitudinal reports.

| Hands-on content | Units | Graded steps | Scope |
|---|---:|---:|---|
| [Revised C lectures](../lectures/c/) | 23 | 140 | Count runnable tasks, manage memory, handle POSIX I/O and build a concurrent event processor. |
| [Kernel models](../guided/kernel.py) | 7 | 35 | C models of system calls, descriptor sharing, scheduling, frame allocation, address translation, interrupts and ELF loading. |
| [SystemVerilog](../lectures/systemverilog/) | 11 | 71 | Simulated RTL from gates to a pipelined processor, plus introductory verification and a branch predictor scoreboard. |
| **Total** | **41** | **246** | These steps include 41 mini-projects. The 34 independent builds follow separately. |

The 35 kernel steps appear alongside C101–C106. They reuse Linux topics and require no guest. All 23 C lectures now connect guided work to independent challenges. The 11 new SystemVerilog lectures and their 66 skills form the fifth discipline. [Icarus Verilog](systemverilog-tools.md) is required to run their simulations.

## Course order and CPU workspace

The [Skill map](http://127.0.0.1:8731/#map) shows an outlined star on the skill associated with the next of **394 core lessons**. The map links to the exact exercise, even if a skill appears in several lessons. Today and the map use the same course order. The route includes 246 practice exercises, 34 independent builds and 114 Linux, hardware and algorithms labs. The 94 primary labs include optional predictions with specific feedback. Twenty additional labs cover difficult transitions. Each C and SystemVerilog project leads to a build. Seven days after a build or a primary lab passes, a new problem becomes available for blind assessment in Review. The [recheck](audits/recheck/README.md) covers all six paths and their order.

The optional [CPU course](http://127.0.0.1:8731/#cpu) has a primary navigation tab, six chapters, 54 levels and 37 additional parts. The sixth column on the map opens each level directly. The local checkout provides 76 individual theory documents and a 276-page combined book. The web editor uses separate drafts, read-only companion files, testbenches and the original isolated quick grader. Its outline lists 292 quick cases and seven extended cases. Early circuits can use Icarus, while later levels need more tools. Some quick cases depend on external assets. Those checks can be blocked, and the website excludes the extended builds and boots. The companion checkout stays outside this repository.

## Assessment boundaries

Compiled exercises now assess implementation for **120 of 175 C skills**, up from 68. Guided passes document success on the stated checks. In [C123](../lectures/c/C123.md), the guided exercise supplies the threaded producer and queue. The graded build requires the ledger and both worker loops. It tests ordered delivery, draining and cancellation. The [final program](../guided/c_capstone.py) adds raw input, thread startup, queue design and joins. The learner writes every line. Eighteen tests check the exact transcript, status and worker starts and joins. Compare the result with a sequential reference and measure latency under backpressure. Race freedom, design decisions and experimental conclusions still need review.

SystemVerilog checks compare sampled outputs with expected values, including clock edges and selected hold checks. All 11 builds change the preceding project’s requirements. The verification unit requires writing both stimulus and checker for 12 devices. The parity lab measures the longest XOR path in a synthesized netlist and estimates its delay using a teaching model. Advanced verification, physical implementation, timing closure and formal proofs fall outside the simulation results.

Duration estimates, review intervals, progression thresholds and interview benchmarks still need calibration with real learners. The platform reports evidence and does not predict hiring outcomes.

## Verification

- The **2,452 catalogue entries** comprise 635 C exercises, 93 SystemVerilog simulations, 15 shell exercises, one guest lab, 294 typed answers, 277 quizzes, one methodology record and 1,136 journals including the six original self-assessed rounds. The six new [timed rounds](../guided/blind_rounds.py) count as executable C exercises. These totals include guided steps, the original week and the individual skill bank.
- **318 Python tests passed** across the regression suites. With Icarus and a temporary guest kernel configured, `./mastery validate --grade` checked all **744 executable exercises** and **294 short-answer keys**. [Guided-step tests](../tests/test_steps.py) exercise each starter and worked solution through saved drafts. [Simulator tests](../tests/test_hdl_runner.py) check circuit execution and diagnostic handling. Automated checks use disposable profiles.
- [Course order tests](../tests/test_progression.py) check all 394 lesson recommendations against the corresponding skills, project prerequisites, draft isolation and progress. The [Chromium journey](../tests/progression.cjs) covers the star in Skill map, lecture links, prerequisite notices, older bookmarks, the handoff to Linux and saved work. Set `SM_ALL_LESSONS=1` to open all 114 labs at phone width. Set `SM_ALL_STEPS=1` for the [280 practice steps and builds](../tests/steps.cjs). [CPU browser tests](../tests/cpu.cjs) check desktop and mobile layouts, theory navigation, autosave, part and level switching, and correct and incorrect level 1 submissions. Isolated spot checks also exercised levels 27, 32, 42 and 54. Full boots and all 292 quick cases have not been verified in the website.
- A [complete replay](../tests/course_replay.py) submitted all 394 recommended exercises to the real graders with a temporary profile. At day seven, all 129 variations across the 128 chapters earned independent transfer credit. L106 has two variations. A separate [browser test](../tests/depth.cjs) exercises prediction feedback, code insertion, recorded timing, a requirement change, recovery after refresh and synthesis feedback.
- The [632 individual skill checks](../skill_checks/) remain separate from the guided steps. They include 113 executable exercises with 901 cases, 294 typed answers and 225 case questions. Of those 632, 153 have a directly checkable core result and 479 check one component of a broader task. [Coverage by subject](../README.md#practise-one-skill) separates assessment scope from format. [Tests](../tests/test_skill_checks.py) submit right and wrong answers for every check and verify the evidence recorded.
- The [73 additional lecture exercises](../practice_labs/) cover 22 algorithms, 31 Linux and 20 hardware topics with 759 cases. The [regression suite](../tests/test_lecture_labs.py) submits a starter, a deliberately flawed implementation and a worked solution for each exercise. The Linux and hardware fixtures test observable results under the stated assumptions. Live kernel work and experimental conclusions still require independent review.
- The original first week retains 36 guided tasks, 280 cases, 35 workshops and 28 recall cards. Regression tests also covered an old schema, versioned drafts, conflicting edits, five years of synthetic scheduling, long absences and separate assisted and independent evidence.
- Chromium opened all 128 lectures. A separate journey opened all 280 steps and builds at a viewport width of 360 pixels. The browser suites also exercised desktop and mobile practice, starting and resuming guided work, retries, circuit inputs, waveforms, projects and earlier week-one routes. Reproduce the complete lecture and step journeys with `SM_ALL_LECTURES=1 node tests/platform.cjs` and `SM_ALL_STEPS=1 node tests/steps.cjs` using Playwright and Chromium.
- The [container launcher](../container) built its image and passed its self-check on Ubuntu 26.04 with rootless Podman 5.7 and with Docker 29.1. Under each engine, a browser submitted one C step, one circuit and CPU level 1 to the containerised server and all three passed. macOS, Windows, SELinux hosts and rootless Docker have not been tried.
- Independent checks exercised 16,382 route problems, descriptor sharing and 23,328 coherence sequences. The matrix probe passed 12 repeat runs and a forced coarse-clock test after an intermittent missing measurement. The three interactive pilots are [A119](http://127.0.0.1:8732/#lecture/A119), [L106](http://127.0.0.1:8732/#lecture/L106) and [H116](http://127.0.0.1:8732/#lecture/H116).
- Codex CLI 0.177.1 produced a live follow-up and an independent evaluation in a disposable interview with synthetic responses and code. Separate live checks verified two related clarification questions and a challenge to a faulty rounding rule. When the synthetic candidate narrowed the claim to positive inputs, Ada shifted her counterexample from zero to eight. Both direct API adapters were tested with mocked HTTPS responses. Regression tests simulate provider calls and cover cancellation, assessment disputes and comparisons. No learner data went to a model. The original learner profile was left alone.

The recall scheduler adapts the [FSRS-6 memory model](https://github.com/open-spaced-repetition/awesome-fsrs/wiki/The-Algorithm#fsrs-6) to binary answers and preserves existing clean-streak intervals. The daily plan prioritises C within a default 180-minute budget. A separate scheduler uses demonstrated practical work. A correct recall answer cannot renew an implementation skill.

## Course and platform history

The five-discipline map was added in `20d73bc`, local SystemVerilog simulation in `e7d6212` and the integrated guided editor in `04c1759`. The counts above refer to the combined checkout.

### Earlier platform commits

Initial platform files were included when the shared repository was established at `4f6d353`. A clean export at `2aa2456` independently passed 44 platform and regression tests plus the new Chromium journey. The integrated source includes the additional learning routes committed by another contributor in `592ad6a`.

| Area | Commit IDs |
|---|---|
| Execution, learning and application integration | `5b5a4a6`, `e896cea`, `5988a62`, `12599c1` |
| Documentation, practice and verification | `882cc81`, `7f86580`, `094045d`, `2debcab` |
| Interview, lectures and recommendations | `27d5f0f`, `30d26a7`, `138e6c4` |
| Drafts, analytics, temporary preview and clock resolution | `d2676cd`, `2aa2456`, `74ed49c`, `863d5a1` |
