#define _GNU_SOURCE
#include "probe.h"
#include <errno.h>
#include <linux/futex.h>
#include <pthread.h>
#include <stdatomic.h>
#include <stdint.h>
#include <sys/syscall.h>
#include <time.h>
#include <unistd.h>

static _Atomic uint32_t full;
static _Atomic int false_wakes;
static int payload;

_Static_assert(sizeof full == 4 && _Alignof(_Atomic uint32_t) >= 4,
               "Linux futex requires a 4-byte, naturally aligned word");

static long sleep_if_empty(void)
{
    const struct timespec limit = { .tv_sec = 2 };
    return syscall(SYS_futex, &full, FUTEX_WAIT_PRIVATE, 0, &limit, NULL, 0);
}

static long wake_one(void)
{
    long w = syscall(SYS_futex, &full, FUTEX_WAKE_PRIVATE, 1, NULL, NULL, 0);
    CHECK(w == 0 || w == 1);
    return w;
}

static void *consumer(void *unused)
{
    (void)unused;
    while (!atomic_load_explicit(&full, memory_order_acquire)) {
        long result = sleep_if_empty();
        if (result < 0) {
            CHECK(errno == EAGAIN || errno == EINTR);
        } else if (!atomic_load_explicit(&full, memory_order_acquire)) {
            atomic_fetch_add(&false_wakes, 1);
        }
    }
    CHECK(payload == 83);
    return NULL;
}

int main(void)
{
    CHECK(atomic_is_lock_free(&full));
    atomic_store(&full, 1);
    CHECK(sleep_if_empty() == -1 && errno == EAGAIN);
    puts("stale expectation: EAGAIN");
    atomic_store(&full, 0);
    pthread_t thread;
    CHECK(pthread_create(&thread, NULL, consumer, NULL) == 0);
    const struct timespec tick = { .tv_nsec = 1000000 };
    long w = 0;
    for (int i = 0; i != 500 && !w; ++i) {
        w = wake_one();
        if (!w) nanosleep(&tick, NULL);
    }
    for (int i = 0; i != 500 && !atomic_load(&false_wakes); ++i)
        nanosleep(&tick, NULL);
    CHECK(w == 1 && atomic_load(&false_wakes) > 0);
    payload = 83;
    atomic_store_explicit(&full, 1, memory_order_release);
    long real = wake_one();
    CHECK(pthread_join(thread, NULL) == 0);
    printf("false wakes=%d final wake count=%ld payload=%d\n",
           atomic_load(&false_wakes), real, payload);
    return 0;
}
