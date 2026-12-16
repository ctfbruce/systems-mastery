#include <pthread.h>
#include <assert.h>
#include <stdatomic.h>
#include <sched.h>
static atomic_int waits;
static atomic_int wake_early;
static int observed_wait(pthread_cond_t *cond, pthread_mutex_t *mutex) {
    if (atomic_exchange(&wake_early, 0)) {
        /* A legal return from wait with the predicate still false. */
        assert(pthread_mutex_unlock(mutex) == 0);
        return pthread_mutex_lock(mutex);
    }
    atomic_fetch_add(&waits, 1);
    return pthread_cond_wait(cond, mutex);
}
#define pthread_cond_wait observed_wait
#include "answer.c"
#undef pthread_cond_wait
struct task { struct mailbox *m; bool writer; };
static void *blocked(void *arg) {
    struct task *job = arg;
    if (job->writer)
        assert(!give(job->m, 99));
    else {
        int out = 52;
        assert(!take(job->m, &out) && out == 52);
    }
    assert(atomic_load(&waits) && "an early wakeup must recheck the predicate");
    return NULL;
}
static void *producer(void *arg) {
    for (int i = 0; i < 128; ++i)
        assert(give(arg, i));
    finish(arg);
    return NULL;
}
int main(void) {
    for (int k = 0; k < 3; ++k) {
        struct mailbox m = {.lock = PTHREAD_MUTEX_INITIALIZER,
                            .changed = PTHREAD_COND_INITIALIZER};
        pthread_t th;
        int out = 0;
        struct task job = {&m, k == 1};
        if (k < 2) {
            if (k)
                assert(give(&m, 42));
            atomic_store(&waits, 0);
            atomic_store(&wake_early, 1);
            assert(pthread_create(&th, NULL, blocked, &job) == 0);
            while (!atomic_load(&waits))
                sched_yield();
            finish(&m);
            assert(pthread_join(th, NULL) == 0);
            if (k)
                assert(take(&m, &out) && out == 42);
        } else {
            assert(pthread_create(&th, NULL, producer, &m) == 0);
            for (int i = 0; i < 128; ++i)
                assert(take(&m, &out) && out == i);
            assert(pthread_join(th, NULL) == 0);
        }
        finish(&m);
        assert(!take(&m, &out));
        assert(!give(&m, 42));
        assert(!pthread_cond_destroy(&m.changed));
        assert(!pthread_mutex_destroy(&m.lock));
    }
}
