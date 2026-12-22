"""C123 independent build. The learner owns both worker loops and the handoff.

The public interface and the checker are frozen in the task. The old chapter
bench remains useful for testing the ledger first, in its original fixture.
"""

PORTS = r"""#include <pthread.h>
#include <stdbool.h>
#include <stdint.h>
#include <stddef.h>

struct event { uint32_t seq; uint16_t channel; uint8_t kind; uint16_t units; };
struct ledger { uint16_t balance[64]; };
enum verdict { APPLIED, INVALID, REFUSED };
struct stream {
    pthread_mutex_t lock;
    pthread_cond_t changed;
    bool full, closed, cancelled;
    struct event item;
    struct ledger state;
};

/* Provided. Call wait_change under lock. Call the other two outside it. */
void wait_change(struct stream *s);
bool next_event(struct event *out);
void emit(struct event event, enum verdict decision);

/* You implement all three. */
enum verdict apply(struct ledger *l, struct event e);
void *produce(void *stream);
void *consume(void *stream);
"""

WORKERS = """
void *produce(void *stream) {
    struct stream *s = stream;
    struct event next;
    while (next_event(&next)) {
        pthread_mutex_lock(&s->lock);
        while (s->full && !s->cancelled) wait_change(s);
        if (s->cancelled) {
            pthread_mutex_unlock(&s->lock);
            break;
        }
        s->item = next;
        s->full = true;
        pthread_cond_broadcast(&s->changed);
        pthread_mutex_unlock(&s->lock);
    }
    pthread_mutex_lock(&s->lock);
    s->closed = true;
    pthread_cond_broadcast(&s->changed);
    pthread_mutex_unlock(&s->lock);
    return NULL;
}

void *consume(void *stream) {
    struct stream *s = stream;
    for (;;) {
        pthread_mutex_lock(&s->lock);
        while (!s->full && !s->closed && !s->cancelled) wait_change(s);
        if (s->cancelled || !s->full) {
            pthread_mutex_unlock(&s->lock);
            return NULL;
        }
        struct event e = s->item;
        s->full = false;
        pthread_cond_broadcast(&s->changed);
        pthread_mutex_unlock(&s->lock);
        emit(e, apply(&s->state, e));
    }
}
"""

CHECK = r"""
#include <errno.h>
#include <poll.h>
#include <stdlib.h>
#include <unistd.h>

enum trial { FLOW, DRAIN, IDLE, BLOCKED };
static struct stream channel;
static struct event sent[128];
static unsigned emitted, records, trailing, fragment;
static int input_pipe[2], stop_pipe[2];
static bool waiting_for_space, reading_input;
static _Thread_local int role;
static int64_t balances[64];

static void expect(bool satisfied, const char *reason) {
    if (!satisfied) {
        fprintf(stderr, "%s\n", reason);
        exit(1);
    }
}

void wait_change(struct stream *s) {
    expect(s == &channel, "Wait on the supplied stream.");
    if (role == 1) {
        expect(s->full, "The producer waited with a free slot.");
        waiting_for_space = true;
        pthread_cond_broadcast(&s->changed);
    }
    assert(!pthread_cond_wait(&s->changed, &s->lock));
}

bool next_event(struct event *out) {
    expect(role == 1, "Only the producer reads input.");
    pthread_mutex_lock(&channel.lock);
    reading_input = true;
    pthread_cond_broadcast(&channel.changed);
    pthread_mutex_unlock(&channel.lock);
    unsigned char b[9];
    size_t used = 0;
    while (used < sizeof b) {
        struct pollfd fds[] = {{input_pipe[0],POLLIN,0}, {stop_pipe[0],POLLIN,0}};
        int ready = poll(fds,2,-1);
        if (ready < 0 && errno == EINTR) continue;
        assert(ready > 0);
        if (fds[1].revents & POLLIN) return false;
        size_t want = sizeof b - used;
        ssize_t n = read(input_pipe[0], b + used, want > fragment ? fragment : want);
        if (n < 0 && errno == EINTR) continue;
        assert(n >= 0);
        if (!n) { trailing = (unsigned)used; return false; }
        used += (size_t)n;
    }
    uint32_t seq = 0;
    for (unsigned i = 0; i < 4; ++i) seq |= (uint32_t)b[i] << (8*i);
    *out = (struct event){seq, (uint16_t)(b[4]+256u*b[5]), b[6], (uint16_t)(b[7]+256u*b[8])};
    return true;
}

void emit(struct event e, enum verdict decision) {
    expect(role == 2, "Only the consumer reports decisions.");
    expect(emitted < records, "The consumer reported an extra record.");
    struct event original = sent[emitted];
    expect(e.seq == original.seq && e.channel == original.channel &&
           e.units == original.units && e.kind == original.kind,
           "An event was lost, changed or reported out of order.");
    enum verdict expected = INVALID;
    if (e.channel < 64 && (e.kind == 1 || e.kind == 2)) {
        int64_t v = balances[e.channel] + (e.kind == 1 ? (int)e.units : -(int)e.units);
        expected = v < 0 || v > 65535 ? REFUSED : APPLIED;
        if (expected == APPLIED) balances[e.channel] = v;
    }
    expect(expected == decision, "The decision differs from sequential execution.");
    for (unsigned j = 0; j < 64; ++j)
        expect(balances[j] == channel.state.balance[j], "The consumer's ledger diverged.");
    emitted++;
}

static void *in_worker(void *s) { role = 1; return produce(s); }
static void *out_worker(void *s) { role = 2; return consume(s); }

static void replay(enum trial mode, unsigned count, unsigned tail, unsigned chunk) {
    assert(count <= 128 && tail < 9 && chunk);
    channel = (struct stream){0};
    assert(!pthread_mutex_init(&channel.lock, NULL));
    assert(!pthread_cond_init(&channel.changed, NULL));
    reading_input = waiting_for_space = false;
    records = count;
    emitted = trailing = 0;
    fragment = chunk;
    for (unsigned j = 0; j < 64; ++j) balances[j] = 0;
    assert(!pipe(input_pipe) && !pipe(stop_pipe));
    unsigned char bytes[9*128+8] = {0};
    uint32_t seed = 37 + tail;
    for (unsigned i = 0; i < count; ++i) {
        struct event e = {0xff001000u + i%5, i%7 == 6 ? 64u : i%3, (i%9==8) ? 3 : 1+i%2, draw(&seed)};
        sent[i] = e;
        unsigned char *b = bytes + i*9;
        for (unsigned j = 0; j < 4; ++j) b[j] = (unsigned char)(e.seq >> (8*j));
        b[4] = (unsigned char)e.channel; b[5] = (unsigned char)(e.channel >> 8);
        b[6] = e.kind; b[7] = (unsigned char)e.units; b[8] = (unsigned char)(e.units >> 8);
    }
    size_t size = 9*count + tail;
    assert(write(input_pipe[1], bytes, size) == (ssize_t)size);
    if (mode != IDLE) assert(!close(input_pipe[1]));
    pthread_t producer, consumer;
    assert(!pthread_create(&producer, NULL, in_worker, &channel));
    if (mode == FLOW || mode == IDLE)
        assert(!pthread_create(&consumer, NULL, out_worker, &channel));
    if (mode == IDLE || mode == BLOCKED) {
        pthread_mutex_lock(&channel.lock);
        while (!(mode == IDLE ? reading_input : waiting_for_space) && !channel.closed)
            pthread_cond_wait(&channel.changed, &channel.lock);
        expect(!channel.closed, "The producer stopped before cancellation.");
        channel.cancelled = true;
        pthread_cond_broadcast(&channel.changed);
        pthread_mutex_unlock(&channel.lock);
        assert(write(stop_pipe[1], "!", 1) == 1);
    }
    assert(!pthread_join(producer, NULL));
    if (mode == DRAIN || mode == BLOCKED)
        assert(!pthread_create(&consumer, NULL, out_worker, &channel));
    assert(!pthread_join(consumer, NULL));
    expect(channel.closed, "Publish closed on every producer exit.");
    if (mode == IDLE || mode == BLOCKED) {
        expect(!emitted && channel.full == (mode == BLOCKED),
               "Cancellation must leave queued work untouched.");
        if (mode == BLOCKED)
            expect(channel.item.seq == sent[0].seq, "Cancellation replaced a pending event.");
    } else {
        expect(emitted == count && !channel.full, "Drain the last complete event on normal close.");
        expect(trailing == tail, "Read to the end, including a partial final record.");
    }
    if (mode == IDLE) assert(!close(input_pipe[1]));
    assert(!close(input_pipe[0]) && !close(stop_pipe[0]) && !close(stop_pipe[1]));
    assert(!pthread_cond_destroy(&channel.changed));
    assert(!pthread_mutex_destroy(&channel.lock));
}

int main(void) {
    unsigned stage;
    if (scanf("%u", &stage) != 1 || stage > 4) return 1;
    if (stage == 0) { check_boundaries(); compare_ledger(); }
    if (stage == 1) replay(DRAIN, 1, 0, 3);
    if (stage == 2) {
        replay(FLOW, 0, 0, 3);
        for (unsigned tail = 0; tail < 9; ++tail) replay(FLOW, 128, tail, 1+tail);
    }
    if (stage == 3) replay(IDLE, 0, 0, 3);
    if (stage == 4) replay(BLOCKED, 3, 0, 3);
    puts("Checks complete");
}
"""

BRIEF = """Run one producer and one consumer with a single shared slot. The checker supplies the threads, a fragmented input pipe, decoding, initialisation and output comparison. The declarations under **Provided interface** are already in scope. Define these three functions.

```c
enum verdict apply(struct ledger *l, struct event e);
void *produce(void *stream);
void *consume(void *stream);
```

**1. Ledger.** For channels 0–63, kind 1 adds units and kind 2 removes them. Return `INVALID` for any other kind or channel. Return `REFUSED` if a valid request would leave 0–65535. Both failures preserve every balance. Otherwise update the one channel and return `APPLIED`. Zero units are legal. Process repeated sequence numbers in arrival order.

**2. Handoff.** Each thread receives the same `struct stream *`, initially empty and zeroed with a working mutex and condition. Hold `s->lock` to access the slot or flags. Call the supplied `wait_change(s)` under that lock to sleep. Like `pthread_cond_wait` it releases the lock, waits, reacquires it and may wake early. Notify peers on `s->changed` after state changes. Use bounded storage. No polling or sleeps.

**3. Producer.** Call `next_event(&e)` outside the lock for each complete record. Wait for room before publishing to `item` and setting `full`. Never overwrite a pending item. A false return means EOF, a truncated tail or cancellation. On every exit set `closed`, wake the consumer and return `NULL`.

**4. Consumer.** Wait for a record while the stream is open. Free the slot before processing your local copy. Apply it to `s->state`, then call `emit(e, decision)` outside the lock. Drain the final item on normal close. Return `NULL` when drained.

**5. Cancellation.** The controller can set `cancelled` under lock and wake both workers, including a producer waiting for input or space. Once cancelled, publish and remove nothing further. Leave any queued item in place. Both workers must terminate.

Use **Try input** with a stage number. 0 checks the ledger, 1 closes with a final item, 2 varies fragmentation and partial tails, 3 cancels during idle input and 4 cancels with a full slot. Begin with temporary worker bodies that return `NULL` and try stage 0 first."""


def strengthen(task):
    before, entry, _ = task['harness'].partition('int main(void) {')
    _, signature, body = task['solution'].partition('enum verdict apply(')
    if not entry or not signature or '#include "pipeline.c"' not in before:
        raise ValueError('Check the C123 benchmark contract')
    cases = [(label, str(i), 'Checks complete') for i, label in enumerate((
        'Ledger boundaries and 10,000 transitions', 'Drain on close',
        'Fragmented streams and every partial tail', 'Cancel during idle input',
        'Cancel while the queue is full'))]
    return dict(task, title='Run and stop a bounded event processor', files={},
                minutes=75, prompt=BRIEF, prelude=PORTS, cases=cases, examples=cases[:1],
                harness=before.replace('#include "pipeline.c"', '')+CHECK,
                solution=signature+body+WORKERS,
                hints=['Draw the states empty, full, closed with an item, closed and empty, and cancelled. '
                       'Which ones let each worker exit?',
                       'After every wait, check cancellation first. A closed stream can still have one last '
                       'item to deliver. Release the mutex before calling either external helper.'],
                explain='A slot and a local copy have different owners. Normal close preserves the last '
                        'pending decision. Cancellation must also wake a worker that cannot publish. '
                        'Explain why the waiting predicate is checked again after a wakeup.')
