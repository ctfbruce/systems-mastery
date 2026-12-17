# Systems Mastery

Practise C on your own Linux machine. Start with an empty stadium, turn the admission rule into a program, then face a ferry that can run out of bicycle spaces before it runs out of seats.

## Start the week

Run this in the project folder and open [Today](http://127.0.0.1:8731/).

```sh
./mastery
```

Choose **Try a challenge** to start with a program, or open the **Warm-up** for guided practice. You can close the browser between tasks. Stop the server with Ctrl+C and run the same command next time. Use `./mastery serve --port 8732` if the default address is busy.

The app works offline. It needs Linux with Python 3.10+, GCC and C headers, Bubblewrap with user namespaces, Bash, GNU coreutils and `prlimit` from util-linux. The [grader](grader.py) expects a merged `/usr` layout. It compiles C17 with warnings treated as errors and launches each test in a new isolated process. If isolation is unavailable it stops and reports the problem. Keep the server on loopback for one learner's own code.

![Today, with the first C exercise and the week overview](web/preview.png)

## Try first

Each day of week one has a short diagnostic. **Run** lets you experiment. **Run checks** gives feedback. **Submit** a passing program without requesting hints or the solution to make the listed exercises optional. You can still do them later. Look for a different problem in Review seven days after you pass.

Every [lecture](http://127.0.0.1:8731/#library) also has a **Try first** route. Attempt a puzzle, read the explanation, change one assumption, compare again and tackle a project. Try [a growing array](http://127.0.0.1:8731/#discover/A102) or [two cores writing counters](http://127.0.0.1:8731/#discover/H116).

All **117 lectures** have a **Graded exercise** button or link. Try [assigning a crew to posts](http://127.0.0.1:8731/#lecture/A115), [reading an ext4 directory fragment](http://127.0.0.1:8731/#lecture/L128) or [measuring a latency percentile](http://127.0.0.1:8731/#lecture/H126). Open **Full editor** from an embedded exercise to try your own inputs, request hints or inspect the worked solution after an attempt. Grading runs locally with no model or API key.

[Connections](http://127.0.0.1:8731/#connections) links ideas across subjects and can reopen your earlier work. [Rapid recognition](http://127.0.0.1:8731/#recognition) gives you a 90-second target to pick an approach without coding. Write your reasoning before seeing the choices.

### Practise one skill

Open [Skill checks in Practice](http://127.0.0.1:8731/#practice/skills) or choose **Skill checks** in a lecture. The Practice mode menu also lets you filter by **Direct checks** or **Partial checks**. Try [packing two fields in C](http://127.0.0.1:8731/#studio/skill-c104-masks-and-shifts), [identifying hard links in Bash](http://127.0.0.1:8731/#studio/skill-l102-identify-an-object) or [tracing overflow](http://127.0.0.1:8731/#studio/skill-h101-overflow). You can save a draft, retry, and open the worked answer after an attempt.

All **808 skills** have at least one automatically scored activity. The [632 individual checks](skill_checks/) fill the gaps left by earlier exercises. Of those, **153** grade a bounded result directly. The other **479** carry a **Partial check** label. For example, reconstructing a sequence of dropped packets tests the accounting step. Finding where packets disappeared on a live system still needs an experiment. After passing, choose **Try the full syllabus task** for the original practical work.

| Subject | C programs | Bash scripts | Typed answers | Case questions | Direct | Partial | Total |
|---|---:|---:|---:|---:|---:|---:|---:|
| C | 15 | 0 | 44 | 61 | 27 | 93 | 120 |
| Algorithms | 52 | 0 | 75 | 15 | 51 | 91 | 142 |
| Linux | 18 | 6 | 89 | 102 | 22 | 193 | 215 |
| Hardware | 22 | 0 | 86 | 47 | 53 | 102 | 155 |
| **Total** | **107** | **6** | **294** | **225** | **153** | **479** | **632** |

The four formats and the two assessment scopes describe the same checks. The 153 direct checks comprise 60 programs or scripts, 80 typed answers and 13 case questions. Run `python3 -B -m skill_checks` to reproduce the counts without opening a learner profile. All grading is local. The new checks use the existing Python, C and Bash runners and require no LLM, API key or guest VM.

## What a pass means

- **Guided build passed** means your implementation met the checks for a problem with a worked solution in the lecture. It moves the study plan forward.
- **Passed without hints** means you passed this copy without requesting help in the editor. Repeating a familiar program is useful practice.
- **Independent transfer** requires a different problem, first opened blind at least seven days after the original pass and solved without hints. You can run, test and debug your own code in that copy. Opening a reserved problem early uses it for practice instead. The app cannot see outside help, so try these with your notes closed.
- **Self-checks** save your project reasoning separately. Pass the graded exercise to advance the study plan. Earlier self-checks keep any lecture unlocks they earned before a graded exercise was added.
- **Skill checks** record one kind of evidence. Programs and scripts count toward implementation, typed answers toward tracing and case questions toward understanding. The lecture’s main graded exercise still controls progression.

Each pass covers the declared skills for that exercise. For example, replaying a trace can show that you accounted for delayed I/O. A real kernel investigation still needs a reproducer, measurements and an explanation of competing causes.

Rapid recognition schedules the first revisit for tomorrow. Extra correct answers before a scheduled revisit leave the date alone. A miss brings that card back tomorrow.

## After the first session

**Today** offers an adaptive programme alongside the week. Set your time budget, subject priority and surprise frequency in **Local profile**. Check the same recommendations at the terminal with `./mastery plan`.

- **Skill map** opens the four curricula and the searchable lecture reader. Try [rolling state](http://127.0.0.1:8731/#lecture/A119), [open descriptions](http://127.0.0.1:8731/#lecture/L106) or [cache coherence](http://127.0.0.1:8731/#lecture/H116).
- **Practice** makes independent copies of exercises for clean starts, blind challenges and timed attempts. Course files stay in place.
- **Review** combines short recall with practical returns. Missed dates never require clearing a whole backlog.
- **Interview** opens in scripted rehearsal mode. Choose **Codex CLI** to use your saved Codex sign-in, or configure a supported API provider. Each live session requires consent. Ordinary training stays local.
- **Evolution** shows evidence by subject, skill and dimension. Open your previous submissions, notes and monthly reports there. Self-checks and map marks stay separate from verified results.

The [platform guide](docs/platform.md) covers content authoring, assessment, local backups, disposable Linux guests and optional interview providers. To upgrade, close editors, stop the old server, run `./mastery backup /path/to/new-backup` and restart with `./mastery`. The backup command copies the existing profile before opening the course. A restore always uses a new directory.

### Interview with Codex

1. On the machine running the app, check `codex login status`. Sign in with `codex login` if needed. A saved ChatGPT sign-in works without a separate API key.
2. Start `./mastery` and open [Interview](http://127.0.0.1:8731/#interview). Select **Codex CLI** under **Interviewers**. The separate `./mastery preview` command always disables live interviews.
3. Set the run limit, review what will be sent to OpenAI, and confirm consent. The opening problems are fixed. Codex challenges your reasoning from the first answer and provides a separate assessment at the end. The application compiles and tests code locally.
4. Choose **Ask Ada** or **Ask Lin** to clarify the current problem, even before submitting code. **Back to answer** returns to your saved draft.
5. **Send answer** invites the interviewer to press you on a claim, edge case or line of code. Defend or revise your answer. **Move on** ends that discussion. Each live follow-up, closing comment or clarification uses one Codex run. One run stays reserved for assessment.

This adapter uses a native Linux Codex binary and a file-based login. Codex account usage limits and charges may apply. See [provider setup and troubleshooting](docs/platform.md#optional-model-providers) for model selection, executable discovery and privacy controls.

## The daily routine

Aim for **three hours**. Allow 10 minutes for recall and a prediction, 150 minutes for guided tasks and independent C workshops, 10 minutes for a break and 10 minutes for a debrief. A day ends when you choose. The next session opens when the required guided tasks pass. Missing a date adds no new coursework.

Each day unlocks five workshops together. Follow the suggestion or pick any of the five. Each has its own C file, tests, hints and worked answer. If you already passed day one, restart the server with `./mastery` and visit [Day 1 workshops](http://127.0.0.1:8731/#reflect/1). Repair a timetable across midnight, detect booking conflicts, count disk blocks, identify a mystery reader and place a job on a rack. Your guided progress and recall dates stay intact.

The plan learns separate estimates for guided tasks and workshops from completed work. Checks and submissions record time in the visible editor, counting up to three minutes per idle gap. **Edit time** corrects your cumulative practice total after paper work, external edits or interruptions. Later attempts add to that correction. You can restore the recorded total. These are estimates, and a fast learner may exhaust all five builds before three hours.

| Day | What you practise |
|---|---|
| 1 | Print a score, read compiler diagnostics and admit a whole group or refuse it. |
| 2 | Give a function one job. Distinguish a decision from an update. |
| 3 | Process a stream until end of input and diagnose a lost counter. |
| 4 | Build a bus occupancy report from a blank file and find an input that exposes a bug. |
| 5 | Index bytes and compare logical CPU numbers with package and core labels. |
| 6 | Split a record into ranges, identify sibling threads and classify worker pairs. |
| 7 | Check the CPUs a child process may use. Write the ferry program from scratch. |

**Run** (Ctrl+Shift+Enter) compiles your current code and shows output and diagnostics without recording an attempt. By default the program receives empty input. Use **Try input** to run an example with your own data. Run reuses that input until you leave the exercise.

**Run checks** (Ctrl+Enter) shows compiler diagnostics or the first mismatch. **Submit** records a pass and unlocks the next task. Expand a case to inspect the input and both outputs. Most checks ignore surrounding whitespace on each line. Shell exercises that require preservation can compare every byte. The app cannot judge naming, code structure or whether you ran the suggested terminal commands.

After two failed attempts you can try a smaller problem. Hints and worked answers are built in. Take one attempt before revealing the answer. Assisted passes are recorded separately. Open **Evolution → Submission history & notes** for submissions, diagnostics and debriefs.

Four recall questions become due the morning after each completed session. A clean streak spaces them out to 3, 7, 21 and then 60 days. A miss brings a question back tomorrow and can shorten later gaps based on estimated memory stability. A round shows at most eight. **Map review** keeps a separate queue of your own self-assessments.

## Use your own editor

The browser autosaves the same `main.c` used by the terminal. Click **Files** to see its location. Reload from disk after outside edits. If there is a conflict, save a draft copy first.

```sh
./mastery today
./mastery start --edit
./mastery check
./mastery submit
./mastery labs 1
./mastery start lab-1-clock --edit
```

Commands default to the next unfinished exercise. Supply an ID such as `./mastery start first-score` to revisit it. `./mastery hint` gives the next hint. For quizzes use `./mastery submit --choice 2` to choose the second option. The browser handles reviews and notes. Use `./mastery labs 1 --minutes 12` to set day one's cumulative practice time to 12 minutes.

Data lives in `~/.local/share/systems-mastery` by default. The app respects `XDG_DATA_HOME`. Set `MASTERY_HOME` to use another directory. To back up progress, stop the app and copy that whole directory including `work/` and `progress.sqlite3`. To transfer self-ratings from the standalone map, export them in the original browser and import the JSON under **Local profile**.

## Four paths

| Syllabus | Topics | Skills | A later challenge |
|---|---:|---:|---|
| [Think in C](syllabi/c.md) | 23 | 175 | Give an unfamiliar library a better interface, preserve existing callers and prove cleanup on every allocation failure. |
| [Linux and kernel internals](syllabi/linux.md) | 37 | 260 | Recover a sparse file from an unmounted ext4 image, then explain a crash recovery using journal records. |
| [Hardware and systems programming](syllabi/hardware.md) | 27 | 194 | Scale a heat simulation across cores, then diagnose the tail latency of a network service. |
| [Algorithms and interviews](syllabi/algorithms.md) | 30 | 179 | Derive and optimise a partition recurrence, show where the proof breaks and defend a solution on unseen inputs. |

The **117 topics** contain **808 individual skills**. Each skill has a task and a check. Each topic adds an integration challenge and a changed problem to revisit later. The Markdown files are the source of truth. The [earlier lab notes](labs/) preserve worked examples and starter code under two-digit labels.


The first seven sessions have complete lessons and automatic grading. [Weeks 2–4](first-month.md) are a suggested route. The [standalone map](skill-map.html) works without the server and keeps marks in that browser. Press `/` to search. Open Algorithms for eight blind interview prompts.

## Checks and editing

```sh
python3 -B -m unittest discover -s tests -v
./mastery validate --grade
node tests/traces.cjs
SM_ALL_LECTURES=1 node tests/platform.cjs
python3 -B map/build.py
```

The tests compile the worked programs and the starters, check resource limits, exercise the CLI and HTTP API, and advance a temporary learner’s calendar. To walk the week through a real browser, use `node tests/browser.cjs` and `SM_NEGATIVE=1 node tests/browser.cjs` plus `SM_WORKSHOPS=1 node tests/browser.cjs` with Playwright and Chromium available. The platform journey uses the same dependencies. These optional browser tests accept `CHROMIUM_PATH` for an existing browser executable.

The [pacing model](pace.py) schedules the 35 independent builds from [days 1–3](week/labs_start.py), [day 4](week/labs_mid.py) and [days 5–7](week/labs_end.py). The [first four days](week/start.py) and [final three](week/finish.py) define lessons, cases, solutions and review cards. The app reads topology and affinity once at startup and labels fallback examples when observations are unavailable. [Warm-ups](web/forecast.js) and [smaller exercises](web/repairs.js) live beside the web interface. Edit the syllabi and run the map builder to regenerate `skill-map.html`. Preserve the identifiers in `map/ids.json` when changing skill names.
