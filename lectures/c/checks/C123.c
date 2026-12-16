#include "answer.c"
#include <assert.h>
#include <stddef.h>
#include "pipeline.c"

static void compare_ledger(void) {
    struct ledger l = {0};
    int64_t reference[64] = {0};
    uint32_t seed = 17;
    for (uint32_t i = 0; i < 10000; ++i) {
        seed = 1664525u * seed + 1013904223u;
        struct event e = {i % 13, (uint16_t)((seed >> 16) % 66),
                          (uint8_t)((seed >> 12) % 4), (uint16_t)seed};
        enum verdict expected = INVALID;
        if (e.channel < 64 && (e.kind == 1 || e.kind == 2)) {
            int64_t next = reference[e.channel] +
                           (e.kind == 1 ? (int64_t)e.units : -(int64_t)e.units);
            expected = next < 0 || next > 65535 ? REFUSED : APPLIED;
            if (expected == APPLIED)
                reference[e.channel] = next;
        }
        assert(apply(&l,e) == expected);
        for (size_t j = 0; j < 64; ++j)
            assert(l.balance[j] == reference[j]);
    }
}

int main(void) {
    compare_ledger();
    for (unsigned tail = 0; tail < 9; ++tail)
        run_pipe(NORMAL, tail);
    run_pipe(IDLE, 0);
    run_pipe(FULL, 0);
}
