/* Model one per-open byte stream. No device or kernel access. */
#include "probe.h"
#include <errno.h>
#include <string.h>

struct stream {
    unsigned char data[4];
    unsigned head, size, accepted, delivered, dropped;
    int closed;
};

static void check(const struct stream *q)
{
    CHECK(q->size <= sizeof q->data);
    CHECK(q->accepted == q->delivered + q->dropped + q->size);
}

static void push(struct stream *q, unsigned char value)
{
    CHECK(!q->closed);
    ++q->accepted;
    if (q->size == sizeof q->data) {
        ++q->dropped;
    } else {
        q->data[(q->head + q->size++) % sizeof q->data] = value;
    }
    check(q);
}

static int read_model(struct stream *q, unsigned char *to, unsigned count, unsigned can_copy)
{
    if (!count) return 0;
    if (!q->size) return q->closed ? 0 : -EAGAIN;
    unsigned n = count < q->size ? count : q->size;
    if (n > can_copy) n = can_copy;
    if (!n) return -EFAULT;
    for (unsigned i = 0; i < n; ++i) {
        to[i] = q->data[q->head];
        q->head = (q->head + 1) % sizeof q->data;
    }
    q->size -= n;
    q->delivered += n;
    check(q);
    return (int)n;
}

int main(void)
{
    struct stream q = {0};
    unsigned char out[6] = {0};
    CHECK(read_model(&q, out, 1, 1) == -EAGAIN);
    for (unsigned i = 1; i <= 5; ++i) push(&q, i);
    CHECK(read_model(&q, out, 4, 0) == -EFAULT);
    CHECK(read_model(&q, out, 4, 2) == 2);
    push(&q, 6);
    push(&q, 7);
    q.closed = 1;
    CHECK(read_model(&q, out+2, 4, 4) == 4);
    CHECK(read_model(&q, out, 1, 1) == 0);
    CHECK(!memcmp(out, (unsigned char[]){1, 2, 3, 4, 6, 7}, sizeof out));
    printf("accepted=%u delivered=%u dropped=%u pending=%u\n",
           q.accepted, q.delivered, q.dropped, q.size);
}
