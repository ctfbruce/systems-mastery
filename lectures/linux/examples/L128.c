/* Decode the depth-zero extent fragment in L128. This is a byte fixture,
 * not a complete filesystem parser. The lab restricts block count to 1024. */
#include "probe.h"
#include <stdint.h>
#include <string.h>

static uint32_t le16(const unsigned char *p)
{
    return (uint32_t)p[0] | (uint32_t)p[1] << 8;
}
static uint32_t le32(const unsigned char *p)
{
    return le16(p) | le16(p+2) << 16;
}

enum kind { DATA, HOLE, UNWRITTEN, REJECT };
struct result { enum kind kind; uint32_t block; };

static struct result locate(const unsigned char *p, size_t n, uint32_t logical)
{
    const struct result bad = { REJECT, 0 };
    if (n != 60 || le16(p) != 0xf30a || le16(p+6) != 0) return bad;
    uint32_t entries = le16(p+2);
    if (entries > le16(p+4) || le16(p+4) != 4) return bad;
    struct result answer = { HOLE, 0 };
    uint64_t end = 0;
    for (uint32_t i = 0; i < entries; ++i) {
        const unsigned char *e = p + 12 + 12*i;
        uint32_t start = le32(e), raw = le16(e+4), block = le32(e+8);
        uint32_t length = raw > 32768 ? raw - 32768 : raw;
        if (!length || le16(e+6) != 0 || start < end || !block ||
            block >= 1024 || length > 1024-block) return bad;
        end = (uint64_t)start + length;
        if (end > (UINT64_C(1) << 32)) return bad;
        if (logical >= start && logical < end) {
            answer.kind = raw > 32768 ? UNWRITTEN : DATA;
            answer.block = block + (logical - start);
        }
    }
    return answer;
}

int main(void)
{
    unsigned char tree[60] = {
        0x0a,0xf3, 3,0, 4,0, 0,0, 0,0,0,0,
        0,0,0,0, 1,0, 0,0, 100,0,0,0,
        2,0,0,0, 1,0x80, 0,0, 150,0,0,0,
        3,0,0,0, 2,0, 0,0, 200,0,0,0,
    };
    CHECK(locate(tree, sizeof tree, 0).block == 100);
    CHECK(locate(tree, sizeof tree, 1).kind == HOLE);
    CHECK(locate(tree, sizeof tree, 2).kind == UNWRITTEN);
    CHECK(locate(tree, sizeof tree, 4).block == 201);
    for (size_t i = 0; i < sizeof tree; ++i) CHECK(locate(tree, i, 0).kind == REJECT);
    tree[6] = 1;
    CHECK(locate(tree, sizeof tree, 0).kind == REJECT);
    tree[6] = 0;
    tree[24] = 0;
    CHECK(locate(tree, sizeof tree, 0).kind == REJECT);
    puts("extent fixture: hole, unwritten, data and rejection cases OK");
}
