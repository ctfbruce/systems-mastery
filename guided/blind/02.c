#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
struct scan;
bool emit(uint64_t offset);
bool init(struct scan *s, const uint8_t *marker, size_t length);
bool feed(struct scan *s, const uint8_t *data, size_t n);
bool finish(struct scan *s);
/* --- */
struct scan {
    const uint8_t *marker;
    uint64_t consumed;
    uint16_t length, matched, border[4096];
    bool open;
};
bool init(struct scan *s, const uint8_t *marker, size_t length) {
    s->open = length >= 1 && length <= 4096;
    if (!s->open) return false;
    s->marker = marker;
    s->length = (uint16_t)length;
    s->consumed = s->matched = s->border[0] = 0;
    uint16_t j = 0;
    for (size_t i = 1; i < length; ++i) {
        while (j && marker[i] != marker[j]) j = s->border[j-1];
        if (marker[i] == marker[j]) ++j;
        s->border[i] = j;
    }
    return true;
}
bool feed(struct scan *s, const uint8_t *data, size_t n) {
    if (!s->open) return false;
    for (size_t i = 0; i < n; ++i) {
        while (s->matched && data[i] != s->marker[s->matched])
            s->matched = s->border[s->matched-1];
        if (data[i] == s->marker[s->matched]) ++s->matched;
        ++s->consumed;
        if (s->matched == s->length) {
            if (!emit(s->consumed - s->length)) {
                s->open = false;
                return false;
            }
            s->matched = s->border[s->length-1];
        }
    }
    return true;
}
bool finish(struct scan *s) {
    bool ok = s->open;
    s->open = false;
    return ok;
}
/* --- */
#include <stdio.h>
#include <string.h>
_Static_assert(sizeof(struct scan) <= 10240, "Stream state exceeds 10240 bytes");
static int sm_fail, sm_calls, sm_got, sm_bad;
static uint64_t sm_offsets[512];
__attribute__((no_sanitize_coverage))
bool emit(uint64_t offset) {
    ++sm_calls;
    if (sm_fail && sm_calls == sm_fail) return false;
    if ((sm_fail && sm_calls > sm_fail) || sm_got == 512) { sm_bad = 1; return false; }
    sm_offsets[sm_got++] = offset;
    return true;
}
__attribute__((no_sanitize_coverage))
static void sm_reset(int fail) {
    sm_fail = fail;
    sm_calls = sm_got = sm_bad = 0;
}
__attribute__((no_sanitize_coverage))
static int sm_terminal(struct scan *s) {
    int before = sm_calls;
    return !finish(s) && !feed(s, NULL, 0) && sm_calls == before && !sm_bad;
}
__attribute__((no_sanitize_coverage))
static int sm_small(void) {
    struct scan s;
    for (int m = 1; m <= 3; ++m) for (int pat = 0; pat < (1<<m); ++pat) {
        uint8_t marker[3];
        for (int i = 0; i < m; ++i) marker[i] = (pat>>i) & 1;
        for (int bits = 0; bits < 64; ++bits) {
            uint8_t src[6];
            for (int i = 0; i < 6; ++i) src[i] = (bits>>i) & 1;
            for (int split = 0; split <= 6; ++split) for (int fail = 0; fail <= 3; ++fail) {
                sm_reset(fail);
                if (!init(&s, marker, m)) return 0;
                int count = 0, start = 0, failed = 0;
                for (int p = 0; p < 3; ++p) {
                    int end = p < 2 ? split : 6;
                    uint8_t packet[6];
                    memcpy(packet, src+start, end-start);
                    int ok = feed(&s, end==start ? NULL : packet, end-start);
                    memset(packet, 0xA5, sizeof packet);
                    for (int j = start; j < end; ++j) {
                        int at = j+1-m;
                        if (at < 0 || memcmp(src+at, marker, m)) continue;
                        if (++count == fail) { failed = 1; break; }
                        if (sm_got < count || sm_offsets[count-1] != (unsigned)at) return 0;
                    }
                    if (failed == ok || sm_calls != count) return 0;
                    if (failed) break;
                    start = end;
                }
                if ((!failed && !finish(&s)) || !sm_terminal(&s)) return 0;
            }
        }
    }
    return 1;
}
__attribute__((no_sanitize_coverage))
static int sm_large(void) {
    uint8_t marker[4096], value = 42;
    memset(marker, 42, sizeof marker);
    struct scan s;
    sm_reset(0);
    if (!init(&s, marker, 4096)) return 0;
    for (int i = 0; i < 4099; ++i) if (!feed(&s, &value, 1)) return 0;
    if (!finish(&s) || sm_got != 4 || sm_offsets[3] != 3) return 0;
    marker[4095] = 99;
    sm_reset(0);
    if (!init(&s, marker, 4096)) return 0;
    for (int i = 0; i < 65535; ++i) if (!feed(&s, &value, 1)) return 0;
    value = 99;
    return feed(&s, &value, 1) && finish(&s) && sm_got == 1 && sm_offsets[0] == 61440;
}
__attribute__((no_sanitize_coverage))
static int sm_interleaved(void) {
    struct scan a, b;
    uint8_t first[] = {0,1}, second[] = {1,0}, packet[] = {9,0};
    sm_reset(0);
    return init(&a,first,2) && feed(&a,packet,2) &&
           init(&b,second,2) && feed(&b,second,1) &&
           feed(&a,first+1,1) && finish(&a) &&
           feed(&b,second+1,1) && finish(&b) &&
           sm_got == 2 && sm_offsets[0] == 1 && sm_offsets[1] == 0;
}
int main(void) {
    int m;
    if (scanf("%d", &m) != 1) return 1;
    struct scan s;
    if (m == -1) {
        uint8_t marker[4097] = {0};
        if (init(&s, marker, 0) || !sm_terminal(&s) || init(&s, marker, 4097) ||
            !sm_terminal(&s) || !init(&s, marker, 1) || !finish(&s) || !sm_terminal(&s))
            puts("Check invalid marker lengths and terminal states");
        else if (!sm_interleaved()) puts("Keep independent state in each scanner");
        else puts("Lifecycle checked");
    } else if (m == -2) {
        puts(sm_small() ? "Small streams checked" : "Check offset, packet boundary or sink refusal");
    } else if (m == -3) {
        puts(sm_large() ? "Long streams checked" : "Check maximum marker across single-byte packets");
    } else {
        int count, fail;
        uint8_t marker[64], data[512];
        if (m < 1 || m > 64 || scanf("%d%d", &count, &fail) != 2 ||
            count < 0 || count > 32 || fail < 0) return 1;
        for (int i = 0; i < m; ++i) if (scanf("%hhu", marker+i) != 1) return 1;
        sm_reset(fail);
        int ok = init(&s, marker, m), total = 0;
        for (int i = 0; i < count && ok; ++i) {
            int n;
            if (scanf("%d", &n) != 1 || n < 0 || n > 512-total) return 1;
            for (int j = 0; j < n; ++j) if (scanf("%hhu", data+j) != 1) return 1;
            total += n;
            ok = feed(&s, n ? data : NULL, n);
            memset(data, 0xA5, sizeof data);
        }
        if (ok) ok = finish(&s);
        if (!sm_terminal(&s)) { puts("Terminal state accepted more input"); return 0; }
        printf("%s", ok ? "OK" : "FAILED");
        for (int i = 0; i < sm_got; ++i) printf(" %llu", (unsigned long long)sm_offsets[i]);
        puts("");
    }
    return 0;
}
