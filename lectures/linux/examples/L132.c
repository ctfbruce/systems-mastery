/* Single-threaded split-ring ownership model. One descriptor per request.
 * This exercises indices and lifetime only, never hardware or DMA. */
#include "probe.h"
#include <stdint.h>
#include <inttypes.h>

enum { N = 4, REQUESTS = 3 * 65536 };
enum owner { FREE, PUBLISHED, DEVICE, RETURNED };
struct descriptor {
    enum owner owner;
    uint32_t tag, payload;
};
static struct descriptor descriptors[N];
static unsigned avail[N], used[N];
static uint16_t producer, seen, done, reclaimed;

int main(void)
{
    uint32_t retired = 0;
    for (uint32_t base = 0; base < REQUESTS; base += N) {
        for (unsigned i = 0; i < N; ++i) {
            struct descriptor *d = &descriptors[i];
            CHECK(d->owner == FREE);
            d->tag = base + i;
            d->owner = PUBLISHED;
            avail[producer % N] = i;
            ++producer;
        }
        CHECK((uint16_t)(producer - seen) == N);
        unsigned batch[N];
        for (unsigned i = 0; i < N; ++i) {
            unsigned id = avail[seen++ % N];
            CHECK(id < N && descriptors[id].owner == PUBLISHED);
            descriptors[id].owner = DEVICE;
            batch[i] = id;
        }
        for (unsigned i = N; i > 0; --i) {
            unsigned id = batch[i-1];
            struct descriptor *d = &descriptors[id];
            CHECK(d->owner == DEVICE);
            d->payload = d->tag + 1;
            d->owner = RETURNED;
            used[done++ % N] = id;
        }
        while (reclaimed != done) {
            unsigned id = used[reclaimed++ % N];
            CHECK(id < N);
            struct descriptor *d = &descriptors[id];
            CHECK(d->owner == RETURNED && d->payload == d->tag + 1);
            d->owner = FREE;
            ++retired;
        }
    }
    CHECK(retired == REQUESTS && producer == 0 && seen == 0 && done == 0 && reclaimed == 0);
    printf("retired=%" PRIu32 " index wraps=3\n", retired);
}
