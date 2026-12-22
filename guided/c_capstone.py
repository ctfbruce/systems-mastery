"""C123 capstone. Reuse only the chapter's data generator and sequential oracle."""

from lectures.c.check_pipeline import WIRE, feeds, transcript


THEORY = """A reader sees eight bytes, then eleven, then four. The consumer stops briefly after the first record. Before writing code, predict the number of decisions and the final exit status. Draw who owns the bytes each time a worker blocks.

The previous build supplied decoding, thread startup and a shared slot. This time the entire program is yours. You can use **Try input** to test a sequential version before adding threads."""


PROMPT = """Write one complete C17 program, including `main`. Supply your own headers, types and functions. GCC links POSIX threads with `-pthread`. The editor accepts hex byte pairs separated by optional whitespace and sends your program the **raw bytes** on standard input. A zero byte or newline can be part of a record. A read can stop between any two bytes.

**Wire format.** Each record has nine bytes. All fields are unsigned and little-endian.

| Byte offsets | Field | Width |
|---|---|---|
| 0–3 | Sequence number | 32 bits |
| 4–5 | Channel | 16 bits |
| 6 | Kind | 8 bits |
| 7–8 | Units | 16 bits |

**Workers.** Start one producer and one consumer with `pthread_create`, even for empty input. Use a fixed-capacity FIFO of your choice. One slot is enough. The producer reads and decodes records in arrival order. It must wait for space without dropping or overwriting an event. The consumer owns the ledger and reports each decision. Keep memory use independent of stream length. On EOF the producer closes admission and wakes the consumer. Drain every complete event and `pthread_join` both workers before returning from `main`.

**Decisions.** Start 64 balances at zero. Process every complete record once, including repeated sequence numbers.

- Channel outside 0–63 or kind other than 1 or 2 gives `INVALID`.
- Kind 1 adds units. Kind 2 removes units. A result outside 0–65535 gives `REFUSED`.
- Otherwise set that channel’s new balance and report `APPLIED`. Zero units are valid. Both failure verdicts preserve every balance.

**Exact output.** Print `position sequence verdict balance` with one space between fields and a newline after every line. Use unsigned decimal numbers without leading zeros. Positions start at 0 and advance for every complete event. Report the channel balance after the decision, even for a bad kind. For an out-of-range channel print `-` in place of the balance. Send diagnostics only to stderr.

**End of stream.** Exit 0 at a record boundary. Empty input produces no output. For 1–8 trailing bytes, print `TAIL n` on its own line after all decisions, replacing `n` with the leftover count, and exit 2. A partial record has no verdict.

**Check your design.** Grading compares the entire transcript and exit status. It also counts successful thread starts and joins. Those counts alone cannot establish how you divided the work. The tests exercise ordinary EOF and truncation. Explain separately how your code enforces the storage bound, avoids races and would handle a blocked worker during cancellation."""


SOLUTION = r"""#include <errno.h>
#include <inttypes.h>
#include <pthread.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>

enum { WIDTH = 9, CAPACITY = 8 };

struct event {
    uint32_t seq;
    uint16_t channel, units;
    uint8_t kind;
};

struct stream {
    pthread_mutex_t lock;
    pthread_cond_t changed;
    struct event fifo[CAPACITY];
    size_t head, count;
    bool closed;

    /* Each worker owns its result until main joins it. */
    size_t trailing;
    bool input_error, output_error;
};

static void check(int error) {
    if (error) {
        fprintf(stderr, "pthread error %d\n", error);
        abort();
    }
}

static uint32_t little(const uint8_t *bytes, unsigned n) {
    uint32_t x = 0;
    for (unsigned i = 0; i < n; ++i)
        x |= (uint32_t)bytes[i] << (8 * i);
    return x;
}

static void enqueue(struct stream *s, struct event e) {
    check(pthread_mutex_lock(&s->lock));
    while (s->count == CAPACITY)
        check(pthread_cond_wait(&s->changed, &s->lock));
    s->fifo[(s->head + s->count) % CAPACITY] = e;
    ++s->count;
    check(pthread_cond_signal(&s->changed));
    check(pthread_mutex_unlock(&s->lock));
}

static void close_input(struct stream *s) {
    check(pthread_mutex_lock(&s->lock));
    s->closed = true;
    check(pthread_cond_broadcast(&s->changed));
    check(pthread_mutex_unlock(&s->lock));
}

static void *produce(void *arg) {
    struct stream *s = arg;
    uint8_t raw[WIDTH];
    size_t used = 0;
    for (;;) {
        ssize_t n = read(STDIN_FILENO, raw + used, WIDTH - used);
        if (n < 0 && errno == EINTR) continue;
        if (n <= 0) {
            s->input_error = n < 0;
            s->trailing = used;
            break;
        }
        used += (size_t)n;
        if (used < WIDTH) continue;
        struct event e = {
            .seq = little(raw, 4),
            .channel = little(raw + 4, 2),
            .kind = raw[6],
            .units = little(raw + 7, 2)
        };
        enqueue(s, e);
        used = 0;
    }
    close_input(s);
    return NULL;
}

static bool dequeue(struct stream *s, struct event *out) {
    check(pthread_mutex_lock(&s->lock));
    while (!s->count && !s->closed)
        check(pthread_cond_wait(&s->changed, &s->lock));
    bool available = s->count != 0;
    if (available) {
        *out = s->fifo[s->head];
        s->head = (s->head + 1) % CAPACITY;
        --s->count;
        check(pthread_cond_signal(&s->changed));
    }
    check(pthread_mutex_unlock(&s->lock));
    return available;
}

static const char *apply(uint16_t balance[64], struct event e) {
    if (e.channel >= 64 || (e.kind != 1 && e.kind != 2)) return "INVALID";
    int32_t delta = e.kind == 1 ? (int32_t)e.units : -(int32_t)e.units;
    int32_t proposed = balance[e.channel] + delta;
    if (proposed < 0 || proposed > UINT16_MAX) return "REFUSED";
    balance[e.channel] = (uint16_t)proposed;
    return "APPLIED";
}

static void *consume(void *arg) {
    struct stream *s = arg;
    uint16_t balance[64] = {0};
    uint64_t pos = 0;
    struct event e;
    while (dequeue(s, &e)) {
        const char *verdict = apply(balance, e);
        int printed;
        if (e.channel < 64)
            printed = printf("%" PRIu64 " %" PRIu32 " %s %u\n",
                             pos, e.seq, verdict, (unsigned)balance[e.channel]);
        else
            printed = printf("%" PRIu64 " %" PRIu32 " %s -\n", pos, e.seq, verdict);
        if (printed < 0) s->output_error = true;
        ++pos;
    }
    return NULL;
}

int main(void) {
    struct stream s = {.lock = PTHREAD_MUTEX_INITIALIZER,
                       .changed = PTHREAD_COND_INITIALIZER};
    pthread_t producer, consumer;
    if (pthread_create(&consumer, NULL, consume, &s)) return 1;
    if (pthread_create(&producer, NULL, produce, &s)) {
        s.input_error = true;
        close_input(&s);
    } else {
        check(pthread_join(producer, NULL));
    }
    check(pthread_join(consumer, NULL));
    check(pthread_cond_destroy(&s.changed));
    check(pthread_mutex_destroy(&s.lock));
    if (s.input_error || s.output_error) return 1;
    if (s.trailing && printf("TAIL %zu\n", s.trailing) < 0) return 1;
    if (fflush(stdout)) return 1;
    return s.trailing ? 2 : 0;
}
"""


def _case(label, data):
    """Use one line per complete record and a final line for any partial one."""
    lines = [data[i:i + WIRE.size].hex(' ') for i in range(0, len(data), WIRE.size)]
    return label, '\n'.join(lines), b''.join(transcript(data)).decode('ascii')


def _examples():
    event = WIRE.pack(0x01020304, 7, 1, 256)
    yield _case('One record · exit 0', event)
    yield _case('Repeated sequence and partial end · exit 2', event +
                WIRE.pack(0x01020304, 7, 2, 257) + WIRE.pack(3, 7, 4, 1) +
                WIRE.pack(4, 64, 1, 1) + b'\xaa\xbb')


def _cases():
    yield from _examples()
    yield _case('No complete record', b'\0\n\xff\x80\0\x01\x02\x03')
    yield _case('A high channel byte changes the verdict', WIRE.pack(0, 256, 1, 12))
    # Keep the test small enough for the output limit, yet exceed the 4 KiB
    # input pipe several times. Feed and oracle are independent of the C code.
    streams = dict(feeds(731))
    replay = streams.pop('replay seed 731')[:1376 * WIRE.size]
    for name, data in streams.items():
        yield _case(name, data)
    yield _case('All kind bytes on a valid channel',
                b''.join(WIRE.pack(0x80000000, 8, kind, 0) for kind in range(256)))
    yield _case('Independent balances across queue wrap',
                b''.join(WIRE.pack(0xffffffff, c, 1, 256 + c) for c in range(64)) +
                b''.join(WIRE.pack(0xffffffff, c, 2, 257) for c in reversed(range(64))))
    yield _case('Replay seed 731 · 1,376 events', replay)


def task():
    return dict(
        id='bridge-c123-stream', unit='C123', stepTopic='C123', after='build-c123',
        requires=['build-c123'], kind='code', type='Capstone', project=False,
        bridge=True, guided=False, privateChecks=True, difficulty='Advanced', minutes=120,
        skill='C123.3', evidence={k: ['implementation'] for k in ('C123.1', 'C123.3', 'C123.5')},
        title='Ship a complete binary event processor', environment='event-stream',
        theory=THEORY, prompt=PROMPT, starter='', solution=SOLUTION,
        cases=list(_cases()), examples=list(_examples()),
        hints=['Run the same bytes once as a clean stream and once with one byte missing. '
               'Do you still report each earlier position exactly once?',
               'Keep the partial bytes private to the producer. The consumer should stop only '
               'when no queued event remains and admission has closed. Who can safely print the '
               'tail count once every row has been reported?'],
        explain='The reference buffers eight events, one decoded event waiting for space and one '
                'being processed. It keeps a separate nine-byte input buffer. The consumer takes a '
                'value before freeing a slot and owns all balances. Joining both workers makes the '
                'final tail line follow every complete result. The example chunks contain 23 bytes, '
                'so two decisions precede TAIL 5 and exit 2. Compare a capacity of one with eight. '
                'The transcript should stay identical even when the waits change.')
