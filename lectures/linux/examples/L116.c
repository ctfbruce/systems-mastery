#define _POSIX_C_SOURCE 200809L
#include "probe.h"
#include <errno.h>
#include <inttypes.h>
#include <sys/timerfd.h>
#include <time.h>
#include <unistd.h>

#define SECOND INT64_C(1000000000)
#define MS INT64_C(1000000)

static struct timespec split(int64_t ns)
{
    return (struct timespec){ ns / SECOND, ns % SECOND };
}

static int64_t now(clockid_t which)
{
    struct timespec t;
    CHECK(clock_gettime(which, &t) == 0);
    return SECOND * t.tv_sec + t.tv_nsec;
}

static void sleep_for(int64_t ns, int absolute)
{
    struct timespec req = split(ns), rem = {0};
    for (;;) {
        int e = clock_nanosleep(CLOCK_MONOTONIC, absolute ? TIMER_ABSTIME : 0,
                                &req, &rem);
        if (e == 0) return;
        CHECK(e == EINTR);
        if (!absolute) req = rem;
    }
}

static void schedule(int absolute)
{
    int64_t errors[6], base = now(CLOCK_MONOTONIC);
    for (int k = 1; k <= 6; ++k) {
        int64_t due = base + k * 4 * MS;
        sleep_for(absolute ? due : 4 * MS, absolute);
        errors[k - 1] = now(CLOCK_MONOTONIC) - due;
        sleep_for(k == 3 ? 9 * MS : MS, 0); /* simulated callback */
    }
    printf("%s phase error (us):", absolute ? "absolute" : "relative");
    for (int k = 0; k < 6; ++k) printf(" %" PRId64, errors[k] / 1000);
    putchar('\n');
}

int main(void)
{
    struct timespec res;
    CHECK(clock_getres(CLOCK_MONOTONIC, &res) == 0);
    int64_t wall = now(CLOCK_MONOTONIC);
    int64_t cpu = now(CLOCK_THREAD_CPUTIME_ID);
    sleep_for(5 * MS, 0);
    int64_t d_cpu = now(CLOCK_THREAD_CPUTIME_ID) - cpu;
    int64_t d_wall = now(CLOCK_MONOTONIC) - wall;
    printf("resolution (ns)=%" PRId64 " slept wall=%" PRId64 " cpu=%" PRId64 "\n",
           SECOND * res.tv_sec + res.tv_nsec, d_wall, d_cpu);
    schedule(0);
    schedule(1);
    int t = timerfd_create(CLOCK_MONOTONIC, TFD_CLOEXEC);
    CHECK(t >= 0);
    struct itimerspec repeat = { .it_interval = split(2 * MS), .it_value = split(2 * MS) };
    CHECK(timerfd_settime(t, 0, &repeat, NULL) == 0);
    sleep_for(11 * MS, 0);
    uint64_t count;
    CHECK(read(t, &count, sizeof count) == sizeof count);
    CHECK(count >= 5);
    printf("one read, expirations=%" PRIu64 "\n", count);
    close(t);
    return 0;
}
