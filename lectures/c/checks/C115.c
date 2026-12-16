#include "answer.c"
#include <assert.h>
#include <stdlib.h>
struct visits { int left; const struct event *items; };
static bool inner(const struct event *e, void *c) {
    unsigned *n = c;
    *n += e->units;
    return true;
}
static bool outer(const struct event *e, void *c) {
    struct visits *v = c;
    assert(e->units == 1);
    unsigned total = 0;
    assert(walk(v->items,3,inner,&total) == 3 && total == 3);
    return --v->left > 0;
}
int main(void) {
    struct event a[] = {{UINT32_MAX,1,1},{0,2,1},{0,0,1}};
    struct visits v = {2,a};
    assert(walk(a,0,outer,&v) == 0);
    assert(walk(a,3,outer,&v) == 2 && !v.left);
    assert(order(a,a) == 0 && order(a,a+1) > 0 && order(a+1,a) < 0);
    qsort(a,3,sizeof a[0],order);
    assert(a[0].channel == 0 && a[1].channel == 2 && a[2].seq == UINT32_MAX);
}
