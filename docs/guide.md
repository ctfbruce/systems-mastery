# Systems Mastery guide

Learn systems programming on your own Linux machine. Start by changing one value in a C program that counts runnable tasks. Then handle a stream of scheduler events, dispatch system calls and find out what happens when a queue fills. You can also start with SystemVerilog and build a processor from individual signals.

## Start coding

Run this in the project folder and open [Today](http://127.0.0.1:8731/).

```sh
./mastery
```

Choose **[Start coding](http://127.0.0.1:8731/#steps/step-c101-1)**. In the first exercise, change the initial ready count so the program prints `Ready = 3`. Choose **Run & check** or press Ctrl+Enter. A passing result saves the step and offers the next one. If a check fails, compare the expected and actual output, change one thing and retry. Hints arrive one at a time. After an attempt you can inspect the worked solution.

The app saves edits locally. Use **Continue** on Today to pick up where you left off. Stop the server with Ctrl+C and restart with `./mastery`. Use `./mastery serve --port 8732` if the default address is busy.

**Crash** joins you in lessons and reacts to checks, sometimes with adult language. Select his portrait in the header to browse **Bug notes** or choose **Hide Crash**. Bring him back from **Local profile**. His lines come from a local file. He chooses a reaction from the current result without keeping a conversation history or sending code anywhere. The grader and the normal rules for hints and assisted work stay the same.

### Requirements

The app runs offline with Linux, Python 3.10+, GCC and C headers, Bubblewrap with user namespaces, Bash, GNU coreutils and `prlimit` from util-linux. The [C grader](../grader.py) expects a merged `/usr` layout. It compiles C17 with warnings treated as errors and launches each test in a new isolated process. If isolation is unavailable it stops and reports the problem. Keep the server on loopback for one learner's own code. Grading needs no model or API key.

**SystemVerilog simulation** also needs Icarus Verilog (`iverilog` and `vvp`). Install it through your distribution or run `./tools/install-iverilog` on Debian or Ubuntu for a per-user installation. [Setup, sample inputs and simulator limits](systemverilog-tools.md) explain how to verify the installation. The lectures and the other disciplines work without Icarus. Live interviews and the disposable Linux guest are optional.

### Run in a container

With Podman or Docker you can skip the requirements above. Run these in the project folder.

```sh
./container setup
./container start
./container stop
```

`setup` builds an image with the compiler, both simulators and the CPU tools. It then grades one answer of each kind to confirm that the sandbox works. Allow a few minutes and about 1 GB of disk. `start` serves [Today](http://127.0.0.1:8731/) to your own computer only. Progress stays in `~/.local/share/systems-mastery`, the folder the native app also uses. After you pull new lessons, stop and start again. You only need `setup` again when the [Dockerfile](../Dockerfile) changes.

The launcher uses Podman when both are installed. Set `MASTERY_ENGINE=docker` to choose Docker and `MASTERY_PORT=8732` if the port is busy. For the CPU course, keep the CPU64 checkout in `../cpu64-course` or set `MASTERY_CPU_COURSE`. The optional OS animations appear when their snapshot is in this checkout.

Every exercise still runs in its own Bubblewrap sandbox. To allow that inside a container, the launcher starts Podman with unmasked system paths. It starts Docker without the default seccomp, AppArmor and masked-path restrictions. Live interviews and the disposable Linux guest need the native app. The container was checked on Ubuntu 26.04 with rootless Podman 5.7 and Docker 29.1. macOS, Windows, SELinux hosts and rootless Docker are untested.

![Systems Mastery on the Today page](../web/preview.png)

## Find your next lesson

Open the [Skill map](http://127.0.0.1:8731/#map). An outlined star marks the skill for your next recommended lesson. Choose **Next lesson** to open its explanation, editor and grader. Select any bubble to open that topic's lecture. If the lecture builds on one you have not finished, the map says so and lets you carry on. Bubbles fill in as you pass lessons. You can explore any discipline at any time.

The **394 core lessons** include 246 programming, circuit and kernel exercises, 34 independent builds and 114 Linux, hardware and algorithms labs. The **[CPU course](http://127.0.0.1:8731/#cpu)** has its own entry in the main navigation, a sixth path on the map and separate progress for its 54 levels. The [curriculum recheck](audits/recheck/README.md) explains what a pass demonstrates in each discipline.

![A star marks the next recommended skill](../map/preview.png)

## Learn by doing

Change a value in the first C exercise, then [write a function from scratch](http://127.0.0.1:8731/#steps/step-c101-2). By the fifth exercise you write a complete program with input and output. **Insert declarations** copies the public interface into an empty file. You supply the implementation. Each of the 23 C and 11 SystemVerilog units leads to an independent build. Earlier lessons you skip stay unchecked.

Seven days after a build or a Linux, hardware or algorithms chapter check passes, [Review](http://127.0.0.1:8731/#review) offers a different problem. Open it blind and solve it without hints for evidence that you can use the skill in a new situation. You can test, debug and resume the same attempt. Previewing the problem early or revealing help makes it practice.

| Route | Practice steps including mini-projects | Independent builds | What you build |
|---|---:|---:|---|
| [C programming](http://127.0.0.1:8731/#steps/c) | 140 | 23 | Count runnable tasks. Progress through byte buffers, memory ownership, POSIX I/O, threads and a live ledger. |
| [Kernel labs](http://127.0.0.1:8731/#steps/kernel) | 35 | 0 | Implement a syscall dispatcher, shared file offsets, a scheduler, a frame allocator, a two-level page walk, device completions and an ELF segment loader. |
| [SystemVerilog](http://127.0.0.1:8731/#steps/sv) | 71 | 11 | Connect a wire, build an ALU, timer, UART and FIFO, run instructions on a small processor, handle pipeline stalls and check a branch predictor. |

The C outline interleaves the seven kernel labs with the first six C units. The table counts them separately. They model kernel decisions in ordinary C and require neither root privileges nor a guest kernel. Try [waking two tasks with one slot left](http://127.0.0.1:8731/#steps/step-c101-6) using **Try input**. Then [identify a system call](http://127.0.0.1:8731/#steps/step-k101-1) and [build the dispatcher](http://127.0.0.1:8731/#steps/step-k101-5).

In [the first circuit](http://127.0.0.1:8731/#steps/step-s101-1), use **Try signals** to toggle a switch and inspect the output. Later, compare actual and expected waveforms at the first differing clock edge. These experiments are ungraded. **Run & check** submits the exercise against its test vectors.

## Go beyond the guided steps

In [C123](http://127.0.0.1:8731/#lecture/C123), first check the ledger, then [write both workers](http://127.0.0.1:8731/#steps/build-c123) and coordinate a shared slot. The grader supplies decoding and thread creation. It checks the ledger, ordered delivery, partial records, draining and cancellation with the producer waiting for input or room. Next, [write the complete binary event processor](http://127.0.0.1:8731/#steps/bridge-c123-stream) including `main`, decoding, both workers and joins. The grader checks the transcript and exit status against the [chapter oracle](../lectures/c/check_pipeline.py) and observes thread starts and joins. Measure latency under load separately. Explain who owns each record and why shutdown cannot leave a worker waiting indefinitely.

In [SystemVerilog](../syllabi/systemverilog.md), each independent build keeps the preceding project's ports and changes its behavior. [Rebalance a parity circuit](http://127.0.0.1:8731/#steps/bridge-s107-parity) to meet a modeled timing budget, then [write the stimulus and checker](http://127.0.0.1:8731/#steps/bridge-s111-testbench) for a bank of 12 devices. You need Icarus Verilog. Timing is estimated from the synthesized circuit under stated assumptions. Physical timing closure and formal proof require separate tools.

The 94 Linux, hardware and algorithms chapters each include an optional prediction with feedback on every choice. For example, [work through four graph problems](http://127.0.0.1:8731/#lesson/bridge-a115-fares) or [diagnose a failed boot from a log](http://127.0.0.1:8731/#lesson/bridge-l113-boot-log). The 20 additional labs appear where difficulty rises.

[Six timed coding rounds](http://127.0.0.1:8731/#practice/rounds) start from a blank C file. Two change the requirements partway through. Successful algorithm runs report local test time and peak process memory, plus a comparison with earlier passes when available. Selected exercises enforce work limits. Keep a separate argument for correctness and complexity.

## Build a 64-bit RISC-V CPU

Choose **[CPU course](http://127.0.0.1:8731/#cpu)** beside **Skill map**. The six chapters take you from NAND gates to a multicore processor and virtualization. Select a chapter, resume a level or search for a filename or test case. On the map, each numbered CPU circle opens its level directly. Before level 09, try the short branch trace to practise the new addressing rules.

![CPU course with six chapters, level progress and a searchable outline](cpu-course.png)

The [CPU workspace](http://127.0.0.1:8731/#cpu) reads a separate CPU64 checkout and needs Python 3.11+. The default location is `../cpu64-course`. To choose another checkout, start with `MASTERY_CPU_COURSE=/path/to/cpu64-course ./mastery`. The checkout supplies the original grader and handouts. Its source files, including any existing edits, provide your starting point. The app saves subsequent edits and results in your local profile and leaves the checkout unchanged.

Open [level 1](http://127.0.0.1:8731/#cpu/1) to read the theory, inspect the testbench and edit the circuit. Use **Run case** (Ctrl+Enter) to investigate, **Check part** for a helper or **Check level** (Ctrl+Shift+Enter) for the whole level. Only a whole-level quick pass using your own prerequisites advances the level. Changing a dependency preserves history and can make a previous result out of date.

Install Poppler (`poppler-utils`) for page previews. The PDF and text remain accessible without it. Early labs use Icarus Verilog. Some later labs need Verilator, `g++`, Make, Perl or RISC-V binutils. On Debian or Ubuntu, `./tools/install-cpu-tools` installs Verilator and RISC-V binutils for your user. **Local tools** in the outline reports availability. The website runs the original quick checks in isolation. Some advanced checks depend on extra images or services. Full builds and long boots run separately. All 54 CPU levels are optional.

## Try first

The original first week remains available from **Today**. Open **Week 01** under **Also today**, then choose **Try a challenge** for a short diagnostic or **Warm-up** to practise a prediction first. **Run** lets you experiment. **Run checks** gives feedback. **Submit** a passing diagnostic without requesting hints or the solution to make the listed exercises optional. You can still do them later. Look for a different problem in Review seven days after you pass.

Every [lecture](http://127.0.0.1:8731/#library) also has a **Try first** route. Attempt a puzzle, read the explanation, change one assumption, compare again and tackle a project. Try [a growing array](http://127.0.0.1:8731/#discover/A102) or [two cores writing counters](http://127.0.0.1:8731/#discover/H116).

All **128 lectures** link to a graded exercise. Try [assigning a crew to posts](http://127.0.0.1:8731/#lecture/A115), [reading an ext4 directory fragment](http://127.0.0.1:8731/#lecture/L128) or [measuring a latency percentile](http://127.0.0.1:8731/#lecture/H126). The part the app checks sits under the reading, headed **Graded exercise**. A **Build** section in a Linux or hardware lecture is a project for your own machine or a disposable guest, and a note under its heading says so. Open **Full editor** from an embedded exercise to try your own inputs, request hints or inspect the worked solution after an attempt.

[Connections](http://127.0.0.1:8731/#connections) links ideas across subjects and can reopen your earlier work. [Rapid recognition](http://127.0.0.1:8731/#recognition) gives you a 90-second target to pick an approach without coding. Write your reasoning before seeing the choices.

### Start with a diagram

With the local [OS Visualized](https://os-visualized.com/) archive installed, related readings and guided exercises start with an **Intuition** section. A lesson leads with its task and keeps the same diagram under the reading as **Background animation**. Open [L106](http://127.0.0.1:8731/#lesson/L106), choose **Background animation** and follow file descriptor 3 to the entry holding its offset. The diagram opens beside your code. Use its arrows to change steps, **Notes** for the full explanation or the menu for another example. Select the heading again to fold the diagram away while you work. The [Lecture shelf](http://127.0.0.1:8731/#library) also lets you browse all 55 animations.

Choose **Try lab** in [scheduling](http://127.0.0.1:8731/#lesson/L117), [deadlocks](http://127.0.0.1:8731/#lesson/L118) or [page replacement](http://127.0.0.1:8731/#lesson/L124) to experiment with the free sample inputs in place. For example, predict whether FIFO gets fewer faults with four frames than with three. Change the frame count and check your answer. **Back to steps** restores your position in the animation. The samples run offline and leave grading and progress unchanged.

To set up another checkout, extract the 22 December 2026 inspector export and run `./tools/import-osv /path/to/OS-Visualized` from this project. The importer verifies that exact snapshot. The animation code, artwork, samples and notes stay in the Git-ignored `local-content/os-visualized/` directory. Without the archive, the app hides the animation controls. Edit [the topic links](../web/osv-links.js) to choose a different opening step or related lesson. An animation is linked only from pages that teach its subject, so some lectures have none.

### Practise one skill

Open [Skill checks in Practice](http://127.0.0.1:8731/#practice/skills) or choose **Skill checks** in a lecture. The Practice mode menu also lets you filter by **Direct checks** or **Partial checks**. Try [packing two fields in C](http://127.0.0.1:8731/#studio/skill-c104-masks-and-shifts), [identifying hard links in Bash](http://127.0.0.1:8731/#studio/skill-l102-identify-an-object) or [tracing overflow](http://127.0.0.1:8731/#studio/skill-h101-overflow). You can save a draft, retry, and open the worked answer after an attempt.

All **874 skills** have at least one automatically scored activity. Compiled C exercises assess implementation on **120 of 175 C skills**, up from 68. Each of the 66 SystemVerilog skills has its own simulation. The separate [bank of 632 individual checks](../skill_checks/) still covers the skills that originally had only open practice. Of those, **153** grade a bounded result directly. The other **479** carry a **Partial check** label. For example, reconstructing a sequence of dropped packets tests the accounting step. Finding where packets disappeared on a live system still needs an experiment. After passing, choose **Try the full syllabus task** for the original practical work.

| Subject | C programs | Bash scripts | Typed answers | Case questions | Direct | Partial | Total |
|---|---:|---:|---:|---:|---:|---:|---:|
| C | 15 | 0 | 44 | 61 | 27 | 93 | 120 |
| Algorithms | 52 | 0 | 75 | 15 | 51 | 91 | 142 |
| Linux | 18 | 6 | 89 | 102 | 22 | 193 | 215 |
| Hardware | 22 | 0 | 86 | 47 | 53 | 102 | 155 |
| **Total** | **107** | **6** | **294** | **225** | **153** | **479** | **632** |

The table describes only that bank. The 153 direct checks comprise 60 programs or scripts, 80 typed answers and 13 case questions. Run `python3 -B -m skill_checks` to reproduce the counts without opening a learner profile. The bank uses Python, C and Bash and needs no guest VM.

## What a pass means

- **Guided practice** records what passed with the starter or other support. Completing a C or SystemVerilog mini-project advances the corresponding study topic. A kernel model leaves the full Linux lab outstanding. Guided progress and the original first-week tasks have separate completion records.
- **Guided build passed** also applies to a C bench with a worked solution in the lecture. It moves the study plan forward.
- **Passed without hints** means you passed this copy without requesting help in the editor. Repeating a familiar program is useful practice.
- **Independent transfer** requires a different problem, first opened blind at least seven days after the original pass and solved without hints. You can run, test and debug your own code in that copy. Opening a reserved problem early uses it for practice instead. The app cannot see outside help, so try these with your notes closed.
- **Self-checks** save your project reasoning separately. Pass the graded exercise to advance the study plan. Earlier self-checks keep any lecture unlocks they earned before a graded exercise was added.
- **Skill checks** record one kind of evidence. Programs and scripts count toward implementation, typed answers toward tracing and case questions toward understanding. Individual checks leave the lecture's study requirement in place.

Each pass covers the declared skills for that exercise. For example, replaying a trace can show that you accounted for delayed I/O. A real kernel investigation still needs a reproducer, measurements and an explanation of competing causes.

Rapid recognition schedules the first revisit for tomorrow. Extra correct answers before a scheduled revisit leave the date alone. A miss brings that card back tomorrow.

## After the first session

**Today** leads with your next step. Open **Week 01** under **Also today** for the week and its adaptive programme. Set your time budget, subject priority and surprise frequency in **Local profile**. Check the same recommendations at the terminal with `./mastery plan`.

- **Skill map** opens the five curricula and the searchable lecture reader. Try [rolling state](http://127.0.0.1:8731/#lecture/A119), [open descriptions](http://127.0.0.1:8731/#lecture/L106) or [cache coherence](http://127.0.0.1:8731/#lecture/H116).
- **Practice** makes independent copies of exercises for clean starts, blind challenges and timed attempts. Course files stay in place.
- **Review** combines short recall with practical returns. Missed dates never require clearing a whole backlog.
- **Interview**, under **More**, opens in scripted rehearsal mode. Choose **Codex CLI** to use your saved Codex sign-in, or configure a supported API provider. Each live session requires consent. Ordinary training stays local.
- **Evolution**, also under **More**, shows evidence by subject, skill and dimension. Open your previous submissions, notes and monthly reports there. Self-checks and map marks stay separate from verified results.

The [platform guide](platform.md) covers content authoring, assessment, local backups, disposable Linux guests and optional interview providers. To upgrade, close editors, stop the old server, run `./mastery backup /path/to/new-backup` and restart with `./mastery`. The backup command copies the existing profile before opening the course. A restore always uses a new directory.

### Interview with Codex

1. On the machine running the app, check `codex login status`. Sign in with `codex login` if needed. A saved ChatGPT sign-in works without a separate API key.
2. Start `./mastery` and open [Interview](http://127.0.0.1:8731/#interview). Select **Codex CLI** under **Interviewers**. The separate `./mastery preview` command always disables live interviews.
3. Set the run limit, review what will be sent to OpenAI, and confirm consent. The opening problems are fixed. Codex challenges your reasoning from the first answer and provides a separate assessment at the end. The application compiles and tests code locally.
4. Choose **Ask Ada** or **Ask Lin** to clarify the current problem, even before submitting code. **Back to answer** returns to your saved draft.
5. **Send answer** invites the interviewer to press you on a claim, edge case or line of code. Defend or revise your answer. **Move on** ends that discussion. Each live follow-up, closing comment or clarification uses one Codex run. One run stays reserved for assessment.

This adapter uses a native Linux Codex binary and a file-based login. Codex account usage limits and charges may apply. See [provider setup and troubleshooting](platform.md#optional-model-providers) for model selection, executable discovery and privacy controls.

## The original first week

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

After two failed attempts you can try a smaller problem. Hints and worked answers are built in. Take one attempt before revealing the answer. Assisted passes are recorded separately. Open **More → Evolution → Submission history & notes** for submissions, diagnostics and debriefs.

Four recall questions become due the morning after each completed session. A clean streak spaces them out to 3, 7, 21 and then 60 days. A miss brings a question back tomorrow and can shorten later gaps based on estimated memory stability. A round shows at most eight. The standalone map keeps a separate **Review** queue of your own self-assessments.

## Use your own editor

For the original week, the browser autosaves the same `main.c` used by the terminal. Click **Files** to see its location. Reload from disk after outside edits. If there is a conflict, save a draft copy first. Guided steps and Practice use separate saved copies. In a step, use **Files → Download file** to export your code.

```sh
./mastery today
./mastery start --edit
./mastery check
./mastery submit
./mastery labs 1
./mastery start lab-1-clock --edit
```

Commands default to the next unfinished exercise. Supply an ID such as `./mastery start first-score` to revisit it. `./mastery hint` gives the next hint. For quizzes use `./mastery submit --choice 2` to choose the second option. The browser handles reviews and notes. Use `./mastery labs 1 --minutes 12` to set day one's cumulative practice time to 12 minutes.

Data lives in `~/.local/share/systems-mastery` by default. The app respects `XDG_DATA_HOME`. Set `MASTERY_HOME` to use another directory. To back up progress, stop the app and copy that whole directory including `work/` and `progress.sqlite3`. To transfer self-ratings from the standalone map, export them in the original browser and import the JSON under **Local profile**. The app shows them as practised bubbles.

## Five disciplines

| Syllabus | Topics | Skills | A later challenge |
|---|---:|---:|---|
| [Think in C](../syllabi/c.md) | 23 | 175 | Give an unfamiliar library a better interface, preserve existing callers and prove cleanup on every allocation failure. |
| [Linux and kernel internals](../syllabi/linux.md) | 37 | 260 | Recover a sparse file from an unmounted ext4 image, then explain a crash recovery using journal records. |
| [Hardware and systems programming](../syllabi/hardware.md) | 27 | 194 | Scale a heat simulation across cores, then diagnose the tail latency of a network service. |
| [Algorithms and interviews](../syllabi/algorithms.md) | 30 | 179 | Derive and optimise a partition recurrence, show where the proof breaks and defend a solution on unseen inputs. |
| [SystemVerilog](../syllabi/systemverilog.md) | 11 | 66 | Implement pipeline stalls and forwarding, then test a predictor with an independent reference model. |

The **128 topics** contain **874 individual skills**. Each skill has a task and a check. Each topic adds an integration challenge and a changed problem to revisit later. The Markdown syllabi define the map. The [earlier lab notes](../labs/) preserve worked examples and starter code under two-digit labels.

The first seven sessions have complete lessons and automatic grading. [Weeks 2–4](../first-month.md) are a suggested route. The [standalone map](../skill-map.html) works without the server and keeps marks in that browser. Press `/` to search. Open Algorithms for eight blind interview prompts.

## Checks and editing

```sh
python3 -B -m unittest discover -s tests -v
./mastery validate --grade
node tests/traces.cjs
node tests/crash.cjs
SM_ALL_LECTURES=1 node tests/platform.cjs
SM_ALL_STEPS=1 node tests/steps.cjs
SM_ALL_LESSONS=1 node tests/progression.cjs
node tests/depth.cjs
node tests/osv.cjs
node tests/cpu.cjs
node tests/pathways.cjs
python3 -B map/build.py
```

The tests compile worked programs and starters, check resource limits, exercise the CLI and HTTP API, and advance a temporary learner’s calendar. Validation reports skipped circuit checks if Icarus is unavailable. The optional guest lab needs a [configured disposable guest](platform.md#execution). The CPU browser test skips when the separate checkout is unavailable.

Browser tests require Playwright and Chromium. Set `CHROMIUM_PATH` to use an existing browser executable. To exercise the original week, run `node tests/browser.cjs`, `SM_NEGATIVE=1 node tests/browser.cjs` and `SM_WORKSHOPS=1 node tests/browser.cjs`. See [implementation status](status.md) for the verification scope.

The [guided units](../guided/) supply starter code, checks, explanations and worked solutions. See [authoring guided steps](platform.md#guided-steps) before editing their sequence.

The [pacing model](../pace.py) schedules the 35 independent builds from [days 1–3](../week/labs_start.py), [day 4](../week/labs_mid.py) and [days 5–7](../week/labs_end.py). The [first four days](../week/start.py) and [final three](../week/finish.py) define lessons, cases, solutions and review cards. The app reads topology and affinity once at startup and labels fallback examples when observations are unavailable. [Warm-ups](../web/forecast.js) and [smaller exercises](../web/repairs.js) live beside the web interface. Edit the syllabi and run the map builder to regenerate `skill-map.html`. Preserve the identifiers in `map/ids.json` when changing skill names.
