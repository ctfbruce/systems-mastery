#include <unistd.h>
#include <assert.h>
#include <errno.h>
#include <string.h>
static int actions[12];
static size_t step, confirmed, total;
static const unsigned char payload[] = "ABCDEFGHIJKLMNOPQR";
static ssize_t scripted(int fd, const void *p, size_t n) {
    assert(fd == 17 && step < 12 && confirmed < total);
    assert(n == total - confirmed && !memcmp(p, payload + confirmed, n));
    int r = actions[step++];
    if (r < 0) {
        errno = -r;
        return -1;
    }
    assert((size_t)r <= n);
    confirmed += (size_t)r;
    return r;
}
#define write scripted
#include "answer.c"
#undef write
int main(void) {
    total = 18;
    for (int cut = 1; cut < 18; ++cut) {
        step = confirmed = 0;
        size_t sent = 0;
        actions[0] = cut;
        actions[1] = -EINTR;
        actions[2] = -EAGAIN;
        actions[3] = 18 - cut;
        assert(send_pending(17, payload, total, &sent) == WAIT);
        assert(sent == (size_t)cut && step == 3);
        assert(send_pending(17, payload, total, &sent) == SENT);
        assert(sent == total && step == 4);
        assert(send_pending(17, payload, total, &sent) == SENT);
    }
    step = confirmed = 0;
    size_t sent = 0;
    actions[0] = 2;
    actions[1] = -EPIPE;
    actions[2] = 0;
    assert(send_pending(17, payload, total, &sent) == FAILED && sent == 2);
    assert(send_pending(17, payload, total, &sent) == FAILED && sent == 2);
    step = confirmed = sent = 0;
    actions[0] = -EAGAIN;
    actions[1] = -EINTR;
    actions[2] = -EINTR;
    actions[3] = 3;
    actions[4] = 7;
    actions[5] = 8;
    assert(send_pending(17, payload, total, &sent) == WAIT && sent == 0 && step == 1);
    assert(send_pending(17, payload, total, &sent) == SENT && sent == total && step == 6);
    step = confirmed = sent = total = 0;
    assert(send_pending(17, payload, total, &sent) == SENT && !sent && !step);
}
