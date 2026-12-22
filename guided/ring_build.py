"""Observe the single-producer ring handoffs before the real threaded replay."""

from .c_advanced import _TRACE_ATOMICS


# During this prefix of the test, only one thread runs. A marker stands in for
# the consumer's input outside its permitted read window. The marker changes
# test visibility, not the actual scheduling of the subsequent threaded test.
_PROBES = r"""
#include <stdbool.h>
enum { RING_HIDDEN = -6173, RING_EXPIRED = -8231 };
struct ring_probe {
    struct ring *q;
    unsigned index;
    int payload;
    bool producer, possible, own_load, acquired, released;
};
static struct ring_probe *ring_watch;

static void trace_access(const volatile void *p, int store, unsigned v, memory_order order) {
    struct ring_probe *s = ring_watch;
    if (!s) return; /* Always disabled before the first pthread_create. */
    struct ring *q = s->q;
    const volatile void *own = s->producer ? &q->tail : &q->head;
    const volatile void *peer = s->producer ? &q->head : &q->tail;
    if (p != own && p != peer) return;
    if (!store) {
        if (p == own) {
            s->own_load = true;
            return;
        }
        if (order != memory_order_acquire && order != memory_order_seq_cst)
            trace_error(s->producer ? "Acquire head before reusing a slot."
                                    : "Acquire tail before reading a slot.");
        if (!s->acquired) {
            if (s->producer && q->slot[s->index] != RING_HIDDEN)
                trace_error("Acquire head before writing the payload.");
            if (!s->producer && s->possible)
                q->slot[s->index] = s->payload;
            s->acquired = true;
        }
        return;
    }

    if (p != own) trace_error("Only offer writes tail. Only poll_one writes head.");
    if (!s->acquired) trace_error("Acquire the other cursor before advancing your own.");
    if (order != memory_order_release && order != memory_order_seq_cst)
        trace_error(s->producer ? "Publish tail with a release store."
                                : "Return head with a release store.");
    if (!s->possible || s->released || v != (s->index + 1) % 3)
        trace_error("Advance your cursor exactly once on success and leave it alone on failure.");
    if (s->producer && q->slot[s->index] != s->payload)
        trace_error("Write the payload before publishing tail.");
    q->slot[s->index] = RING_EXPIRED;
    s->released = true;
}

static void probe_ring(unsigned head, unsigned count, bool producer, int payload) {
    unsigned tail = (head + count) % 3;
    struct ring q = {.head = head, .tail = tail, .slot = {11, 23, 37}};
    struct ring_probe probe = {
        .q = &q, .index = producer ? tail : head, .payload = payload,
        .producer = producer, .possible = producer ? count < 2 : count > 0
    };
    q.slot[probe.index] = RING_HIDDEN;
    int out = 71;
    ring_watch = &probe;
    bool ok = producer ? offer(&q, payload) : poll_one(&q, &out);
    ring_watch = NULL;

    if (!probe.own_load || !probe.acquired)
        trace_error("Use atomic loads for both cursors. Acquire the other cursor.");
    if (ok != probe.possible)
        trace_error(producer ? "Offer succeeds exactly when the ring has space."
                             : "Poll succeeds exactly when the ring holds an item.");
    if (probe.released != ok)
        trace_error("Use an atomic release store for the updated cursor on success.");
    if (q.head != (head + (ok && !producer)) % 3 || q.tail != (tail + (ok && producer)) % 3)
        trace_error("Advance only the cursor belonging to the successful operation.");
    if (!ok && (out != 71 || q.slot[probe.index] != RING_HIDDEN))
        trace_error("Leave the slot and output unchanged on failure.");
    if (ok && q.slot[probe.index] != RING_EXPIRED)
        trace_error("Stop writing to the slot before releasing your cursor.");
    if (ok && !producer && out != payload)
        trace_error("Copy the payload after acquiring tail and before releasing head.");
}

static void check_ring_handoffs(void) {
    const int payloads[] = {0, -7, 41};
    for (unsigned head = 0; head < 3; ++head)
        for (unsigned count = 0; count < 3; ++count)
            for (unsigned i = 0; i < 3; ++i) {
                probe_ring(head, count, true, payloads[i]);
                probe_ring(head, count, false, payloads[i]);
            }
}
"""


def strengthen(task):
    """Return the independent build with extra checks, leaving the old bench intact."""
    before, entry, after = task['harness'].partition('int main(void) {')
    if not entry:
        raise ValueError('Missing C118 bench entry point')
    return dict(
        task,
        prelude=task.get('prelude', '') + _TRACE_ATOMICS.replace('@type@', 'unsigned'),
        harness=_PROBES + before + entry + '\n    check_ring_handoffs();' + after,
        prompt=task['prompt'] + '\n\n'
               'For this check read both positions on each attempt with `atomic_load` and update '
               'your own position with `atomic_store` on success. Their `_explicit` forms also work. '
               'Your own load may be relaxed. Acquire the other position on every attempt, even '
               'when full or empty. Access the slot only after acquisition and release your update '
               'after the write or copy. Sequential consistency works '
               'throughout. The driver checks these operations in one thread before the threaded run.',
        explain=task['explain'] + '\n\n'
                'The driver samples a write at publication. It makes the expected input visible '
                'to a reader only between acquisition and release. A local copy saved in that '
                'interval is still valid afterward.',
    )
