#include "answer.c"
#include <assert.h>
#include <stddef.h>
#include <stdio.h>
#include "pipeline.c"

static void check_transition(struct ledger *l, int64_t reference[64], struct event e) {
    enum verdict expected = INVALID;
    if (e.channel < 64 && (e.kind == 1 || e.kind == 2)) {
        int64_t next = reference[e.channel] +
                       (e.kind == 1 ? (int64_t)e.units : -(int64_t)e.units);
        expected = next < 0 || next > 65535 ? REFUSED : APPLIED;
        if (expected == APPLIED)
            reference[e.channel] = next;
    }
    enum verdict got = apply(l, e);
    if (got != expected)
        fprintf(stderr, "channel %u, kind %u, units %u: expected verdict %d, got %d\n",
                (unsigned)e.channel, (unsigned)e.kind, (unsigned)e.units, (int)expected, (int)got);
    assert(got == expected);
    for (size_t j = 0; j < 64; ++j)
        assert(l->balance[j] == reference[j]);
}

static void check_boundaries(void) {
    const uint16_t channels[] = {0, 63, 64, UINT16_MAX};
    const uint16_t amounts[] = {0, 1, 2, UINT16_MAX - 1, UINT16_MAX};
    for (size_t c = 0; c < sizeof channels / sizeof channels[0]; ++c)
        for (size_t i = 0; i < sizeof amounts / sizeof amounts[0]; ++i)
            for (size_t u = 0; u < sizeof amounts / sizeof amounts[0]; ++u)
                for (unsigned k = 0; k < 256; ++k) {
                    struct ledger l;
                    int64_t reference[64];
                    for (size_t j = 0; j < 64; ++j) {
                        l.balance[j] = j == channels[c] ? amounts[i] : (uint16_t)(100 + j);
                        reference[j] = l.balance[j];
                    }
                    struct event e = {0, channels[c], (uint8_t)k, amounts[u]};
                    check_transition(&l, reference, e);
                }
}

static uint32_t draw(uint32_t *seed) {
    *seed = 1664525u * *seed + 1013904223u;
    return *seed >> 16;
}

static void compare_ledger(void) {
    struct ledger l = {0};
    int64_t reference[64] = {0};
    uint32_t seed = 17;
    for (uint32_t i = 0; i < 10000; ++i) {
        struct event e = {.seq = i % 13};
        e.channel = (uint16_t)(draw(&seed) % 66);
        e.kind = (uint8_t)(draw(&seed) % 4);
        e.units = (uint16_t)draw(&seed);
        check_transition(&l, reference, e);
    }
}

int main(void) {
    check_boundaries();
    compare_ledger();
    for (unsigned tail = 0; tail < 9; ++tail)
        run_pipe(NORMAL, tail);
    run_pipe(IDLE, 0);
    run_pipe(FULL, 0);
}
