# Can you get from a first edit to independent systems work?

**Yes, if you take the independent builds seriously.** The early C and SystemVerilog work is approachable. The later projects reach advanced material. The main weakness is the jump between finishing a partly written function and designing the whole program or circuit yourself.

Six reviewers inspected the learner tasks, source and checks. A seventh compared what each exercise assumes with the order in which the ideas are taught. The judgments below describe the work a learner can practise. We have no cohort data on how often beginners reach these outcomes or how long it takes.

## What the tracks can support

| Review | Entry and likely depth with independent practice | What a passing check can miss |
|---|---|---|
| [C programming](c.md) | A genuine first language route. Strong intermediate systems C is plausible with the chapter builds. | A supplied threaded queue hides a large part of the design. A sequential driver can accept an incorrect memory order. |
| [Algorithms](algorithms.md) | Starts well once you can pass arrays to C functions. Reaches advanced interview problems, especially dynamic programming. | Rescanning every interval passed the prefix-sum exercise. Ask for an operation count and try unfamiliar inputs. |
| [Linux and kernel internals](linux.md) | Shell work and C models provide an early entry. Strong intermediate Linux work and selected advanced kernel investigations are possible with a guest. | Choosing which boot phase failed is a small part of building a kernel and diagnosing an actual failed boot. |
| [Hardware and systems programming](hardware.md) | Begin with bits and traces. C, Linux and measurement practice support substantial performance engineering projects. | A scalar loop passed all 28 vector exercise checks. Inspect the generated instructions and demonstrate the effect. |
| [SystemVerilog](systemverilog.md) | Starts from a wire. A learner who rebuilds the designs independently can reach intermediate synchronous RTL design and introductory verification. | A countdown passed the processor’s 200 samples. Change the program and the destination registers. Advanced verification and physical timing need further work. |
| [Optional CPU course](cpu.md) | Start alongside the circuits and aim for level 13 first. Later levels reach advanced architecture and systems integration. | A successful boot with a supplied processor cannot validate an earlier core. Some checks need external tools and artifacts. |

## How the route changed

Open the [skill tree](http://127.0.0.1:8731/#path). It lays out 318 individual lessons across 128 lectures and seven early kernel models. Each circle opens theory and a graded exercise together. The numbers give a suggested order across disciplines. Select a number and choose **Show route here** to trace the prerequisites. For example, [L137](http://127.0.0.1:8731/#path/to-L137) brings together interval sorting from Algorithms and the C event processor.

- **Teach the syntax before the exercise needs it.** Use branches for a syscall dispatcher. Share a file offset after arrays. Try shell arguments before asking for a report on a real machine. Introduce pointers before writing the scan, and masks before coding Unix permission checks.
- **Bring the same prediction back under harder conditions.** Trace a descriptor offset in K102, then check it on a real file in L106. Predict a schedule in K103 and compare it with actual runnable delay in L117. Reuse a C queue trace to test simultaneous input and output in S108.
- **Separate coverage from mastery.** A mini-project can advance the core route. Review the corresponding chapter check, the independent goal and the questions at difficult transitions. The open-ended questions provide practice. They award no automatic evidence. Kernel models and CPU results stay separate from Linux credit.
- **Keep a route open for specialists.** A student concentrating on RTL can open [S101](http://127.0.0.1:8731/#steps/step-s101-1) directly. The main order is a recommendation. A machine without the companion checkout can use the entire core route.

The individual reviews document the state found during the audit. The tree now corrects the ordering issues, includes 43 targeted practice prompts, and links back to the earlier models. The CPU editor also exposes the companion material and interspersed level 40 checks flagged during review. The underlying assessment gaps above still matter.

## What would establish independence?

After a week, give the learner a different input format, timing constraint or machine. Start with a blank file and withhold the solution. Ask them to reproduce a failure, write a test that catches it, fix it and defend the result. Keep the code, measurements and rejected alternatives. For a service, first establish that every request received the right reply and that queues stayed bounded. A lower latency number is easy to obtain by losing the slowest requests.

For a future learner study, record where people first need the solution, which exercises they abandon, and how they perform on the changed task. Compare those results across the transition from C pointers to ownership, from queue models to threads, and from supplied processor logic to an independent decoder. Those are the places to add or remove support first.
