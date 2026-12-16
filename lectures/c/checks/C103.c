#include "answer.c"
#include <assert.h>
#include <stdio.h>
#include <string.h>

static void number(const unsigned char *p, size_t n, bool ok, unsigned want) {
    uint16_t out = 91;
    assert(parse_u16(p, n, &out) == ok);
    assert(out == want);
}

static void record(const char *s, int want) {
    uint16_t a = 91;
    uint16_t b = 92;
    assert(parse_add((const unsigned char *)s, strlen(s), &a, &b) == want);
    assert(a == (want ? 91 : 7));
    assert(b == (want ? 92 : 120));
}

int main(void) {
    int n = 7;
    change_copy(n);
    assert(n == 7);
    change_object(&n);
    assert(n == 8);

    const unsigned char bytes[] = {'A', 0, 'B', 'A'};
    assert(find_byte(bytes, 4, 0) == bytes + 1);
    assert(find_byte(bytes, 4, 'B') == bytes + 2);
    assert(find_byte(bytes, 4, 'A') == bytes);
    assert(find_byte(bytes, 4, 'X') == NULL);
    assert(find_byte(bytes, 0, 'A') == NULL);
    const unsigned char raw[] = {'1','2','3','X'};
    number(raw, 0, false, 91);
    number(raw, 3, true, 123);
    number(raw, 4, false, 91);
    number((const unsigned char *)"1\0" "2", 3, false, 91);
    number((const unsigned char *)"-1", 2, false, 91);
    number((const unsigned char *)" 9", 2, false, 91);
    unsigned char many[1001];
    memset(many, '0', 1000);
    many[1000] = '7';
    number(many, 1001, true, 7);

    for (unsigned long i = 0; i <= 65536; ++i) {
        char s[12];
        int size = snprintf(s, sizeof s, "%lu", i);
        assert(size > 0 && (size_t)size < sizeof s);
        number((unsigned char *)s, (size_t)size, i <= 65535,
               i <= 65535 ? (unsigned)i : 91);
    }

    record("", 1);
    record("A", 1);
    record("B,07,120", 1);
    record("A,", 2);
    record("A,07", 2);
    record("A,,120", 2);
    record("A,x,y", 2);
    record("A,65536,9", 2);
    record("A,07,", 3);
    record("A,07,12X", 3);
    record("A,07,120,", 3);
    record("A,07,65536", 3);
    record("A,07,120", 0);

    const unsigned char slice[] = {'A',',','0',',','6','5','5','3','5',0};
    uint16_t channel = 15, units = 16;
    assert(parse_add(slice, sizeof slice, &channel, &units) == 3);
    assert(channel == 15 && units == 16);
    assert(parse_add(slice, sizeof slice - 1, &channel, &units) == 0);
    assert(channel == 0 && units == 65535);
    assert(parse_add((const unsigned char *)"A,65535,0", 9, &channel, &units) == 0);
    assert(channel == 65535 && units == 0);
}
