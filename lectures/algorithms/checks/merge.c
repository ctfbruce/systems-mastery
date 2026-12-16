struct reading { int tick, id; };
#include "answer.c"
#include <stdio.h>

int main(void) {
    int n, split;
    struct reading records[128];
    if (scanf("%d%d", &n, &split) != 2 || n < 0 || n > 128 || split < 0 || split > n) return 1;
    for (int i = 0; i < n; ++i) {
        if (scanf("%d", &records[i].tick) != 1) return 1;
        records[i].id = i;
        if (i && i != split && records[i].tick < records[i - 1].tick) {
            fputs("Each batch must be sorted.\n", stderr);
            return 1;
        }
    }
    printf("%d\n", merge(records, n, split));
    for (int i = 0; i < n; ++i)
        printf("%d@%d%c", records[i].tick, records[i].id, i + 1 == n ? '\n' : ' ');
}
