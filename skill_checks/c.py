"""Boundary and state tests for the C syllabus."""
from .programs import function


def tasks():
    yield function('C103.2', 'Traverse a byte array using a pointer and an exclusive end. Return the sum '
        'of every byte times its one-based position. The check compares results.',
        """
        long long total = 0;
        for (const int *p = a; p != a + n; ++p)
            total += (p - a + 1) * *p;
        return total;
        """, lambda a: sum(i*x for i,x in enumerate(a,1)),
        [[4, 8, 2], [], [9], [0, 255], [255]*128, [8, 0, 3, 0]],
        'The one-past pointer marks the stop. Subtracting the base gives the current index.', scope='P')

    yield function('C103.3', 'Return the sum of the first count signed ints. Return −1 for count '
        'outside 0…n. Ignore any remaining elements.',
        """
        if (count < 0 || count > n) return -1;
        long long total = 0;
        for (int i = 0; i < count; ++i) total += a[i];
        return total;
        """, lambda a,k: sum(a[:k]) if 0<=k<=len(a) else -1,
        [([4,7,9],2), ([],0), ([1],2), ([3],-1), ([9],0), ([-2,4],2), ([2**30]*4,4)],
        'The array parameter is a pointer. Use the supplied bounds and a wide sum.',params='count')

    yield function('C104.5', 'Pack priority (0…7) in the high three bits and channel (0…31) in the low '
        'five bits. Report each packed byte or −1 for either invalid field.',
        """
        for (int i=0; i<n; ++i) {
            int p = priority[i], c = channel[i];
            out[i] = (unsigned)p < 8 && (unsigned)c < 32 ? (p << 5) | c : -1;
        }
        """, lambda a: [p*32+c if 0<=p<8 and 0<=c<32 else -1 for p,c in a],
        [[(3,12)],[(0,-1),(-1,0)],[(8,0),(7,32)],[(0,0),(7,31)],
         *[[(p,c) for c in range(32)] for p in range(8)]],
        'Validate first. Shifting a valid priority by five leaves exactly five free channel bits.',
        columns='priority channel', vector=True, minimum=1)

    yield function('C105.2', 'Return the first zero-byte index or −1 if there is no terminator within '
        'the given byte values. An empty range has no terminator.',
        """
        for (int i=0; i<n; ++i) if (!a[i]) return i;
        return -1;
        """, lambda a: a.index(0) if 0 in a else -1,
        [[65,0,66], [], [0], [255], [1]*127+[0], [0,0,0], [12,3,6]],
        'Scan only the supplied range. Stop at the first equal byte.')

    yield function('C105.4', 'Compare byte sequences a[0..split) and a[split..n) lexicographically. '
        'Return −1, 0 or 1 for less, equal or greater. Zero is ordinary data and 0 ≤ split ≤ n.',
        """
        int right = n - split;
        for (int i=0; i<split && i<right; ++i)
            if (a[i] != a[split+i]) return a[i] < a[split+i] ? -1 : 1;
        return (split > right) - (split < right);
        """, lambda a,k: int(a[:k]>a[k:])-int(a[:k]<a[k:]),
        [([1,2,1,2,4],2), ([],0), ([2],0), ([3],1), ([255,0,255,0],2),
         ([0,7,0,6],2), ([254,255],1), ([3,4,3],2)],
        'After matching the common prefix, length alone decides the order.',params='split')

    yield function('C105.5', 'Count maximal runs of non-whitespace bytes in the C locale. Each int '
        'stores one byte 0…255, including zero. Use isspace.',
        """
        int words = 0, inside = 0;
        for (int i=0; i<n; ++i) {
            int word = !isspace((unsigned char)a[i]);
            words += word && !inside;
            inside = word;
        }
        return words;
        """, lambda a: len(bytes(a).split()),
        [[65,32,66], [], [9,10,11,12,13,32], [255,0,65], [9,65,10,0,11,255,12,1,13], [32,1,32,32,2]],
        'A word begins on a transition from whitespace or the start. Pass an unsigned byte to isspace.',
        helpers='#include <ctype.h>')

    yield function('C106.3', 'For each signed int, return the same value if representable in uint16_t, '
        'or −1 otherwise. A wrapped result is invalid.',
        """
        for (int i=0; i<n; ++i)
            out[i] = a[i] >= 0 && a[i] <= UINT16_MAX ? a[i] : -1;
        """, lambda a: [x if 0<=x<65536 else -1 for x in a],
        [[12,70000], [-1], [0], [65535,65536], [131073,-65536], [-2**31,2**31-1]],
        'Test in the original type before any narrowing.',vector=True, minimum=1)

    yield function('C106.6', 'For each signed 32-bit int, return its nonnegative magnitude, including '
        'the most negative value. The output array has wider elements.',
        """
        for (int i=0; i<n; ++i)
            out[i] = a[i] < 0 ? 0u - (unsigned)a[i] : (unsigned)a[i];
        """, lambda a: list(map(abs,a)),
        [[-3,2], [0], [-2**31], [2**31-1], [-1,0,1], [-5]*128],
        'Unsigned subtraction is modular. Convert before negation to handle INT_MIN.',vector=True, minimum=1)

    yield function('C108.2', 'Read element (row,col) of a row-major n/4 × 4 matrix stored as ints. '
        'n is a multiple of four. Invalid signed coordinates return −1.',
        """
        if ((unsigned)row >= (unsigned)n/4 || (unsigned)col >= 4) return -1;
        return a[4*row+col];
        """, lambda a,r,c: a[4*r+c] if 0<=r<len(a)//4 and 0<=c<4 else -1,
        [(list(range(8)),1,2), ([],0,0), ([3]*4,1,0), (list(range(12)),0,4),
         ([1,2,3,4],0,-1), (list(range(128)),31,3), ([8]*4,-1,0)],
        'Check row and column separately so a column cannot wrap into another row.',params='row col', scope='P')

    yield function('C108.3', 'Flat byte image with n/stride rows, 1 ≤ width ≤ stride ≤ 32 and n divisible '
        'by stride. Sum only the first width values of every row, ignoring all padding.',
        """
        int sum = 0;
        for (int y=0; y<n; y+=stride)
            for (int x=0; x<width; ++x) sum += a[y+x];
        return sum;
        """, lambda a,w,s: sum(x for i,x in enumerate(a) if i%s<w),
        [([1,2,99,3,4,99],2,3), ([],1,1), ([255],1,1), ([1,2,3,4],2,2),
         (list(range(128)),1,32), ([0,255]*16,1,2)],
        'The stride advances to the next physical row. Width ends the logical row.',params='width stride', scope='P')

    yield function('C109.2', 'Each row gives a byte offset 0…INT_MAX and alignment in {1,2,4,8,16}. '
        'Report the number of bytes to skip to reach the next aligned address, zero if aligned.',
        """
        for (int i=0; i<n; ++i)
            out[i] = (align[i] - offset[i] % align[i]) % align[i];
        """, lambda rows: [(-x)%a for x,a in rows],
        [[(3,8)],[(0,16)],[(2**31-1,16)],[(99,1)],[(4,4),(5,4)],[(i,8) for i in range(32)]],
        'Compute padding from the remainder to avoid adding alignment to a large offset.',
        columns='offset align',vector=True,minimum=1)

    yield function('C114.3', 'A capacity-three FIFO starts empty. Positive inputs offer an item. '
        'Return 0 for accepted or −1 for full. Zero polls and reports the oldest item or −2 for empty.',
        """
        int q[3], head = 0, size = 0;
        for (int i=0; i<n; ++i) {
            if (a[i] && size == 3) out[i] = -1;
            else if (a[i]) { q[(head+size++)%3] = a[i]; out[i] = 0; }
            else if (!size) out[i] = -2;
            else { out[i] = q[head]; head = (head+1)%3; --size; }
        }
        """, fifo, [[1,2,3,4,0], [0], [1,0,0], [1,2,3,0,4,0,0,0], [5]*8, [7,0]*64],
        'Track the number of occupied slots separately from the head to use all three slots.',
        vector=True, minimum=1, minutes=20)

    yield function('C116.3', 'Accumulate a stream of nine-byte records. Positive chunks are 1…1000 bytes. '
        'Report the number of complete records newly produced by each chunk. A final zero signals EOF. '
        'For EOF report −1 if a partial record remains and 0 otherwise.',
        """
        int pending = 0;
        for (int i=0; i<n; ++i) {
            pending += a[i];
            out[i] = a[i] ? pending/9 : (pending ? -1 : 0);
            pending %= 9;
        }
        """, lambda a: [(sum(a[:i+1])//9-sum(a[:i])//9) if x else -int(sum(a[:i])%9 != 0)
                          for i,x in enumerate(a)],
        [[2,1,6,0],[0],[9,9,0],[8,0],[1,17,18,1,0],[1000,8,0],[1]*27+[0]],
        'Keep the remainder across reads and check it when the stream ends.', vector=True, minimum=1)

    yield function('C119.5', 'An arena has 64 bytes and cursor mark (0…64). Reserve n fields of 0…64 '
        'bytes each. Return the final cursor on success or the original mark on any failure.',
        """
        int cursor = mark;
        for (int i=0; i<n; ++i) {
            if (a[i] > 64 - cursor) return mark;
            cursor += a[i];
        }
        return cursor;
        """, lambda a,k: k if k+sum(a)>64 else k+sum(a),
        [([3,4],1), ([],5), ([8,9,50],4), ([1],64), ([0,60],4), ([1]*65,0)],
        'Keep the checkpoint intact until the final field succeeds.',params='mark')

    yield function('C119.7', 'An empty 64-byte arena aligns each successful request to 8. For every '
        'size 1…70, report cumulative padding consumed. Failed requests consume nothing.',
        """
        int cursor = 0, total = 0;
        for (int i=0; i<n; ++i) {
            int pad = (8 - cursor%8)%8;
            if (cursor + pad + a[i] <= 64) {
                cursor += pad + a[i];
                total += pad;
            }
            out[i] = total;
        }
        """, padding, [[3,2,8], [64,1], [1,64,2], [8]*8, [70,63], [1]*12],
        'Charge alignment waste only after confirming the whole request fits.',vector=True,minimum=1, scope='P')


def fifo(events):
    q = []
    for x in events:
        if not x:
            yield q.pop(0) if q else -2
        elif len(q) == 3:
            yield -1
        else:
            q.append(x)
            yield 0


def padding(sizes):
    used = allocated = 0
    for size in sizes:
        end = (used+7)//8*8 + size
        if end <= 64:
            used = end
            allocated += size
        yield used-allocated
