#include "answer.c"
#include <assert.h>
enum { ITEMS = 65538 };
static struct sample a[ITEMS];
static uint16_t c[ITEMS], u[ITEMS];
int main(void) {
    uint64_t totals[7] = {0};
    for (unsigned i = 0; i < ITEMS; ++i) {
        c[i] = a[i].channel = i % 7;
        u[i] = a[i].units = (uint16_t)(i * 19);
        a[i].kind = 1 + i%2;
        totals[c[i]] += u[i];
    }
    for (int key = 0; key < 7; ++key) {
        assert(records(a, ITEMS, key) == totals[key]);
        assert(columns(c,u,ITEMS,key) == totals[key]);
    }
    assert(records(a, 0, 0) == 0 && columns(c,u,0,0) == 0);
    assert(records(a, ITEMS, 7) == 0 && columns(c,u,ITEMS,7) == 0);
    a[0] = (struct sample){0, 0, 23, 5, 2};
    a[1] = (struct sample){0, 0, 23, 8, 1};
    c[0] = c[1] = 23;
    u[0] = 5;
    u[1] = 8;
    assert(records(a,1,23) == 5 && columns(c,u,1,23) == 5);
    assert(records(a,2,23) == 13 && columns(c,u,2,23) == 13);
    for (unsigned i = 0; i < ITEMS; ++i) {
        c[i] = a[i].channel = UINT16_MAX;
        u[i] = a[i].units = UINT16_MAX;
    }
    uint64_t expected = (uint64_t)ITEMS * UINT16_MAX;
    assert(records(a,ITEMS,UINT16_MAX) == expected);
    assert(columns(c,u,ITEMS,UINT16_MAX) == expected);
}
