#include "answer.c"
#include <assert.h>
#include <pthread.h>
#include <sched.h>
static void *sender(void *arg) {
    for (int i = 0; i < 4096; ++i)
        while (!offer(arg, i))
            sched_yield();
    return NULL;
}
int main(void) {
    struct ring q;
    atomic_init(&q.head, 0);
    atomic_init(&q.tail, 0);
    int out = 99;
    assert(!poll_one(&q, &out) && out == 99);
    assert(offer(&q, 1) && offer(&q, 2) && !offer(&q, 3));
    assert(poll_one(&q, &out) && out == 1);
    assert(offer(&q, 3));
    assert(poll_one(&q, &out) && out == 2);
    assert(poll_one(&q, &out) && out == 3);
    pthread_t th;
    assert(pthread_create(&th, NULL, sender, &q) == 0);
    for (int i = 0; i < 4096; ++i) {
        while (!poll_one(&q, &out))
            sched_yield();
        assert(out == i);
    }
    assert(!pthread_join(th, NULL));
    assert(!poll_one(&q, &out));
}
