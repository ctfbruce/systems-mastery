"""Cold C projects for streams, callbacks, storage, measurement and repair."""
from .c_returns import _variation


def tasks():
    yield _variation('C113.5', 'Read a length-prefixed sample', 23,
        """A recorder sends a one-byte length (0–8) followed by that many binary bytes. Zero length is a complete sample. Read exactly one sample from the borrowed stream. On success set `out->len` and its first len data bytes and return SAMPLE. Unused bytes are unspecified.

Return END for clean EOF before a length, SHORT for clean EOF inside a payload and BAD_LENGTH for a length above eight. Return FAULT for an input error, including after a partial payload. Preserve the entire output on every unsuccessful call. Keep the stream open for the next call.

Run takes n (0–32), a fault position and n decimal bytes. Position −1 means no fault. Position k replaces the byte at zero-based index k with a read error, or replaces EOF if k equals n. The driver reads until a status other than SAMPLE. Each line shows the status name and, for a sample, the length and payload.""",
        'enum status read_sample(FILE *in, struct sample *out)',
        '(void)in; (void)out;\nreturn END;',
        """int length = fgetc(in);
if (length == EOF) return ferror(in) ? FAULT : END;
if (length > 8) return BAD_LENGTH;
unsigned char tmp[8];
size_t need = (size_t)length;
if (fread(tmp, 1, need, in) != need)
    return ferror(in) ? FAULT : SHORT;
memcpy(out->data, tmp, need);
out->len = (unsigned char)length;
return SAMPLE;""",
        r"""
#include <errno.h>
struct stream { unsigned char data[32]; int n, pos, fault; };
static ssize_t supply(void *cookie, char *b, size_t n) {
    struct stream *s = cookie;
    if (s->pos == s->fault) { errno = EIO; return -1; }
    if (!n || s->pos == s->n) return 0;
    memcpy(b, s->data + s->pos++, 1);
    return 1;
}
int main(void) {
    struct stream s = {{0},0,0,0};
    if (scanf("%d%d", &s.n, &s.fault) != 2 || s.n < 0 || s.n > 32 ||
        s.fault < -1 || s.fault > s.n) return 1;
    for (int i = 0; i < s.n; ++i)
        if (scanf("%hhu", &s.data[i]) != 1) return 1;
    FILE *file = fopencookie(&s, "r", (cookie_io_functions_t){.read = supply});
    if (!file) return 1;
    for (int i = 0; i <= s.n; ++i) {
        struct sample out;
        memset(&out, 91, sizeof out);
        enum status status = read_sample(file, &out);
        if (status != SAMPLE) {
            int changed = out.len != 91;
            for (int j = 0; j < 8; ++j) if (out.data[j] != 91) changed = 1;
            if (changed) puts("Failed read changed the output");
            else if (status == END) puts("END");
            else if (status == SHORT) puts("SHORT");
            else if (status == FAULT) puts("FAULT");
            else if (status == BAD_LENGTH) puts("BAD_LENGTH");
            else puts("Unexpected status");
            break;
        }
        if (out.len > 8) { puts("Invalid sample length"); break; }
        printf("SAMPLE %d", out.len);
        for (int j = 0; j < out.len; ++j) printf(" %d", out.data[j]);
        puts("");
    }
    return fclose(file) != 0;
}""",
        [('Two samples then a fragment', '7 -1 2 0 255 1 9 3 1', 'SAMPLE 2 0 255\nSAMPLE 1 9\nSHORT'),
         ('Empty stream', '0 -1', 'END'),
         ('A sample with no payload', '1 -1 0', 'SAMPLE 0\nEND'),
         ('Eight data bytes', '9 -1 8 1 2 3 4 5 6 7 8', 'SAMPLE 8 1 2 3 4 5 6 7 8\nEND'),
         ('Oversize', '2 -1 9 1', 'BAD_LENGTH'),
         ('Highest byte is data', '3 -1 1 255 255', 'SAMPLE 1 255\nBAD_LENGTH'),
         ('No first byte', '2 0 1 99', 'FAULT'),
         ('Error after two payload bytes', '5 3 4 8 7 6 5', 'FAULT'),
         ('Fault after a whole sample', '2 2 1 4', 'SAMPLE 1 4\nFAULT'),
         ('Only a length', '1 -1 5', 'SHORT')],
        ['What distinguishes the value 255 from EOF and an empty sample from an empty file?',
         'Keep the length in an int until you check EOF. Stage the payload locally. Check ferror before reporting truncation.'],
        'A successful zero-byte payload still consumed its length byte. A failed payload may have consumed input without changing the last complete sample.',
        helpers="""#define _GNU_SOURCE
#include <stdio.h>
#include <string.h>
enum status { SAMPLE, END, SHORT, BAD_LENGTH, FAULT };
struct sample { unsigned char len, data[8]; };
""")

    yield _variation('C115.2', 'Let two readers pull different matches', 20,
        """Two readers share a read-only list. Each cursor has its own `pos`, the next unexamined index in `values[0..n)`. Starting there, call `keep` on each original element's address and the supplied context, in order, exactly once per examined element. Any nonzero result is a match.

On the first match, write the value to `*out` and return 1. With no match return 0 and preserve `*out`. Advance pos past every examined item, including a match. Keep cursor state in the caller's cursor. Retain no pointers after the call.

Run takes n (0–16), two integer cutoffs, a string of 1–16 letters A or B and n values. Reader A accepts values at least its cutoff. B accepts values at most its cutoff. Each letter requests one match from that reader. The driver prints the reader, success bit, output (initially 99 per call) and new position. It checks callback arguments and visit order.""",
        'int next_match(struct cursor *c, Filter keep, void *context, int *out)',
        '(void)c; (void)keep; (void)context; (void)out;\nreturn 0;',
        """while (c->pos < c->n) {
    const int *p = c->values + c->pos++;
    if (keep(p, context)) {
        *out = *p;
        return 1;
    }
}
return 0;""",
        r"""
static int values[16], cutoff[2], active, wrong;
static size_t count, checked[2];
static int accept(const int *item, void *context) {
    if (context != &cutoff[active] || checked[active] >= count ||
        item != values + checked[active]) { wrong = 1; return 0; }
    ++checked[active];
    return active ? (*item <= cutoff[1] ? -1 : 0) : (*item >= cutoff[0] ? 7 : 0);
}
int main(void) {
    char script[17];
    if (scanf("%zu%d%d%16s", &count, cutoff, cutoff+1, script) != 4 || count > 16) return 1;
    for (size_t i = 0; i < count; ++i) if (scanf("%d", values+i) != 1) return 1;
    struct cursor c[2] = {{values,count,0}, {values,count,0}};
    for (int i = 0; script[i]; ++i) {
        if (script[i] != 'A' && script[i] != 'B') return 1;
        active = script[i] == 'B';
        int value = 99;
        int found = next_match(c+active, accept, cutoff+active, &value);
        if (wrong || c[active].pos != checked[active] ||
            c[active].values != values || c[active].n != count) {
            puts("Check the borrowed pointers and examined indices");
            break;
        }
        printf("%c %d %d %zu\n", script[i], found, value, c[active].pos);
    }
}""",
        [('Interleaved', '4 5 2 ABAB 1 8 2 5', 'A 1 8 2\nB 1 1 1\nA 1 5 4\nB 1 2 3'),
         ('Exhaustion persists', '2 3 1 AAA 0 3', 'A 1 3 2\nA 0 99 2\nA 0 99 2'),
         ('No match', '3 9 -2 BA 5 0 1', 'B 0 99 3\nA 0 99 3'),
         ('Empty list', '0 0 0 AB', 'A 0 99 0\nB 0 99 0'),
         ('Repeated matches', '2 -2 -2 BBAA -2 -2', 'B 1 -2 1\nB 1 -2 2\nA 1 -2 1\nA 1 -2 2'),
         ('Last item', '4 3 0 BAB 8 6 5 0', 'B 1 0 4\nA 1 8 1\nB 0 99 4'),
         ('The output sentinel may match', '1 99 100 AAB 99', 'A 1 99 1\nA 0 99 1\nB 1 99 1')],
        ['Where should the next call begin when the last match was at index zero?',
         'Save the address of the current element. Advance pos exactly once for every call to the filter.'],
        'The cursor belongs to a reader. The filter context belongs to the caller. Neither has to share mutable state with the other reader.',
        helpers="""#include <stddef.h>
struct cursor { const int *values; size_t n, pos; };
typedef int (*Filter)(const int *value, void *context);
""")

    yield _variation('C119.2', 'Grow an index and its payload toward each other', 24,
        """A fixed block has a free byte interval [lo, hi). Each reservation consumes a four-byte directory entry at lo and a nonempty payload near hi. Choose the greatest starting offset divisible by align such that the payload ends at or before the old hi. Any padding above it becomes unavailable.

Return 1 on success, advance lo by four, set hi to the payload's start and publish that start in `*offset`. The two reservations may touch but cannot overlap. Return 0 and preserve all three outputs on invalid bounds (lo greater than hi), zero bytes, insufficient space or an alignment outside 1, 2, 4, 8, 16. This exercise manages offsets only.

Run takes lo and hi (0–256) followed by one or more pairs of bytes and align. For these size_t requests, −1 denotes SIZE_MAX. The driver prints success, offset, lo and hi after each request. The offset starts at 91 and carries over between calls.""",
        'int reserve_entry(struct gap *g, size_t bytes, size_t align, size_t *offset)',
        '(void)g; (void)bytes; (void)align; (void)offset;\nreturn 0;',
        """if (g->lo > g->hi || !bytes || bytes > g->hi) return 0;
if (!align || align > 16 || (align & (align - 1))) return 0;
size_t at = g->hi - bytes;
at -= at % align;
if (at < g->lo || at - g->lo < 4) return 0;
g->lo += 4;
g->hi = at;
*offset = at;
return 1;""",
        r"""
int main(void) {
    struct gap g;
    size_t offset = 91, bytes, align;
    if (scanf("%zu%zu", &g.lo, &g.hi) != 2 || g.lo > 256 || g.hi > 256) return 1;
    while (scanf("%zu%zu", &bytes, &align) == 2) {
        int ok = reserve_entry(&g, bytes, align, &offset);
        printf("%d %zu %zu %zu\n", ok, offset, g.lo, g.hi);
    }
}""",
        [('Two claims then no room', '1 27 4 8 4 4 1 1', '1 16 5 16\n1 12 9 12\n0 12 9 12'),
         ('Edges touch', '4 12 4 8', '1 8 8 8'),
         ('Padding consumes the gap', '5 15 3 8', '0 91 5 15'),
         ('No space for the entry', '0 3 1 1', '0 91 0 3'),
         ('Alignment rejected', '0 64 1 3 1 32 1 0 1 16', '0 91 0 64\n0 91 0 64\n0 91 0 64\n1 48 4 48'),
         ('Impossible size', '0 32 -1 1 0 1 5 2', '0 91 0 32\n0 91 0 32\n1 26 4 26'),
         ('Invalid starting interval', '90 45 4 4', '0 91 90 45'),
         ('Oversized alignment', '0 100 3 -1', '0 91 0 100'),
         ('Earlier payload unaffected', '2 20 4 4 11 1 6 2', '1 16 6 16\n0 16 6 16\n1 10 10 10')],
        ['What remains for the directory after you account for padding at the high end?',
         'Check the subtraction before computing hi minus bytes. Round down, then verify that the gap below the candidate start still contains four bytes.'],
        'Working downwards turns alignment into rounding down. Both pieces fit or neither cursor moves. A failed attempt leaves the previous offset useful.',
        helpers="""#include <stddef.h>
#include <stdint.h>
struct gap { size_t lo, hi; };
""")

    yield _variation('C120.3', 'Hand a packet to a different allocator', 28,
        """Two distinct packet handles belong to fixed pools. An empty handle has a null byte pointer and n equal to zero. A nonempty handle owns exactly n bytes. Implement `deliver`. Return 0 without changing either handle if src is empty or dst is occupied.

If both pool pointers are identical, transfer the byte pointer directly without any allocator calls. Otherwise obtain n bytes once with the destination pool's get function. A null result means failure. Preserve the source and return 0. On success copy all bytes before giving the old block back once through the source pool's put function. Every call takes its own pool's context first. Use only the supplied allocators.

On either successful path return 1 with dst owning the bytes and src empty. Preserve both pool pointers. Run takes length (0–8), same-pool flag, occupied-destination flag and allocation-failure flag (each 0 or 1). The driver prints success, get and put call counts, source and destination lengths and all destination bytes. The source begins at byte 10 and increases by one. An occupied destination starts with the single byte 77. The driver checks block identities and allocation lifetimes.""",
        'int deliver(struct packet *dst, struct packet *src)',
        '(void)dst; (void)src;\nreturn 0;',
        """if (!src->n || dst->n) return 0;
unsigned char *next = src->bytes;
if (dst->pool != src->pool) {
    next = dst->pool->get(dst->pool->ctx, src->n);
    if (!next) return 0;
    memcpy(next, src->bytes, src->n);
    src->pool->put(src->pool->ctx, src->bytes);
}
dst->bytes = next;
dst->n = src->n;
src->bytes = NULL;
src->n = 0;
return 1;""",
        r"""
static unsigned char old[8], fresh[8], existing[1] = {77};
static int cookies[2], fail, gets_called, puts_called, wrong;
static size_t length;
static unsigned char *take_block(void *ctx, size_t n) {
    ++gets_called;
    if (ctx != &cookies[1] || gets_called != 1 || n != length || !n) wrong = 1;
    return wrong || fail ? NULL : fresh;
}
static void return_block(void *ctx, unsigned char *p) {
    ++puts_called;
    if (ctx != &cookies[0] || p != old || puts_called != 1 || !gets_called || fail) wrong = 1;
    memset(old, 255, sizeof old);
}
int main(void) {
    int same, busy;
    if (scanf("%zu%d%d%d", &length, &same, &busy, &fail) != 4 || length > 8 ||
        (same & ~1) || (busy & ~1) || (fail & ~1)) return 1;
    for (size_t i = 0; i < length; ++i) old[i] = (unsigned char)(10+i);
    struct pool a = {cookies, take_block, return_block};
    struct pool b = {cookies+1, take_block, return_block};
    struct packet src = {&a, length, length ? old : NULL};
    struct packet dst = {same ? &a : &b, busy ? 1u : 0u, busy ? existing : NULL};
    int ok = deliver(&dst, &src);
    if (wrong || src.pool != &a || dst.pool != (same ? &a : &b) ||
        src.n != (ok ? 0 : length) || dst.n != (ok ? length : (size_t)busy) ||
        src.bytes != (ok || !length ? NULL : old) ||
        dst.bytes != (ok ? (same ? old : fresh) : (busy ? existing : NULL))) {
        puts("Check the owner, pool context and lifetime of each block");
        return 0;
    }
    for (size_t i = 0; i < src.n; ++i)
        if (src.bytes[i] != 10+i) { puts("Source changed after a refusal"); return 0; }
    printf("%d %d %d %zu %zu", ok, gets_called, puts_called, src.n, dst.n);
    for (size_t i = 0; i < dst.n; ++i) printf(" %d", dst.bytes[i]);
    puts("");
}""",
        [('Cross the pool boundary', '4 0 0 0', '1 1 1 0 4 10 11 12 13'),
         ('Move despite allocation failure', '3 1 0 1', '1 0 0 0 3 10 11 12'),
         ('Foreign allocation fails', '4 0 0 1', '0 1 0 4 0'),
         ('Occupied destination', '5 0 1 0', '0 0 0 5 1 77'),
         ('Empty source', '0 0 0 0', '0 0 0 0 0'),
         ('Busy in the same pool', '1 1 1 0', '0 0 0 1 1 77'),
         ('Copy every byte', '8 0 0 0', '1 1 1 0 8 10 11 12 13 14 15 16 17'),
         ('Direct transfer', '1 1 0 0', '1 0 0 0 1 10')],
        ['Identical function pointers can still operate on different allocator contexts. Which pointer identifies the pool?',
         'On the cross-pool path, acquire the new block, copy while the old one is live, then release it. Clear the source only after success.'],
        'Each block must return to its own pool. Distinct pools require a copy even if their functions are identical. This check uses instrumented pools and leaves binary compatibility to a separate build.',
        level='Advanced', helpers="""#include <stddef.h>
#include <string.h>
struct pool {
    void *ctx;
    unsigned char *(*get)(void *ctx, size_t n);
    void (*put)(void *ctx, unsigned char *bytes);
};
struct packet { struct pool *pool; size_t n; unsigned char *bytes; };
""")

    yield _variation('C121.1', 'Catch the first wrong range query', 23,
        """A faster index proposes totals for a set of queries. Implement a reference check over the original, unsorted events. For each query in order, sum units where the channel matches and `lo <= tick < hi`. Count every matching row, including duplicates. Events can arrive in any order. A query with lo equal to hi selects nothing.

Return the zero-based index of the first proposed total that differs. Write the true total for that query to `*actual`. If all match, return the number of queries and preserve `*actual`. This checks workload equivalence, with no timing claim.

Run takes n events and m queries (counts 0–32). Then come n rows of tick, channel, units and m rows of lo, hi, channel, proposed total. Event fields, bounds and channels are unsigned 32-bit values. Proposed totals fit unsigned 64 bits. The driver prints the returned index and actual, initially 91.""",
        'size_t audit(const struct event rows[], size_t n, const struct query qs[], size_t m, uint64_t *actual)',
        '(void)rows; (void)n; (void)qs; (void)m; (void)actual;\nreturn 0;',
        """for (size_t j = 0; j < m; ++j) {
    uint64_t total = 0;
    for (size_t i = 0; i < n; ++i) {
        if (rows[i].channel == qs[j].channel &&
            qs[j].lo <= rows[i].tick && rows[i].tick < qs[j].hi)
            total += rows[i].units;
    }
    if (total != qs[j].proposed) {
        *actual = total;
        return j;
    }
}
return m;""",
        r"""
#include <inttypes.h>
int main(void) {
    size_t n, m;
    struct event a[32];
    struct query q[32];
    if (scanf("%zu%zu", &n, &m) != 2 || n > 32 || m > 32) return 1;
    for (size_t i = 0; i < n; ++i)
        if (scanf("%" SCNu32 "%" SCNu32 "%" SCNu32,
                  &a[i].tick, &a[i].channel, &a[i].units) != 3) return 1;
    for (size_t i = 0; i < m; ++i)
        if (scanf("%" SCNu32 "%" SCNu32 "%" SCNu32 "%" SCNu64,
                  &q[i].lo, &q[i].hi, &q[i].channel, &q[i].proposed) != 4) return 1;
    uint64_t actual = 91;
    size_t at = audit(a, n, q, m, &actual);
    printf("%zu %" PRIu64 "\n", at, actual);
}""",
        [('Earlier query agrees', '3 2\n7 2 6\n4 2 8\n4 1 9\n4 7 2 8\n4 8 2 13', '1 14'),
         ('Lower edge included', '2 1\n6 3 100\n5 3 7\n5 6 3 7', '1 91'),
         ('Repeated events', '3 1\n8 2 4\n8 2 4\n8 2 4\n8 9 2 4', '0 12'),
         ('No queries', '1 0\n1 8 13', '0 91'),
         ('No events', '0 2\n0 5 1 0\n3 4 2 8', '1 0'),
         ('Only the first difference', '1 3\n7 5 4\n0 8 5 3\n1 3 6 5\n0 10 5 9', '0 4'),
         ('Wide sum', '2 1\n1 1 4294967295\n0 1 4294967295\n0 2 1 4294967294', '0 8589934590'),
         ('Wide proposal matches', '2 1\n0 1 4294967295\n1 1 1\n0 2 1 4294967296', '1 91'),
         ('No shared accumulator', '2 3\n3 1 7\n1 2 5\n1 4 1 7\n3 3 1 0\n0 2 2 5', '3 91')],
        ['Try one row on each endpoint and two identical rows strictly inside the interval.',
         'Start a wide sum from zero for each query. Only publish it after checking the final row and finding a discrepancy.'],
        'A single aggregate across queries can hide two offsetting errors. Reporting the first divergent query makes a fast implementation easier to diagnose before comparing speed.',
        helpers="""#include <stdint.h>
#include <stddef.h>
struct event { uint32_t tick, channel, units; };
struct query { uint32_t lo, hi, channel; uint64_t proposed; };
""")

    yield _variation('C122.4', 'Retire acknowledged bytes exactly once', 22,
        """A relay sometimes discards a second group of bytes when a peer repeats a receipt. The receipt gives the absolute offset of the first byte still needed. The old implementation mistook this offset for a count.

Each window holds up to eight outstanding bytes in an eight-slot ring. `first` is the absolute offset of its oldest byte, `used` the number outstanding and `slot` the ring index of that oldest byte. Starting windows are valid. The exclusive end fits uint64_t.

Implement `ack`. A receipt at or below first is stale or duplicate. Return 0 without change. A receipt beyond the exclusive end is impossible. Return −1 without change. Otherwise discard exactly the acknowledged prefix and return 1. Advance first and slot by the number discarded, wrapping slot modulo eight. Keep the resulting slot even when the ring empties.

Run takes A's first, used and slot followed by pairs of session ID and receipt offset. ID 0 selects A, 1 selects B. B starts at first 10, used 4 and slot 7. For each receipt the driver prints the status and that session's new first, used and slot. Only the state transition is checked.""",
        'int ack(struct window *w, uint64_t receipt)',
        '(void)w; (void)receipt;\nreturn 0;',
        """if (receipt <= w->first) return 0;
uint64_t count = receipt - w->first;
if (count > w->used) return -1;
w->first = receipt;
w->used -= (unsigned)count;
w->slot = (w->slot + (unsigned)count) % 8;
return 1;""",
        r"""
#include <inttypes.h>
int main(void) {
    struct window pair[2] = {{0,0,0}, {10,4,7}};
    if (scanf("%" SCNu64 "%u%u", &pair[0].first, &pair[0].used, &pair[0].slot) != 3 ||
        pair[0].used > 8 || pair[0].slot >= 8 || UINT64_MAX - pair[0].first < pair[0].used) return 1;
    unsigned id;
    uint64_t receipt;
    while (scanf("%u%" SCNu64, &id, &receipt) == 2) {
        if (id > 1) return 1;
        struct window *w = pair + id;
        int status = ack(w, receipt);
        printf("%d %" PRIu64 " %u %u\n", status, w->first, w->used, w->slot);
    }
}""",
        [('Receipt repeated', '100 5 6 0 103 0 103 0 105', '1 103 2 1\n0 103 2 1\n1 105 0 3'),
         ('Earlier than the retained bytes', '4 4 5 0 2', '0 4 4 5'),
         ('Two sessions', '0 4 2 1 11 0 3 1 14 0 4', '1 11 3 0\n1 3 1 5\n1 14 0 3\n1 4 0 6'),
         ('Entire ring', '0 8 3 0 8 0 8', '1 8 0 3\n0 8 0 3'),
         ('Impossible then valid', '6 2 0 0 9 0 7', '-1 6 2 0\n1 7 1 1'),
         ('Initially empty', '10 0 1 0 11 0 10', '-1 10 0 1\n0 10 0 1'),
         ('Wide receipt', '0 8 4 0 4294967297', '-1 0 8 4'),
         ('Last possible offset', '18446744073709551613 2 7 0 18446744073709551615',
          '1 18446744073709551615 0 1')],
        ['Replay a duplicate receipt on paper. Which offset now identifies the oldest outstanding byte?',
         'Compare the receipt with first before subtracting. Check the full-width difference against used before narrowing it to advance the ring.'],
        'The difference between two absolute offsets is a byte count. Updating first to the acknowledged offset makes a repeated report harmless. Testing two sessions catches state that leaks between callers.',
        helpers="""#include <stdint.h>
struct window { uint64_t first; unsigned used, slot; };
""")
