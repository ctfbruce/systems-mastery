"""Short projects on concurrency, bounded storage and a live event stream."""

from textwrap import dedent


def _step(skill, title, explain, prompt, code, initial, answer, hints, takeaway,
          harness, cases, *, threads=False, **extras):
    """Keep the scaffold identical on both sides of the learner's edit."""
    def render(edit):
        line = next(s for s in code.splitlines() if '@edit@' in s)
        indent = line[:len(line) - len(line.lstrip())]
        block = dedent(edit).strip().replace('\n', '\n' + indent)
        return code.strip().replace('@edit@', block) + '\n'

    step = dict(skill=skill, title=title, explain=explain, prompt=prompt,
                starter=render(initial), solution=render(answer), hints=hints,
                takeaway=takeaway, harness='#include <stdio.h>\n' + harness.strip() + '\n',
                cases=cases, **extras)
    if threads:
        step['environment'] = 'threads'
    return step


_THREADS = [
    _step(
        'C117.1', 'Give each worker a home',
        'Two disk requests can finish in either order. Each worker gets a pointer to its own job. '
        'The caller keeps both jobs alive until `pthread_join` reports completion. '
        'The `void *` parameter can carry the address of either job.',
        'Return the address of job `i` for `pthread_create`. We verify both addresses before starting '
        'the workers. Input gives two block counts. Each worker adds two ticks of startup time, '
        'and the caller prints the estimates in submission order.',
        """
struct job { int blocks, ticks; };

void *argument(struct job jobs[2], int i) {
    @edit@
}
""", """
        (void)i;
        return &jobs[0];
        """, 'return &jobs[i];',
        ['The original passes the very same address to both workers. Which argument tells them apart?',
         'Use `&` to take the address after indexing the array with the worker number.'],
        'A join lets the caller see the completed write. Separate result slots keep both workers independent.',
        r"""
#include <pthread.h>
#include <stdlib.h>
static void *worker(void *arg) {
    struct job *j = arg;
    j->ticks = j->blocks + 2;
    return NULL;
}
int main(void) {
    struct job jobs[2] = {0};
    pthread_t ids[2];
    void *args[2];
    if (scanf("%d%d", &jobs[0].blocks, &jobs[1].blocks) != 2) return 1;
    for (int i = 0; i < 2; ++i) {
        args[i] = argument(jobs, i);
        if (args[i] != &jobs[i]) {
            printf("Worker %d needs its own job.\n", i);
            return 0;
        }
    }
    for (int i = 0; i < 2; ++i)
        if (pthread_create(&ids[i], NULL, worker, args[i])) abort();
    for (int i = 0; i < 2; ++i)
        if (pthread_join(ids[i], NULL)) abort();
    printf("%d %d\n", jobs[0].ticks, jobs[1].ticks);
}
""",
        [('Different jobs', '3 7', '5 9'), ('Zero blocks', '0 4', '2 6'),
         ('Submission order', '17 1', '19 3')], threads=True),
    _step(
        'C117.2', 'Hand out the spare pages',
        'Four workers scan consecutive pages. Integer division gives each a base count. '
        'The remainder is the number of extra pages. For six pages, imagine dealing out four, then another two.',
        'Return the count for worker `i` (0–3). Hand the extras to the lowest indices, one each. '
        'We print all four counts for each input size.',
        """
unsigned pages(unsigned n, unsigned i) {
    unsigned extra = n % 4;
    return n / 4 + @edit@;
}
""", '(i == extra)', '(i < extra)',
        ['For six pages, workers 0 and 1 both get an extra. Worker 2 gets none.',
         'In C a true comparison contributes 1. Which indices come before `extra`?'],
        'Starting each range after the preceding count covers the input once, even when some workers have nothing to do.',
        r"""
int main(void) {
    unsigned n;
    if (scanf("%u", &n) != 1) return 1;
    for (unsigned i = 0; i < 4; ++i)
        printf("%u%c", pages(n, i), i == 3 ? '\n' : ' ');
}
""",
        [('Two spare pages', '6', '2 2 1 1'), ('One page', '1', '1 0 0 0'),
         ('Empty batch', '0', '0 0 0 0'), ('Full rounds', '16', '4 4 4 4'),
         ('Uneven batch', '17', '5 4 4 4')]),
    _step(
        'C117.7', 'Defuse a lock cycle',
        'A transfer grabs two account locks. Alice grabs 3 and needs 8. Bob grabs 8 and needs 3. '
        'Both can wait forever. Agreeing on the same order breaks the cycle.',
        'Plan the acquisitions for two nonnegative account IDs. Write the smaller ID into `first` and the larger into '
        '`second`. For a self-transfer set `second` to −1 so the caller locks only once.',
        """
struct plan { int first, second; };

struct plan locks(int from, int to) {
    @edit@
}
""", 'return (struct plan){from, to};',
        """
        if (from == to) return (struct plan){from, -1};
        if (from < to) return (struct plan){from, to};
        return (struct plan){to, from};
        """,
        ['Draw the sequences for 8 → 3 and 3 → 8. They must match.',
         'Handle equality first. A compound literal such as `(struct plan){to, from}` returns both IDs.'],
        'Lock ordering works across callers only when every path follows the same rule.',
        r"""
int main(void) {
    int a, b;
    if (scanf("%d%d", &a, &b) != 2) return 1;
    struct plan p = locks(a, b);
    printf("%d %d\n", p.first, p.second);
}
""",
        [('Reverse transfer', '8 3', '3 8'), ('Forward transfer', '3 8', '3 8'),
         ('Self-transfer', '5 5', '5 -1'), ('First account', '4 0', '0 4')]),
    _step(
        'C117.5', 'Wake up and look again',
        'A sleeping reader can wake up while its queue is still empty. A condition wait releases the lock '
        'while sleeping and retakes it before returning. We script these wakeups so you can reproduce a rare schedule.',
        'Call `wait_once(q)` while the queue is empty and open. The script uses `.` for no change, '
        '`D` for data and `X` for close. We print how many waits ran, then the reason for stopping.',
        """
struct queue { int full, closed; };
void wait_once(struct queue *q);

void await_item(struct queue *q) {
    @edit@ (!q->full && !q->closed)
        wait_once(q);
}
""", 'if', 'while',
        ['On `..D`, how many times will an `if` test the condition?',
         'Choose the control statement that tests the same condition after every wakeup.'],
        'The queue state decides when to proceed. A wakeup gives you another chance to inspect it.',
        r"""
static char script[33];
static int waits;
void wait_once(struct queue *q) {
    if (waits == 32 || !script[waits]) { q->closed = 1; return; }
    char c = script[waits++];
    if (c == 'D') q->full = 1;
    if (c == 'X') q->closed = 1;
}
int main(void) {
    if (scanf("%32s", script) != 1) return 1;
    struct queue q = {0};
    await_item(&q);
    printf("%d %s\n", waits, q.full ? "data" : q.closed ? "closed" : "still empty");
}
""",
        [('Early wakeups', '..D', '3 data'), ('Close while empty', '.X', '2 closed'),
         ('Data on the first wake', 'D.X', '1 data'), ('Immediate close', 'XD', '1 closed')]),
    _step(
        'C117.6', 'Drain the last message',
        'Build the receiving side of a one-slot mailbox. A producer can close the mailbox immediately after '
        'posting. The waiting reader still owns the right to that final message. The caller holds the mutex here.',
        'Return 1 after moving a waiting value into `*out` and clearing `full`. With no value, return 0 if closed '
        'or −1 if open and leave the output untouched. Input is `full closed value`. We try twice, starting each output at 99.',
        """
struct box { int full, closed, value; };

int receive(struct box *q, int *out) {
    @edit@
}
""", """
        (void)out;
        return q->closed ? 0 : -1;
        """,
        """
        if (!q->full) return q->closed ? 0 : -1;
        *out = q->value;
        q->full = 0;
        return 1;
        """,
        ['Draw the four states. Both full states have the same next action.',
         'Handle an empty slot first. The success path writes the payload and frees the slot for the next call.'],
        'Close ends admission. A consumer can drain earlier work. In the threaded version, notify waiting writers after freeing a slot.',
        r"""
int main(void) {
    struct box q;
    if (scanf("%d%d%d", &q.full, &q.closed, &q.value) != 3) return 1;
    for (int i = 0; i < 2; ++i) {
        int out = 99;
        int code = receive(&q, &out);
        printf("%d %d\n", code, out);
    }
}
""",
        [('Closed with one item', '1 1 42', '1 42\n0 99'),
         ('Open with a zero', '1 0 0', '1 0\n-1 99'),
         ('Open and waiting', '0 0 3', '-1 99\n-1 99'),
         ('Drained', '0 1 4', '0 99\n0 99')]),
]


# Run one scripted peer at a time. Record the actual object and order passed
# to the C17 operations, even when a learner uses helper functions or aliases.
# Define our wrappers before redirecting the public macros so each argument
# is evaluated once and the underlying operations still go to <stdatomic.h>.
_FETCH_ADD = r"""
#include <stdatomic.h>
static _Atomic unsigned *ticket_counter;
static unsigned increments;
static inline unsigned issue_add(volatile _Atomic unsigned *p, unsigned n, memory_order order) {
    if (p == ticket_counter && n == 1) ++increments;
    return atomic_fetch_add_explicit(p, n, order);
}
#undef atomic_fetch_add_explicit
#undef atomic_fetch_add
#define atomic_fetch_add_explicit(p, n, order) issue_add((p), (n), (order))
#define atomic_fetch_add(p, n) issue_add((p), (n), memory_order_seq_cst)
"""

_TRACE_ATOMICS = r"""
#include <stdatomic.h>
#include <stdio.h>
#include <stdlib.h>
typedef @type@ trace_value;
static void trace_access(const volatile void *p, int store, trace_value v, memory_order order);
static void trace_error(const char *message) {
    puts(message);
    exit(0);
}
static inline trace_value trace_load(const volatile _Atomic trace_value *p, memory_order order) {
    if (order != memory_order_relaxed && order != memory_order_consume &&
        order != memory_order_acquire && order != memory_order_seq_cst)
        trace_error("Invalid order for an atomic load.");
    trace_value v = atomic_load_explicit(p, order);
    trace_access(p, 0, v, order);
    return v;
}
static inline void trace_store(volatile _Atomic trace_value *p, trace_value v, memory_order order) {
    if (order != memory_order_relaxed && order != memory_order_release && order != memory_order_seq_cst)
        trace_error("Invalid order for an atomic store.");
    atomic_store_explicit(p, v, order);
    trace_access(p, 1, v, order);
}
#undef atomic_load_explicit
#undef atomic_store_explicit
#undef atomic_load
#undef atomic_store
#define atomic_load_explicit(p, order) trace_load((p), (order))
#define atomic_store_explicit(p, v, order) trace_store((p), (v), (order))
#define atomic_load(p) trace_load((p), memory_order_seq_cst)
#define atomic_store(p, v) trace_store((p), (v), memory_order_seq_cst)
"""

_ACCESS_API = ('Use `atomic_load` and `atomic_store` or their `_explicit` forms so the checker can observe '
               'the handoff. Sequentially consistent operations also work. ')


_ATOMICS = [
    _step(
        'C118.1', 'Sell two tickets',
        'Two CPUs can both read 7 before either writes 8. An atomic fetch-add claims the old number '
        'and changes the counter in one operation. Relaxed ordering is enough when we only need unique numbers.',
        'Issue one ticket with `atomic_fetch_add_explicit` or `atomic_fetch_add`. Return the old number and advance by one. '
        'Input sets the first ticket. We print two issued numbers and the next available number.',
        """
#include <stdatomic.h>

unsigned issue(_Atomic unsigned *next) {
    return @edit@;
}
""", 'atomic_load_explicit(next, memory_order_relaxed)',
        'atomic_fetch_add_explicit(next, 1, memory_order_relaxed)',
        ['A load leaves the counter unchanged. The argument after the pointer is the amount to add.',
         'Fetch-add already returns the old value. Keep `memory_order_relaxed` as its final argument.'],
        'The update is indivisible. A separate payload still needs a publication protocol.',
        r"""
int main(void) {
    unsigned n;
    if (scanf("%u", &n) != 1) return 1;
    _Atomic unsigned counter = n;
    ticket_counter = &counter;
    unsigned a = issue(&counter);
    if (increments != 1) { puts("Use a single fetch-add of one on the shared counter."); return 0; }
    unsigned b = issue(&counter);
    if (increments != 2) { puts("Each call needs a fetch-add of one on the shared counter."); return 0; }
    printf("%u %u %u\n", a, b, atomic_load(&counter));
}
""",
        [('Counter at seven', '7', '7 8 9'), ('First two', '0', '0 1 2'),
         ('Three digits', '99', '99 100 101')], version=2, prelude=_FETCH_ADD),
    _step(
        'C118.2', 'Ring the bell last',
        'A network worker writes a packet length, then raises a ready flag. A release store on the flag '
        'can publish earlier writes to an acquiring reader. The supplied `announce` records the length at that instant.',
        'Move the release announcement after the payload write. Input is the new length. '
        'We print the payload at announcement and `release` for either release or sequentially consistent ordering.',
        """
#include <stdatomic.h>
struct slot { int length; _Atomic int ready; };
void announce(struct slot *s, memory_order order);

void publish(struct slot *s, int n) {
    @edit@
}
""", """
        announce(s, memory_order_release);
        s->length = n;
        """,
        """
        s->length = n;
        announce(s, memory_order_release);
        """,
        ['Stop at the call to `announce`. What length has the producer set so far?',
         'Switch the two lines. The reader may run as soon as ready becomes visible.'],
        'An acquire load that observes this release orders the earlier payload write before the reader’s later access.',
        r"""
void announce(struct slot *s, memory_order order) {
    int releases = order == memory_order_release || order == memory_order_seq_cst;
    printf("%d %s\n", s->length, releases ? "release" : "other");
    if (releases)
        atomic_store_explicit(&s->ready, 1, order);
}
int main(void) {
    int n;
    if (scanf("%d", &n) != 1) return 1;
    struct slot s = { .length = -1, .ready = 0 };
    publish(&s, n);
    if (!atomic_load(&s.ready) || s.length != n) puts("incomplete");
}
""",
        [('Short packet', '48', '48 release'), ('Empty payload', '0', '0 release'),
         ('Large packet', '4096', '4096 release')], version=2),
    _step(
        'C118.3', 'Give the slot back',
        'After publication the producer must wait for permission to reuse the slot. The consumer can '
        'give permission by clearing ready with a release store after it copies the value. The producer must acquire that zero.',
        'Acquire a set flag, copy the value and release the slot by clearing the flag. ' +
        _ACCESS_API + 'Input is `ready length`. '
        'Two reads start with outputs of −1. We print each status and output, then the final flag.',
        """
#include <stdatomic.h>
struct slot { int length; _Atomic int ready; };

int read_once(struct slot *s, int *out) {
    if (!atomic_load_explicit(&s->ready, memory_order_acquire))
        return 0;
    *out = s->length;
    @edit@
    return 1;
}
""", '/* Acknowledge the copy here. */',
        'atomic_store_explicit(&s->ready, 0, memory_order_release);',
        ['The second call must see an empty slot even when the length was zero.',
         'Use `atomic_store_explicit` on the ready flag with value 0 and `memory_order_release`.'],
        'The simulated producer makes the length visible on acquisition and reuses the slot on release. '
        'Explain why the real producer must acquire the cleared flag before overwriting the length.',
        r"""
static struct slot *observed;
static int payload, acquired, acknowledged;
static void trace_access(const volatile void *p, int store, int v, memory_order order) {
    if (!observed || p != &observed->ready) return;
    if (!store) {
        if (v && (order == memory_order_acquire || order == memory_order_seq_cst)) {
            observed->length = payload;
            acquired = 1;
        }
        return;
    }
    if (!acquired) trace_error("Acquire the set ready flag before acknowledging.");
    if (order != memory_order_release && order != memory_order_seq_cst)
        trace_error("Clear ready with a release store so the producer can reuse the slot.");
    if (v != 0 || acknowledged) trace_error("Clear ready once after copying the payload.");
    acknowledged = 1;
    observed->length = !payload;  /* Model immediate reuse. A saved local copy remains valid. */
}
int main(void) {
    int ready, n;
    if (scanf("%d%d", &ready, &n) != 2) return 1;
    struct slot s = { .length = !n, .ready = ready };
    payload = n;
    for (int i = 0; i < 2; ++i) {
        int out = -1;
        int available = s.ready;
        observed = &s;
        acquired = acknowledged = 0;
        int ok = read_once(&s, &out);
        observed = NULL;
        if (available && !acquired) trace_error("Load ready with acquire ordering before reading the payload.");
        if (available && !acknowledged) trace_error("Use an atomic release store to clear ready after the copy.");
        if (available && out != n) trace_error("Copy the payload after acquisition and before releasing the slot.");
        printf("%d %d\n", ok, out);
    }
    printf("ready %d\n", atomic_load(&s.ready));
}
""",
        [('Read only once', '1 12', '1 12\n0 -1\nready 0'),
         ('Empty slot', '0 7', '0 -1\n0 -1\nready 0'),
         ('Zero length', '1 0', '1 0\n0 -1\nready 0')], version=2, prelude=_TRACE_ATOMICS.replace('@type@', 'int')),
    _step(
        'C118.4', 'Keep one place empty',
        'A three-slot ring uses `head` for the next read and `tail` for the next write. '
        'Equal positions mean empty. Reserve one space so a full ring has a different shape.',
        'Return 1 when advancing tail would hit head, otherwise 0. Both input positions range from 0 to 2. '
        'Check the seam between 2 and 0.',
        """
int full(unsigned head, unsigned tail) {
    return @edit@;
}
""", 'tail + 1 == head', '(tail + 1) % 3 == head',
        ['For head 0 and tail 2, both usable slots are occupied.',
         'Use a remainder after adding one to tail. Then compare the wrapped result with head.'],
        'Keeping one position free buys a simple full test and gives each thread its own cursor.',
        r"""
int main(void) {
    unsigned h, t;
    if (scanf("%u%u", &h, &t) != 2) return 1;
    printf("%d\n", full(h, t));
}
""",
        [(f'Head {h}, tail {t}', f'{h} {t}', str(int((h, t) in ((0, 2), (1, 0), (2, 1)))))
         for h in range(3) for t in range(3)]),
    _step(
        'C118.5', 'Publish a burst',
        'Build the producer side of a three-slot ring. Only this producer changes tail. '
        'The supplied consumer reads the payload before releasing head. Acquiring head lets us reuse the freed storage.',
        'Finish `offer`. Reject a full ring with 0. Otherwise acquire head before writing the old tail slot, '
        'release the new tail and return 1. ' +
        _ACCESS_API + 'Each digit tries a push. A dash pops. We print each outcome in order.',
        """
#include <stdatomic.h>
struct ring { int data[3]; _Atomic unsigned head, tail; };

int offer(struct ring *q, int value) {
    unsigned t = atomic_load_explicit(&q->tail, memory_order_relaxed);
    unsigned next = (t + 1) % 3;
    if (next == atomic_load_explicit(&q->head, memory_order_acquire))
        return 0;
    @edit@
}
""", """
        (void)value;
        return 0;
        """,
        """
        q->data[t] = value;
        atomic_store_explicit(&q->tail, next, memory_order_release);
        return 1;
        """,
        ['For `123-`, the first two digits enter. The third has to wait. The first pop must return 1.',
         'Write `q->data[t]` before `atomic_store_explicit(&q->tail, next, memory_order_release)`.'],
        'The driver checks the requested memory orders and samples the slot at publication. '
        'For a concurrent ring, explain both release/acquire pairs and name the single writer of each cursor.',
        r"""
static struct ring *observed;
static unsigned slot_index, next_tail;
static int payload, acquired, published;
static void trace_access(const volatile void *p, int store, unsigned v, memory_order order) {
    if (!observed) return;
    if (!store) {
        if (p == &observed->head && (order == memory_order_acquire || order == memory_order_seq_cst)) {
            if (!acquired && observed->data[slot_index] != -1)
                trace_error("Acquire head before writing the slot.");
            acquired = 1;
        }
        return;
    }
    if (p == &observed->head) trace_error("Only the consumer may update head.");
    if (p != &observed->tail) return;
    if (!acquired) trace_error("Load head with acquire ordering before reusing a slot.");
    if (order != memory_order_release && order != memory_order_seq_cst)
        trace_error("Publish tail with a release store so the consumer sees the payload.");
    if (published || v != next_tail || v == observed->head)
        trace_error("Publish exactly one new tail and only when space is available.");
    if (observed->data[slot_index] != payload) trace_error("Write the payload before publishing tail.");
    published = 1;
}

static int checked_offer(struct ring *q, int value) {
    unsigned initial_head = q->head;
    slot_index = q->tail;
    if (initial_head >= 3 || slot_index >= 3) trace_error("Keep both positions within the ring.");
    next_tail = (slot_index + 1) % 3;
    payload = value;
    q->data[slot_index] = -1; /* Tail is always unused. Every offered digit differs from this marker. */
    observed = q;
    acquired = published = 0;
    int ok = offer(q, value);
    observed = NULL;
    if (ok != 0 && ok != 1) trace_error("Return 1 on success or 0 when full.");
    if (ok && !published) trace_error("Use an atomic release store to publish the new tail.");
    if (!ok && (published || q->data[slot_index] != -1)) trace_error("Do not change the ring on failure.");
    if (q->head != initial_head || q->tail != (ok ? next_tail : slot_index))
        trace_error("Only a successful offer advances tail. Leave head untouched.");
    return ok;
}

int main(void) {
    struct ring q = {0};
    char c;
    while (scanf(" %c", &c) == 1) {
        if (c >= '0' && c <= '9') {
            puts(checked_offer(&q, c - '0') ? "in" : "full");
        } else if (c == '-') {
            unsigned h = atomic_load_explicit(&q.head, memory_order_relaxed);
            if (h == atomic_load_explicit(&q.tail, memory_order_acquire)) {
                puts("empty");
                continue;
            }
            if (h >= 3) return 1;
            printf("out %d\n", q.data[h]);
            atomic_store_explicit(&q.head, (h + 1) % 3, memory_order_release);
        } else return 1;
    }
}
""",
        [('Backpressure', '123---', 'in\nin\nfull\nout 1\nout 2\nempty'),
         ('Two wraps', '12-3-4-5-6--', 'in\nin\nout 1\nin\nout 2\nin\nout 3\nin\nout 4\nin\nout 5\nout 6'),
         ('Zero is data', '-0--', 'empty\nin\nout 0\nempty'),
         ('Full after wrap', '67-89--', 'in\nin\nout 6\nin\nfull\nout 7\nout 8')],
        version=2, prelude=_TRACE_ATOMICS.replace('@type@', 'unsigned')),
]


_ARENAS = [
    _step(
        'C119.1', 'Rescue a reading',
        'A driver reuses its scratch buffer for every sample. A pointer into it still points to the same '
        'address after reuse, but the next batch can change the bytes at that address.',
        'Keep the first reading in `saved` before the second reading takes its place. '
        'We print the saved reading and the current reading.',
        """
struct session { int saved; };

void keep(struct session *s, int *scratch, int next) {
    @edit@
}
""", """
        *scratch = next;
        s->saved = *scratch;
        """,
        """
        s->saved = *scratch;
        *scratch = next;
        """,
        ['For input `31 32`, which line destroys the only copy of 31?',
         'Copy the value into session storage before writing the next sample into scratch.'],
        'A reset can discard a whole batch at once when every longer-lived value already has its own home.',
        r"""
int main(void) {
    int sample, next;
    struct session s = {0};
    if (scanf("%d%d", &sample, &next) != 2) return 1;
    keep(&s, &sample, next);
    printf("%d %d\n", s.saved, sample);
}
""",
        [('Consecutive readings', '31 32', '31 32'), ('Next batch is empty', '7 0', '7 0'),
         ('Signed readings', '-4 6', '-4 6')]),
    _step(
        'C119.2', 'Claim a slice',
        'A bump allocator keeps just the offset of the next unused byte. For this step, every request fits. '
        'If the first three bytes are busy, the next allocation starts at offset 3.',
        'Return the starting offset of the new slice while advancing the cursor. Input is the starting cursor '
        'and two positive sizes. We print both slice starts and the final cursor.',
        """
#include <stddef.h>

size_t reserve(size_t *cursor, size_t bytes) {
    @edit@
}
""", """
        *cursor += bytes;
        return *cursor;
        """,
        """
        size_t start = *cursor;
        *cursor += bytes;
        return start;
        """,
        ['Draw the slice [3, 7). Which number belongs to the next allocation?',
         'Save the old cursor in a local variable. Return that saved value after the increment.'],
        'Each slice ends where the next one starts. Capacity checks make this tiny allocator usable on untrusted lengths.',
        r"""
int main(void) {
    size_t used, a, b;
    if (scanf("%zu%zu%zu", &used, &a, &b) != 3) return 1;
    size_t first = reserve(&used, a);
    size_t second = reserve(&used, b);
    printf("%zu %zu %zu\n", first, second, used);
}
""",
        [('Nonempty arena', '3 4 2', '3 7 9'), ('Adjacent bytes', '0 1 1', '0 1 2'),
         ('Two pages', '0 4096 4096', '0 4096 8192')]),
    _step(
        'C119.3', 'Reject an impossible alignment',
        'The padding calculation from C109 can align an offset within an arena. It also needs a promise '
        'about the base address. A base divisible by eight can guarantee alignments of 1, 2, 4 and 8.',
        'Read the cursor and a requested alignment. Return the required padding for those four supported values '
        'or −1 for any other request. Check support before calculating a remainder.',
        """
#include <stddef.h>

int padding(size_t cursor, size_t align) {
    if (@edit@) return -1;
    size_t offset = cursor % align;
    return offset == 0 ? 0 : (int)(align - offset);
}
""", 'align == 0 || align > 8', 'align == 0 || 8 % align != 0',
        ['An eight-byte boundary could be at address 16. Is that also a multiple of three?',
         'Reject zero first. Every supported alignment divides eight exactly.'],
        'An aligned offset alone cannot rescue a base that lacks the requested guarantee.',
        r"""
int main(void) {
    size_t pos, align;
    if (scanf("%zu%zu", &pos, &align) != 2) return 1;
    printf("%d\n", padding(pos, align));
}
""",
        [('Unsupported divisor', '3 3', '-1'), ('Already aligned', '8 8', '0'),
         ('After one byte', '1 4', '3'), ('One byte short', '15 8', '1'),
         ('Byte alignment', '9 1', '0'), ('Word pair', '3 2', '1'),
         ('Over-aligned', '0 16', '-1'), ('Zero alignment', '3 0', '-1')]),
    _step(
        'C119.4', 'Test the room before adding',
        'The arena stores byte counts as unsigned 64-bit offsets. Adding one to its maximum wraps to zero. A check that adds first '
        'can admit an impossibly large packet. Subtraction is safe once we know the cursor is within capacity.',
        'Reject a zero-size request, a cursor beyond capacity or a request that won’t fit. Return 0 and leave '
        'the cursor unchanged on failure. Otherwise advance and return 1. Input is `capacity cursor size`.',
        """
#include <stdint.h>

int try_bytes(uint64_t cap, uint64_t *used, uint64_t n) {
    if (@edit@) return 0;
    *used += n;
    return 1;
}
""", '!n || *used + n > cap', '!n || *used > cap || n > cap - *used',
        ['Compute what `1 + UINT64_MAX` does before the comparison runs.',
         'Reject a bad cursor first. Then compare `n` against the remaining `cap - *used` bytes.'],
        'Short-circuit evaluation makes the room calculation safe. Equality still allows a perfect fit.',
        r"""
#include <inttypes.h>
int main(void) {
    uint64_t cap, used, n;
    if (scanf("%" SCNu64 "%" SCNu64 "%" SCNu64, &cap, &used, &n) != 3) return 1;
    int ok = try_bytes(cap, &used, n);
    printf("%d %" PRIu64 "\n", ok, used);
}
""",
        [('Length wraps', '8 1 18446744073709551615', '0 1'),
         ('Exact fit', '8 3 5', '1 8'), ('One byte over', '8 3 6', '0 3'),
         ('Broken cursor', '4 5 1', '0 5'), ('Zero-size policy', '4 2 0', '0 2'),
         ('Largest legal request', '18446744073709551615 0 18446744073709551615', '1 18446744073709551615')]),
    _step(
        'C119.5', 'Reserve an entire record',
        'A record needs a two-byte header, padding to a four-byte boundary, then a nonempty body. '
        'One failed field must leave the whole record unclaimed. Until the last check passes, keep the new offset private.',
        'Use `claim` on a local copy of the cursor. Commit only if header, padding and body all fit. '
        'Return 1 for success or 0 for failure. Input starts with capacity and cursor, then body sizes. '
        'We print each status and the cursor after it.',
        """
#include <stddef.h>

/* Zero padding is fine. Callers decide if a zero body is valid. */
int claim(size_t cap, size_t *p, size_t n) {
    if (*p > cap || n > cap - *p) return 0;
    *p += n;
    return 1;
}

int record(size_t cap, size_t *used, size_t body) {
    @edit@
}
""", 'return claim(cap, used, body);',
        """
        size_t p = *used;
        if (!body || !claim(cap, &p, 2)) return 0;
        size_t pad = (4 - p % 4) % 4;
        if (!claim(cap, &p, pad) || !claim(cap, &p, body)) return 0;
        *used = p;
        return 1;
        """,
        ['For capacity 8 at cursor 0, the first body starts at 4. A body of 5 must leave the cursor at 0.',
         'After claiming the header, `(4 - p % 4) % 4` gives the padding. Pass `&p` into every claim.'],
        'A single final assignment publishes the reservation. A failed record leaves every earlier slice in place.',
        r"""
int main(void) {
    size_t cap, used, body;
    if (scanf("%zu%zu", &cap, &used) != 2) return 1;
    while (scanf("%zu", &body) == 1) {
        int ok = record(cap, &used, body);
        printf("%d %zu\n", ok, used);
    }
}
""",
        [('Rollback then retry', '8 0 5 4', '0 0\n1 8'),
         ('Header already aligns', '16 2 1 8', '1 5\n1 16'),
         ('Padding fails', '6 3 1', '0 3'), ('No room for header', '5 4 1', '0 4'),
         ('Invalid lengths', '12 0 0 13 2 4', '0 0\n0 0\n1 6\n1 12')]),
]


_LIBRARIES = [
    _step(
        'C120.2', 'Work behind a header',
        'A forward declaration lets a public header name a structure without exposing its fields. '
        'Clients carry a pointer and use functions to ask questions. The library can replace its internal data structure.',
        'Use the public `entries` function to return the number of archived events. Input is the number '
        'of live events and the number already archived.',
        """
struct log;
unsigned entries(const struct log *archive);

unsigned total(unsigned live, const struct log *archive) {
    (void)archive;
    return live + @edit@;
}
""", '0', 'entries(archive)',
        ['The pointer already has the type expected by `entries`.',
         'Call `entries(archive)` once. There is no need to know a private field name.'],
        'A client can count events even when the archive divides them across several internal batches.',
        r"""
struct log { unsigned batches, tail; };
unsigned entries(const struct log *archive) {
    return 8 * archive->batches + archive->tail;
}
int main(void) {
    unsigned live, count;
    if (scanf("%u%u", &live, &count) != 2) return 1;
    struct log data = { count / 8, count % 8 };
    printf("%u\n", total(live, &data));
}
""",
        [('Two sources', '3 9', '12'), ('All archived', '0 17', '17'),
         ('Empty archive', '5 0', '5'), ('Several full batches', '1 32', '33')]),
    _step(
        'C120.3', 'Transfer a packet once',
        'This API accepts ownership of a packet on success. On failure the caller keeps the packet and can retry. '
        'Setting the old pointer to null records exactly when its cleanup obligation ends.',
        'Move `*caller` to `*slot` only when the caller owns a packet and the slot is empty. '
        'Return 1 after a move or 0 with both pointers unchanged. Input flags tell us which pointers start occupied. '
        'We print the status, caller ID and slot ID. Zero denotes an empty pointer.',
        """
struct packet { int id; };

int handoff(struct packet **caller, struct packet **slot) {
    if (!*caller || *slot) return 0;
    *slot = *caller;
    @edit@
    return 1;
}
""", '/* Finish the transfer. */', '*caller = 0;',
        ['After a successful move, which pointer still looks responsible for freeing the packet?',
         'Clear the caller’s stored pointer using `*caller`. Assigning to `caller` alone changes only the parameter.'],
        'Exactly one owner remains on every path. Copying a pointer alone leaves two apparent owners.',
        r"""
int main(void) {
    int a, b;
    if (scanf("%d%d", &a, &b) != 2) return 1;
    struct packet x = {17}, y = {23};
    struct packet *caller = a ? &x : NULL, *slot = b ? &y : NULL;
    int ok = handoff(&caller, &slot);
    printf("%d %d %d\n", ok, caller ? caller->id : 0, slot ? slot->id : 0);
}
""",
        [('Successful move', '1 0', '1 0 17'), ('Full slot', '1 1', '0 17 23'),
         ('No source packet', '0 1', '0 0 23'), ('Both empty', '0 0', '0 0 0')]),
    _step(
        'C120.4', 'Preserve the first error',
        'A kernel read can fail for several reasons. The archive library gives each failure a distinct negative '
        'status. The application decides whether to log, retry or stop. It needs the original reason and position.',
        'Scan `n` per-event statuses. Return the first negative value and store its zero-based position '
        'in `*bad`. On success return 0 without changing `*bad`. The test sets it to −1.',
        """
int scan(const int *status, int n, int *bad) {
    for (int i = 0; i < n; ++i) {
        if (status[i] < 0) {
            *bad = i;
            @edit@
        }
    }
    return 0;
}
""", 'return -1;', 'return status[i];',
        ['Two failing events may mean different things to the caller.',
         'The first failing value is still available at the index written into `*bad`.'],
        'The library can propagate a useful error without printing text or terminating its host process.',
        r"""
int main(void) {
    int data[64], n = 0, bad = -1;
    while (n < 64 && scanf("%d", &data[n]) == 1) ++n;
    int result = scan(data, n, &bad);
    printf("%d %d\n", result, bad);
}
""",
        [('Two failures', '0 3 -5 -9', '-5 2'), ('Immediate error', '-28 0', '-28 0'),
         ('All good', '2 0 7', '0 -1'), ('No events', '', '0 -1')]),
    _step(
        'C120.5', 'Unwind a failed open',
        'Opening an archive here needs three handles. The supplied `open_part` returns a handle or −1. '
        'If the third call fails, the first two handles still belong to us. Closing those in reverse order also '
        'works for a shorter successful prefix.',
        'When opening fails, call `release` once per acquired handle, newest first. '
        'Input identifies the failed call (1–3), or 0 for success. We trace releases, then print the result. '
        'The successful caller takes all three handles.',
        """
int open_part(void);
void release(int handle);

int open_log(int handles[3]) {
    for (int i = 0; i < 3; ++i) {
        handles[i] = open_part();
        if (handles[i] == -1) {
            @edit@
            return 0;
        }
    }
    return 1;
}
""", '/* Close the acquired prefix. */',
        'while (i > 0) release(handles[--i]);',
        ['At the failure, `i` is the number of successfully opened handles. Which index came last?',
         'Test that `i` is positive, then decrement it before indexing the array.'],
        'One cleanup loop covers all failure points, including the case where nothing opened.',
        r"""
static int fail, calls;
int open_part(void) {
    ++calls;
    return fail == calls ? -1 : 100 + calls;
}
void release(int handle) { printf("close %d\n", handle); }
int main(void) {
    int handles[3] = {0};
    if (scanf("%d", &fail) != 1) return 1;
    if (open_log(handles))
        printf("open %d %d %d\n", handles[0], handles[1], handles[2]);
    else puts("failed");
}
""",
        [('Third open fails', '3', 'close 102\nclose 101\nfailed'),
         ('Second open fails', '2', 'close 101\nfailed'), ('First open fails', '1', 'failed'),
         ('All handles handed off', '0', 'open 101 102 103')]),
    _step(
        'C120.1', 'Ship a streaming client',
        'Give a batch tool and a live reader one public operation. A callback receives each value and returns '
        '0 to continue, 1 to stop normally or a negative error. A function pointer such as `visit` can be called just like a function.',
        'Walk the opaque archive in order using `entries` and `at` (indices start at 0). Call `visit` once per '
        'value. Return its first nonzero result immediately, or 0 at the end. The test visitor stops at 0 and '
        'reports a negative value as an error. It prints each visited value.',
        """
struct log;
int entries(const struct log *archive);
int at(const struct log *archive, int index);

int stream(const struct log *archive, int (*visit)(int)) {
    @edit@
}
""", """
        (void)archive;
        (void)visit;
        return 0;
        """,
        """
        int n = entries(archive);
        for (int i = 0; i < n; ++i) {
            int status = visit(at(archive, i));
            if (status != 0) return status;
        }
        return 0;
        """,
        ['The visitor owns the decision. Your loop only has to deliver the value and inspect the status.',
         'Save `visit(at(archive, i))` in a local variable. Repeating the call repeats its side effects.'],
        'The same library now supports a full scan, an early answer and error propagation through a small public interface.',
        r"""
struct log { int count, data[32]; };
int entries(const struct log *archive) { return archive->count; }
int at(const struct log *archive, int index) {
    return index >= 0 && index < archive->count ? archive->data[index] : -999;
}
int visitor(int x) {
    printf("visit %d\n", x);
    if (!x) return 1;
    return x < 0 ? x : 0;
}
int main(void) {
    struct log archive = {0};
    int x;
    while (archive.count < 32 && scanf("%d", &x) == 1)
        archive.data[archive.count++] = x;
    int result = stream(&archive, visitor);
    printf("status %d\n", result);
}
""",
        [('Early answer', '3 0 7', 'visit 3\nvisit 0\nstatus 1'),
         ('Error before stop', '4 -5 0', 'visit 4\nvisit -5\nstatus -5'),
         ('Full batch', '2 1', 'visit 2\nvisit 1\nstatus 0'),
         ('Empty archive', '', 'status 0'), ('First event fails', '-7 3', 'visit -7\nstatus -7')]),
]


_MEASURES = [
    _step(
        'C121.1', 'Prove the baseline',
        'An archive query totals units for one channel. An optimized version must agree with a simple reference '
        'before anyone reaches for a stopwatch. One million events can each contribute 65,535 units.',
        'Fix the accumulator type so the total survives long batches. Input gives the number of matching events '
        'and a common units value. The driver interleaves unrelated events as well.',
        """
#include <stdint.h>

uint64_t total(const uint16_t *channel, const uint16_t *units, int n) {
    @edit@ sum = 0;
    for (int i = 0; i < n; ++i)
        if (channel[i] == 7) sum += units[i];
    return sum;
}
""", 'uint32_t', 'uint64_t',
        ['65,537 copies of 65,535 exactly fill an unsigned 32-bit sum. Try one more.',
         'Make the running sum as wide as the return value. A conversion at return time cannot recover lost bits.'],
        'A correct result on a tiny sample can hide a broken baseline. Keep a boundary case in every benchmark suite.',
        r"""
#include <inttypes.h>
static uint16_t channels[2000000], units[2000000];
int main(void) {
    int n;
    unsigned value;
    if (scanf("%d%u", &n, &value) != 2 || n < 0 || n > 1000000 || value > 65535) return 1;
    for (int i = 0; i < n; ++i) {
        channels[2*i] = 7;
        units[2*i] = value;
        channels[2*i+1] = 9;
        units[2*i+1] = 13;
    }
    printf("%" PRIu64 "\n", total(channels, units, 2*n));
}
""",
        [('First overflowing sum', '65538 65535', '4295032830'),
         ('Exact 32-bit limit', '65537 65535', '4294967295'),
         ('Maximum workload', '1000000 65535', '65535000000'), ('Small batch', '3 4', '12'),
         ('Empty batch', '0 50', '0')]),
    _step(
        'C121.2', 'Cross a clock boundary',
        'A monotonic timestamp has seconds and nanoseconds. Subtracting the nanosecond fields alone can '
        'give a negative answer when the second ticks over. Use signed differences for these short runs.',
        'Return elapsed nanoseconds for two readings at most a minute apart. Input gives start seconds, '
        'start nanoseconds, end seconds and end nanoseconds. One second is 1,000,000,000 nanoseconds.',
        """
struct stamp { long long sec, ns; };

long long elapsed(struct stamp a, struct stamp b) {
    return (b.sec - a.sec) * @edit@ + (b.ns - a.ns);
}
""", '1000LL', '1000000000LL',
        ['From 3.9 seconds to 4.1 seconds, the fractional difference is −800,000,000 ns.',
         'Use a signed long long constant ending in `LL` to express the conversion factor.'],
        'Now you can measure setup and the query separately. Our fixed readings check arithmetic without relying on scheduler timing.',
        r"""
int main(void) {
    struct stamp a, b;
    if (scanf("%lld%lld%lld%lld", &a.sec, &a.ns, &b.sec, &b.ns) != 4) return 1;
    printf("%lld\n", elapsed(a, b));
}
""",
        [('Second boundary', '3 900000000 4 100000000', '200000000'),
         ('One nanosecond', '8 999999999 9 0', '1'), ('One tick', '12 10 12 15', '5'),
         ('Several seconds', '70 61 75 61', '5000000000')]),
    _step(
        'C121.3', 'Predict the cache footprint',
        'A query visits every channel and units entry. Each field is two bytes. The fields live in two '
        'separate arrays, each starting on its own 64-byte cache line. Even a partly used line counts.',
        'For 0 to one million events, return the number of distinct lines touched across both columns. '
        'Assume a cold cache and count each touched line only once.',
        """
unsigned lines(unsigned n) {
    unsigned per_column = @edit@;
    return 2 * per_column;
}
""", 'n / 32', '(n + 31) / 32',
        ['A column of 33 entries uses 66 bytes. How many lines does its final entry occupy?',
         'Each line holds 32 entries. Round the number of groups up with an addition before division.'],
        'This predicts a footprint. Prefetch, cache reuse and the rest of the workload can change observed traffic.',
        r"""
int main(void) {
    unsigned n;
    if (scanf("%u", &n) != 1) return 1;
    printf("%u\n", lines(n));
}
""",
        [('One extra entry', '33', '4'), ('One entry', '1', '2'), ('Full lines', '32', '2'),
         ('Empty columns', '0', '0'), ('Large batch', '1000000', '62500')]),
    _step(
        'C121.7', 'Keep the slow sample',
        'A preemption can turn one fast query into a long one. Keep it in the sample. '
        'The median captures the middle run and the range shows how far the observations spread.',
        'For an odd number of sorted readings, return the median and write the range (largest minus smallest) '
        'to `*spread`. We print both numbers. There is always at least one reading.',
        """
int summarize(const int *ns, int n, int *spread) {
    @edit@
}
""", """
        *spread = ns[n - 1];
        return ns[0];
        """,
        """
        *spread = ns[n - 1] - ns[0];
        return ns[n / 2];
        """,
        ['With five samples the middle index is 2, counting from zero.',
         'For one sample the median is that sample and the range is zero.'],
        'Two experiments can have identical medians and very different ranges. Keep raw paired readings for diagnosis.',
        r"""
int main(void) {
    int values[31], n = 0, spread = -1;
    while (n < 31 && scanf("%d", &values[n]) == 1) ++n;
    if (!n) return 1;
    int mid = summarize(values, n, &spread);
    printf("%d %d\n", mid, spread);
}
""",
        [('One slow run', '9 10 11 11 800', '11 791'), ('Single reading', '27', '27 0'),
         ('Consistent runs', '5 5 5', '5 0'), ('Seven readings', '10 11 11 12 20 21 27', '12 17')]),
    _step(
        'C121.7', 'Find the first real win',
        'The old query scans records. A column scan costs less per query on some workloads, but first you must '
        'convert the archive. The same converted columns can serve many queries. Use the supplied median costs as a model.',
        'Input is `conversion old_query new_query` in microseconds, each 0 to one billion. Return the first '
        'positive query count where conversion plus all new queries is strictly cheaper, or −1 if that never happens.',
        """
long long first_win(long long conversion, long long old, long long newer) {
    @edit@
}
""", """
        (void)conversion;
        return newer < old ? 1 : -1;
        """,
        """
        long long saving = old - newer;
        if (saving <= 0) return -1;
        return conversion / saving + 1;
        """,
        ['Solve `queries × (old − newer) > conversion`. What happens when the saving is zero?',
         'When the saving is positive, divide by the saving and add one. Equality is a tie.'],
        'Your threshold is a prediction. Measure both sides of it and check whether the spread lets you distinguish a winner.',
        r"""
int main(void) {
    long long setup, a, b;
    if (scanf("%lld%lld%lld", &setup, &a, &b) != 3) return 1;
    printf("%lld\n", first_win(setup, a, b));
}
""",
        [('Tie at five queries', '200 60 20', '6'), ('Partial saving', '25 10 7', '9'),
         ('Equal times', '0 7 7', '-1'), ('Slower conversion path', '100 5 6', '-1'),
         ('Free conversion', '0 4 3', '1'), ('Tiny saving', '1000000000 8 7', '1000000001')]),
]


_RELAY = [
    _step(
        'C122.1', 'Reproduce the echo',
        'The C116 relay has a cousin with a strange bug. It sends at most two bytes per turn. '
        'It remembers how many bytes remain but starts every turn from the beginning. Trace that exact behavior before fixing it.',
        'Complete a model of the broken relay. For each zero-based output position, return the source index '
        'it reads. Input is a short word. The driver prints the resulting output.',
        """
unsigned old_index(unsigned position) {
    return @edit@;
}
""", 'position', 'position % 2',
        ['Try the word ABCDE. The old relay chooses A, B, then A again.',
         'The index repeats every two output positions. Use a remainder.'],
        'Now you can reproduce the complaint without a network. A three-byte message with different first and third bytes is enough.',
        r"""
#include <string.h>
int main(void) {
    char message[33];
    if (scanf("%32s", message) != 1) return 1;
    unsigned n = (unsigned)strlen(message);
    for (unsigned i = 0; i < n; ++i) {
        unsigned j = old_index(i);
        if (j >= n) return 1;
        putchar(message[j]);
    }
    putchar('\n');
}
""",
        [('Echo starts at byte three', 'ABC', 'ABA'), ('Five bytes', 'ABCDE', 'ABABA'),
         ('Already fits', 'QR', 'QR'), ('One byte', 'X', 'X'), ('Hidden by repetition', 'AAAA', 'AAAA')]),
    _step(
        'C122.2', 'Write a regression detector',
        'Comparing output lengths missed the echo. An exact transcript also catches reordering and truncation. '
        'Identify the earliest difference so you know which send to inspect.',
        'Return the zero-based position of the first unequal character or −1 for identical C strings. '
        'If one ends early, report the first missing position. Input gives expected and actual words.',
        """
int first_difference(const char *want, const char *got) {
    int i = 0;
    while (want[i] && got[i] && want[i] == got[i]) ++i;
    return @edit@;
}
""", 'i', 'want[i] == got[i] ? -1 : i',
        ['For identical words both characters at the stopping index are the string terminator.',
         'Compare the two bytes at index `i` after the loop. An unequal pair identifies a failure.'],
        'Keep examples that already worked as well as a failing example. A repair should preserve the supported cases.',
        r"""
int main(void) {
    char a[33], b[33];
    if (scanf("%32s%32s", a, b) != 2) return 1;
    printf("%d\n", first_difference(a, b));
}
""",
        [('Previously correct', 'AB AB', '-1'), ('Short write', 'ABC ABA', '2'),
         ('Truncated', 'APPLE APP', '3'), ('Extra byte', 'ABC ABCD', '3'), ('Reordered', 'ABC BAC', '0')]),
    _step(
        'C122.3', 'Extract the progress rule',
        'The old implementation mixes sending with bookkeeping. Separate a pure state transition you can test '
        'with numbers. An accepted count is valid only when it fits the part still owed.',
        'Input gives `total sent accepted`. Return the new sent count, or −1 if the prior state or the '
        'report is impossible. Counts are nonnegative and at most one million. A zero report is a stall.',
        """
int after(int total, int sent, int accepted) {
    @edit@
}
""", """
        (void)total;
        return sent + accepted;
        """,
        """
        if (sent > total || accepted > total - sent) return -1;
        return sent + accepted;
        """,
        ['An accepted count of 3 would fit a five-byte message, unless four bytes already left.',
         'Validate the old cursor first. Then compare accepted with the remaining length.'],
        'This function works with scripted counts, a real socket or a fake transport. Each caller can choose its own error policy.',
        r"""
int main(void) {
    int n, sent, count;
    if (scanf("%d%d%d", &n, &sent, &count) != 3) return 1;
    printf("%d\n", after(n, sent, count));
}
""",
        [('Impossible report', '5 4 3', '-1'), ('Partial write', '5 2 1', '3'),
         ('Stall after completion', '5 5 0', '5'), ('Final write', '5 4 1', '5'),
         ('Bad starting cursor', '5 6 0', '-1')]),
    _step(
        'C122.4', 'Fix the right byte',
        'The cursor has been correct all along. After a two-byte write of ABCDE, the next attempt must '
        'offer CDE, even when the previous call stalled. Keep this patch focused on the starting address.',
        'Fix the pointer supplied to `send_some`. It accepts at most the next allowance and prints accepted bytes. '
        'Input is the message followed by one allowance per turn. A zero allowance leaves the cursor unchanged.',
        """
int send_some(const char *p, int n);

int turn(const char *text, int total, int sent) {
    int accepted = send_some(@edit@, total - sent);
    return sent + accepted;
}
""", 'text', 'text + sent',
        ['When sent is 2, inspect the character at the current pointer.',
         'Pointer addition advances by characters. Add the number already delivered to the base address.'],
        'A two-byte send, a stall and a retry now produce the exact original bytes. Save that trace as a regression check.',
        r"""
#include <string.h>
static int allowance;
int send_some(const char *p, int n) {
    int accepted = n < allowance ? n : allowance;
    for (int i = 0; i < accepted; ++i) putchar(p[i]);
    return accepted;
}
int main(void) {
    char text[33];
    if (scanf("%32s", text) != 1) return 1;
    int total = (int)strlen(text), sent = 0;
    while (scanf("%d", &allowance) == 1) {
        if (sent < 0 || sent > total || allowance < 0) return 1;
        sent = turn(text, total, sent);
    }
    putchar('\n');
}
""",
        [('First divergent byte', 'ABC 2 1', 'ABC'), ('Retry after stall', 'ABCDE 2 0 2 1', 'ABCDE'),
         ('Too little room', 'HELLO 1 0 2', 'HEL'), ('Already complete', 'ZY 8 3', 'ZY'),
         ('Many short turns', 'ABCDE 1 1 1 1 1', 'ABCDE')]),
    _step(
        'C122.5', 'Run two relays side by side',
        'Two descriptors become writable in alternating turns. Each has a message and a progress counter. '
        'A caller-owned structure keeps one stream’s short write from moving the other stream’s cursor.',
        'Implement one turn. Call `emit` with the unsent suffix and a count capped by both the allowance '
        'and the remaining length. Advance just this relay. A and B carry ABC and 12345. Each input token gives '
        'a relay letter and an allowance from 0 to 9. We print each stream’s output.',
        """
struct relay { const char *text; int total, sent; };
void emit(const char *p, int count);

void turn(struct relay *r, int allowance) {
    @edit@
}
""", """
        (void)r;
        (void)allowance;
        """,
        """
        int left = r->total - r->sent;
        int count = allowance < left ? allowance : left;
        if (!count) return;
        emit(r->text + r->sent, count);
        r->sent += count;
        """,
        ['For `A2 B1 A1`, A should emit AB then C. B should emit only 1.',
         'Calculate the count once. Use it both in `emit` and in the update to `r->sent`.'],
        'Each context now owns its own position. Interleaving a second session preserves both original transcripts.',
        r"""
#include <stdlib.h>
#include <string.h>
static char output[2][33];
static int active, written[2];
void emit(const char *p, int count) {
    if (count < 0 || count > 32 - written[active]) exit(1);
    memcpy(output[active] + written[active], p, (size_t)count);
    written[active] += count;
}
int main(void) {
    struct relay sessions[2] = {{"ABC", 3, 0}, {"12345", 5, 0}};
    char name;
    int allowance;
    while (scanf(" %c%d", &name, &allowance) == 2) {
        if ((name != 'A' && name != 'B') || allowance < 0 || allowance > 9) return 1;
        active = name == 'B';
        turn(&sessions[active], allowance);
    }
    printf("A [%s]\nB [%s]\n", output[0], output[1]);
}
""",
        [('Interleaved sessions', 'A2 B1 A1', 'A [ABC]\nB [1]'),
         ('Room left over', 'B2 A9 B8 A3', 'A [ABC]\nB [12345]'),
         ('Stalled writer', 'B1 A0 B0 B1', 'A []\nB [12]'),
         ('Repeated short writes', 'B1 A1 B1 A1 A1 B1 B1 B1', 'A [ABC]\nB [12345]')]),
]


# A producer decodes records directly from stdin. The learner owns the consumer
# and its ledger. Close preserves the final slot. Returning early cancels a
# blocked producer so even an unfinished starter gets a useful transcript.
_STREAM_DRIVER = r"""
#include <pthread.h>
#include <stdlib.h>

static pthread_mutex_t lock = PTHREAD_MUTEX_INITIALIZER;
static pthread_cond_t changed = PTHREAD_COND_INITIALIZER;
static struct event slot;
static int full, closed, tail;

static void check(int error) {
    if (error) abort();
}

static unsigned little(const unsigned char *p, int n) {
    unsigned value = 0;
    for (int i = n; i > 0; --i)
        value = (value << 8) | p[i - 1];
    return value;
}

static void *produce(void *arg) {
    (void)arg;
    unsigned char data[9];
    unsigned byte;
    int n = 0;
    while (scanf("%2x", &byte) == 1) {
        data[n++] = (unsigned char)byte;
        if (n < 9) continue;
        check(pthread_mutex_lock(&lock));
        while (full && !closed) check(pthread_cond_wait(&changed, &lock));
        if (closed) {
            check(pthread_mutex_unlock(&lock));
            return NULL;
        }
        slot = (struct event){little(data, 4), little(data + 4, 2), data[6], little(data + 7, 2)};
        full = 1;
        n = 0;
        check(pthread_cond_signal(&changed));
        check(pthread_mutex_unlock(&lock));
    }
    check(pthread_mutex_lock(&lock));
    tail = n;
    closed = 1;
    check(pthread_cond_broadcast(&changed));
    check(pthread_mutex_unlock(&lock));
    return NULL;
}

int next_event(struct event *e) {
    check(pthread_mutex_lock(&lock));
    while (!full && !closed) check(pthread_cond_wait(&changed, &lock));
    int result = -tail;
    if (full) {
        *e = slot;
        full = 0;
        result = 1;
        check(pthread_cond_signal(&changed));
    }
    check(pthread_mutex_unlock(&lock));
    return result;
}

const char *apply(struct event e, unsigned balance[64]) {
    if (e.channel >= 64 || (e.kind != 1 && e.kind != 2)) return "INVALID";
    int proposed = (int)balance[e.channel] + (e.kind == 1 ? (int)e.units : -(int)e.units);
    if (proposed < 0 || proposed > 65535) return "REFUSED";
    balance[e.channel] = (unsigned)proposed;
    return "APPLIED";
}

int main(void) {
    pthread_t producer;
    check(pthread_create(&producer, NULL, produce, NULL));
    consume();
    check(pthread_mutex_lock(&lock));
    closed = 1;
    check(pthread_cond_broadcast(&changed));
    check(pthread_mutex_unlock(&lock));
    check(pthread_join(producer, NULL));
    check(pthread_cond_destroy(&changed));
    check(pthread_mutex_destroy(&lock));
}
"""


_LIVE = [
    _step(
        'C123.1', 'Make a decision before a write',
        'A channel holds 0 to 65,535 credits. Kind 1 adds and kind 2 removes. Invalid operations and refused '
        'amounts are separate outcomes. Both leave the original balance intact.',
        'Input gives the starting balance, kind and amount (0–65,535). Complete the refusal test before the write. '
        'The driver prints the decision and resulting balance. Here `int` can hold the full proposed range.',
        """
const char *decide(int *balance, int kind, int amount) {
    if (kind != 1 && kind != 2) return "INVALID";
    int next = *balance + (kind == 1 ? amount : -amount);
    if (@edit@) return "REFUSED";
    *balance = next;
    return "APPLIED";
}
""", 'next < 0', 'next < 0 || next > 65535',
        ['An account with 65,535 credits can accept zero more. How about one more?',
         'Check both endpoints of the closed interval before assigning to `*balance`.'],
        'The proposed balance stays private until the operation passes every check. That gives you a reliable sequential reference.',
        r"""
int main(void) {
    int balance, kind, amount;
    if (scanf("%d%d%d", &balance, &kind, &amount) != 3) return 1;
    const char *decision = decide(&balance, kind, amount);
    printf("%s %d\n", decision, balance);
}
""",
        [('One credit over', '65535 1 1', 'REFUSED 65535'), ('Fill exactly', '1 1 65534', 'APPLIED 65535'),
         ('Empty exactly', '9 2 9', 'APPLIED 0'), ('Insufficient balance', '8 2 9', 'REFUSED 8'),
         ('Unknown kind', '42 7 0', 'INVALID 42'), ('Zero removal', '0 2 0', 'APPLIED 0')]),
    _step(
        'C123.2', 'Recover the sequence number',
        'The nine-byte event starts with a four-byte sequence number, least significant byte first. '
        'A repeated number is legal. We keep it so we can identify the sender’s record in the trace.',
        'Complete the unsigned little-endian decoder for the first four bytes. Input is a nine-byte event '
        'written in hex. We print the sequence in decimal.',
        """
#include <stdint.h>

uint32_t sequence(const unsigned char *data) {
    uint32_t value = 0;
    for (int i = 0; i < 4; ++i)
        value |= (uint32_t)data[i] << @edit@;
    return value;
}
""", 'i', '(8 * i)',
        ['Byte 0 starts at bit 0. Byte 1 starts at bit 8. Where does byte 3 start?',
         'Multiply the byte index by eight inside parentheses. Keep the unsigned cast before the shift.'],
        'An explicit shift preserves the wire order even when the host represents integers differently.',
        r"""
#include <inttypes.h>
int main(void) {
    unsigned char event[9];
    for (int i = 0; i < 9; ++i) {
        unsigned byte;
        if (scanf("%2x", &byte) != 1) return 1;
        event[i] = (unsigned char)byte;
    }
    printf("%" PRIu32 "\n", sequence(event));
}
""",
        [('Byte one', '00010000 0100 01 0200', '256'), ('High bit', '00000080 0000 02 0000', '2147483648'),
         ('Mixed bytes', '04030201 0000 01 0100', '16909060'), ('Maximum', 'ffffffff 0100 01 ffff', '4294967295'),
         ('Ignore later fields', '00000000 ffff 03 ffff', '0')]),
    _step(
        'C123.3', 'Assemble a fragmented stream',
        'A pipe read can stop halfway through an event or return more than one. An assembler stores at most '
        'eight unfinished bytes between reads. Count complete events as soon as the ninth byte arrives.',
        'For each read size (0–4,096), return the number of newly complete events and update `*pending` to '
        'the leftover byte count. The driver starts at zero and prints both values after each read.',
        """
unsigned feed(unsigned *pending, unsigned bytes) {
    @edit@
}
""", """
        *pending = bytes % 9;
        return bytes / 9;
        """,
        """
        unsigned total = *pending + bytes;
        *pending = total % 9;
        return total / 9;
        """,
        ['A first read of eight bytes and a second read of one together make a whole event.',
         'Add the old leftover to this read before dividing by nine. Use the same total for the remainder.'],
        'The assembler only hands over complete records. A short tail at end of input can now be reported separately.',
        r"""
int main(void) {
    unsigned pending = 0, bytes;
    while (scanf("%u", &bytes) == 1) {
        unsigned n = feed(&pending, bytes);
        printf("%u %u\n", n, pending);
    }
}
""",
        [('Two fragments', '8 1', '0 8\n1 0'), ('Cross two boundaries', '4 15 8', '0 4\n2 1\n1 0'),
         ('No new data', '7 0 2', '0 7\n0 7\n1 0'), ('Many records', '4096 5', '455 1\n0 6'),
         ('Aligned input', '9 18', '1 0\n2 0')]),
    _step(
        'C123.5', 'Close without losing a record',
        'The one-slot mailbox from C117 now carries complete events. A clean close or truncated tail allows '
        'draining. A fatal worker failure cancels intake and marks unfinished work for investigation.',
        'Return the next action for `failed full closed tail_bytes`. Failure means STOP. Otherwise a full slot '
        'means DRAIN. An empty open queue means WAIT. After draining a closed queue, report TAIL or DONE.',
        """
const char *action(int failed, int full, int closed, int tail) {
    if (failed) return "STOP";
    @edit@
    return "WAIT";
}
""", """
        if (closed) return tail ? "TAIL" : "DONE";
        if (full) return "DRAIN";
        """,
        """
        if (full) return "DRAIN";
        if (closed) return tail ? "TAIL" : "DONE";
        """,
        ['A complete record can be waiting ahead of a two-byte truncated tail. Which should the customer see first?',
         'Place the full-slot test after the failure check and before the close check.'],
        'A final record survives closure. A fatal failure also needs a way to wake every blocked worker in a real service.',
        r"""
int main(void) {
    int failed, full, closed, tail;
    if (scanf("%d%d%d%d", &failed, &full, &closed, &tail) != 4) return 1;
    puts(action(failed, full, closed, tail));
}
""",
        [('Pending record then tail', '0 1 1 2', 'DRAIN'), ('Clean close with data', '0 1 1 0', 'DRAIN'),
         ('Fatal error', '1 1 1 2', 'STOP'), ('Still open', '0 0 0 0', 'WAIT'),
         ('Incomplete last event', '0 0 1 8', 'TAIL'), ('Clean end', '0 0 1 0', 'DONE'),
         ('Steady state', '0 1 0 0', 'DRAIN')]),
    _step(
        'C123.6', 'Run the live ledger',
        'A producer thread decodes nine-byte events into a one-slot queue. Hex fields are sequence, channel, kind '
        'and units (4, 2, 1 and 2 bytes, little-endian). Your consumer alone owns 64 balances. `next_event` returns 1 for an '
        'event, 0 at clean end or a negative tail length. `apply` updates a valid balance and returns the verdict.',
        'Finish `consume`. Start all balances at zero. For every complete event call `apply` once and print '
        '`position sequence verdict` on its own line, starting at position 0. Preserve arrival order, including '
        'repeated sequences. After draining, print `TAIL n` only for a partial final record, with n positive.',
        r"""
#include <stdio.h>
struct event { unsigned seq, channel, kind, units; };
int next_event(struct event *e);
const char *apply(struct event e, unsigned balance[64]);

void consume(void) {
    @edit@
}
""", r"""
        struct event e;
        while (next_event(&e) == 1)
            printf("%u\n", e.seq);
        """,
        r"""
        unsigned balance[64] = {0};
        unsigned position = 0;
        struct event e;
        int status;
        while ((status = next_event(&e)) == 1) {
            const char *verdict = apply(e, balance);
            printf("%u %u %s\n", position, e.seq, verdict);
            ++position;
        }
        if (status < 0) printf("TAIL %d\n", -status);
        """,
        ['Keep the balances and position outside the loop. Sequence is supplied by the sender. '
         'Position counts every record, including invalid ones.',
         'Save the result of `next_event(&e)` before comparing it with 1. After the loop, negate a negative '
         'result to get the final byte count.'],
        'You have drained a real producer thread through a bounded queue. The full C123 lab adds a pipe, '
        'worker cancellation, independent replay and timing under load.',
        _STREAM_DRIVER,
        [('Two events, same sequence', '01000000 0200 01 0700\n01000000 0200 02 0800',
          '0 1 APPLIED\n1 1 REFUSED'),
         ('Drain before tail', '07000000 0100 01 ffff\n04000000 0100 01 0100\n08000000 0100 02 ffff\naa bb',
          '0 7 APPLIED\n1 4 REFUSED\n2 8 APPLIED\nTAIL 2'),
         ('Invalid channel and kind', 'ffffffff 4000 01 0100\n02000000 0000 03 0000',
          '0 4294967295 INVALID\n1 2 INVALID'),
         ('Independent balances', '03000000 3f00 01 0100\n04000000 0000 02 0100\n05000000 3f00 02 0100',
          '0 3 APPLIED\n1 4 REFUSED\n2 5 APPLIED'),
         ('Only a tail', 'aa bb cc dd ee ff 00 01', 'TAIL 8'), ('Empty stream', '', '')],
        threads=True),
]


UNITS = [
    dict(topic='C117', title='Let two workers share the load',
         intro='Start two real threads. Divide the work, rehearse a surprise wakeup and drain a one-slot mailbox.',
         lessons=_THREADS),
    dict(topic='C118', title='Pass a message between CPUs',
         intro='Claim a ticket, publish a payload and earn permission to reuse the space in a tiny ring.',
         lessons=_ATOMICS),
    dict(topic='C119', title='Fit a batch into one buffer',
         intro='Give a decoder a fixed budget. Align each record and make a failed allocation safe to retry.',
         lessons=_ARENAS),
    dict(topic='C120', title='Give an archive a public API',
         intro='Write code a client can trust, even when opening a handle fails or a reader stops early.',
         lessons=_LIBRARIES),
    dict(topic='C121', title='When does a faster query pay off?',
         intro='Verify the result, account for conversion and make a prediction you can test with real measurements.',
         lessons=_MEASURES),
    dict(topic='C122', title='Track down a repeating byte',
         intro='Reproduce an inherited bug, make the smallest repair and run two independent relay sessions.',
         lessons=_RELAY),
    dict(topic='C123', title='Bring the event stream to life',
         intro='Follow fragments from a producer thread into a bounded queue. Account for every complete event and every leftover byte.',
         lessons=_LIVE),
]
