#define _GNU_SOURCE
#include "probe.h"
#include <sys/mman.h>
#include <sys/resource.h>
#include <sys/wait.h>
#include <unistd.h>

static long minor(void)
{
    struct rusage usage;
    CHECK(getrusage(RUSAGE_SELF, &usage) == 0);
    return usage.ru_minflt;
}

static void experiment(int mode)
{
    long ps = sysconf(_SC_PAGESIZE);
    CHECK(ps > 0 && ps <= 65536);
    size_t size = (size_t)ps * 16;
    long a = minor();
    void *base = mmap(NULL, size, PROT_READ | PROT_WRITE,
                      MAP_ANONYMOUS | mode, -1, 0);
    CHECK(base != MAP_FAILED);
    volatile unsigned char *p = base;
    long b = minor();
    for (size_t i = 0; i < size; i += ps) CHECK(p[i] == 0);
    long c = minor();
    for (size_t i = 0; i < size; i += ps) p[i] = 'P';
    long d = minor();
    printf("%s address=%p length=%zu minor deltas=%ld,%ld,%ld\n",
           mode == MAP_PRIVATE ? "private" : "shared", base, size, b-a, c-b, d-c);
    CHECK(fflush(stdout) == 0);
    int report[2], release[2];
    CHECK(pipe(report) == 0 && pipe(release) == 0);
    pid_t child = fork();
    CHECK(child >= 0);
    if (child == 0) {
        close(report[0]);
        close(release[1]);
        p[0] = 'C';
        char ch = (char)p[0];
        if (write(report[1], &ch, 1) != 1) _exit(1);
        _exit(read(release[0], &ch, 1) == 1 ? 0 : 1);
    }
    close(report[1]);
    close(release[0]);
    char ch;
    CHECK(read(report[0], &ch, 1) == 1 && ch == 'C');
    CHECK(p[0] == (mode == MAP_PRIVATE ? 'P' : 'C'));
    printf("while child alive: parent=%c child=%c\n", p[0], ch);
    CHECK(write(release[1], "!", 1) == 1);
    close(report[0]);
    close(release[1]);
    int s;
    CHECK(waitpid(child, &s, 0) == child && WIFEXITED(s) && WEXITSTATUS(s) == 0);
    CHECK(munmap(base, size) == 0);
}

int main(void)
{
    experiment(MAP_PRIVATE);
    experiment(MAP_SHARED);
}
