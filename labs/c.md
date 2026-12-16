# C fluency from a blank file

> Supplementary lab notes for the [full syllabus](../syllabi/c.md). Two-digit labels and time estimates apply to this practice collection. Use the three-digit topics in the [skill map](../skill-map.html) for the current route.

Can you write a small program twice? The first time a compiler, a manual and some hints help you along. A week later someone changes the input format and hands you an empty editor. That second program tells you what stuck.

The running project is a live event feed. A device sends messages that add or remove units from numbered channels. You start by updating one counter. Eventually you will decode a binary stream, transfer events between threads and explain an occasional slow response down to the source line. Short independent problems keep you from becoming fluent in just this one project.

## How to train


Use C17 on Linux. Learn portable C first and label Linux and POSIX interfaces when you use them. During practice, use manuals, a debugger, a compiler and examples. The planned assessment packets will include a specification, examples, test inputs and an expected result or a measurement rubric. No AI service is needed.

1. **Predict.** Trace a tiny example on paper. Answer one question about its output and one about what could go wrong.
2. **Build.** Start each new component in an empty file. Write a failing example, make it pass, then handle the boundaries. Keep working components for later units.
3. **Get unstuck.** Ask for a smaller input, then a diagram of the state, then pseudocode. If you study the solution, close it and rebuild the smallest interesting part.
4. **Return.** A supported pass unlocks further practice. For an independent pass, solve the changed problem unaided and explain a boundary case. Revisit it in another context several weeks later. A failed return schedules the named repair drill.

## C01 · First programs and integers

**10 hours · No prerequisites.** Start with the terminal, files, `main`, standard output and exit status. Learn to read the first compiler diagnostic. Trace expressions, integer division, signedness, loops, branches and function calls.

Start with one line of output. The first line tells the compiler where to find the declaration of `printf`. Execution begins in `main`. The `%d` gives the number a place in the text and `\n` ends the line. Change the initial value and predict the result.

```c
#include <stdio.h>

int main(void) {
    int seats_taken = 0;
    printf("Occupied seats = %d\n", seats_taken);
    return 0;
}
```

**Build.** Print a scoreboard. Then write a function that accepts a change to a counter only when the result stays between 0 and 100. Starting at zero, the changes +70, +40, −20 must leave 50 and one rejection. Inputs are integers between −100 and 100. Rejecting a change leaves the old state intact. Write the calls directly in `main` for now. Try a loop that applies +30 five times.

```sh
cc -std=c17 -Wall -Wextra -Wpedantic -g score.c -o score
./score
```

For day 3, use this input loop inside `main`. The exercise supplies only valid integers from −100 to 100. One successful conversion gives `scanf` a return value of 1. The expression `&change` tells it where to put the number. C03 will let you write a function with the same kind of output parameter.

```c
int change;
while (scanf("%d", &change) == 1) {
    /* Apply your decision and print the updated scoreboard here. */
}
```

Try `printf '70 40 -20\n' | ./score` in the terminal. To test empty input use `./score </dev/null`. Print the final totals once after the loop so you can inspect them even when no changes arrived.

**Pass.** Check both exact limits, empty input and consecutive rejections. Compile without warnings. Explain each iteration aloud before running a new example.

**Return.** Count seats on a bus with a variable capacity. If the count drifts, draw a three-column ledger of old value, proposed change and accepted value.

## C02 · Arrays, text and lengths

**11 hours · After C01.** Separate allocated capacity, meaningful length and the terminating zero in a C string. Practice indexing, nested loops, character classification and bounded output.

**Build.** Turn a line such as `A,07,120` into a list of field offsets and lengths using fixed arrays. This example gives `(0,1) (2,2) (5,3)`. Preserve empty fields. Then write a second program that counts byte frequencies in a file, including zero bytes.

**Pass.** Handle a leading comma, a trailing comma, consecutive commas and a line that exactly fills the input buffer. Reject excess fields before writing outside the array. Match individual histogram bins on known files and check the sum against the number of bytes read.

**Return.** Split a tab-separated line without modifying it. If a trailing field disappears, mark every boundary between characters, including the one after the last byte.

## C03 · Pointers and output parameters

**14 hours · After C02.** Learn addresses, dereferencing, pointer arithmetic within an array, object lifetime, `const`, pass-by-value and how a function gives its caller both a status and a value.

**Build.** Parse a channel number from an explicit byte range. The worked progression below defines the contract. Reuse the parser to read the numeric fields from C02.

**Pass.** A failed parse preserves the caller's previous output. A successful parse reads exactly the requested bytes. Draw the caller's object and the callee's local variables, then point to the write that changes the caller's value.

**Return.** Parse a hexadecimal field with a caller-supplied limit. If a pointer assignment changes the wrong object, first write two tiny functions that replace a local copy and update a caller's integer respectively.

### A practice ladder for C03

Start by converting one ASCII digit. Next accumulate three known digits. Add an explicit length, detect invalid input, and finally handle large numbers. Each rung has a small test before the next rule appears.

```c
bool parse_u16(const unsigned char *bytes, size_t n, uint16_t *out);
```

For this exercise, `out` points to a writable object. The input holds at least `n` readable bytes. Accept one or more decimal digits, including leading zeros, with a value from 0 through 65535. Reject signs, whitespace and zero bytes inside the range. Never inspect a byte after it. Set the output only on success. Begin each test with the output set to 91.

| Input bytes | Length | Result | Output |
|---|---:|---|---:|
| Empty | 0 | Failure | 91 |
| `0042` | 4 | Success | 42 |
| `123X` | 3 | Success | 123 |
| `123X` | 4 | Failure | 91 |
| `65535` | 5 | Success | 65535 |
| `65536` | 5 | Failure | 91 |
| A digit, a zero byte, a digit | 3 | Failure | 91 |

**First hint.** Cover the last digit of 65536. What is the largest final digit you may append to the prefix?

**Second hint.** Compare the current value with the quotient of the limit divided by ten. When they match, the remainder decides which digits fit.

**Repair.** If a long run of nines sneaks through, trace the value just before each multiplication. If `123X` leaves 123 in the output on failure, mark every place where your function writes through `out`. Try again on a fresh input.

**Independent return.** A week later, tackle the hexadecimal version from the specification alone. A later interview drill gives you a decimal length followed by a binary payload. Return a view into the payload only when the entire record is present.

## C04 · Structs and wire bytes

**13 hours · After C03.** Study structure fields, alignment, padding, fixed-width integers, masks, shifts and byte order. Separate an in-memory value from its serialized representation.

**Build.** Write an encoder and decoder for this nine-byte record. Multi-byte fields use little-endian order. Kind 1 adds units and kind 2 removes them.

```text
Offset       0    1    2    3      4    5       6       7    8
Field       [    sequence     ]  [ channel ]  [kind]  [ units  ]
Example       04   03   02   01    01   00      01      00   01
```

**Pass.** Decode the example as sequence 16909060, channel 1, add 256. Compare output with independently prepared bytes. Reject truncated records and unknown kinds. Repeat with the first byte at an odd address.

**Return.** Convert a big-endian record with reordered fields. If a round trip passes but a fixture fails, check one field against its expected bytes in isolation.

## C05 · Heap ownership

**17 hours · After C04.** Learn storage duration, allocation failure, checked size calculations, resizing, ownership transfer, borrowed views and cleanup after partial initialization.

**Build.** Store decoded events in a growable array. Implement initialization, append, lookup, clear and destruction. Write an ownership table for each operation. Give the caller a precise rule for how long a pointer returned by lookup remains usable.

**Pass.** Force each allocation in turn to fail. Verify that previous records survive a failed append and every acquired allocation is released exactly once. Check growth near a size limit using a small artificial cap. Run memory diagnostics on successful and failed paths.

**Return.** Build a growable collection of individually owned strings. If cleanup fails, draw the owners after each successful allocation and unwind the drawing in reverse.

## C06 · The object model and arithmetic

**16 hours · After C05.** Study conversions, integer promotions, signed and unsigned arithmetic, shift widths, aliasing, alignment and object lifetime. Distinguish a compiler-dependent observation from a language guarantee.

**Build.** Write checked addition, multiplication and range validation for an event archive. Audit every size and offset in C04–05. Explain the type and permitted range of each intermediate expression.

**Pass.** Match an independent wide-arithmetic oracle on boundary inputs. Compare GCC and Clang at two optimization levels. Explain why agreement between builds alone cannot certify defined behaviour.

**Return.** Validate a rectangular image with dimensions, row stride and a buffer length. If an extreme input slips through, solve the corresponding four-bit arithmetic problem by hand.

## C07 · Debugging and tests

**18 hours · After C06.** Read stack traces, use GDB breakpoints and watchpoints, separate causes from symptoms, and combine assertions, sanitizers, randomized testing and small reproducible inputs.

**Build.** Write a seeded event generator and a simple reference ledger. Compare every state transition with a second implementation. Investigate supplied faulty versions with a stale pointer, a mistaken length and a lost final event.

**Pass.** Reduce each failure to a reproducible input. Identify the first divergent operation, explain the cause, and retain a regression test that catches the original defect.

**Return.** Debug an unfamiliar queue whose final count is correct but order is wrong. If you start guessing, pause after the first two operations and compare full states.

## C08 · Translation units and libraries

**20 hours · After C07.** Follow preprocessing, compilation, assembly and linking. Learn declarations, linkage, headers, opaque types, function pointers, ABI boundaries, symbol inspection and incremental builds.

**Build.** Package the decoder and archive as a library. Give independent clients a streaming callback and a batch interface. Build static and shared variants. Follow one public function from source to an exported symbol and its caller's assembly.

**Pass.** Compile a separate client with the public header alone. Compare both library variants on identical input. A clean build and an incremental rebuild after a header change must agree. Document error ownership and callback lifetimes.

**Return.** Replace the backing store without editing either client. If the change leaks into callers, draw the boundary between public declarations and private representation.

## C09 · Systems I/O

**18 hours · After C08.** Move to POSIX descriptors, reads and writes, error reporting, blocking and nonblocking operation, interrupted calls, end of input and cleanup.

**Build.** Stream C04 records through a pipe to a consumer. Implement a decoder that retains incomplete records across reads. Use a scripted I/O adapter to force short transfers and temporary unavailability deterministically.

**Pass.** Split each record at every byte boundary and combine several in one read. Preserve order, emit every complete record exactly once and distinguish clean shutdown from a truncated tail. Show how progress resumes after a stalled writer.

**Return.** Handle a length-prefixed stream. On duplicate output, trace consumed bytes and pending bytes separately for a two-record input.

## C10 · Measurement and optimization

**22 hours · After C09.** Study data layout, locality, compiler optimization, vectorization, measurement overhead and variation between runs.

**Build.** Compute per-channel totals over a large archive. Compare an array of structures with separate field arrays. Predict the bytes each version needs, inspect generated assembly and measure processing with and without layout conversion.

**Pass.** Match the C07 oracle. Report repeated timings at three input sizes, the median and spread, compiler flags and the break-even point if one exists. A well-explained slowdown is a valid finding.

**Return.** Change the query to consume every field. If the result surprises you, isolate conversion cost and verify that both loops contribute to observable output.

## C11 · Threads and atomics

**24 hours · After C09.** Learn POSIX threads, mutexes, condition variables, data races, C atomics, release and acquire operations, and cache-line contention.

**Build.** Connect one producer to one consumer through a bounded queue. Start with a mutex and condition variables. Then implement a separate single-producer, single-consumer ring. Draw the event publication and slot reuse paths.

**Pass.** Test tiny capacities, repeated wraparound, delayed peers and termination while full or empty. Verify exact ordering and payloads. Explain both synchronization directions. Stress tests alone cannot establish that every permitted interleaving is correct.

**Return.** Add batched reads. If an event is overwritten, draw a two-slot trace and mark the earliest safe reuse of each slot.

## C12 · Event processor

**28 hours · After C10 and C11.** Combine ownership, library boundaries, stream handling, concurrency and performance under one specification.

**Build.** Replay a deterministic feed of C04 records over a pipe into a bounded two-thread pipeline. Channels 0–63 start at zero. Apply updates in arrival order. Reject unknown channels, invalid kinds and updates that would take a balance outside 0–65535. Count each rejected event once. Report a truncated tail separately. Emit final balances and rejection counts. Allocate all processing buffers before the timed phase.

**Pass.** Match a sequential oracle on unseen feeds, including stalls and a burst near shutdown. Measure sustained throughput and the 99th percentile of per-event latency from scheduled arrival to completed update. Compare batch sizes at the same offered rate. Explain the trade-off and defend one design decision in five minutes.

**Return.** Rebuild one component during a timed interview. Then change one requirement, such as adding a second producer. Identify the first invalid assumption before revising the design. If stuck, reduce the failure to a single component and rerun its earlier drill.

## What carries into the other tracks

| After | Take this skill with you |
|---|---|
| C02–03 | Implement algorithmic problems with explicit input lengths. State the loop invariant and test an empty range. |
| C04–06 | Decode hardware records, reason about integer widths and explain a memory layout on paper. |
| C07–09 | Use the debugger, build a Linux userspace probe and trace one pipe transfer into the kernel. |
| C10–12 | Reuse the benchmark and event stream for hardware, HPC and low-latency investigations. Keep every correctness check when changing the performance objective. |
