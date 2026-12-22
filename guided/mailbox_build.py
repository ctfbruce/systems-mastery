"""Give C117 two blocked peers in addition to its real pthread stress run.

A legal condition schedule can wake just one waiter on signal, with no
spurious wakeups. Real threads model this schedule using wake credits under
a separate lock. Once every worker has either returned or parked and no
credit remains, nobody can make progress. This avoids timeout-based grading.
"""

_HOOKS = """
#undef pthread_cond_wait
static inline int pair_wait(pthread_cond_t *, pthread_mutex_t *);
static inline int pair_signal(pthread_cond_t *);
static inline int pair_broadcast(pthread_cond_t *);
#define pthread_cond_wait pair_wait
#define pthread_cond_signal pair_signal
#define pthread_cond_broadcast pair_broadcast
"""

_CHECK = """
#undef pthread_cond_signal
#undef pthread_cond_broadcast

/* Only the paired shutdown trials use this condition schedule. The ordinary
   early wakeup, single blocked worker and 128-message run still use pthreads. */
static pthread_cond_t *pair_target;
static pthread_mutex_t pair_lock = PTHREAD_MUTEX_INITIALIZER;
static pthread_cond_t pair_change = PTHREAD_COND_INITIALIZER;
static unsigned sleepers, credits, finished_workers;

static inline int pair_wait(pthread_cond_t *cv, pthread_mutex_t *mutex) {
    if (cv != pair_target) return observed_wait(cv, mutex);
    atomic_fetch_add(&waits, 1);
    assert(!pthread_mutex_lock(&pair_lock));
    ++sleepers;
    assert(!pthread_mutex_unlock(mutex));
    assert(!pthread_cond_broadcast(&pair_change));
    while (!credits)
        assert(!pthread_cond_wait(&pair_change, &pair_lock));
    --credits;
    --sleepers;
    assert(!pthread_mutex_unlock(&pair_lock));
    return pthread_mutex_lock(mutex);
}

static int pair_notify(int all) {
    assert(!pthread_mutex_lock(&pair_lock));
    if (all) credits = sleepers;
    else if (credits < sleepers) ++credits;
    assert(!pthread_cond_broadcast(&pair_change));
    return pthread_mutex_unlock(&pair_lock);
}

static inline int pair_signal(pthread_cond_t *cv) {
    return cv == pair_target ? pair_notify(0) : pthread_cond_signal(cv);
}

static inline int pair_broadcast(pthread_cond_t *cv) {
    return cv == pair_target ? pair_notify(1) : pthread_cond_broadcast(cv);
}

static void *blocked_pair(void *arg) {
    blocked(arg);
    assert(!pthread_mutex_lock(&pair_lock));
    ++finished_workers;
    assert(!pthread_cond_broadcast(&pair_change));
    assert(!pthread_mutex_unlock(&pair_lock));
    return NULL;
}

static int close_pair(bool writers) {
    struct mailbox m = {.lock = PTHREAD_MUTEX_INITIALIZER,
                        .changed = PTHREAD_COND_INITIALIZER};
    struct task job = {&m, writers};
    pthread_t threads[2];
    if (writers) assert(give(&m, 42));
    atomic_store(&waits, 0);
    pair_target = &m.changed;
    sleepers = credits = finished_workers = 0;
    for (int i = 0; i < 2; ++i)
        assert(!pthread_create(&threads[i], NULL, blocked_pair, &job));

    assert(!pthread_mutex_lock(&pair_lock));
    while (sleepers != 2 || credits) {
        assert(!finished_workers && "Wait while the mailbox is open and blocked.");
        assert(!pthread_cond_wait(&pair_change, &pair_lock));
    }
    assert(!pthread_mutex_unlock(&pair_lock));
    finish(&m);

    assert(!pthread_mutex_lock(&pair_lock));
    while (sleepers + finished_workers != 2 || credits)
        assert(!pthread_cond_wait(&pair_change, &pair_lock));
    int stranded = sleepers != 0;
    if (stranded) {
        /* Wake the remaining workers for cleanup, after recording the error. */
        credits = sleepers;
        assert(!pthread_cond_broadcast(&pair_change));
    }
    assert(!pthread_mutex_unlock(&pair_lock));
    for (int i = 0; i < 2; ++i) assert(!pthread_join(threads[i], NULL));
    pair_target = NULL;
    int out = 0;
    if (writers) assert(take(&m, &out) && out == 42);
    assert(!take(&m, &out));
    assert(!pthread_cond_destroy(&m.changed));
    assert(!pthread_mutex_destroy(&m.lock));
    if (stranded)
        printf("Two %s were waiting at close. Wake every blocked worker in finish.\\n",
               writers ? "writers" : "readers");
    return !stranded;
}
"""


def strengthen(task):
    before, entry, after = task['harness'].partition('int main(void) {')
    if not entry or '#undef pthread_cond_wait' not in before:
        raise ValueError('Missing C117 mailbox driver')
    return dict(
        task,
        prelude=task['prelude'] + _HOOKS,
        harness=before + _CHECK + entry + '\n    if (!close_pair(false) || !close_pair(true)) return 0;' + after,
        prompt=task['prompt'] + '\n\nThe shutdown checks park two readers on an empty mailbox and '
               'then two writers on a full one. Use the supplied condition variable and pthread '
               'condition calls. A signal may wake just one waiter. No further item may arrive.',
        explain=task['explain'] + '\n\nClose changes the predicate for every waiter. If only one '
                'worker wakes, a second worker can sleep forever even though the mailbox has closed.',
    )
