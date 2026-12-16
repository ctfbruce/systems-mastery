struct job { int start, end, clean, reward; };
struct plan {
    int score;
    unsigned long long ways;
    int length, ids[60];
};
#include "answer.c"
#include <stdio.h>

int main(void) {
    struct job jobs[60] = {0}, input[60] = {0};
    int n;
    if (scanf("%d", &n) != 1 || n < 0 || n > 60) return 1;
    for (int i = 0; i < n; ++i) {
        struct job j;
        if (scanf("%d%d%d%d", &j.start, &j.end, &j.clean, &j.reward) != 4 ||
            j.start < 0 || j.end <= j.start || j.end > 1000 ||
            j.clean < 0 || j.clean > 1000 || j.reward < -1000 || j.reward > 1000)
            return 1;
        input[i] = jobs[i] = j;
    }
    struct plan p = schedule(input, n);
    if (p.length < 0 || p.length > n) {
        printf("Illegal schedule length %d for %d jobs.\n", p.length, n);
        return 0;
    }
    int next = 0, earned = 0;
    for (int i = 0; i < p.length; ++i) {
        int id = p.ids[i];
        if (id < 0 || id >= n) {
            printf("Unknown original job ID %d at position %d.\n", id, i);
            return 0;
        }
        if (jobs[id].start < next) {
            printf("Job %d starts at %d. Still occupied until %d.\n", id, jobs[id].start, next);
            return 0;
        }
        earned += jobs[id].reward;
        next = jobs[id].end + jobs[id].clean;
    }
    if (earned != p.score) {
        printf("Witness earns %d but claims %d.\n", earned, p.score);
        return 0;
    }
    printf("%d %llu\n", p.score, p.ways);
}
