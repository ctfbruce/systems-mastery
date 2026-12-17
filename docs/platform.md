# Platform notes

## Starting point

The original launcher calls cli.main, which shares training.Course with the loopback ThreadingHTTPServer. The browser uses hash routes, a static allowlist, an origin-checked JSON API and a same-origin standalone map. home.js owns the presentation helpers, practice.js owns the editor, and app.js owns routing. The illustrations, CSS variables and coach are reusable. The map builder parses the four syllabi. Its registry maps display numbers to durable slugs. The three Markdown directories are independent read-only inputs.

week supplies ordered tasks, workshops, hints, harnesses and recall prompts. The prompts have digest IDs. pace.py fits separate guided and workshop estimates. Grading runs GCC and fresh test processes under Bubblewrap and prlimit. The learner directory contains work/<exercise>/main.c and progress.sqlite3 in WAL mode. The old tables hold attempts including answer/result snapshots, help, reviews, warmups, notes, adjustments and map_marks. Map ratings are self-reports. Course days advance on passing submissions, while cards follow calendar dates.

The extension keeps those contracts. A normalised catalogue joins week and file-based content to the existing skill registry. An additive migration indexes historical attempts without rewriting them. Old definitions absent at migration time cannot be reconstructed. Independent practice uses its own versioned drafts so the shared CLI files stay intact. The optional interview controller has a separate outbound boundary.

## Working locally

For an isolated tour, run `./mastery preview` and open [the preview](http://127.0.0.1:8732/). It creates an empty temporary profile, disables live interviews and displays a banner. Ctrl+C discards preview work. To keep progress, use the normal server.

Start with `./mastery`. The six tabs share one profile. Use **Local profile** to set the daily time budget, priority and invitation frequency. Use **Today → Adaptive programme** or `./mastery plan` to inspect recommendations. **Evolution → Submission history & notes** opens the complete paginated archive. The standalone skill map remains usable offline. In the app, open the lecture shelf from Skill map or Practice. The shelf discovers each author's Markdown without running their scripts. Inline code and shell editors save an independent copy after a short pause. Full editor opens the same copy. A conflicting edit produces a warning. Reload the server after changing graded exercises.

A weekly lesson still writes the same CLI source file. Practice saves separate copies, including blank starts, in SQLite. Closed copies remain available from the task and its history. A blind challenge hides the title and tags. Only accepting a timed challenge starts its clock. Use **Another time** to silence further automatic invitations for that browser session today. The clock is informational for ordinary practice.

### Backup and restore

With editors and the server stopped, back up into a new directory. The copy includes the work tree and uses SQLite's backup API for committed WAL pages. Restoration checks database integrity and refuses existing destinations. Keep the original directory until the restored profile is satisfactory.

```sh
./mastery backup /path/to/new-backup
./mastery restore /path/to/new-backup /path/to/new-restored-profile
MASTERY_HOME=/path/to/new-restored-profile ./mastery
```

Migrations run in a transaction, versioned by `platform_version`. The first three add evidence and session tables, activity, then dated reflections. The fourth adds saved predictions, diagnostic results, recurring observations and recognition rounds. They preserve all old answer, help, review and note rows. To roll back to an earlier application release use a pre-upgrade backup in a separate directory. No downgrade deletes evidence in place. Future changes should append migrations. Old attempts have no catalogue hash and are marked as legacy. For new attempts and drafts, `definitions` stores the exact exercise body by SHA-256. Changes in the author's prompt, tests, flags or examples leave old drafts intact.

## Schedule and evidence

The [FSRS equations](https://github.com/open-spaced-repetition/awesome-fsrs/wiki/The-Algorithm#fsrs-6) model difficulty, stability and elapsed time. [SM-2](https://super-memory.org/english/ol/sm2.htm) adapts a repetition interval with an ease factor. We use FSRS-6's day-scale forgetting curve and stability updates for binary recall, since these cards have one check per day and can be overdue. Correct maps to Good, incorrect to Again. There are no invented ease ratings. The original review calendar survives migration. Successful streaks keep its 3, 7, 21 and 60-day steps. A miss returns tomorrow and subsequent gaps can shorten with lower stability. Risk, lateness and prior misses order each batch of eight. This hybrid is uncalibrated for this learner.

Practical reviews count the latest graded outcome per copy and skill dimension. A successful check alone earns no credit. Worked C benches count as guided practice even if the learner did not request an editor hint. Historical submissions remain inspectable when a new exercise version replaces the tests. Only current versions contribute to current skill status.

A changed task with `transferFrom` is reserved until seven days after a successful source submission. Its first draft must open blind on or after that date. A prior opening, prior submission or earlier interview showing the task makes it familiar. The learner can run examples, debug and resume the same draft. Hints and solution reveals prevent independent credit. The transfer observation applies to the common primary skill. Retention on an implementation or repair requires both a delayed transfer and spaced successes without help on the same skill and dimension. Repeating the identical implementation never qualifies. Recall intervals are evaluated separately. At more than 1.5 intervals a skill can appear rusty. Much older observations become insufficient recent evidence.

Routine review gets up to one third of remaining minutes or 40 minutes. A longer blind return can use the main practice block. Estimates adapt by kind, difficulty and familiarity. The selected priority biases the rotation. The weights still need calibration with learner data.

Lecture and practice recommendations share prerequisite study history. A passed code or shell build opens further study. C101 and C102 require two different practical skills, including applied work with decisions or fields respectively. All 117 topics have a graded exercise. For the 73 topics that previously had only a project, version 1 project submissions retain their earlier study unlocks. Version 2 project submissions save a self-check and require the linked graded pass to advance. Neither project version awards verified skill credit. Manual browsing stays available. A guided solution can advance study without counting as independent work.

Inspect the expandable domain rows in Evolution. Each dimension links to its source attempts. Review answers, implementation speed, active time and assisted work are separate. Monthly summaries are deterministic and archived when Evolution first reads a closed month. They report only dated observations. JSON export includes evidence IDs. Complete answer bodies are retained locally in the profile. Reading positions, durations and notes are separate from graded evidence. No interaction logs are sent to an external service.

### Challenge-first learning

- A week-one diagnostic is a versioned Practice copy. Only the active day can grant a shortcut. Requesting a lesson or a worked answer makes that copy assisted. A successful independent submission makes only its named drills optional, preserves their workspaces and keeps their pass counts unchanged. A successful diagnostic schedules a changed problem after seven days. It stays due until solved independently.
- A failed check can offer **Help me investigate**. Nine authored output patterns can prompt a question. Some exercises also try smaller legal inputs inside the sandbox. A smaller case appears only after the submission fails on it. Repeats count across different tasks or dates. The prompt is a hypothesis, and the learner chooses when to see it.
- The two opening predictions for each lecture live in `content/openers-*.json`. Scratch answers stay in the current browser tab. **Graded exercise** leads to the embedded exercise or its Practice page. You can also choose **Start graded exercise** in the Build stage of Try first. Due reviews never erase prior study.
- Cross-subject examples live in `content/bridges.json`. The coach links back to the learner’s actual submission when a relevant verified attempt exists. Guided work is labelled. Each comparison includes a prediction and a limit.
- Recognition uses `content/recognition.json`. Start with familiar topics or explicitly mix subjects. The timer keeps going across reloads. A locked prediction reveals shuffled choices. Only the selected choice is checked. The first correct answer schedules a check tomorrow. Correct answers on or after due dates then advance to 3, 7, 21 and 60 days. A miss resets the schedule to tomorrow. Extra correct drills never move an existing date. Recognition stays separate from code grades.

Run `node tests/pathways.cjs` with the same Playwright and Chromium setup as the other browser tests. It uses a disposable profile and advances the date for the return problem.

## Authoring

### Individual skill checks

The [skill bank](../skill_checks/) contains one exercise for each of the 632 skills that previously had only open practice. `python3 -B -m skill_checks` reports counts by track, format and assessment scope. Run `python3 -B -m unittest tests.test_skill_checks` to exercise draft storage, wrong answers, reference solutions, private cases, assistance, evidence and progression.

Every exercise uses the skill registry’s stable slug with a `skill-` prefix. The corresponding `notebook-` entry preserves the full syllabus task. The reader links these activities from a separate list so the main lecture editor, old drafts and earlier study requirements keep their meaning. The practice filter groups the new activities together. After week one, the coach can add a short check from a studied topic when there is time.

Use scope `D` when the central result has a checkable answer under the stated assumptions. Use `P` when the exercise checks only a component, such as a model of an experiment, one step of a proof or the output of an algorithm whose specific implementation still needs review. These are editorial classifications. Neither promises general mastery. A direct check may be a calculation or a decision. A programming check may be partial.

In the subject text files, write one exercise per line. Separate fields with a vertical bar. The first field contains a skill ID and scope. Follow it with the prompt, the answer, optionally two distractors, then the explanation. The loader deterministically shuffles the three choices. For typed answers, use ordered tokens and add `literal` after the scope when case matters, for example for compiler flags or paths. Spaces, commas, semicolons and line breaks separate tokens. The comparator accepts a typographic minus and never evaluates the submitted text.

For executable exercises, use [the function helper](../skill_checks/programs.py) with a C17 solution and a Python reference calculation or [the Bash helper](../skill_checks/linux.py) with disposable file fixtures. Only the first example appears before submission. Tests exercise the existing sandbox and reject programs that repeat the public example. A passing result establishes behavior on the tested cases. Check asymptotic complexity, method, hardware timing and experimental validity separately.

### C functions with numeric fixtures

The [lecture labs](../practice_labs/) use the existing isolated C17 runner. The modules cover [algorithms](../practice_labs/algorithms.py), [Linux](../practice_labs/linux.py) and [hardware](../practice_labs/hardware.py). These 73 exercises require no guest, host probes or language model. Their contracts cover observable results, including explicit models of systems behaviour. A pass alone cannot establish asymptotic complexity, race freedom, real-world throughput or experience operating a kernel.

The `lab` helper takes a skill, task text, hints, an explanation, a worked C function body and test cases. Supply each case as `(label, rows, expected, *parameters)`. The first case is public. The C driver reads the row count and integer parameters, then passes each numeric column as a separate read-only array. Return a single `long long`, or use `vector=True` and fill one output per row. The driver contains no expected answers. The optional `differential` helper freezes seeded comparisons with a small Python oracle at catalogue construction.

Run `python3 -B -m unittest tests.test_lecture_labs tests.test_discovery` to check the study routes, the visibility of private cases and the actual sandbox results. Each lab has a deliberately incorrect implementation in the test suite. A valid negative control must compile and fail on a result mismatch.

### Declarative exercises

Put an array of objects in `content/<collection>.exercise.json`. Inspect [the core examples](../content/core.exercise.json), [bounded search](../content/bound.exercise.json), [laboratories](../content/labs.exercise.json) and [prerequisite exercises](../content/foundations.exercise.json). For example, a new quiz can be defined entirely as data.

```json
[
  {
    "id": "copy-after-call",
    "version": 1,
    "title": "A copy in the caller",
    "kind": "quiz",
    "type": "Prediction",
    "skill": "C101.6",
    "evidence": {"C101.6": ["tracing"]},
    "requires": ["C101"],
    "difficulty": "Foundation",
    "minutes": 1,
    "prompt": "A function changes its int parameter from 3 to 7. The caller ignores the return. What value is in the caller’s original object?",
    "choices": ["3", "7"],
    "answer": 0,
    "hints": ["Draw both objects."],
    "explain": "The assignment changes the parameter object."
  }
]
```

- Keep IDs stable across reorderings. Increment `version` on contract changes. Never repurpose a slug. The map registry translates display numbers to immutable skill names. `requires` can name a topic or another exercise. Omission inherits the primary topic prerequisites.
- `evidence` lists only assessed dimensions for each skill. Declare recall, understanding, tracing, implementation, diagnosis, optimisation or communication. Verified transfer is assigned automatically. Multiple facets still represent one attempt. Quizzes cannot establish implementation. `transferFrom` adds transfer evidence only on a delayed, blind variation. Keep its primary skill identical to the original. Use `privateChecks` for a hidden driver and `prelude` for the visible types. The local repository remains readable.
- Use `code` for C programs or functions. Provide `starter`, `solution` and `cases`. Every case is a triple of name, standard input and expected output. `examples` are visible triples. Other tests stay on the server until execution. `harness` follows the learner's source. For supporting files use `files` with editable `main` and fixed flat .c or .h inputs. Only the main translation unit compiles automatically. `prelude` precedes the submitted source when a trusted driver instruments a function. The built-in generator names are steps, stride, adder, bounds and upper. New algorithms can use explicit fixtures without a generator.
- Use `shell` for disposable Bash (set `exactOutput` for byte comparisons), `guest` for BusyBox under QEMU, `experiment` for a labelled measurement record or `journal` for a human-checked answer. The last two keep observations separate from verified competence. `rubric` lists required fields for experiments. `type` is the filter label. `difficulty` supports Foundation, Intermediate and Advanced. `theory`, `hints`, `mistakes`, `remedial`, `variants` and `transfer` add material and related exercise IDs.
- Set `lecture` to a topic ID to embed a quiz or C task in its lecture. The reader supports fenced code, tables, math delimiters, text diagrams, exact details/summary disclosures and local companion links. Raw arbitrary HTML and images are disabled. Use `traces` in [traces.js](../web/traces.js) for new models. Each model computes all frames from the input and draws a single immutable frame. Register the topic in `PILOTS`. The descriptor and coherence models are deliberately scoped teaching machines.
- Run `./mastery validate` for structural checks and local links. Run `./mastery validate --grade` to verify executable reference solutions and nonempty starters. Authors' Markdown and companion checks are read-only. Adding a new bench requires reviewing its actual assertions and declaring the corresponding evidence. External links are never fetched by the learner application.

## Execution

The host must support unprivileged Bubblewrap user namespaces. The default C runner keeps process creation disabled, no host work tree, no network and bounded CPU, memory, files, diagnostics and output. For opted-in thread benches `threads` enables pthread compilation and a six-task ceiling inside the isolated PID namespace. `scratch` provides 4 MiB of temporary storage. Bash exercises have their own 4 MiB working directory, limited processes and no profile files. The variant checker uses deterministic exhaustive cases and seeded samples against independent Python oracles. On output mismatch it tries smaller domain-specific witnesses under the same deadline. This is bounded reduction, with no global minimality claim.

The optional Linux guest requires x86-64 QEMU, cpio, a static BusyBox and an operator-supplied readable Linux bzImage in `MASTERY_VM_KERNEL`. Override `MASTERY_VM_BUSYBOX` if needed. The image must support initramfs, procfs, sysfs, serial console and poweroff. The controller builds a fresh in-memory root for each case and boots one TCG CPU with 256 MiB of guest RAM in an outer Bubblewrap sandbox. QEMU has no disks, host shares, network or monitor. Missing prerequisites fail closed. The example checks a guest identity observation. Privileged tracing and custom kernel bring-up require appropriate additional fixtures.

The matrix probe runs fixed, checksum-verified code in the C sandbox. It returns actual process-clock samples with no speed requirement. Method checks verify fields and sample structure. They cannot certify the truth of a causal interpretation or the absence of races. This remains a loopback, single-learner training tool.

## Optional model providers

Local rehearsal is selected by default. In normal server mode the app also offers **Codex CLI** when it finds a native Linux executable and a readable login file. Discovery only checks local files. A live session requires an explicit selection and consent. The preview command disables live providers.

### Codex CLI setup

Use [Codex authentication](https://developers.openai.com/codex/auth) to sign in on the server machine. Run `codex login status` as the user who starts Systems Mastery. The adapter uses the file login at `$CODEX_HOME/auth.json`, normally `~/.codex/auth.json`. Keyring-only sign-ins are unsupported. The application never parses this file or returns it to the browser.

Start with `./mastery`. If another provider is configured, use `MASTERY_INTERVIEW_PROVIDER=codex ./mastery`. To hide live options, use `MASTERY_INTERVIEW_PROVIDER=test ./mastery`. The adapter checks the native executable on PATH, common native payloads of the npm launcher and the Linux desktop installation. Set `MASTERY_CODEX_BIN` to an absolute native executable path if discovery fails.

Each invocation uses [Codex non-interactive mode](https://developers.openai.com/codex/noninteractive) with a structured response schema, an ephemeral session, read-only sandboxing and user configuration disabled. The CLI selects its default model unless `MASTERY_INTERVIEW_MODEL` is set. Pin a supported model ID for comparable runs across CLI updates. The model configured in your personal Codex settings is ignored.

The [adapter](../codex_cli.py) supplies the interview request over standard input. Bubblewrap gives the CLI a private home and working directory, a read-only mount of the login file, network access for inference, DNS and certificate files, and any system Codex policy. The repository, learner profile and host shell stay outside. The CLI runs with shell tools, apps, plugins, web search and hooks disabled. Its diagnostics are discarded. Only validated interview actions are accepted. Code inspection and tests run through the local controller.

The limit counts CLI invocations. A run can make multiple model requests. Each run gets at most 48,000 bytes of application input and 90 seconds. The adapter accepts a final response up to 64 KiB. Codex controls token usage. A request to inspect a submission or run tests consumes a run, and one run remains reserved for assessment. The controller can cancel a running process when you pause. If authentication expires, check the login outside the app, renew it if needed and choose **Resume**. If the CLI lacks the required flags, update it. There is no fallback to an unrestricted process.

### Direct APIs

The [OpenAI Responses reference](https://developers.openai.com/api/reference/resources/responses/methods/create) and [function calling guide](https://developers.openai.com/api/docs/guides/function-calling) describe the OpenAI API adapter. The other direct adapter uses [Claude Messages](https://platform.claude.com/docs/en/build-with-claude/working-with-messages) and [client tools](https://platform.claude.com/docs/en/agents-and-tools/tool-use/overview). Set the variables in the server environment before starting. Never put keys in source or browser storage.

| Server setting | Meaning |
|---|---|
| `MASTERY_INTERVIEW_PROVIDER` | `openai`, `anthropic`, `codex` or `test` |
| `MASTERY_INTERVIEW_MODEL` | Account-accessible model supporting the adapter's tool schema. Optional with Codex CLI |
| `OPENAI_API_KEY` or `ANTHROPIC_API_KEY` | Corresponding provider credential from the server's secret store |
| `MASTERY_ANTHROPIC_VERSION` | Optional Messages API version override |
| `MASTERY_INTERVIEW_CALLS` | Maximum API requests or CLI runs per session, default 18 and configurable from 2 to 100 |

### Interview privacy and limits

Every new live session, retry and rematch needs explicit consent. Outbound messages contain assigned interview material, bounded transcripts, relevant submitted code and test evidence. No profile path, ordinary notes or weeks of submissions are sent. Provider retention and charges apply. Direct API requests are capped at 48,000 encoded body bytes and 1,600 output tokens. A reserved call funds an independent assessment. Use account-level controls for monetary limits.

The two roles share one record. After a fixed opening pair, the live model presents questions within the assigned scope and can inspect a submitted snapshot or ask to rerun its approved tests. No tool accepts arbitrary commands, filenames, model-written source or extra tests. Pausing invalidates late responses. A sent request can still be charged. Resume retries a pending interview prompt or evaluation. Finish locally preserves the record when a service is unavailable. If the server restarts during a request, cancel the pending turn before resuming.

### Defending your answer

**Send answer** keeps you with the current interviewer for follow-up questions, including on the opening pair. Ada might ask you to prove a claim or trace a counterexample. Lin can challenge the exact code you submitted or ask where an observed test failure begins. You can keep running tests on scratch edits. Your original submission, hint status and benchmark time are fixed when you send the main answer.

Live interviewers ask at least one follow-up at Technical, two at Advanced and three at Elite while time and requests permit. After that, they can keep probing, press on a correction or close the discussion with a specific observation. Each live follow-up or closing comment costs one Codex run or API request. Generating the next problem can use another request. The clock pauses during provider calls. Local rehearsal uses two, three or four scripted follow-ups respectively and cannot judge the quality of your explanation.

**Move on** passes on the current follow-up. When you have entered a reply, **Send and move on** records it before leaving the problem. The report separates unanswered follow-ups from unanswered main questions. The transcript records each answer and its timing. The independent evaluator sees your original answer and subsequent revisions. **Retry** repeats the original prompts and follow-ups, while **Rematch** challenges your answers on changed problems.

### Asking the interviewer

Choose **Ask Ada** or **Ask Lin** and **Send question** to check an assumption, ask for a rephrasing or follow up on the last reply. This works on opening benchmarks, follow-ups, coding tasks and retries. Each exchange stays on the same problem. **Back to answer**, Escape or Alt+A returns to your saved answer. The question, answer and code have separate local drafts.

Each live clarification uses one Codex run or API request. The last request stays available for assessment. While you wait, the interview clock pauses. The interviewer receives your question, the problem, earlier exchanges and relevant context from the previous answer. Your unfinished answer and unsubmitted code stay local. The only action available on this turn is a text reply. If a request fails or you cancel it, **Resume** restores your question draft so you can decide whether to send it again. Local rehearsal uses scripted notes and excerpts from the problem statement.

Clarifications appear in replay and export. They establish shared assumptions for subsequent questions and evaluation. Asking leaves the answer, submitted code, hint status and benchmark intact. Use **Request hint** for solution guidance where available.

Ctrl+Enter sends the message in the active box. Alt+E focuses the editor, where Ctrl+Enter checks code and Ctrl+Shift+Enter runs a custom example. Shift+Tab leaves the editor. Use **Submit code** before handing a contract back to the panel.

The evaluator sees a separate evidence view and a fixed rubric. A disputed assessment suppresses its scheduling signal. Passing the same coding task independently later retires the revision suggestion. If a large interview requires excerpts to fit a request, the report discloses the shortened assessment view and preserves the full local transcript. The test provider labels language judgments unassessed. No result predicts a particular employer's hiring decision.

## Verification

Run `python3 -B -m unittest discover -s tests -v`. Use `node tests/traces.cjs` to check every closed-step combination through step 12, descriptor aliases and every sequence of five supported MESI operations under all three layouts. The original three Chromium journeys are documented in the README. Run `SM_ALL_LECTURES=1 node tests/platform.cjs` with Playwright and Chromium available for the new browser journey. All harnesses use temporary learner directories. The HTTP tests mock both API providers. The Codex tests use synthetic processes and check isolation options, cancellation, input limits and allowed actions. Automated tests use no live model credit.
