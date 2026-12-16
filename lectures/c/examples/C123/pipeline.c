/* Included after the learner's apply function by checks/C123.c.
   Assertions make unexpected fixture or system failures fatal. The coordinator
   waits on predicates instead of sleeping for the scheduler to get lucky. */
#include <assert.h>
#include <errno.h>
#include <poll.h>
#include <pthread.h>
#include <stdbool.h>
#include <unistd.h>

enum scenario { NORMAL, IDLE, FULL };
struct fixture {
    int data[2], cancel[2];
    pthread_mutex_t lock;
    pthread_cond_t changed;
    bool full, closed, cancelled, entering_poll, waiting_room;
    enum scenario mode;
    struct event item;
    struct ledger state;
    uint32_t seq[5];
    enum verdict decisions[5];
    unsigned processed;
    size_t tail;
};

static struct event unpack(const unsigned char *b) {
    uint32_t seq = 0;
    for (unsigned i = 0; i < 4; ++i)
        seq |= (uint32_t)b[i] << (8u * i);
    return (struct event){seq, (uint16_t)(b[4] + 256u * b[5]), b[6],
                          (uint16_t)(b[7] + 256u * b[8])};
}

static void notify(struct fixture *f) {
    assert(!pthread_cond_broadcast(&f->changed));
}

static bool enqueue(struct fixture *f, struct event e) {
    assert(!pthread_mutex_lock(&f->lock));
    while (f->full && !f->cancelled) {
        f->waiting_room = true;
        notify(f);
        assert(!pthread_cond_wait(&f->changed, &f->lock));
    }
    bool ok = !f->cancelled;
    if (ok) {
        f->item = e;
        f->full = true;
        notify(f);
    }
    assert(!pthread_mutex_unlock(&f->lock));
    return ok;
}

static void *produce(void *arg) {
    struct fixture *f = arg;
    struct pollfd ports[] = {{f->data[0],POLLIN,0}, {f->cancel[0],POLLIN,0}};
    unsigned char buf[9];
    size_t used = 0;
    for (;;) {
        assert(!pthread_mutex_lock(&f->lock));
        f->entering_poll = true;
        notify(f);
        assert(!pthread_mutex_unlock(&f->lock));
        int ready = poll(ports,2,-1);
        if (ready < 0 && errno == EINTR)
            continue;
        assert(ready > 0);
        if (ports[1].revents & POLLIN)
            break;
        assert(ports[0].revents & (POLLIN | POLLHUP));
        /* Our fixture has only this reader, and a bounded, pre-filled pipe.
           Limit reads to three bytes to force fragmented records. */
        size_t want = sizeof buf - used;
        ssize_t got = read(ports[0].fd, buf+used, want < 3 ? want : 3);
        if (got < 0 && errno == EINTR)
            continue;
        assert(got >= 0);
        if (got == 0)
            break;
        used += (size_t)got;
        if (used == sizeof buf) {
            if (!enqueue(f, unpack(buf)))
                break;
            used = 0;
        }
    }
    assert(!pthread_mutex_lock(&f->lock));
    f->closed = true;
    f->tail = used;
    notify(f);
    assert(!pthread_mutex_unlock(&f->lock));
    return NULL;
}

static void *consume(void *arg) {
    struct fixture *f = arg;
    assert(!pthread_mutex_lock(&f->lock));
    if (f->mode != NORMAL) {
        while (!(f->mode == IDLE ? f->entering_poll : f->waiting_room))
            assert(!pthread_cond_wait(&f->changed, &f->lock));
        f->cancelled = true;
        notify(f);
        assert(!pthread_mutex_unlock(&f->lock));
        assert(write(f->cancel[1], "!", 1) == 1);
        return NULL;
    }
    for (;;) {
        while (!f->full && !f->closed)
            assert(!pthread_cond_wait(&f->changed, &f->lock));
        if (!f->full)
            break;
        struct event e = f->item;
        f->full = false;
        notify(f);
        assert(!pthread_mutex_unlock(&f->lock));

        assert(f->processed < 5);
        f->seq[f->processed] = e.seq;
        f->decisions[f->processed++] = apply(&f->state, e);
        assert(!pthread_mutex_lock(&f->lock));
    }
    assert(!pthread_mutex_unlock(&f->lock));
    return NULL;
}

static void run_pipe(enum scenario mode, unsigned tail) {
    struct fixture f = {.mode = mode, .lock = PTHREAD_MUTEX_INITIALIZER,
                        .changed = PTHREAD_COND_INITIALIZER};
    assert(!pipe(f.data) && !pipe(f.cancel));
    const unsigned char bytes[53] = {
        10,0,0,0, 7,0,1,255,255,
        11,0,0,0, 7,0,1,1,0,
        12,0,0,0, 64,0,2,1,0,
        11,0,0,0, 7,0,2,255,255,
        14,0,0,0, 7,0,2,1,0
    };
    if (mode != IDLE)
        assert(write(f.data[1], bytes,45+tail) == (ssize_t)(45+tail));
    if (mode == NORMAL)
        assert(!close(f.data[1]));
    pthread_t in, out;
    assert(!pthread_create(&in, NULL, produce, &f));
    assert(!pthread_create(&out, NULL, consume, &f));
    assert(!pthread_join(in, NULL) && !pthread_join(out, NULL));
    assert(f.closed);
    if (mode == NORMAL) {
        assert(f.processed == 5 && !f.full && f.tail == tail);
        const enum verdict expected[] = {APPLIED,REFUSED,INVALID,APPLIED,REFUSED};
        for (size_t i = 0; i < 5; ++i)
            assert(f.seq[i] == bytes[9*i] && f.decisions[i] == expected[i]);
        assert(f.state.balance[7] == 0);
    } else {
        assert(f.cancelled && !f.processed && f.full == (mode == FULL));
        assert(!close(f.data[1]));
    }
    assert(!close(f.data[0]));
    assert(!close(f.cancel[0]) && !close(f.cancel[1]));
    assert(!pthread_cond_destroy(&f.changed));
    assert(!pthread_mutex_destroy(&f.lock));
}
