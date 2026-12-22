# Systems Mastery · implementation status

22 December 2026

[Open the temporary preview](http://127.0.0.1:8732/) · [First C exercise](http://127.0.0.1:8732/#steps/step-c101-1) · [C & kernel](http://127.0.0.1:8732/#steps/c) · [Kernel labs](http://127.0.0.1:8732/#steps/kernel) · [SystemVerilog](http://127.0.0.1:8732/#steps/sv) · [Lecture shelf](http://127.0.0.1:8732/#library)

Run `./mastery preview` to start a temporary profile with live model calls disabled. Work clears when the preview stops. For normal use, run `./mastery` and choose **Start coding** or **Continue** on [Today](http://127.0.0.1:8731/).

## Using your existing progress

Open or refresh [Today](http://127.0.0.1:8731/) for normal use. For a future backup, save ongoing work and stop the server with Ctrl+C. Keep your usual profile environment. From the project directory, the following saves a fresh copy and restarts the app.

```sh
./mastery backup "${XDG_DATA_HOME:-$HOME/.local/share}/systems-mastery-backup-$(date +%Y%m%d-%H%M%S)" && ./mastery
```

The additive migration preserves old records. Legacy attempts retain their recorded answers and results. Earlier problem definitions may be unavailable. See the [platform guide](platform.md) for restoration, authoring, interview providers and isolation.

## Delivery

The five disciplines contain **128 lectures and 874 skills**. Every lecture links to a graded exercise. Every skill has at least one automatically scored activity. The six tabs share one profile, with versioned drafts, adaptive scheduling, eight evidence dimensions, independent practice, timed challenges, interviews and longitudinal reports.

| Guided content | Units | Graded steps | Scope |
|---|---:|---:|---|
| [Revised C lectures](../lectures/c/) | 23 | 123 | Count runnable tasks, manage memory, handle POSIX I/O and build a concurrent event processor. |
| [Kernel models](../guided/kernel.py) | 7 | 35 | C models of system calls, descriptor sharing, scheduling, frame allocation, address translation, interrupts and ELF loading. |
| [SystemVerilog](../lectures/systemverilog/) | 11 | 66 | Simulated RTL from gates to a pipelined processor, plus introductory verification and a branch predictor scoreboard. |
| **Total** | **41** | **224** | Each unit ends with one mini-project, included in the step count. |

The 35 kernel steps appear alongside C101–C106. They reuse Linux topics and require no guest. All 23 C lectures now connect guided work to independent challenges. The 11 new SystemVerilog lectures and their 66 skills form the fifth discipline. [Icarus Verilog](systemverilog-tools.md) is required to run their simulations.

## Course order and CPU workspace

The [skill tree](http://127.0.0.1:8731/#path) has **318 core lessons**. Each of the 224 guided exercises has its own node. The 30 algorithms, 27 hardware and 37 Linux lectures each pair [a short explanation](../lesson_theory.py) with a graded exercise and an expandable chapter. Numbers show the suggested order. Lines connect prerequisites, and selecting a number reveals the lesson’s immediate inputs and follow-ups. The complete route to any lesson is available through **Show route here**. Today and the tree use saved progress for recommendations. A project can advance the recommendation while skipped exercises stay unchecked. The [six audits](audits/README.md) explain the choices and remaining assessment gaps. The 43 extra practice prompts remain ungraded.

The optional [CPU course](http://127.0.0.1:8731/#cpu) adds 54 levels with 37 parts. The local checkout provides 76 individual theory documents and a 276-page combined book. The web editor uses separate drafts, read-only companion files, testbenches and the original isolated quick grader. Its outline lists 292 quick cases and seven extended cases. Early circuits can use Icarus, while later levels need more tools. Some quick cases depend on external assets. Those checks can be blocked, and the website excludes the extended builds and boots. The companion checkout stays outside this repository.

## Assessment boundaries

Compiled exercises now assess implementation for **118 of 175 C skills**, up from 68. Guided passes document success on the stated checks. In [C123](../lectures/c/C123.md), the guided exercise supplies the threaded producer and queue. The independent build requires a sequential reference and a complete bounded pipeline. A learner can demonstrate exact replay, graceful draining after a truncated record, cancellation of blocked workers and measured latency under backpressure. Race freedom, design decisions and experimental conclusions still need review.

SystemVerilog checks compare sampled outputs with expected values, including clock edges and selected hold checks. The verification unit asks learners to detect faults and account for exercised cases. Advanced verification, physical implementation, timing closure and formal proofs fall outside the simulation results.

Duration estimates, review intervals, progression thresholds and interview benchmarks still need calibration with real learners. The platform reports evidence and does not predict hiring outcomes.

## Verification

- The **2,247 catalogue entries** comprise 462 C exercises, 66 SystemVerilog simulations, 10 shell exercises, one guest lab, 294 typed answers, 277 quizzes, one methodology record and 1,136 journals including six timed blind rounds. These totals include guided steps, the original week and the individual skill bank.
- **161 Python tests passed** across the regression suites. With Icarus and a temporary guest kernel configured, `./mastery validate --grade` checked all **539 executable exercises** and **294 short-answer keys**. [Guided-step tests](../tests/test_steps.py) exercise each starter and worked solution through saved drafts. [Simulator tests](../tests/test_hdl_runner.py) check circuit execution and diagnostic handling. Automated checks use disposable profiles.
- [Course order tests](../tests/test_progression.py) check the lesson graph, project prerequisites, draft isolation and progress. The [Chromium journey](../tests/progression.cjs) covers search, branch selection, routes to goals, the handoff to Linux, saved work and optional CPU links. Set `SM_ALL_LESSONS=1` to open all 94 chapter lessons at phone width. Set `SM_ALL_STEPS=1` for the [224 guided lessons](../tests/steps.cjs). [CPU browser tests](../tests/cpu.cjs) check desktop and mobile layouts, theory navigation, autosave, part and level switching, and correct and incorrect level 1 submissions. Isolated spot checks also exercised levels 27, 32, 42 and 54. Full boots and all 292 quick cases have not been verified in the website.
- The [632 individual skill checks](../skill_checks/) remain separate from the guided steps. They include 113 executable exercises with 901 cases, 294 typed answers and 225 case questions. Of those 632, 153 have a directly checkable core result and 479 check one component of a broader task. [Coverage by subject](../README.md#practise-one-skill) separates assessment scope from format. [Tests](../tests/test_skill_checks.py) submit right and wrong answers for every check and verify the evidence recorded.
- The [73 additional lecture exercises](../practice_labs/) cover 22 algorithms, 31 Linux and 20 hardware topics with 756 cases. The [regression suite](../tests/test_lecture_labs.py) submits a starter, a deliberately flawed implementation and a worked solution for each exercise. The Linux and hardware fixtures test observable results under the stated assumptions. Live kernel work and experimental conclusions still require independent review.
- The original first week retains 36 guided tasks, 280 cases, 35 workshops and 28 recall cards. Regression tests also covered an old schema, versioned drafts, conflicting edits, five years of synthetic scheduling, long absences and separate assisted and independent evidence.
- Chromium opened all 128 lectures. A separate journey opened all 224 steps at a viewport width of 360 pixels. The browser suites also exercised desktop and mobile practice, starting and resuming guided work, retries, circuit inputs, waveforms, projects and earlier week-one routes. Reproduce the complete lecture and step journeys with `SM_ALL_LECTURES=1 node tests/platform.cjs` and `SM_ALL_STEPS=1 node tests/steps.cjs` using Playwright and Chromium.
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
