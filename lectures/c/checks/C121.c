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
    for (unsigned i = 0; i < ITEMS; ++i) {
        c[i] = a[i].channel = UINT16_MAX;
        u[i] = a[i].units = UINT16_MAX;
    }
    uint64_t expected = (uint64_t)ITEMS * UINT16_MAX;
    assert(records(a,ITEMS,UINT16_MAX) == expected);
    assert(columns(c,u,ITEMS,UINT16_MAX) == expected);
}
