/* Local diagnostic only. Compiled separately from the submission. These figures
   never determine correctness. The measured process includes the test driver
   and excludes the compiler and sandbox startup. Elapsed time can be affected
   by other processes. The high-water mark includes the process launcher. */
#define _POSIX_C_SOURCE 200809L
#include <stdio.h>
#include <sys/resource.h>
#include <time.h>

#define OBSERVER __attribute__((no_instrument_function, no_sanitize_coverage))
static struct timespec started;
static int started_ok;

OBSERVER __attribute__((constructor))
static void begin_sample(void) {
    started_ok = clock_gettime(CLOCK_MONOTONIC, &started) == 0;
}

OBSERVER __attribute__((destructor))
static void end_sample(void) {
    struct timespec end;
    struct rusage usage;
    if (!started_ok || clock_gettime(CLOCK_MONOTONIC, &end) != 0) return;
    long long ns = (end.tv_sec - started.tv_sec) * 1000000000LL + end.tv_nsec - started.tv_nsec;
    long kib = getrusage(RUSAGE_SELF, &usage) == 0 ? usage.ru_maxrss : 0;
    fprintf(stderr, "\nSM_PERF %lld %ld\n", ns, kib);
}
