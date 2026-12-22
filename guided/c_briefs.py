"""The public contracts for the C lecture benches, independent of worked code."""

from textwrap import dedent


def _brief(minutes, goal, interface, contract, hint, nudge, explain):
    declarations = dedent(interface).strip()
    prompt = (f'{goal} The checker supplies `main` and handles output.\n\n'
              f'```c\n{declarations}\n```\n\n{contract}')
    return dict(prompt=prompt, minutes=minutes, hints=[hint, nudge], explain=explain)


BRIEFS = {
    'C101': _brief(
        8, 'Write the gatekeeper for a stadium. A group enters or leaves together.',
        """
        int fits(int count, int change, int capacity);
        """,
        'Replace the final `;` with a function body. The stadium holds 1–100 people. '
        'The current count is between zero and capacity. A change from −100 to 100 '
        'moves that count up or down.\n\n'
        'Return `1` if the new count would be between zero and capacity inclusive, '
        'otherwise `0`. With 3 inside and room for 4, admitting one works and admitting two fails.',
        'Try four people leaving when only three are inside. Which limit matters here?',
        'Give the proposed count a name. Both limits must hold at the same time.',
        'An empty stadium and a full one are legal. Explain how testing those exact counts '
        'catches a stricter comparison that would pass every interior example.'),

    'C102': _brief(
        25, 'Split a byte buffer into fields without modifying the input.',
        """
        #include <stddef.h>
        size_t split(const unsigned char line[], size_t n,
                     unsigned char sep, size_t starts[],
                     size_t lengths[], size_t cap);
        """,
        'Read exactly `n` bytes (0–256). Any byte, including zero, can be the separator. '
        'For each field in order, store its zero-based start and byte length, excluding separators. '
        'Keep empty fields. An empty input has one. For `,A,` the starts are `0 1 3` '
        'and lengths are `0 1 0`.\n\n'
        'Return the field count, or `0` if it exceeds `cap`. Partial results are allowed on failure. '
        'Both output arrays have `cap` slots. All three arrays are separate and valid even at size zero.',
        'Mark the gaps before, between and after the commas in `,,`. Which gap starts at `n`?',
        'The end closes one more field. Check for that boundary before reading a byte, '
        'and check the output index before storing either number.',
        'The byte count determines where input ends. Try splitting the same buffer twice, '
        'once on a comma and once on a zero byte. Both runs leave the original available.'),

    'C103': _brief(
        45, 'Build five functions that take you from changing one integer to parsing an add request.',
        """
        #include <stddef.h>
        #include <stdbool.h>
        #include <stdint.h>
        void change_copy(int n);
        void change_object(int *p);
        const unsigned char *find_byte(
            const unsigned char *p, size_t n, unsigned char wanted);
        bool parse_u16(const unsigned char *p, size_t n,
                       uint16_t *out);
        int parse_add(const unsigned char *p, size_t n,
                      uint16_t *channel, uint16_t *units);
        """,
        'Increment the local copy in `change_copy` and the caller’s integer in `change_object`. '
        'Both increments fit. Search only the given `n` bytes in `find_byte`. Return the first '
        'matching address or `NULL`.\n\n'
        'Inputs are valid byte spans up to 4 KiB. Outputs are separate writable objects. '
        '`parse_u16` accepts one or more ASCII decimal digits worth 0–65535, including leading zeros. '
        'Store the value and return `true`, or return `false` without changing it.\n\n'
        '`parse_add` accepts `A,channel,units` with two such numbers. Check in order. Return `1` '
        'for a bad `A,` prefix, `2` for a missing second comma or invalid channel, `3` for bad units '
        'including any trailing bytes. Preserve both outputs on failure. On success write both '
        'and return `0`. For example, `A,07,120` gives 7 and 120.',
        'Try `A,07,120X`. Which values can you trust before the last byte? Which outputs may change?',
        'Check whether each new digit fits before multiplying by ten. Parse the two spans into '
        'temporary values so a late error can leave the caller’s objects alone.',
        'Passing a pointer copies an address. Writing through it changes an object that can survive '
        'the call. This is why the last invalid digit matters to both output fields.'),

    'C104': _brief(
        35, 'Write a two-way codec for a nine-byte event. Define the types and both functions.',
        """
        #include <stdbool.h>
        #include <stddef.h>
        #include <stdint.h>
        enum kind { ADD = 1, REMOVE = 2 };
        struct event {
            uint32_t seq;
            uint16_t channel;
            uint8_t kind;
            uint16_t units;
        };
        bool decode(const unsigned char *p, size_t n,
                    struct event *out);
        void encode(unsigned char *p, struct event e);
        """,
        'Offsets 0–3 hold the sequence, 4–5 the channel, 6 the kind and 7–8 the units. '
        'Multi-byte fields put the least significant byte first. The byte buffer may be unaligned. '
        'Source and destination are separate.\n\n'
        'Decode exactly nine bytes with kind `ADD` or `REMOVE`. Write every field and return `true`. '
        'For any other length or kind, return `false` and leave the event unchanged. '
        'Encode a valid event into exactly nine writable bytes.',
        'Write the bytes of `0x01020304` on paper. Which byte belongs at offset zero?',
        'A struct may have padding. Work at the specified offsets and widen a byte to an unsigned '
        '32-bit value before shifting it into the highest position.',
        'An encoder and decoder can agree on the same wrong byte order. Compare each direction '
        'with bytes you chose independently, including a sequence whose highest bit is set.'),

    'C105': _brief(
        20, 'Append a span of bytes to a text label, even when both share storage.',
        """
        #include <stdbool.h>
        #include <string.h>
        bool append(char *dst, size_t cap, size_t *length,
                    const char *src, size_t n);
        """,
        'The current string has `*length` characters and a terminating zero inside `cap` writable '
        'bytes. The length object is separate. The `n` readable source bytes can overlap the write '
        'area, including initialized spare space.\n\n'
        'Return `false` if the span contains a zero or appending it would leave no room for '
        'the terminator. Preserve every destination byte and the length on failure. Otherwise '
        'append the span, terminate, update the length and return `true`. An empty append succeeds.',
        'If the capacity is 7 and the label has 3 characters, how many more can you store?',
        'Check the exact source span for zero before any write. Which standard memory copy '
        'operation allows overlapping ranges?',
        'Self-append can place two copies side by side without overlap. A source in spare storage '
        'can overlap the destination, which makes it a stronger test.'),

    'C106': _brief(
        20, 'Decide whether a padded image fits in a byte buffer.',
        """
        #include <stdbool.h>
        #include <stddef.h>
        #include <stdint.h>
        bool fits_image(size_t width, size_t height, size_t bpp,
                        size_t stride, size_t available);
        """,
        'The dimensions count pixels, `bpp` is bytes per pixel, and `stride` is the byte distance '
        'between row starts. Return `false` for a zero dimension, zero `bpp` or a stride shorter '
        'than one row, even for a single row.\n\n'
        'Otherwise return whether every pixel fits in `available` bytes. No padding is needed '
        'after the last row. Three six-byte rows with stride eight need 22 bytes. '
        'Handle values through `SIZE_MAX` without letting arithmetic wrap.',
        'Draw row starts at 0, 8 and 16. How many complete strides precede the last row?',
        'Check the size of one row before multiplying. After reserving that many bytes, '
        'how many strides fit in the remaining space?',
        'The final row needs only its actual pixels. A one-row image with a large stride '
        'distinguishes the required storage from the spacing between rows.'),

    'C107': _brief(
        35, 'Grow an archive of sequence numbers while keeping its old contents safe on failure.',
        """
        #include <stdbool.h>
        #include <stdint.h>
        #include <stdlib.h>
        struct archive { unsigned *data; size_t len, cap; };
        bool push(struct archive *a, unsigned seq);
        void clear(struct archive *a);
        void destroy(struct archive *a);
        """,
        'Start with a null pointer and zero length and capacity. `push` appends one value in order '
        'and returns `true`. Grow only when full. Use `realloc` for exactly four elements at first '
        'and double the capacity thereafter. Reject an impossible byte size before accessing elements '
        'or allocating. Never request zero bytes.\n\n'
        'On failure return `false` and preserve all fields and live items. `clear` empties the '
        'archive while retaining storage. `destroy` frees it and restores the starting state, '
        'even when called again. The driver can move a block or force allocation failure.',
        'With a 255-byte limit and four-byte elements, can capacity 32 safely double?',
        'Work out the largest element count before doubling. Keep the current pointer available '
        'until the allocator reports success.',
        'A successful resize can move the archive. On failure the original block still belongs '
        'to the archive. Explain which old pointers a caller may use in each case.'),

    'C108': _brief(
        35, 'Allocate rows of different lengths and recover cleanly if any allocation fails.',
        """
        #include <stdbool.h>
        #include <stdint.h>
        #include <stdlib.h>
        struct table { int **rows; size_t count; };
        bool make(struct table *out, const size_t *lengths,
                  size_t n);
        void drop(struct table *t);
        """,
        'The caller owns `n` lengths and supplies an empty table. Use `calloc` for the pointer '
        'array and separately for each nonempty row of zeroed integers. Empty rows are `NULL`. '
        'Count all rows including empty ones. Zero rows succeed without allocation.\n\n'
        'Return `true` on success. Reject any size that would overflow before requesting that '
        'allocation. On failure free everything acquired, leave `out` unchanged and return `false`. '
        '`drop` frees the rows and pointer array, then restores a null pointer and zero count.',
        'Sketch the allocations for lengths `4 0 7 1`. Which objects exist if the seven-item row fails?',
        'Keep track of how many row pointers are safe to inspect while building. Can the same '
        'cleanup function handle both a partial table and a completed one?',
        'The pointer array and each nonempty row have distinct lifetimes. A single count can '
        'describe the initialized prefix even when that prefix contains null rows.'),

    'C109': _brief(
        15, 'Remove a range from a binary trace while keeping every surviving byte in order.',
        """
        #include <stdbool.h>
        #include <string.h>
        bool erase(unsigned char *p, size_t *length,
                   size_t at, size_t count);
        """,
        'The buffer has `*length` live bytes and the length object is separate. Delete `count` '
        'bytes starting at zero-based offset `at`, close the gap, update the length and return '
        '`true`. Bytes past the new length need no clearing.\n\n'
        'Zero bytes may be removed anywhere through the end. If the start is past the end or '
        'the range extends beyond it, return `false` without changing any byte or the length. '
        'Either argument can be as large as `SIZE_MAX`.',
        'Mark the surviving suffix in `ABCDE` when removing one byte at index 1. '
        'Its old and new locations share some bytes.',
        'First establish that the starting offset is legal. Compare the count with the space '
        'from there to the end, so a huge count cannot wrap around.',
        'The logical length defines the live range. Removing the final byte can succeed '
        'without moving anything, even if the old byte remains in storage.'),

    'C110': _brief(
        15, 'Report the first event kind and give callers a precise reason for failure.',
        """
        #include <stddef.h>
        typedef enum { OK, TRUNCATED, BAD_KIND, NO_ROOM } Status;
        Status first_kind(const unsigned char *wire,
                          size_t available_bytes,
                          unsigned char *kinds,
                          size_t capacity_events);
        """,
        'Read only the first nine-byte event in the available span. The separate output holds '
        '`capacity_events` one-byte kinds. Apply these rules in order.\n\n'
        '- Fewer than nine bytes available gives `TRUNCATED`.\n'
        '- A byte at offset 6 other than 1 or 2 gives `BAD_KIND`.\n'
        '- Zero output capacity gives `NO_ROOM`.\n'
        '- Otherwise write only `kinds[0]` and return `OK`.\n\n'
        'Leave the entire destination unchanged on any failure. Ignore later records.',
        'A buffer has eight bytes, an invalid kind and no output space. Which error has priority?',
        'Check when the first record is complete before inspecting its contents. '
        'Identify the only path on which a write is allowed.',
        'The order of errors is part of the interface. With two records available, even an invalid '
        'second record has no bearing on the first result.'),

    'C111': _brief(
        12, 'Repair the units reader for a single binary record.',
        """
        #include <stdbool.h>
        #include <stddef.h>
        #include <stdint.h>
        bool read_units(const unsigned char *src, size_t size,
                        uint16_t *out);
        """,
        'Accept exactly nine bytes with kind 1 or 2 at offset 6. Read an unsigned 16-bit '
        'value with the low byte at offset 7 and high byte at offset 8. Store it through '
        '`out` and return `true`. On any other length or kind return `false` and preserve `*out`.\n\n'
        'Submit the decoder alone. Build repairs and debugger watchpoints are separate lecture work.',
        'Try the same valid record with reported sizes 8, 9 and 10. Which calls may change the output?',
        'Use two unequal bytes. A low byte of 5 and high byte of 1 should give 261.',
        'A decoder for a single record rejects a spare tenth byte. To investigate an unexpected '
        'write in the larger program, compare when the output changes with when the caller uses it.'),

    'C112': _brief(
        18, 'Find the earliest step where two ledger histories disagree.',
        """
        #include <stdbool.h>
        #include <stddef.h>
        #include <stdint.h>
        struct step { unsigned balance[4]; bool accepted; };
        size_t divergence(const struct step *a, size_t n,
                          const struct step *b, size_t m);
        """,
        'The two arrays have `n` and `m` steps and remain valid even when empty. Compare '
        'the decision and all four balances by value at each index. Return the first zero-based '
        'index with any difference.\n\n'
        'If one history ends first after a matching prefix, return its length. Return `SIZE_MAX` '
        'for identical histories, including two empty ones.',
        'Two transactions can cancel out. Which row reveals a wrong decision if the final balances agree?',
        'Inspect only the rows that both arrays contain. Struct padding can differ between '
        'objects whose named fields all match.',
        'Returning the first mismatch gives a debugger a place to start. Matching end balances '
        'alone would miss a rejected zero-unit operation.'),

    'C113': _brief(
        25, 'Read one complete nine-byte record from a binary stream on each call.',
        """
        #include <stdio.h>
        #include <string.h>
        enum result { RECORD, END, TAIL, IO_ERROR };
        enum result next_record(FILE *in, unsigned char out[9]);
        """,
        'The caller owns the open stream. Consume at most nine bytes, keeping all byte values. '
        'A complete record replaces `out` and returns `RECORD`. At clean end return `END` '
        'if no bytes arrived on this call or `TAIL` if 1–8 arrived.\n\n'
        'Return `IO_ERROR` on input error, even after a partial read, or on a read that makes '
        'no progress without reaching end. Only `RECORD` may change the output.',
        'For a file of 17 bytes, predict the results of the first two calls. Can a count of '
        'whole nine-byte objects distinguish eight remaining bytes from none?',
        'Read into temporary storage in units of one byte. Check the error and end indicators '
        'separately before deciding what a short count means.',
        'A partial final record has consumed input even though the output stays unchanged. '
        'The caller can now report truncation separately from ordinary end of file.'),

    'C114': _brief(
        35, 'Build a five-slot hash table that still finds colliding keys after deletion.',
        """
        #include <stdbool.h>
        enum state { EMPTY, LIVE, DEAD };
        struct slot { enum state state; unsigned key, value; };
        int locate(const struct slot *a, unsigned key);
        bool put(struct slot *a, unsigned key, unsigned value);
        bool remove_key(struct slot *a, unsigned key);
        """,
        'All slots start `EMPTY`. Begin at `key % 5`, advance one slot at a time and wrap at five. '
        'Each search must end within one lap. `EMPTY` means never used. `DEAD` means deleted.\n\n'
        '- `locate` returns the index of a live match or `-1`.\n'
        '- `put` updates an existing key in place even when full. Otherwise insert at the first '
        'free slot on the path. Return `true` on success or `false` without change if full.\n'
        '- `remove_key` marks a live match `DEAD` and returns `true`. An absent key gives '
        '`false` without change.',
        'Insert 4, 9 and 14. Delete 4, then update 14. What would happen if you stopped '
        'at the first deleted slot?',
        'Separate the question “is this key already live?” from “where could a new key go?” '
        'A table can have five deleted slots and no never-used slot.',
        'Deleting a key leaves a record that the search path continued through that slot. '
        'The first reusable slot can precede an existing copy of the key.'),

    'C115': _brief(
        25, 'Let a caller visit events in order, stop early and sort by two keys.',
        """
        #include <stdbool.h>
        #include <stddef.h>
        #include <stdint.h>
        struct event { uint32_t seq; uint16_t channel, units; };
        typedef bool (*Visitor)(const struct event *e,
                                void *context);
        size_t walk(const struct event *items, size_t n,
                    Visitor visit, void *context);
        int order(const void *left, const void *right);
        """,
        '`walk` calls the visitor with each original element’s address in increasing index order '
        'and the same context. Stop on `false` and count that visit. Return the number visited, '
        'zero for empty input. Allow a visitor to start another walk. Leave the array unchanged '
        'and retain no pointers after return.\n\n'
        'For `qsort`, compare two events by unsigned sequence then unsigned channel, both ascending. '
        'Return negative for left first, positive for right first and zero for equal keys. Ignore units.',
        'A visitor stops on the second event. How many calls did it receive? Where can you keep '
        'the index so an inner walk cannot reset it?',
        'Compare sequence values 0 and `UINT32_MAX` in both orders. Subtracting unsigned values '
        'can give the wrong sign after conversion.',
        'A nested walk needs its own position. A comparator also has a precise contract. '
        'Two events with different units can compare equal without being interchangeable as data.'),

    'C116': _brief(
        30, 'Resume a POSIX stream write without sending an accepted byte twice.',
        """
        #include <errno.h>
        #include <unistd.h>
        enum result { SENT, WAIT, FAILED };
        enum result send_pending(int fd, const unsigned char *p,
                                 size_t n, size_t *sent);
        """,
        'The readable message has `n` bytes, at most 4096. The first `*sent` bytes are already '
        'accepted, from zero through `n`. Use `write` to offer the entire remaining suffix each '
        'time. Record positive progress and continue. Keep confirmed progress on every return.\n\n'
        '- Return `SENT` when complete, including an initially complete message.\n'
        '- Retry an interruption (`EINTR`). Return `WAIT` for `EAGAIN` or `EWOULDBLOCK`.\n'
        '- Return `FAILED` for a zero-byte result on a nonempty request or any other error.\n\n'
        'The driver scripts the write results and checks the bytes and length on each attempt.',
        'Three of eight bytes were accepted before an interruption. Which byte should the next '
        'attempt start with, and how many should it offer?',
        'Treat the confirmed count as a position in the original message. Look at `errno` '
        'only after a negative result, and never send an empty request.',
        'A later error cannot undo earlier progress. The caller needs the exact accepted prefix '
        'to resume after a wait. Acceptance alone gives no proof that a peer read those bytes.'),

    'C117': _brief(
        50, 'Implement a blocking one-item mailbox that drains safely when closed.',
        """
        #include <pthread.h>
        #include <stdbool.h>
        #include <stdlib.h>
        struct mailbox {
            pthread_mutex_t lock;
            pthread_cond_t changed;
            bool closed, full;
            int value;
        };
        bool give(struct mailbox *m, int value);
        bool take(struct mailbox *m, int *value);
        void finish(struct mailbox *m);
        """,
        'The caller manages the mutex and condition variable. Other fields start at zero. '
        'Protect mailbox state with the mutex. While open, wait with `pthread_cond_wait` if '
        'a writer finds a full slot or a reader finds an empty one. A successful operation '
        'transfers one item, wakes waiting peers and returns `true`.\n\n'
        '`finish` closes admission and wakes all waiters. Repeating it is safe. After close, '
        '`give` returns `false`. A reader can still take the last item. Once drained, `take` '
        'returns `false` and leaves its output unchanged.\n\n'
        'Tests include an early wakeup and blocked shutdowns. Passing leaves other schedules untested.',
        'A full mailbox holds 42. A writer waits to give 99 and another thread closes the mailbox. '
        'Predict the writer’s result and the next two reads.',
        'Waking grants no ownership. Recheck the reason for sleeping under the lock each time. '
        'A single condition variable can have readers and writers waiting together.',
        'Closing prevents new writes. It preserves a value already accepted. Defend the design '
        'by identifying the moment each operation takes effect under the lock and explaining '
        'why every blocked thread can leave after close.'),

    'C118': _brief(
        40, 'Pass integers in order between exactly one producer and one consumer.',
        """
        #include <stdatomic.h>
        #include <stdbool.h>
        struct ring {
            _Atomic unsigned head, tail;
            int slot[3];
        };
        bool offer(struct ring *q, int value);
        bool poll_one(struct ring *q, int *out);
        """,
        'Both positions start at zero and wrap after index 2. Only the producer advances '
        '`tail`, the next write slot. Only the consumer advances `head`, the next read slot. '
        'Equal positions mean empty. Keep one slot unused, so two items fill the ring.\n\n'
        '`offer` returns `false` immediately on observing full. `poll_one` does the same on '
        'empty, preserving its separate output. Otherwise transfer one item in FIFO order and '
        'return `true`. Use C atomics to protect publication and reuse of the ordinary slots.\n\n'
        'The driver tests wraparound and 4,096 ordered transfers. These runs cannot prove memory ordering.',
        'Draw two successful offers, a rejected third, one poll and another offer. '
        'Which index wraps first?',
        'Begin with sequentially consistent atomic loads and stores. Identify what must finish '
        'before the peer sees each changed index, in both directions.',
        'Publishing a new tail makes a written item available. Publishing a new head lets the '
        'producer reuse storage. Explain how both orderings protect an ordinary slot before '
        'trying weaker atomic operations.'),

    'C119': _brief(
        25, 'Reserve aligned ranges from one fixed block of memory.',
        """
        #include <stddef.h>
        struct arena { unsigned char *base; size_t cap, used; };
        void *reserve(struct arena *a, size_t bytes,
                      size_t alignment);
        """,
        'The caller owns a nonempty `malloc` block of `cap` bytes. Its first `used` bytes are '
        'unavailable, with `used` between zero and `cap`. Support positive powers of two '
        'through `_Alignof(max_align_t)`.\n\n'
        'Return the earliest aligned address where the request fits and advance `used` past '
        'the padding and range. An exact fit succeeds. Return `NULL` for zero bytes, unsupported '
        'alignment or insufficient space. Preserve the arena on failure even for huge requests.',
        'In a 16-byte block with one byte used, draw a six-byte request at alignment four. '
        'Where does the next free byte lie?',
        'Calculate padding from the current offset. Check it fits before subtracting it from '
        'the remaining space. Treat the requested byte count as a separate check.',
        'Alignment can consume capacity before the first requested byte. Confirm that an already '
        'aligned offset needs zero padding and a failed reservation leaves no gap.'),

    'C120': _brief(
        45, 'Build a bounded archive behind the supplied `archive.h` interface.',
        """
        #include "archive.h"
        #include <stdint.h>
        #include <stdlib.h>
        Archive *archive_new(size_t limit);
        void archive_drop(Archive *a);
        Result archive_put(Archive *a, unsigned value);
        const unsigned *archive_view(const Archive *a,
                                     size_t index);
        Result archive_copy(const Archive *a, size_t index,
                            unsigned *out);
        void archive_move(Archive **dst, Archive **src);
        """,
        'Include the header once. It declares `Archive`, `Result` and these functions. Define '
        'your private `struct archive`. Reject a zero limit or an `unsigned` array whose byte '
        'size would overflow `size_t` before allocating. Use `malloc` once for the descriptor, then once for the array. '
        'Return an empty owned archive or `NULL` after cleaning up any failure.\n\n'
        '- Put appends a copy and returns `STORED`, or `FULL` without change.\n'
        '- View returns a borrowed pointer at a zero-based index until mutation or destruction, '
        'or `NULL` if missing.\n'
        '- Copy returns `STORED` with an independent value or `MISSING` with `*out` unchanged.\n'
        '- Move transfers ownership into a distinct empty destination and nulls the source. '
        'Drop frees the archive and accepts `NULL`.\n\n'
        'The editor checks API behavior and allocation failures. Static and shared linking are separate exercises.',
        'Draw the two allocations. Which one must the constructor release if the second fails?',
        'Label each pointer as owner or borrower. After a move, only one handle should need '
        'destruction. After destruction, a successful copy must still be usable.',
        'A public incomplete type lets a client hold a pointer without knowing the private layout. '
        'A borrowed view has a shorter lifetime than a copied value, even if an append happens '
        'to keep the array at the same address.'),

    'C121': _brief(
        18, 'Run the same channel query over rows and over separate columns.',
        """
        #include <stddef.h>
        #include <stdint.h>
        struct sample {
            uint64_t when;
            uint32_t seq;
            uint16_t channel, units;
            uint8_t kind;
        };
        uint64_t records(const struct sample *p, size_t n,
                         uint16_t key);
        uint64_t columns(const uint16_t *channels,
                         const uint16_t *units,
                         size_t n, uint16_t key);
        """,
        'Define `struct sample` once. In both functions sum the units of all entries whose '
        'channel equals `key`. Include every operation kind. Removing 5 and adding 8 both '
        'contribute to a total of 13. Return zero for empty input or no matches.\n\n'
        'Read exactly `n` entries, at most one million, with corresponding column values at '
        'the same index. Return the full 64-bit total. The check measures correctness only. '
        'Timing and performance claims require a separate experiment.',
        'Which two fields does the query read, and which field could accidentally turn it '
        'into a balance calculation?',
        'Estimate the largest possible sum before choosing an accumulator. A wide return type '
        'cannot recover earlier lost bits.',
        'Equivalent results are the starting point for measuring layout cost. To compare speed, '
        'hold the input and selected channel constant and verify results outside the timed interval.'),

    'C122': _brief(
        12, 'Track delivery progress independently for each relay session.',
        """
        #include <stddef.h>
        #include <stdbool.h>
        struct pending { size_t total, sent; };
        bool advance(struct pending *p, size_t accepted);
        """,
        'Define `struct pending` once. `total` is the original message size and `sent` the '
        'count already delivered. For a valid report increase `sent` by `accepted`, keep `total` '
        'unchanged and return `true`. Zero progress is valid even after completion.\n\n'
        'Return `false` without changing either field if the starting count exceeds the total '
        'or the report exceeds the remaining bytes. Handle values through `SIZE_MAX`. The driver '
        'interleaves sessions and tests the counter alone.',
        'If a three-byte message already sent two bytes, compare reports of zero, one and two.',
        'Check that the starting state is valid before subtracting. An attempted sum can wrap '
        'near the largest representable count.',
        'Correct accounting alone cannot prevent duplicate output. In the full relay, inspect '
        'the starting address and length of the next write after a short transfer.'),

    'C123': _brief(
        20, 'Decide one incoming event for a ledger with 64 independent balances.',
        """
        #include <stdint.h>
        struct event {
            uint32_t seq;
            uint16_t channel;
            uint8_t kind;
            uint16_t units;
        };
        struct ledger { uint16_t balance[64]; };
        enum verdict { APPLIED, INVALID, REFUSED };
        enum verdict apply(struct ledger *l, struct event e);
        """,
        'Define the types once. Process each event as it arrives, even when `seq` repeats. '
        'Kind 1 adds units and kind 2 removes them. Zero units are legal.\n\n'
        '- Return `INVALID` for any other kind or a channel outside 0–63.\n'
        '- Return `REFUSED` if a valid request would leave its balance outside 0–65535.\n'
        '- Otherwise update only that channel and return `APPLIED`.\n\n'
        'Preserve the whole ledger on either failure. The driver compares decisions and balances '
        'across boundary cases and 10,000 transitions, then runs your function in a supplied '
        'two-thread pipeline. Your own queue and shutdown design need separate tests.',
        'Try removing zero units with kind 2, then sending zero units with kind 4. '
        'Can a balance alone tell these results apart?',
        'Check the channel before indexing. Decide whether the change fits before storing a '
        'narrowed result. Compare the available headroom for additions with the balance for removals.',
        'The ledger has one decision per event, including refused and invalid ones. To test a '
        'complete processor, compare the ordered decisions from sequential and threaded runs, '
        'then exercise shutdown with input idle and with the queue full.'),
}
