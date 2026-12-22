# Think in C

A queue has room for one more task. Two tasks must enter together. If the kernel rejects the request, which values should change? You will return to the same question with a half-written message, a failed allocation and two threads competing for space.

Start in [Guided steps](http://127.0.0.1:8731/#steps/c). Your first C17 program already runs. Change one number to record three ready tasks, handle a stream of requests, then build a system call dispatcher. Each unit starts with a small edit and finishes with a project. When you can explain the rule, choose **Start from scratch** to try it with a blank editor.

The [kernel labs](http://127.0.0.1:8731/#steps/kernel) fit between the first six C units. Each uses an ordinary C program to make one kernel decision visible. You can change a rule, break a test and fix it without changing the running kernel.

| After | Build | Question to test |
|---|---|---|
| C101 · Conditions | A syscall dispatcher | Which error takes precedence if the call number and the priority are both invalid? |
| C102 · Arrays | A descriptor table | When two handles share a file, which byte comes next? |
| C103 · Pointers | A four-task scheduler | Who runs after the current task falls asleep? |
| C104 · Bits | A frame allocator and a page-table walker | Can a buffer cross a boundary or land on a protected page? |
| C105 · Bytes | An interrupt handler | Which events survive a busy handler? |
| C106 · Integers | A segment loader | Can a malformed range change the destination? |

The lectures and the stadium exercises are another way to practise the same C skills. Work one bullet at a time. Draw the objects, name the owner of each one, predict the first write, then run your code. Manuals and a debugger are welcome during practice. On the return visit, close the previous solution and try the changed problem unaided.

Make two passes over every challenge. First make it work. Then read it as the person who will have to change it next year. Remove a special case, improve a name, narrow a lifetime or simplify a caller. Keep the old tests and explain what became easier to reason about. A shorter function that hides the important rule can lose this comparison.

## C101 · A stadium in one file

**Requires** none

**Goal** Turn a rule into a small program whose decisions you can predict line by line.

- **First executable** — Save `score.c` with `main` and one print. Compile with `cc -std=c17 -Wall -Wextra -Wpedantic -g score.c -o score` and run `./score`. → See `Occupied seats = 0` and a successful exit.
- **Reading a diagnostic** — Remove one closing parenthesis, find the first complaint and repair the expression. → Rebuild without warnings and explain which file the compiler read.
- **Names and assignment** — Starting at zero, compute a proposed count separately from the accepted count. → An arrival of 70 gives two values you can point to before committing the change.
- **Branching on a rule** — Accept whole groups only when the new count stays within 0–100. → Changes +70, +40, −20 give 70, 70, 50 and one rejection.
- **Integer expressions** — Arrange the remaining seats in rows of eight using division and remainder. → With 50 free seats, report six complete rows and two spare seats.
- **Functions by value** — Extract a yes/no function with arguments for count, change and capacity, each within ±100. → Exactly filling or emptying succeeds. A request for one more fails. Zero is legal.
- **Short-circuit evaluation** — Compute seats per open gate only if at least one gate is open. Compare a guarded expression with a nested branch. → Zero gates take the fallback without evaluating a division. Test the other arm as well.
- **Loops and termination** — Use a provided integer reader for changes until input ends. Keep the rejection tally in the caller. → Empty input leaves both counts zero. Two rejections in a row leave attendance unchanged.

**Challenge** Rebuild the scoreboard for any capacity from 1 to 100. Check each decision against a handwritten trace. The rule should appear in one place and the function deciding it should print nothing.

**Return** Run a ferry with separate passenger and bicycle limits. If either limit fails, both counts must stay unchanged.

## C102 · Arrays, text and bytes

**Requires** C101

**Goal** Choose the right stopping rule for every loop over memory.

- **Zero-based indexing** — Draw the eight bytes of `A,07,120` with indices above them. → The first comma is at 1 and the last digit at 7.
- **Length versus capacity** — Store the line in a larger character array. Compare its byte count, string length and available capacity. → Explain where the ninth byte goes when you store it as a C string.
- **Half-open ranges** — Record field starts and lengths in parallel arrays. → The sample gives `(0,1) (2,2) (5,3)` and the input survives unchanged.
- **Empty fields** — Split `,A,,B,` without skipping repeated delimiters. → Find five fields. The last begins at offset 6 and has length zero.
- **Bounds before writes** — Permit exactly four output fields. Reject a fifth before storing its offset. → Four fields fit. A guarded extra array element keeps its initial value.
- **Bytes versus end of input** — Read standard input with `getchar` into an `int`. Count the 256 byte values on this machine. → The hex bytes `00 ff 41 ff` give two counts for 255 and one each for 0 and 65.
- **Finding a bad test** — Exchange the histogram bins for 65 and 255. → The total still passes. An independent per-bin check catches the mistake.

**Challenge** Print the start and length of every field in a bounded line, including a final empty field. Treat an empty line as one empty field. Reject an overlong line explicitly and leave the next line readable.

**Return** Split tab-delimited binary records that can contain zero bytes. A field containing a single zero must have length one.

## C103 · Pointers and contracts

**Requires** C102

**Goal** Explain which object a function may read or change and how the caller learns what happened.

- **Values and addresses** — Pass `n` to one function and `&n` to another. Increment the first function's local argument and the second function's `*p`. → Starting with 7, the caller observes 7 after the first call and 8 after the second.
- **Pointer arithmetic** — Walk the same array using indices and a pointer with an end marker. → Both visit the same addresses in order and neither reads the end marker.
- **Array parameters** — Move a sum loop into a function taking a pointer and a `size_t` count. → Sum a two-element prefix of a longer array. Explain why the function needs the count.
- **Read-only input** — Give a search function a `const` byte pointer. Return a pointer to the first match or `NULL`. → Find an embedded zero and handle an absent byte without dereferencing the result.
- **An explicit slice** — Parse three decimal digits from the first three bytes of `123X`. → Return 123 without inspecting the fourth byte or expecting a string terminator.
- **Bounded accumulation** — Before appending a digit, compare the prefix and digit with the quotient and remainder of 65535 divided by ten. → Accept 65535 and a thousand leading zeros. Reject 65536.
- **One final write** — Return success separately from a `uint16_t` output. Compute in a local variable. → With output initially 91, empty input, `-1` and four bytes of `123X` all leave 91 untouched.
- **Lifetime of a view** — Return a field inside a caller-owned line. Draw how long the result is usable. → Explain why returning an address inside a local scratch array would break the contract.

**Challenge** Parse two numeric fields from `A,07,120`. On malformed input, report the first failing field and leave both numeric outputs unchanged. Try a valid first field and a bad last digit.

**Return** Write the same parser for hexadecimal with a caller-supplied maximum. Handle the case where even one digit exceeds the limit.

## C104 · Structs, bits and a wire format

**Requires** C103

**Goal** Design a readable in-memory event and a precise representation for sending it elsewhere.

- **Grouping related facts** — Replace parallel field arrays with an array of structures containing offset and length. → Sorting or moving one entry keeps its pair together.
- **Named alternatives** — Define an event with sequence, channel, kind and units. Use named constants for add and remove. → A reader can construct a removal with designated initializers and no unexplained numeric operation code.
- **Tags and variants** — Describe a third control message with a different payload using an enum tag and a union. Dispatch with a `switch` and an explicit unknown case. → Read only the member selected by a validated tag. Keep this extension separate from the original two-kind wire format.
- **Field layout** — Compare `sizeof` and `offsetof` with the wire offsets 0, 4, 6 and 7. → Label every field and any padding on your machine.
- **Masks and shifts** — Pack a three-bit priority and five-bit channel into a separate practice byte. → All 256 byte values unpack and repack exactly. Reject priority 8.
- **Little-endian integers** — Assemble four bytes using unsigned 32-bit operands before shifting on the target. → `04 03 02 01` gives 16909060. `00 00 00 80` gives 2147483648.
- **Decoding from bytes** — Read a nine-byte record with unsigned fields of 4, 2, 1 and 2 bytes. → `04 03 02 01 01 00 01 00 01` means sequence 16909060, channel 1, add 256. Starting one byte later in memory also works.
- **Validation before publication** — Accept kind 1 for add and 2 for remove. Decode into a temporary event. → Lengths 0–8 and unknown kinds preserve the caller's previous event.
- **Independent fixtures** — Write the reverse encoder. Compare it with a hand-authored removal record. → A swapped byte order fails even if your own decoder makes the same mistake.

**Challenge** Translate a text event into exactly nine bytes and back. Show the predicted bytes before execution. Keep text parsing, validation and encoding independently callable.

**Return** Read a second format with reordered fields and big-endian integers. Both decoders must produce the same logical event for equivalent messages.

## C105 · Strings and byte ranges

**Requires** C103

**Goal** Know which library functions you can call just by looking at the caller’s contract.

- **Text or bytes** — Compare the three-byte sequence A, zero, B using a length-aware routine and as a valid string starting at A. → Explain why the same storage describes a string of length one and a buffer of length three.
- **Find the terminator** — Use `memchr` to check whether a buffer contains a terminator before passing it to a string routine. → Test an empty buffer, zero at the very last byte and a full buffer with no terminator.
- **Searching** — Compare `strchr` and `memchr` when looking for B after an embedded zero. → Only the search across the entire byte range finds B.
- **Comparing** — Order two bounded names lexicographically by common prefix and length. → Equal prefixes of different lengths remain distinct. Compare only the sign of the library result.
- **Character classes** — Write a word counter with `isspace` in the C locale. → Distinguish an input byte converted through unsigned char from the separate EOF return. Exercise tabs, 0xff and final input without a newline.
- **Overlap** — Remove a repeated slash from an editable path with `memmove`. → Move the terminator as well as the suffix. Mark the two ranges that make `memcpy` unsuitable here.
- **Bounded formatting** — Construct a report label with `snprintf`. → Distinguish a negative return from truncation. Try zero capacity, room for exactly the characters and room for the terminator too.
- **Readonly storage** — Compare a pointer to a literal, a mutable array initialised from it and a borrowed substring. → Explain which bytes can be edited and whether a borrowed slice is terminated without attempting an invalid write.

**Challenge** Implement a fixed-capacity text builder with append, clear and length. Preserve the old string after any failed append. State the policy for embedded zeros and self-append. Check exact fit, repeated appends and a canary byte after the destination.

**Return** Adapt the builder for binary payloads. Identify every old test that accidentally stopped at a zero byte and replace it with an explicit length check.

## C106 · Integer reasoning

**Requires** C104

**Goal** Predict the type and range of every intermediate expression before trusting its result.

- **Promotions** — Subtract two small unsigned byte values and predict the result type on the lab machine. → Explain how 1 minus 2 can produce −1 before assignment to a byte.
- **Mixed signs** — Diagnose a negative search result compared with an unsigned length. → A failed search goes down the error path before any conversion to an index.
- **Narrowing** — Convert a wide channel number to 16 bits only after checking it. → 65535 survives. 65536 cannot quietly become channel zero.
- **Overflow boundaries** — Write checked addition and multiplication for `size_t`. → Test zero, one, `SIZE_MAX` and the last product that fits for element size nine.
- **Subranges** — Validate an offset and length without first adding them together. → A zero-length slice at the end succeeds. An offset past the end fails even for length zero.
- **Signed limits** — Compute the magnitude of a signed integer in an unsigned result. → Cover `INT_MIN` without first negating that value in its signed type.
- **Floating-point choices** — Compare repeated addition of fractional prices with integer ticks. → Ten ticks of one tenth total exactly ten ticks. Record what a high-precision print reveals about the floating-point version.

**Challenge** Validate a rectangular image described by width, height, bytes per pixel, stride and buffer length. Compare against hand-drawn small layouts. Reject an overflowing final row before forming any address.

**Return** Average two unsigned counters with downward rounding. Match a wider reference on boundary pairs, including two maximum values.

## C107 · Owning heap memory

**Requires** C106

**Goal** Make ownership visible enough that a reader can predict every allocation and release.

- **Storage duration** — Draw a local vector descriptor, its heap allocation and a borrowed element pointer. → Mark which object survives a function return and who eventually releases it.
- **An empty object** — Represent a new vector with zero length, zero capacity and a null data pointer. → Clearing and destroying an empty vector are valid operations.
- **Allocation size** — Compute space using `sizeof *data` and guard multiplication before allocating. → An excessive count fails without calling the allocator.
- **Growth and failure** — Grow capacity geometrically with checked arithmetic. Assign the result of a nonzero-size `realloc` to a temporary first. → A forced failure leaves the original pointer, length, capacity and old contents intact.
- **Borrowing rules** — Write a lookup that lends an element pointer. Save indices across growth and look up again afterwards. → A test allocator that moves every block preserves previously inserted values.
- **Copy versus transfer** — Implement a deep copy and an ownership transfer that empties the source. → Changing a copy leaves the original alone. Both objects can be destroyed after a transfer.
- **Partial construction** — Build a list of separately owned labels. Release earlier labels when a later allocation fails. → Force failure at each allocation and reconcile every acquired block with exactly one release.

**Challenge** Write a growable event archive. Append 1,000 events, clear it, reuse the capacity and destroy it. A fixed-array reference agrees at every step, including a failed growth followed by a successful retry.

**Return** Add an operation that appends a copy of an existing element by index even when growth moves the allocation.

## C108 · Pointers to pointers and arrays

**Requires** C107

**Goal** Choose a memory layout you can draw and a declaration that describes it exactly.

- **Read a declaration** — Distinguish an array of four pointers from a pointer to an array of four integers. → Predict the result type of one dereference and the byte distance to the next element in each layout.
- **Matrix indexing** — Pass a rectangular array to a function with the correct row type. → Access element [1][2] of a two-by-four table. Show why an `int **` parameter would describe a different object.
- **Pitch and subviews** — Represent a flat image by a pointer, width, height and row stride. → A crop of a padded image edits its parent at the intended offsets and leaves padding intact.
- **Changing the caller's pointer** — Write a constructor that allocates one object and updates its caller through a pointer to a pointer. → On allocation failure the caller keeps the original value. On success exactly one owner must release the result.
- **Ragged rows** — Give each row a separate length and allocation. → Release a partial matrix if the third allocation fails. Empty rows must survive construction and destruction.
- **Indirection as an index** — Sort a table of pointers to records while keeping the backing array still. → Index order changes and record addresses stay fixed. Explain when moving the backing array invalidates the index.
- **Const at each level** — Compare a pointer to constant data with a constant pointer and a read-only table of read-only strings. → State which assignments each declaration permits and why assigning a pointer-to-pointer to an incompatible type is unsafe.

**Challenge** Build a table of variable-length measurements with a dense and a ragged representation. Print identical row totals, verify the two cleanup paths under injected failure and count allocations and unused bytes.

**Return** Hand a caller a zero-copy view of every second row. Show how a resize affects the view and offer an alternative lifetime contract.

## C109 · The C object model

**Requires** C107

**Goal** Separate guarantees of C17 from assumptions about a compiler, processor or file format.

- **A portability ledger** — Record byte width, standard integer sizes and required exact-width types. → Use `_Static_assert` for the codec's eight-bit-byte requirement and explain how a mismatch is reported.
- **Alignment** — Lay out a byte header followed by a naturally aligned integer. → Compute padding using `_Alignof` and verify both an aligned start and an odd offset without performing an invalid load.
- **Object representation** — Inspect a local integer through unsigned bytes and reconstruct a same-type copy with `memcpy`. → The copy compares equal and your wire encoder still defines its own byte order.
- **Effective type and aliasing** — Review a cast that treats a packet as a structure. Rewrite it with explicit decoding. → Identify which assumptions about alignment, type and padding the rewrite removes.
- **Overlapping storage** — Delete a range from the middle of an array with `memmove`. → Prefix and suffix survive pulls of zero, one and all remaining elements.
- **Sequencing** — Rewrite an expression that modifies an index twice without sequencing. → Each update occupies an explicit step. A hand trace and the new program agree on the destination indices.
- **Equality and initialization** — Replace a raw structure byte comparison with field comparisons. → Two independently initialized events with equal fields compare equal without inspecting padding.
- **Limits of observation** — Classify signed overflow, plain `char` signedness and the order of independent function arguments. → Distinguish undefined, implementation-defined and unspecified behaviour and give a portable rewrite for each.

**Challenge** Review a packet decoder written for one machine. Submit a short assumption list, portable code and fixtures for misalignment, overlap where permitted and high bits. Explain why two agreeing compiler builds cannot certify the original.

**Return** Adapt a file index to a machine with narrower `size_t`. Preserve wide file offsets and reject unrepresentable in-memory ranges before conversion.

## C110 · Code worth reading

**Requires** C104

**Goal** Write a small public contract and make the implementation read like its proof.

- **Names that carry units** — Review a function with ambiguous `n`, `len` and `size`. → A caller can distinguish byte count, event count and output capacity from the declaration and its contract.
- **Separating policy and effects** — Split printing, validation and balance updates. → A decision can be checked with no terminal and no global state.
- **Guard clauses** — Replace nested validation with early returns while preserving the agreed error priority. → A short message with an invalid kind still reports truncation first.
- **An error vocabulary** — Define named results for success, truncation, invalid kind and insufficient output space. → Callers handle every result without interpreting an ambiguous zero.
- **Type names** — Give an event a short `typedef` and compare the resulting public declarations with a typedef that hides a pointer. → A reader can identify value copies, borrow lifetimes and mutable parameters without hunting through the implementation.
- **Comments that earn their place** — Document one invariant, one lifetime and the reason for one surprising boundary. → A fresh reader can tell whether a failed call changes the destination.
- **Composition** — Implement one-record and many-record processing with one shared rule. → The batch result agrees with calling the single-record version in order.
- **Review by changing a rule** — Change the maximum balance in an unfamiliar implementation. → Only one policy definition changes. Parsing, output and past test fixtures stay independent.

**Challenge** Refactor a tangled scoreboard into decisions, state transitions and presentation. Preserve a transcript of accepted and rejected requests. Defend one helper you extracted and one abstraction you deliberately left out.

**Return** Introduce a new failure that callers can recover from. Show the smallest public interface change and one caller that retries correctly.

## C111 · Building, linking and GDB

**Requires** C104

**Goal** Follow a line of source through a build and stop a running program at its first incorrect state.

- **Translation stages** — Produce preprocessed source, assembly, an object and an executable for the decoder. → Point to a header declaration, emitted function and call site in their respective outputs.
- **Header hygiene** — Give the decoder a self-contained guarded header. Include it first in its implementation. → A tiny client compiles with that header alone and can include it twice.
- **Linkage** — Keep private helpers `static` and inspect symbols with `nm`. → Public entry points resolve across two translation units. Private names stay local.
- **Failure classification** — Diagnose a missing declaration, a missing object and a duplicate definition. → Identify which stage first fails and fix each problem at its source.
- **Separate compilation** — Compare an external declaration, one file-scope definition and a static local object that persists across calls. → Identify which translation units can use each name and which values survive a second call.
- **Incremental builds** — Write a small Makefile with generated header dependencies and separate debug and release outputs. → Editing one shared header rebuilds exactly its dependents. A second unchanged build does no work.
- **Stack frames** — Stop in GDB at an invalid record, inspect arguments, move to the caller and examine nine bytes. → Reconstruct the input and call chain from the stopped process.
- **Watchpoints** — Track an output value changed on failure. → Name the first incorrect store and the input that reaches it before editing the code.
- **Runtime diagnostics** — Build a separate instrumented binary with address and undefined-behaviour sanitizers. → Interpret a supplied failing report, repair the example and explain one error these tools can miss.

**Challenge** Receive a small broken multi-file project. Repair a stale dependency, a link failure and a wrong event field. Show clean and incremental builds agree and save a debugger trace locating the bad write.

**Return** Diagnose a bug that changes with optimization. Reduce it to a small input and explain why a variable may be unavailable in the optimized debugger view.

## C112 · Tests that can surprise you

**Requires** C107, C110, C111

**Goal** Build a test suite that exposes credible mistakes and leaves a small reproducible case.

- **Table-driven examples** — Represent input, expected status and expected output as data. → A failure prints the case name, expected value and actual value without a debugger.
- **Boundary partitions** — Draw the valid region for a balance update. → Cover exactly empty, exactly full and one step either side, with distinct checks for state and status.
- **A deliberately simple oracle** — Write a slow sequential ledger independently of the production update helper. → Compare every balance and rejection after each event, including a rejection between equal and opposite updates.
- **Generated cases** — Generate valid and malformed messages from a recorded seed. → Repeating the seed reproduces the same first divergent event and preceding state.
- **Properties** — Check that a rejected update leaves balances unchanged and that successful independent channel updates commute. → Explain why swapping two requests on one channel can change the result.
- **Fault injection** — Give the allocator scripted outcomes. → Fail the second allocation and verify cleanup, preserved old state and a successful retry.
- **Reduction** — Delete records and shrink values while keeping the symptom. → A long failure becomes a standalone failing test with the same first violated invariant.
- **Testing the tests** — Try a wrong comparison, a swapped field and a silently discarded final record in practice copies. → The suite detects all three and names a relevant failing case.

**Challenge** Hand a peer one command and one small input that reproduce a defect. Demonstrate the regression before and after the fix. Explain which independent check catches an error shared by the encoder and decoder.

**Return** Diagnose a generator that never creates full queues. Add a coverage count and demonstrate a run that crosses the boundary in both directions.

## C113 · Files, streams and command-line tools

**Requires** C104, C105

**Goal** Build a predictable C command-line tool that handles data, diagnostics and failure separately.

- **Arguments and exit status** — Accept one file name or `-` for standard input. → Missing and excess arguments give usage on standard error and a failing exit status.
- **Opening and cleanup** — Use `FILE *` for an input file and a separate report file. → Failure opening the second file still releases the first owned stream.
- **Bounded text lines** — Read with `fgets` and distinguish an exact fit, an overlong line and a final line without a newline. → Recover at the next line after rejecting excessive input.
- **Conversions with evidence** — Use `strtoul` with a stated decimal grammar, range checks and an end pointer. → Accept `007` as seven. Reject a minus sign, a trailing letter, an empty field and overflow.
- **Binary reads** — Accumulate `fread` results counted in bytes. Distinguish clean end, a partial record and a stream error. → Files of 0, 9, 17 and 18 bytes yield zero, one, one plus truncation and two records respectively.
- **Formatted output** — Print sizes and fixed-width integers with matching format specifiers. → Maximum sequence and channel values print correctly and format warnings stay clean.
- **Delayed errors** — Check writes, flushing and closing. Exercise an output failure using Linux `/dev/full`. → The tool reports a write failure even when a buffered write initially appeared successful.
- **Actionable diagnostics** — Preserve the relevant error before cleanup. → A bad record reports its input name and byte offset. An open failure identifies the path. Neither contaminates the data stream.

**Challenge** Write a binary-to-text event dumper usable in a pipeline. Verify standard input and a file yield byte-identical output. A truncated tail retains complete preceding lines and returns failure.

**Return** Process multiple files, continue after one unreadable input and still report failure for the whole invocation.

## C114 · Data structures you can maintain

**Requires** C112, C108

**Goal** Select a representation by its operations, invariants, memory cost and invalidation rules.

- **Vector deletion** — Implement stable removal and swap-with-last removal. → Deleting the second item from `A B C D` produces `A C D` or `A D C` according to the selected contract.
- **Linked ownership** — Remove matching nodes using a pointer to the link that reaches the current node. → Consecutive head matches, a tail match and an empty list need no duplicate deletion logic.
- **A bounded ring** — Represent the head and live count explicitly. → A capacity-three queue holds three elements, distinguishes full from empty and returns items in order through repeated wraps.
- **A binary heap** — Order deadlines by timestamp then insertion number. → Repeated extraction matches a separately sorted copy, including equal deadlines.
- **Hash collisions** — Build an open-addressed channel map and force three keys to share an initial bucket. → Removing the first leaves the other two findable. An absent lookup terminates on a saturated table.
- **Rehashing** — Build replacement storage before releasing the old table. → Forced allocation failure preserves every mapping. A successful resize retains exactly one entry per key.
- **Representation review** — Compare a direct array, sorted vector and hash map for dense and sparse channel identifiers. → Calculate bytes for concrete workloads and identify which operations move entries.

**Challenge** Schedule the next due request per channel. Combine a lookup structure with a deadline queue. Compare insertions, reschedules and cancellations with a linear scan and bound storage over repeated updates to one key.

**Return** Support cancellation by a reusable external handle. Reject a stale handle after its slot has been assigned to someone else.

## C115 · Callbacks and generic C

**Requires** C110, C111

**Goal** Offer variation to callers while preserving type safety and an understandable control flow.

- **Reading a declaration** — Declare a callback that receives a read-only event and a caller context. → A matching callback compiles cleanly and a mismatched signature receives a diagnostic.
- **Context ownership** — Implement a counter and a text reporter over one traversal. → Two independent counters can run interleaved without sharing mutable globals.
- **Early termination** — Let a callback stop after a selected event. → No callback executes after the stop and the caller learns exactly how many records were visited.
- **Comparators** — Sort records with `qsort` by sequence then channel using relational comparisons. → Zero and the largest sequence sort correctly. Equal keys compare equal. Reversing arguments reverses the sign for unequal keys.
- **Untyped storage** — Walk fixed-size records through an unsigned byte pointer with validated stride and length. → Reject zero stride and a truncated final record before passing an invalid view to a callback.
- **Macro evaluation** — Trace an unsafe minimum macro with a side-effecting argument on paper. Replace it with typed `static inline` functions. → A counting helper is called once for each argument.
- **Selective genericity** — Dispatch to typed helpers with C17 `_Generic`. → Supported signed and unsigned calls choose the intended helper. An unsupported pointer produces a build diagnostic.
- **Preprocessor restraint** — Inspect expanded code for a macro that generates repetitive declarations. → Compare with an ordinary typed function and justify which implementation a maintainer should inherit.

**Challenge** Publish a traversal interface with a documented lifetime for each borrowed event and context. Write three independent clients. One stops early and one makes a nested read-only traversal without disturbing the outer traversal.

**Return** Replace the visitor with a pull iterator. Identify how ownership, cancellation and end-of-stream reporting change for the same three clients.

## C116 · POSIX streams under pressure

**Requires** C113, C112

**Goal** Preserve progress when a system call completes only part of the requested work.

- **Descriptor ownership** — Draw both ends of a pipe and close unused copies. → The reader reaches end of input after the final writer closes. An extra live writer explains a delayed end.
- **Return types** — Inspect a signed transfer result before converting it into a count. → A forced error leaves the destination offset unchanged.
- **Short reads** — Feed one record in fragments of 2, 1 and 6 bytes. → Publish exactly one event after the third fragment. Repeat at every possible split.
- **Short writes** — Track a pending suffix through a scripted writer accepting three bytes per call. → The receiving end sees every byte once, in order.
- **Temporary failures** — Handle `EINTR` and nonblocking `EAGAIN` separately. → A scripted interruption loses no bytes. A would-block result returns control to the caller without spinning.
- **Readiness and pressure** — Use `poll` and a bounded pending buffer. → A slow reader stops upstream intake at the limit. Draining the buffer permits input to resume.
- **Peer shutdown** — Exercise a closed reader with an explicit lab policy for `SIGPIPE`. → Report the broken stream and release owned descriptors once, including on the error path.

**Challenge** Build an event relay. Try every split of two consecutive records, several complete records at once and a truncated tail. Byte order, event counts, pending capacity and termination must agree with your model.

**Return** Relay two independent streams. Stall one consumer and demonstrate that the other still makes progress without exceeding either memory allowance.

## C117 · Threads and shared state

**Requires** C107, C111

**Goal** Explain which thread owns each object, when it may change and how all workers stop.

- **Starting and joining** — Give each POSIX worker a separate argument object that survives until join. → Every worker reports its own index even when the creator finishes its loop first.
- **Partitioning** — Split an array into disjoint ranges and combine local sums after joining. → Match a sequential sum for 0, 1 and 17 items across four workers.
- **Recognizing a data race** — Mark conflicting accesses in an unsynchronized counter example. → Explain why a C data race has undefined behaviour. On paper only, trace a lost update. In C118 reproduce the effect with defined atomic steps.
- **Mutex boundaries** — Protect a transfer between two balances as a single operation. → Every snapshot taken under the same lock preserves their combined total.
- **Condition predicates** — Wait for room or data in a bounded queue. Recheck the predicate after each wakeup. → Waking with an unchanged predicate causes no invalid enqueue or dequeue.
- **Closing a queue** — Define what happens to pending elements and blocked callers at close. → A blocked writer returns a closed result. Readers drain accepted items, then observe end of input.
- **Lock ordering** — Give account locks a consistent acquisition order and handle transfers to self. → Opposite-direction transfers acquire locks in the same order. No path acquires a nonrecursive lock twice.
- **Partial startup** — Simulate failure while creating worker three. → Earlier workers receive a stop signal and join before their shared resources are released.

**Challenge** Connect a producer and consumer through a mutex-protected ring. Force capacity one, a slow peer and shutdown with a full queue. Compare every item with the source. Explain which condition justifies each sleep and wakeup.

**Return** Add a second consumer. Log removal order inside the critical section and completion order outside it. Show why those orders can differ without losing work.

## C118 · Atomics and publication

**Requires** C117, C109

**Goal** Justify visibility and safe reuse of shared data with explicit ordering arguments.

- **Atomic objects** — Replace a statistics counter with a C atomic and use a relaxed fetch-add. → First force two separate atomic loads followed by two atomic stores of the incremented value. Contrast that lost update with two fetch-adds. Explain which unrelated data the counter cannot publish alone.
- **Happens-before diagrams** — Draw one producer writing a payload and releasing a ready flag. → Mark the acquiring read that observes publication and the first permitted payload access.
- **Safe reuse** — Add a reader acknowledgment before a writer overwrites a slot. → The diagram accounts for the last read of the old value and first write of the next one.
- **Ring ownership** — Give the producer and consumer one cursor each. Start with sequentially consistent operations and one reserved slot. → An array of three slots stores two items and survives repeated wraparound.
- **Weaker ordering with a reason** — Use release and acquire on the publication and reclamation paths. → For every ordinary payload access, identify what prevents a simultaneous conflicting access.
- **Compare and exchange** — Implement a bounded ticket dispenser with a retry loop. → Competing workers obtain each ticket below the cap exactly once. Explain how a failed attempt changes the expected value.
- **Progress guarantees** — Query `atomic_is_lock_free` and inspect generated code on the available target. → Distinguish the measured implementation property from the progress argument for the whole algorithm.

**Challenge** Implement a nonblocking single-producer, single-consumer queue with explicit full and empty results. Compare it with the locked queue on the same schedules. Supply a two-slot ownership trace as well as stress results.

**Return** Publish batches with one cursor update. Show why an incomplete batch stays invisible and identify the first assumption broken by a second producer.

## C119 · Arenas and bounded storage

**Requires** C109, C112

**Goal** Match an allocation strategy to a workload's lifetimes and failure policy.

- **Lifetime grouping** — Draw which decoded objects die after one record, one batch or the full session. → Every pointer retained across a batch reset refers to separately owned storage.
- **A bump allocator** — Manage an aligned allocation using capacity and the next free offset. → Two nonempty successful allocations occupy disjoint ranges inside the block.
- **Alignment and padding** — Support fundamental alignments within the backing allocation's guarantee. → A byte followed by a suitably aligned event is valid. An unsupported alignment is rejected before changing state.
- **Exhaustion** — Guard padding and size calculations and choose a zero-size policy. → An exact fit succeeds. A request one byte too large preserves the cursor.
- **Marks and rollback** — Save a position before parsing a compound record. → Failure in the last field restores the original mark and leaves earlier records usable.
- **A fixed object pool** — Maintain a free list of slots and a debug occupancy map. → Exhaustion is explicit. Returning a slot makes it reusable. Duplicate release is detected during debugging.
- **Accounting** — Record requested bytes, padding, peak occupancy and failed requests. → A hand-computed allocation trace reconciles all four counts.

**Challenge** Build a batch decoder with a strict memory allowance. Reject an oversized batch without partially publishing it. Run the next valid batch in the same space and explain every pointer that escaped the reset.

**Return** Retain one event after every batch without retaining whole batches. Demonstrate bounded memory for the most recent ten retained events.

## C120 · A library other people can use

**Requires** C114, C115

**Goal** Design a small stable public interface whose implementation can evolve independently of its clients.

- **Designing from the caller** — Write a batch client and a streaming client before the header. → Both can express success, early stop and failure without inspecting private state.
- **Opaque types** — Hide archive representation behind an incomplete structure type. → A separate client creates, queries and destroys an archive with only the installed public header.
- **Ownership vocabulary** — Use distinct operations for copying, borrowing and transferring an event. → Every call site can identify its cleanup obligation after both success and failure.
- **Error propagation** — Keep diagnostics at the application boundary. → A library failure produces a status and useful context without printing or terminating the host process.
- **Resource unwinding** — Implement a constructor with several fallible steps. Compare a shared `goto cleanup` path with repeated early cleanup. → Each injected failure releases exactly the resources acquired so far. Explain which version you would keep.
- **Static and shared linking** — Produce archive and shared-library variants and inspect exported symbols. → Both run the same client tests. Internal helpers remain private.
- **Compatibility** — Change the private backing store and add a public operation. → Existing client source still builds. A previously linked dynamic client continues working against the compatible replacement on the lab system.

**Challenge** Hand off a header, library, tiny example and a page of behavioural guarantees. Build a third client from those materials alone. Replace the private container without editing any client.

**Return** Add a caller-supplied allocator. Show the contract for pairing allocation with release and test two simultaneously live archives using different allocators.

## C121 · Performance you can defend

**Requires** C119, C120

**Goal** Improve a measured cost while preserving the public contract and a trustworthy comparison.

- **A useful baseline** — Generate a fixed event corpus and compute verified totals. → Every timed version produces the same observable result as the independent ledger.
- **A measurement boundary** — On Linux, use a monotonic clock and time setup, conversion and processing separately. → State the timer overhead and show which costs enter each measurement.
- **A falsifiable prediction** — Estimate the bytes touched by a query reading only channel and units. → Compare interleaved records with separate arrays at three working-set sizes.
- **Profiles and assembly** — Locate a hot loop in a profile or a supplied trace, then inspect optimized instructions. → Match a costly operation to a source expression and predict which change would affect it.
- **Aliasing contracts** — Compare a general transformation with a disjoint-buffer version using `restrict`. → Document exactly which callers qualify. Test overlapping buffers only through the general path.
- **Allocation strategy** — Replay identical batches with individual allocations and an arena. → Reconcile allocation counts and peak bytes before interpreting any speed difference.
- **Repeatability** — Interleave versions, retain raw timings and report a median and spread. → Identify a break-even workload or explain why the observations support no reliable crossover.

**Challenge** Improve one real workload and supply a counterexample where the change costs more. Account for conversion, memory and maintenance costs. Keep the simpler implementation if the observations cannot distinguish them.

**Return** The primary query now consumes every field and runs only once per batch. Re-evaluate the design from its cost model before measuring again.

## C122 · Inheriting unfamiliar code

**Requires** C116, C120

**Goal** Change somebody else's program safely and leave the next reader a better design.

- **Reading from the boundary** — Trace one input byte through an unfamiliar event tool to its output. → Draw which function owns each buffer and where an error can be lost.
- **Characterization tests** — Capture existing results, exit statuses and diagnostics for representative files. → Identify one behaviour to preserve and one disputed behaviour to check against the specification.
- **Finding the seam** — Separate a state transition from file access and logging. → Exercise that transition deterministically without a real stream.
- **A minimal fix** — Reduce a duplicate-output defect to a short write followed by a retry. → The regression fails on the old code and passes after one focused repair.
- **Incremental refactoring** — Remove a duplicated parser and narrow mutable globals into an explicit context. → Two interleaved instances produce the same results as two isolated executions.
- **Reviewing the diff** — Separate behaviour changes from naming and mechanical edits. → A reviewer can identify the repaired invariant without reading unrelated formatting changes.
- **Deleting an abstraction** — Replace one wrapper that hides ownership or error handling. → The revised caller makes cleanup obvious and preserves all documented failure outcomes.

**Challenge** Submit a small sequence of independently reviewable changes to an unfamiliar relay. Preserve supported clients, fix a reproduced failure and explain one tempting rewrite you avoided. Run the existing examples against each revision.

**Return** Receive a different implementation with the same external symptom. Locate the first divergent state before deciding whether the previous fix applies.

## C123 · A live event processor

**Requires** C118, C121, C122

**Goal** Deliver a bounded concurrent program whose correctness, failure handling and latency you can defend from source.

- **Specify the ledger** — Start 64 channels at zero. Process additions and removals in arrival order. → Reject unknown channels and balances outside 0–65535 without changing any balance. Distinguish invalid records from rejected updates.
- **A sequential reference** — Decode nine-byte events, retain their sequence numbers for diagnosis and report final balances and rejection counts. → A trace containing full, empty and repeated rejections matches a hand ledger.
- **Bounded execution** — Feed records through a pipe to a producer and a single consumer using preallocated storage. → Trace the ownership of one event and verify that processing performs no application heap allocations after setup.
- **Overload policy** — Apply backpressure when the queue fills. → A deliberately slow consumer increases pending time while memory remains bounded and all accepted records eventually arrive in order.
- **Termination protocol** — Handle clean end, a truncated tail and a worker error. → Complete preceding records drain on clean end or truncation. Test a fatal worker failure with a full ring and again with an idle input pipe whose writer stays open. Monitor a cancellation channel alongside that input and wake queue waiters. Require both joins within a deadline before cleanup.
- **Independent comparison** — Replay unseen streams under different fragmentation and scheduling patterns. → Compare the entire ordered decision trace with the reference and identify the first mismatch by input position.
- **Latency accounting** — Record scheduled arrival, actual admission and completion on the same clock. → Report throughput and median and 99th-percentile end-to-end latency. A forced stall appears in the arrival-to-completion measurement.
- **A design defence** — Compare two batch sizes at the same offered rate. → Explain the memory bound, one publication guarantee, one failure path and the throughput versus latency trade-off using your own measurements.

**Challenge** Give someone a clean build command, a small replay file and the expected decisions. Then handle an unseen burst near shutdown. Reconcile every record, show the maximum live storage and explain the slowest event from the trace.

**Return** Rebuild one component from its public contract without notes. Then accept two input sources with a specified merge order. Identify which single-producer assumption stops holding, choose a safe replacement and test a stalled source.
