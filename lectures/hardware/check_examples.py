"""Check the lecture fixtures locally. No benchmarks or learner profiles are used."""

from collections import Counter
from itertools import combinations_with_replacement, permutations, product
from pathlib import Path
import platform
import re
import statistics
import struct
import subprocess
import tempfile


HERE = Path(__file__).resolve().parent


def chapter(number):
    return (HERE / f"H{number}.md").read_text(encoding="utf-8")


def block(number, language):
    parts = re.findall(r"```" + language + r"\n(.*?)\n```", chapter(number), re.S)
    assert len(parts) == 1
    return parts[0]


def check_structure():
    syllabus = (HERE / "../../syllabi/hardware.md").read_text(encoding="utf-8")
    index = (HERE / "README.md").read_text(encoding="utf-8")
    skills = 0
    sections = syllabus.split("## H")[1:]
    assert len(sections) == 27
    for n, section in enumerate(sections, 101):
        text = chapter(n)
        assert text.startswith(f"# H{n} · ")
        assert "## Surprise round" in text
        assert text.count("<details>") == text.count("</details>") >= 3
        assert text.count("```") % 2 == 0
        for target in re.findall(r"\]\(([^)]+)\)", text):
            assert target.startswith("https://") or (HERE / target).is_file(), target
        line, = [row for row in index.splitlines() if row.startswith(f"| [H{n} ")]
        for name in re.findall(r"^- \*\*([^*]+)\*\*", section, re.M):
            assert name in line, (n, name)
            skills += 1
    assert skills == 194
    print("27 chapters, 194 index entries and internal links checked")


def check_compiled_examples():
    # Supply only surrounding types and independent checks for fragments.
    source = r"""
#include <stdint.h>
#include <stddef.h>
#include <assert.h>
#include <time.h>
#include <pthread.h>
static void clock_example(void) {
    struct timespec a = {5, 999900000L}, b = {6, 100000L};
""" + block(105, "c") + r"""
    assert(elapsed == 200000);
}
static uint32_t grouped_sum(const uint32_t *a, size_t n) {
""" + block(112, "c") + r"""
    return sum;
}
static void bandwidth_example(void) {
    size_t lo = 0, hi = 2;
    double a[2], b[] = {1,2}, c[] = {4,5};
""" + block(115, "c").replace("\n", "\n    assert(a[0] == 1 && a[1] == 2);\n") + r"""
    assert(a[0] == 9 && a[1] == 12);
}
""" + block(116, "c") + "\n" + block(120, "c") + r"""
static void *worker(void *arg) {
    count(arg, 37);
    return NULL;
}
int main(void) {
    clock_example();
    bandwidth_example();
    uint32_t a[25];
    for (unsigned i = 0; i < 25; ++i) a[i] = i%2 ? 1 : UINT32_MAX;
    for (unsigned off = 0; off < 8; ++off) {
        uint32_t ref = 0;
        for (unsigned n = 0; n <= 17; ++n) {
            assert(grouped_sum(a+off,n) == ref);
            ref += a[off+n];
        }
    }
    const unsigned layout[] = {0,1,8};
    for (unsigned k = 0; k < 3; ++k) {
        unsigned j = layout[k];
        for (unsigned i = 0; i < 16; ++i) atomic_store(&slots[i], 0);
        pthread_t t[2];
        assert(pthread_create(&t[0],NULL,worker,&slots[0]) == 0);
        assert(pthread_create(&t[1],NULL,worker,&slots[j]) == 0);
        assert(pthread_join(t[0],NULL) == 0);
        assert(pthread_join(t[1],NULL) == 0);
        check(j,37);
    }
    ring q;
    atomic_init(&q.head,0);
    atomic_init(&q.tail,0);
    record out;
    for (uint64_t base = 0; base < 400; base += N-1) {
        assert(!try_pop(&q,&out));
        for (uint64_t i = base; i < base+N-1; ++i)
            assert(try_push(&q,(record){i,~i}));
        assert(!try_push(&q,(record){999,999}));
        for (uint64_t i = base; i < base+N-1; ++i) {
            assert(try_pop(&q,&out));
            assert(out.seq == i && out.check == ~i);
        }
    }
#ifdef TEST_ABI
    extern size_t first(const uint32_t *,size_t,uint32_t);
    uint32_t prices[] = {3,8,8,2,UINT32_MAX};
    uint32_t qs[] = {0,3,4,8,9,UINT32_MAX};
    assert(first(NULL,0,3) == 0);
    for (unsigned n = 0; n <= 5; ++n)
        for (unsigned j = 0; j < 6; ++j) {
            unsigned i = 0;
            while (i < n && prices[i] < qs[j]) ++i;
            assert(first(prices,n,qs[j]) == i);
        }
#endif
    return 0;
}
"""
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory)
        (path / "examples.c").write_text(source)
        cmd = ["cc", "-std=c17", "-O2", "-Wall", "-Wextra", "-Werror", "-pthread",
               "examples.c", "-o", "examples"]
        if platform.machine() == "x86_64" and platform.system() == "Linux":
            (path / "first.S").write_text(block(104, "asm") + "\n")
            cmd.extend(["-DTEST_ABI", "first.S"])
        else:
            print("H104 skipped outside x86-64 Linux")
        subprocess.run(cmd, cwd=path, check=True, timeout=15)
        subprocess.run(["./examples"], cwd=path, check=True, timeout=5)
    print("Compiled excerpts and tiny deterministic result checks passed")


def check_models():
    for a, b, c in product(range(2), repeat=3):
        nand = lambda x, y: int(not (x and y))
        d = nand(a, b)
        t = nand(nand(a, d), nand(b, d))
        assert t == a ^ b
        assert (t ^ c) + 2 * ((a & b) | (t & c)) == a + b + c
    for op, d, s, i in product(range(6), range(8), range(8), range(-32, 32)):
        word = op << 12 | d << 9 | s << 6 | i & 63
        fields = word >> 12, word >> 9 & 7, word >> 6 & 7, ((word + 32) & 63) - 32
        assert fields == (op, d, s, i)
    # Assemble the seven-instruction sum, then check the first bad fetch of data.
    data = struct.pack("<5I", 3, 1, 4, 1, 5)
    for n in (5, 6):
        program = [0x0600 | n, 0x2440, 0x1880, 0x0244, 0x06ff, 0x463b, 0x5000]
        regs = [0] * 8
        pc = 0
        for _ in range(30):
            word = program[pc // 2]
            op, d, src = word >> 12, word >> 9 & 7, word >> 6 & 7
            imm = ((word + 32) & 63) - 32
            if op == 0:
                regs[d] = (regs[src] + imm) & 0xffffffff
            elif op == 1:
                regs[d] = (regs[d] + regs[src]) & 0xffffffff
            elif op == 2:
                address = regs[src] + imm
                if not 0 <= address <= len(data)-4:
                    assert n == 6 and address == 20
                    break
                regs[d], = struct.unpack_from("<I", data, address)
            elif op == 4 and regs[d]:
                pc += 2*imm
            elif op == 5:
                assert n == 5
                break
            pc += 2
        else:
            raise AssertionError("sum program failed to stop")
        assert (pc, regs[1:5]) == (12 if n == 5 else 2, [20, 5, n-5, 14])
    sample = chapter(105)
    a, b = [[int(i) for i in row.split()] for row in re.findall(
        r"^[AB] +([0-9 ]+)$", sample, re.M)]
    delta = [y-x for x, y in zip(a, b)]
    assert statistics.median(delta) == -1 and sum(x < 0 for x in delta) == 7

    def misses(bits, history):
        counters = [1, 1]
        previous = errors = 0
        for bit in bits:
            index = previous if history else 0
            value = counters[index]
            errors += (value >= 2) != bit
            counters[index] = min(3, max(0, value + (1 if bit else -1)))
            previous = bit
        return errors

    for bits, expected in [([1,0]*16, [32,1]), ([1]*16 + [0]*16, [3,4])]:
        assert [misses(bits, h) for h in (0, 1)] == expected
    assert sum(1 for n in range(8) for _ in combinations_with_replacement(range(4), n)) == 330
    assert (0x12345 >> 12, 0x12345 >> 6 & 63, 0x12345 & 63) == (0x12,13,5)
    for pages in (32, 33):
        recent, hits = [], 0
        for i in list(range(pages))*2:
            if i in recent:
                hits += 1
                recent.remove(i)
            recent = [i] + recent[:31]
        assert hits == (32 if pages == 32 else 0)
    f = lambda x: struct.unpack("<f", struct.pack("<f", x))[0]
    assert f(2**24 + 1) == 2**24
    product_value = (1 + 2**-23)*(1 - 2**-23)
    assert f(product_value)-1 == 0 and f(product_value-1) == -(2**-46)
    assert [[sum(a*b for a,b in zip(row,col)) for col in [(1,2,3),(0,1,1)]]
            for row in [(1,2,3),(4,5,6)]] == [[14,5],[32,11]]
    assert 750*140+250*85 == 126250
    assert [sum(i != j for i,j in zip(w, w[1:])) for w in ("AAAABBBB","ABABABAB")] == [1,7]
    outcomes = Counter()
    for order in set(permutations("AABB")):
        stores, reads = set(), {}
        for actor in order:
            if actor not in stores:
                stores.add(actor)
            else:
                reads[actor] = int(len(stores) == 2)
        outcomes[reads["A"], reads["B"]] += 1
    assert outcomes == {(0,1): 1, (1,1): 4, (1,0): 1}
    costs = [9]*4+[1]*13
    assert [sum(costs[i::4]) for i in range(4)] == [13,12,12,12]
    grid = [[0.0]*9 for _ in range(9)]
    grid[4][4] = 8
    for expected in (4, 2.5):
        result = [[0.0]*9 for _ in range(9)]
        for i, j in product(range(1,8), repeat=2):
            result[i][j] = (4*grid[i][j] + grid[i-1][j] + grid[i+1][j]
                            + grid[i][j-1] + grid[i][j+1]) / 8
        assert result[4][4] == expected
        grid = result
    assert (513*769*50, 515*776*16) == (19724850,6394240)
    assert [divmod(n,9) for n in (2,12,18)] == [(0,2),(1,3),(2,0)]
    assert struct.pack("<BIHHBH", 1,0x1234,5,3,1,513) == bytes.fromhex(
        "01 34 12 00 00 05 00 03 00 01 01 02")
    assert [t-a for t,a in zip((2,2,2,15,23),(0,1,2,10,18))] == [2,1,0,5,5]
    assert [52+i*2-i*10 for i in range(6)] == [52,44,36,28,20,12]
    balance, rejected = 0, 0
    for i, line in enumerate(re.findall(r"^[0-9a-f]{2} [0-9a-f ]+$", chapter(127), re.M)):
        seq, channel, kind, units = struct.unpack("<IHBH", bytes.fromhex(line))
        assert seq == i
        new = balance + (units if kind == 1 else -units)
        if channel >= 64 or kind not in (1,2) or not 0 <= new <= 65535:
            rejected += 1
        else:
            balance = new
    assert (balance,rejected) == (65534,2)
    print("Selected arithmetic, model traces and wire fixtures checked")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O so assertions are enabled")
    check_structure()
    check_models()
    check_compiled_examples()
