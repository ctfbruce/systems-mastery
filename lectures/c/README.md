# Think in C · The lecture bench

Where is the first write you would regret if the **next** byte turned out to be wrong? Follow that question from a stadium counter to a concurrent event processor. See the [syllabus](../../syllabi/c.md), [first month](../../first-month.md) and [independent labs](../../labs/c.md). One lecture can occupy several sessions. Stop at a prediction and give the machine a chance to disagree with you.

## How to use a lecture

1. Use the [guided path](http://127.0.0.1:8731/#steps/c) for short runnable exercises. Open the [lectures in the app](http://127.0.0.1:8731/#library) to follow the embedded links directly into the editor. Each chapter builds toward a separate implementation. Draw the objects and mark what may change on failure.
2. Build the smallest useful part. Check it against a tiny example you can solve by hand. Keep the first failing input. The **bench** names the precise interface tested here. Leave out `main` when using that check.
3. Read the code again as a maintainer. Can a function do one less job? Change one rule and check how many places you touch. Open one hint at a time. If you read the solution, close it and rebuild independently the next day.
4. Keep prediction, implementation, diagnosis and unaided transfer as separate results. Try the **return** from a blank file after a week, then again with a changed constraint. Start the **surprise** clock only when ready. Explain a wrong answer before going faster.

From this directory, run these commands on Linux with Python 3.10+ and GCC or Clang.

```sh
python3 verify.py C103 --mine /path/to/my_parser.c
python3 verify.py C103
python3 verify.py --cc clang
```

The first command substitutes your own source for the worked answer. The second extracts the C code directly from the lecture. The last checks every available lecture. The [checker](verify.py) compiles one test file at a time with assertions and strict warnings, then runs it in a temporary directory. **Only run code you trust.** These are local compiler calls with your permissions. A temporary working directory provides no isolation. No progress is saved. The checks cover the named bench, leaving larger builds, timing experiments and explanations for your own evidence.

Assume Linux, eight-bit bytes, ASCII-compatible text and available fixed-width integer types. The language baseline is C17. Links to [WG14 N1570](https://www.open-std.org/jtc1/sc22/wg14/www/docs/n1570.pdf) use the freely available C11 draft for clauses shared with C17. POSIX interfaces are called out separately.

## Lectures

| Topic | Bring | What to keep |
|---|---|---|
| [C101 · Admission control in C](C101.md) | Begin here | Capacity policy and independent ledger |
| [C102 · Byte buffers, bounds and empty fields](C102.md) | C101 | Binary-safe field splitter |
| [C103 · Pointers and updates that can fail](C103.md) | C102 | A decimal parser that preserves both outputs on error |
| [C104 · Decode a nine-byte event](C104.md) | C103 | Portable wire codec and independent fixtures |
| [C105 · C strings and bounded byte ranges](C105.md) | C103 | Failure-preserving text builder |
| [C106 · Check buffer sizes before arithmetic wraps](C106.md) | C104 | Checked image geometry |
| [C107 · Ownership across allocation and resize](C107.md) | C106 | Growable archive with allocation failure tests |
| [C108 · Rectangular arrays and tables of pointers](C108.md) | C107 | Ragged rows and partial cleanup |
| [C109 · Decode unaligned records and compact a trace buffer](C109.md) | C107 | Object model audit and bounded deletion |
| [C110 · Specify decoder errors and preserve output on failure](C110.md) | C104 | Failure priority and an explicit API |
| [C111 · Trace a decoder fault from the linker to a GDB watchpoint](C111.md) | C104 | Broken build, debugger trace and repair |
| [C112 · Find the first incorrect state transition](C112.md) | C107, C110, C111 | Independent ledger comparison |
| [C113 · Detect truncated records and report stream errors](C113.md) | C104, C105 | Exact record reader and CLI |
| [C114 · Preserve lookup paths after hash table deletion](C114.md) | C108, C112 | Bounded hash probes and scheduling |
| [C115 · Design a callback API for ordered event traversal](C115.md) | C110, C111 | Reentrant traversal and sorting |
| [C116 · Resume a partial write without duplicating bytes](C116.md) | C113, C112 | POSIX retries and pressure control |
| [C117 · Threads, shared state and queue shutdown](C117.md) | C107, C111 | Draining queue with explicit close |
| [C118 · Atomic publication and safe slot reuse](C118.md) | C117, C109 | Publication and safe ring reuse |
| [C119 · Arena allocation under a fixed memory budget](C119.md) | C109, C112 | Aligned arena and rollback |
| [C120 · Ownership and binary compatibility in a C library](C120.md) | C114, C115 | Opaque library and linked clients |
| [C121 · Measuring the cost of a data layout](C121.md) | C119, C120 | Verified workload and timing plan |
| [C122 · Diagnosing duplicate output after a short write](C122.md) | C116, C120 | Inherited relay and reduced regression |
| [C123 · A bounded event processor with a verifiable shutdown](C123.md) | C118, C121, C122 | Concurrent event processor and shutdown tests |

## How far does each check go?

The chapter headings follow all 175 C skill numbers on the [map](../../skill-map.html). That's a reading route. A green program check covers **one implementation contract** per lecture. It can't grade the quality of your ownership argument, infer the timing of your machine or certify a concurrency proof.

* C101–C106 check decisions, field splitting, decimal parsing, binary decoding, string preservation and size arithmetic. C103 tries every decimal value from 0 through 65536.
* C107–C112 exercise allocation limits without large allocations, forced movement and failure, partial cleanup, deletion, error priority, field extraction and comparison of complete traces. The C111 debugging task uses a separate, intentionally broken build in a scratch copy.
* C113–C118 exercise short files, collisions, reentrant traversal, simulated writes and real POSIX threads. C117 injects an early wakeup and waits for an observable condition-variable wait before closing a capacity-one mailbox. C118 sends 4,096 ordered items through a three-slot ring.
* C119–C123 exercise alignment, allocation failure, equivalent queries, delivery state and a two-thread replay. The local C120 verifier also checks static and shared linking with `ar`. C123 checks boundary combinations and 10,000 transitions, then uses the supplied fixture to test each tail length and two cancellation schedules.

For C123, build **your own complete executables** separately. Run `python3 check_pipeline.py ./sequential` and `python3 check_pipeline.py ./threaded --seed 731` against the contract in [C123](C123.md). The [local integration checker](check_pipeline.py) compares every emitted decision and the final exit status. Use only trusted executables. It does not award editor credit or certify scheduling, bounded storage, cancellation or speed.

The checks for allocation, writes and wakeups intercept the named operations to force unusual cases. Use the interfaces and function names specified by the lesson for the bench. Implement a different design in your independent build and keep an equivalent external test. Local checker timeouts guard against hangs. They are never a speed score.
