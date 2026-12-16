#define _POSIX_C_SOURCE 200809L
#include "probe.h"
#include <errno.h>
#include <signal.h>
#include <unistd.h>

static int take_one(const sigset_t *set, siginfo_t *info)
{
    const struct timespec now = {0, 0};
    int got;
    do got = sigtimedwait(set, info, &now);
    while (got < 0 && errno == EINTR);
    CHECK(got >= 0 || errno == EAGAIN);
    return got;
}

int main(void)
{
    int rt = SIGRTMIN;
    sigset_t set, pending;
    CHECK(sigemptyset(&set) == 0);
    CHECK(sigaddset(&set, SIGUSR1) == 0);
    CHECK(sigaddset(&set, rt) == 0);
    CHECK(sigprocmask(SIG_BLOCK, &set, NULL) == 0);
    for (int i = 0; i != 3; ++i) CHECK(kill(getpid(), SIGUSR1) == 0);
    CHECK(sigpending(&pending) == 0 && sigismember(&pending, SIGUSR1) == 1);
    siginfo_t info;
    CHECK(take_one(&set, &info) == SIGUSR1);
    CHECK(take_one(&set, &info) == -1);
    puts("standard: sent=3 received=1");
    int count = 0;
    for (; count != 3; ++count) {
        union sigval val = { .sival_int = 40 + count };
        if (sigqueue(getpid(), rt, val) < 0) {
            CHECK(errno == EAGAIN);
            break;
        }
    }
    printf("real-time: queued=%d", count);
    for (int i = 0; i != count; ++i) {
        CHECK(take_one(&set, &info) == rt);
        CHECK(info.si_value.sival_int == 40 + i);
        printf(" %d", info.si_value.sival_int);
    }
    CHECK(take_one(&set, &info) == -1);
    putchar('\n');
    return 0;
}
