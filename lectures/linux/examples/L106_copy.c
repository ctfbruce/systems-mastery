// Replace copy() with your implementation and keep the deterministic tests.
#include <assert.h>
#include <errno.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>

static const char src[] = "AB\0CDEFG";
static unsigned char dst[sizeof src];
static size_t rpos, wpos, rcalls, wcalls;
static int permanent;

static ssize_t incoming(void *p, size_t n)
{
    if (++rcalls == 2) {
        errno = EINTR;
        return -1;
    }
    if (n > 3) n = 3;
    if (n > sizeof src - 1 - rpos) n = sizeof src - 1 - rpos;
    memcpy(p, src + rpos, n);
    rpos += n;
    return (ssize_t)n;
}

static ssize_t outgoing(const void *p, size_t n)
{
    ++wcalls;
    if (wcalls == 2 || (permanent && wcalls == 3)) {
        errno = wcalls == 2 ? EINTR : ENOSPC;
        return -1;
    }
    if (n > 2) n = 2;
    assert(n && n <= sizeof dst - wpos);
    memcpy(dst + wpos, p, n);
    wpos += n;
    return (ssize_t)n;
}

static int copy(void)
{
    unsigned char block[16];
    for (;;) {
        ssize_t got = incoming(block, sizeof block);
        if (got == 0) return 0;
        if (got < 0) {
            if (errno == EINTR) continue;
            return -1;
        }
        size_t sent = 0;
        while (sent < (size_t)got) {
            ssize_t n = outgoing(block + sent, (size_t)got - sent);
            if (n < 0 && errno == EINTR) continue;
            if (n < 0) return -1;
            if (n == 0) {
                errno = EIO;
                return -1;
            }
            sent += (size_t)n;
        }
    }
}

int main(void)
{
    assert(copy() == 0);
    assert(wpos == sizeof src - 1 && !memcmp(src, dst, wpos));
    printf("copied %zu bytes, %zu reads, %zu writes\n", wpos, rcalls, wcalls);
    permanent = 1;
    wpos = rpos = wcalls = rcalls = 0;
    assert(copy() == -1 && errno == ENOSPC);
    assert(wpos == 2 && !memcmp(src, dst, wpos) && wcalls == 3);
    puts("stopped with ENOSPC after 2 bytes");
}
