# Systems Mastery · implementation status

17 December 2026

[Open the temporary preview](http://127.0.0.1:8732/) · [Practice](http://127.0.0.1:8732/#practice) · [Lecture shelf](http://127.0.0.1:8732/#library) · [Interview rehearsal](http://127.0.0.1:8732/#interview)

The preview uses an empty, temporary profile with live model calls disabled. Its work clears when the preview stops. Run `./mastery preview` to open it.

## Using your existing progress

Open or refresh [Today](http://127.0.0.1:8731/) for normal use. For a future backup, save ongoing work and stop the server with Ctrl+C. Keep your usual profile environment. From the project directory, the following saves a fresh copy and restarts the app.

```sh
./mastery backup "${XDG_DATA_HOME:-$HOME/.local/share}/systems-mastery-backup-$(date +%Y%m%d-%H%M%S)" && ./mastery
```

The additive migration preserves old records. Legacy attempts retain their recorded answers and results. Earlier problem definitions may be unavailable. See `docs/platform.md` in the project for restoration, content examples, model configuration and isolation details.

## Delivery

| State | Scope |
|---|---|
| Implemented | Six tabs, eight evidence dimensions, adaptive scheduling, independent practice and timed challenges, Markdown reader, three interactive models, grading, two interview roles, replay, retry, rematch and longitudinal reports. |
| Integrated | Browser and CLI share course files and SQLite. Each of the 117 lectures links to a graded exercise. Evolution links evidence back to attempts. Projects keep their own self-checks. |
| Verified | 106 Python tests, 315 executable exercises including the optional guest, 294 short-answer keys, all 117 lectures in Chromium, and desktop and mobile practice journeys. All automated checks used disposable profiles. |
| Requires real learner calibration | Duration estimates, review gaps, surprise frequency, progression thresholds and interview benchmarks. No hiring predictions or inferred mastery percentages. |
| Optional dependencies | Live interviews support a signed-in Codex CLI or a configured API provider. Each session requires consent. The optional guest needs QEMU, static BusyBox, cpio and a readable kernel selected with `MASTERY_VM_KERNEL`. A temporary test kernel was used successfully. |
| Planned | Extend partial checks with additional executable exercises, visual models and guest fixtures. Human review remains necessary for open reasoning, experimental conclusions and research. |

## Verification boundaries

- The combined checkout has **117 lectures and 1,935 catalogue entries**. These include 304 C exercises, 10 shell exercises, one guest lab, 294 typed answers, 277 quizzes, one methodology record and 1,048 self-checks, including six timed blind rounds. Automatically assessed activities now cover all 808 skill IDs.
- The [632 new skill checks](../skill_checks/) include 113 executable exercises with 901 cases, 294 typed answers and 225 case questions. Of those 632, 153 have a directly checkable core result and 479 check one component of a broader task. [Coverage by subject](../README.md#practise-one-skill) separates assessment scope from exercise format. [Tests](../tests/test_skill_checks.py) submit right and wrong answers for every check and verify the evidence recorded. Completing these checks alone leaves the main lecture requirements in place.
- The [73 additional lecture exercises](../practice_labs/) cover 22 algorithms, 31 Linux and 20 hardware topics with 756 cases. The [regression suite](../tests/test_lecture_labs.py) submits a starter, a deliberately flawed implementation and a worked solution for each exercise. The Linux and hardware fixtures test observable results under the stated assumptions. Live kernel work and experimental conclusions still require independent review.
- Regression tests covered 36 guided tasks, 280 cases, 35 workshops and 28 recall cards. Tests also covered an old schema, versioned drafts, conflicting edits, five years of synthetic scheduling, long absences and separate assisted and independent evidence.
- Chromium opened all 117 lectures. Visual review covered desktop and phone widths. Independent checks exercised 16,382 route problems, descriptor sharing and 23,328 coherence sequences. The matrix probe passed 12 repeat runs and a forced coarse-clock test after an intermittent missing measurement. The three interactive pilots are [A119](http://127.0.0.1:8732/#lecture/A119), [L106](http://127.0.0.1:8732/#lecture/L106) and [H116](http://127.0.0.1:8732/#lecture/H116).
- Codex CLI 0.177.1 produced a live follow-up and an independent evaluation in a disposable interview with synthetic responses and code. Separate live checks verified two related clarification questions and a challenge to a faulty rounding rule. When the synthetic candidate narrowed the claim to positive inputs, Ada shifted her counterexample from zero to eight. Both direct API adapters were tested with mocked HTTPS responses. Regression tests simulate provider calls and cover cancellation, assessment disputes and comparisons. No learner data went to a model. The original learner profile and CPU64 projects were left alone.

The recall scheduler adapts the [FSRS-6 memory model](https://github.com/open-spaced-repetition/awesome-fsrs/wiki/The-Algorithm#fsrs-6) to binary answers and preserves existing clean-streak intervals. The daily plan prioritises C within a default 180-minute budget. A separate scheduler uses demonstrated practical work. A correct recall answer cannot renew an implementation skill.

## Platform commits

Initial platform files were included when the shared repository was established at `4f6d353`. Subsequent work was committed separately. Counts above reflect the integrated checkout, including parallel contributions to placement, recognition and lecture content. A clean export at `2aa2456` independently passed 44 platform and regression tests plus the new Chromium journey. The integrated source includes the additional learning routes committed by another contributor in `592ad6a`.

| Area | Commit IDs |
|---|---|
| Execution, learning and application integration | `5b5a4a6`, `e896cea`, `5988a62`, `12599c1` |
| Documentation, practice and verification | `882cc81`, `7f86580`, `094045d`, `2debcab` |
| Interview, lectures and recommendations | `27d5f0f`, `30d26a7`, `138e6c4` |
| Drafts, analytics, temporary preview and clock resolution | `d2676cd`, `2aa2456`, `74ed49c`, `863d5a1` |
