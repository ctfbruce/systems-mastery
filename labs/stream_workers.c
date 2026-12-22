/* C123 full-program lab. Count successful POSIX calls, regardless of the
   learner's queue implementation. The transcript is checked independently.
   Counts alone cannot establish ownership, scheduling, or absence of races. */
#include <pthread.h>
#include <stdatomic.h>
#include <stdio.h>
#include <stdlib.h>

static atomic_uint started, joined;
int __real_pthread_create(pthread_t *, const pthread_attr_t *, void *(*)(void *), void *);
int __real_pthread_join(pthread_t, void **);

int __wrap_pthread_create(pthread_t *id, const pthread_attr_t *attr,
                          void *(*run)(void *), void *arg) {
    int rc = __real_pthread_create(id, attr, run, arg);
    if (!rc) atomic_fetch_add(&started, 1);
    return rc;
}

int __wrap_pthread_join(pthread_t id, void **result) {
    int rc = __real_pthread_join(id, result);
    if (!rc) atomic_fetch_add(&joined, 1);
    return rc;
}

__attribute__((destructor))
static void report_workers(void) {
    fprintf(stderr, "\nSM_WORKERS %u %u\n", atomic_load(&started), atomic_load(&joined));
}
