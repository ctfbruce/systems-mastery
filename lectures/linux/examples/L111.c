#define _GNU_SOURCE
#include "probe.h"
#include <errno.h>
#include <fcntl.h>
#include <pthread.h>
#include <unistd.h>

enum { N = 3 };
static pthread_mutex_t mutex = PTHREAD_MUTEX_INITIALIZER;
static pthread_cond_t changed = PTHREAD_COND_INITIALIZER;
static _Thread_local int tls;
static int shared, ready, go, fd;
static int *heap;

struct worker {
    pthread_t thread;
    pid_t tid;
    int id;
};

static void *run(void *ptr)
{
    struct worker *w = ptr;
    int local = w->id;
    tls = local;
    CHECK(pthread_mutex_lock(&mutex) == 0);
    w->tid = gettid();
    printf("worker=%d pid=%ld tid=%ld stack=%p tls=%p heap=%p global=%p\n",
           local, (long)getpid(), (long)w->tid, (void *)&local, (void *)&tls,
           (void *)heap, (void *)&shared);
    ++ready;
    CHECK(pthread_cond_broadcast(&changed) == 0);
    while (!go) CHECK(pthread_cond_wait(&changed, &mutex) == 0);
    CHECK(pthread_mutex_unlock(&mutex) == 0);
    if (!local && go > 0) CHECK(close(fd) == 0);
    return NULL;
}

int main(int argc, char **argv)
{
    int stop_at = argc == 2 ? atoi(argv[1]) : N;
    struct worker workers[N] = {0};
    heap = malloc(sizeof *heap);
    CHECK(heap);
    fd = open("/dev/null", O_RDONLY);
    CHECK(fd >= 0);
    int made = 0;
    for (; made < N && made != stop_at; ++made) {
        workers[made].id = made;
        if (pthread_create(&workers[made].thread, NULL, run, &workers[made])) break;
    }
    CHECK(pthread_mutex_lock(&mutex) == 0);
    while (ready != made) CHECK(pthread_cond_wait(&changed, &mutex) == 0);
    for (int i = 0; i < made; ++i) {
        char path[80];
        snprintf(path, sizeof path, "/proc/self/task/%ld", (long)workers[i].tid);
        CHECK(access(path, F_OK) == 0);
        CHECK(!pthread_equal(workers[i].thread, pthread_self()));
    }
    go = made == N ? 1 : -1;
    CHECK(pthread_cond_broadcast(&changed) == 0);
    CHECK(pthread_mutex_unlock(&mutex) == 0);
    for (int i = 0; i < made; ++i) CHECK(pthread_join(workers[i].thread, NULL) == 0);
    if (go < 0) CHECK(close(fd) == 0);
    CHECK(fcntl(fd, F_GETFD) == -1 && errno == EBADF);
    printf("joined=%d descriptor closed by %s\n", made, go > 0 ? "worker" : "parent");
    free(heap);
    return 0;
}
