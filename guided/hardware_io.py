"""Hardware return visits · stream boundaries, queue pressure and latency."""
from .hardware_depth import compared, exercise


def _gather(rows, skip, budget, vectors):
    before = 0
    for length in rows:
        end = before + length
        count = max(0, min(end, skip + budget) - max(before, skip))
        yield count if vectors else 0
        if count and vectors:
            vectors -= 1
        before = end


def _segments(r):
    items = [r.randrange(9) for _ in range(20)]
    return items, r.randint(0,sum(items)), r.randrange(35), r.randint(1,6)


def _frames(rows):
    current = []
    for byte in rows:
        if byte == -1:
            yield -1
            continue
        if current and current[-1] is None:
            current[-1] = byte
        elif byte == 126:
            yield len(current)
            current = []
            continue
        else:
            current.append(None if byte == 125 else byte)
        yield -1


def _watermarks(rows, low, high):
    blocked = set()
    for client, queued in rows:
        if queued >= high:
            blocked.add(client)
        if queued <= low:
            blocked.discard(client)
        yield len(blocked)


def _drops(rows, capacity):
    # Keep occupancy rather than free descriptors.
    used = [0, 0]
    lost = 0
    for queue, event in rows:
        if event <= 0:
            used[queue] = max(0, used[queue] + event)
        else:
            need = 1 + (event - 1) // 1024
            if used[queue] + need <= capacity:
                used[queue] += need
            else:
                lost += event
    return lost


def _quantile(rows, percent):
    total = sum(weight for _, weight in rows)
    if total == 0:
        return -1
    seen = 0
    for duration, weight in sorted(rows):
        seen += weight
        if 100 * seen >= total * percent:
            return duration
    raise AssertionError("Missing quantile")


def _streams(rows, start):
    expected = [start] * 4
    pending = [set() for _ in expected]
    failed = set()
    for stream, seq in rows:
        if (seq - expected[stream]) % 256 > 1:
            failed.add(stream)
        if stream in failed:
            yield -1
            continue
        window = pending[stream]
        window.add(seq)
        removed = 0
        while expected[stream] in window:
            window.remove(expected[stream])
            expected[stream] = (expected[stream] + 1) % 256
            removed += 1
        yield removed


def _reordered(r):
    start = r.randrange(248,256)
    next_id = [start] * 4
    events = []
    for _ in range(12):
        stream = r.randrange(4)
        seq = next_id[stream]
        skip = r.randrange(2)
        events.extend((stream, (seq+1) % 256) for _ in range(skip * r.randint(1,2)))
        events.append((stream, seq))
        next_id[stream] = (seq + 1 + skip) % 256
    events.append((0, (next_id[0]+2) % 256))
    events.append((0, next_id[0]))
    return events, start


def tasks():
    yield exercise('H122.6', 'Build the next scatter/gather submission', 22,
        'skip budget vectors', 'length',
        """A write spans n buffers in order. The first skip bytes have already been accepted. The next call can offer at most budget bytes and at most vectors nonempty segments. Offer the longest available prefix under both limits. Empty segments use no entry. Report the bytes offered from each original buffer on this call, including zero for skipped and unused buffers.

Lengths range from 0 through 1,000,000. Skip is between zero and the total length. Budget is 0…128,000,000 and vectors is 1…128.""",
        ['If the previous write stopped inside a segment, which part of that segment can be offered?',
         'Track bytes to skip, bytes still allowed and available vector entries separately. Only a positive offer consumes an entry.'],
        'The byte cursor and descriptor count advance at different times. An empty segment changes neither limit, and a partial segment consumes one entry.',
        """
        for (int i = 0; i < n; ++i) {
            int done = skip < length[i] ? skip : length[i];
            skip -= done;
            int left = length[i] - done;
            int offer = left < budget ? left : budget;
            out[i] = vectors ? offer : 0;
            if (out[i]) {
                --vectors;
                budget -= offer;
            }
        }
        """, compared(122, _gather, [
            ('Two partial segments', [4,0,6,3], 2, 5, 3),
            ('Descriptor limit', [0,1,2,0,4], 0, 8, 2),
            ('Byte limit', [2,3,4], 2, 3, 2), ('Done', [4,0,4], 8, 3, 2),
            ('No space', [5], 0, 0, 1)], _segments), vector=True)

    yield exercise('H123.3', 'Decode escaped frame boundaries', 18, '', 'event',
        """The stream starts with an empty payload. An unescaped byte 126 ends the frame. Report its decoded payload length, then start an empty frame. Byte 125 quotes the next byte, making that next byte one ordinary payload byte even if it is 125 or 126. The quote itself adds no length. Other bytes are ordinary data.

Each event is a byte (0…255) or −1 for a read boundary that changes nothing, even inside a quoted pair. Report −1 on every event that does not end a frame. Leave a final unfinished frame pending.""",
        ['Which state must survive when a read ends immediately after a quote?',
         'Handle read boundaries first. A pending quote changes the meaning of exactly one subsequent byte.'],
        'Transport reads divide the byte stream independently of the protocol. A delimiter closes a frame only when no quote is pending.',
        """
        int count = 0, quoted = 0;
        for (int i = 0; i < n; ++i) {
            out[i] = -1;
            if (event[i] < 0) continue;
            if (quoted) {
                ++count;
                quoted = 0;
            } else if (event[i] == 125) quoted = 1;
            else if (event[i] == 126) {
                out[i] = count;
                count = 0;
            } else ++count;
        }
        """, compared(123, _frames, [
            ('Split escape', [65,125,-1,126,126]),
            ('Quoted quote', [125,125,126,126]), ('Dangling quote', [0,255,125,-1]),
            ('Repeated boundaries', [-1,125,-1,-1,0,126,-1,126])],
            lambda r: ([r.choice([-1,0,17,125,126,255]) for _ in range(20)] + [126,126],)),
        vector=True)

    yield exercise('H124.6', 'Count paused client connections', 17, 'low high', 'client queued',
        """Track eight independent connections, IDs 0…7. All start enabled. Each row replaces the queued byte count of one client. Pause it at or above high and enable it at or below low. Preserve its earlier state between thresholds. A count of −1 closes the connection and resets the ID to enabled for reuse. Every other count is 0…1,000,000.

Report the total number of paused connections after each row. The thresholds satisfy 0 ≤ low < high ≤ 1,000,000.""",
        ['Can one client draining its queue resume a different client?',
         'Remember one pause state per client. Repeated high readings for a paused client should leave the total unchanged.'],
        'Each connection has its own history. Reusing an ID must clear the old history, including a pause caused by the previous client.',
        """
        int paused[8] = {0}, total = 0;
        for (int i = 0; i < n; ++i) {
            int id = client[i], old = paused[id];
            if (queued[i] >= high) paused[id] = 1;
            if (queued[i] <= low) paused[id] = 0;
            total += paused[id] - old;
            out[i] = total;
        }
        """, compared(124, _watermarks, [
            ('Independent histories', [(1,8),(3,4),(1,4),(3,9),(1,2)], 2, 8),
            ('Close and reuse', [(7,6),(7,7),(7,-1),(7,4)], 1, 6),
            ('Close one of two paused clients', [(3,9),(1,8),(3,-1),(3,4),(1,4)], 2, 7),
            ('Equality and repeat', [(0,0),(0,1),(0,1),(0,0),(0,0)], 0, 1)],
            lambda r: ([(r.randrange(8),r.randint(-1,12)) for _ in range(32)], 3, 8)), vector=True)

    yield exercise('H125.4', 'Account for multi-buffer receive drops', 17, 'capacity', 'queue event',
        """Two receive queues each start with capacity posted descriptors. A positive event is one packet of that many bytes. Each descriptor holds up to 1024 bytes. If the selected queue has enough descriptors, consume the minimum whole number needed. Otherwise drop the entire packet without consuming any descriptors.

A negative event reposts up to its magnitude in descriptors to that same queue, capped at capacity. Zero is idle. Return total bytes dropped across both queues. Queue IDs are 0 and 1, capacity is 1…64 and events are −100…8192.""",
        ['A packet needs two descriptors but only one is posted. Can the next small packet still use that one?',
         'Compute the whole-packet requirement before reducing the selected queue’s free count. Reposts affect only that queue.'],
        'One exhausted receive queue can drop a large packet while another queue has spare descriptors. Accounting in bytes makes the cost of those drops visible.',
        """
        int free_count[2] = {capacity, capacity};
        long long loss = 0;
        for (int i = 0; i < n; ++i) {
            int q = queue[i], bytes = event[i];
            if (bytes <= 0) {
                free_count[q] -= bytes;
                if (free_count[q] > capacity) free_count[q] = capacity;
            } else {
                int need = (bytes + 1023) / 1024;
                if (need > free_count[q]) loss += bytes;
                else free_count[q] -= need;
            }
        }
        return loss;
        """, compared(125, _drops, [
            ('Drop preserves one descriptor', [(0,1024),(0,1025),(0,1),(1,2048)], 2),
            ('Repost to other ring', [(1,1),(0,-2),(1,20),(0,1024)], 1),
            ('Cap reposts', [(0,-99),(0,2049),(0,2048),(0,2)], 2),
            ('No loss', [(0,8192),(0,-8),(0,8192)], 8)],
            lambda r: ([(r.randrange(2),r.choice([-3,-1,0,1,1024,1025,4111,8192]))
                        for _ in range(20)], r.randint(1,8))))

    def histogram(r):
        return [(r.randrange(8)*20,r.randint(0,20)) for _ in range(14)], r.randint(1,100)

    yield exercise('H126.3', 'Recover a percentile from compressed samples', 20, 'percent', 'duration count',
        """Each row means exactly count observations lasted duration microseconds. Rows are unsorted and can repeat a duration. The parameter `percent` gives the target percentile. Return the smallest observed duration with at least that percentage of observations at or below it. Return −1 when there are no observations. Do not expand the observations.

Duration is 0…2,000,000,000, count is 0…1,000,000,000 and percent is 1…100.""",
        ['Should a row with count zero affect the 100th percentile?',
         'For a candidate duration, compare 100 times the total count at or below it with the target percentage times the overall count.'],
        'Percentiles depend on observation counts. Treating each compressed row as a single sample can hide the slow tail or exaggerate it.',
        """
        long long total = 0, best = LLONG_MAX;
        for (int i = 0; i < n; ++i) total += count[i];
        if (!total) return -1;
        for (int i = 0; i < n; ++i) {
            long long at_or_below = 0;
            for (int j = 0; j < n; ++j)
                if (duration[j] <= duration[i]) at_or_below += count[j];
            if (100 * at_or_below >= percent * total && duration[i] < best)
                best = duration[i];
        }
        return best;
        """, compared(126, _quantile, [
            ('Split fast bucket', [(100,1),(5,30),(5,69)], 99),
            ('Beyond the cutoff', [(1,98),(2,2)], 99),
            ('No observations', [(8,0),(3,0)], 30), ('Empty list', [], 1),
            ('Wide total', [(1,10**9),(3,10**9),(8,10**9),(12,0)], 68),
            ('Zero-count maximum', [(0,3),(5,0)], 100)], histogram), minimum=0)

    yield exercise('H127.3', 'Repair one out-of-order record per feed', 24, 'start', 'stream seq',
        """A receiver merges four independent feeds. Each starts expecting sequence start, advances modulo 256 and can hold one early record. If a record matches the expected sequence, deliver it and then immediately deliver any held record. Advance once per delivery. If the record is exactly one ahead, hold it. A duplicate of the held record is harmless.

Any other sequence permanently stops just that feed. Report −1 on that event and all later events for the stopped feed. Otherwise report how many records were delivered on that event (0, 1 or 2). Stream IDs are 0…3. Start and sequence values are 0…255. Repeating the most recently delivered record is an error.""",
        ['If the expected value is 255, which record can be held?',
         'Keep the next sequence, a held flag and a stopped flag separately for each feed. Check the stopped flag before interpreting the next record.'],
        'The reorder window admits exactly one future sequence. Recovery can release two consecutive records at once. A permanent gap in one stream leaves other streams independent.',
        """
        int next[4] = {start,start,start,start}, held[4] = {0}, stopped[4] = {0};
        for (int i = 0; i < n; ++i) {
            int s = stream[i];
            if (stopped[s]) out[i] = -1;
            else if (seq[i] == next[s]) {
                out[i] = 1 + held[s];
                next[s] = (next[s] + out[i]) % 256;
                held[s] = 0;
            } else if (seq[i] == (next[s]+1) % 256) {
                held[s] = 1;
                out[i] = 0;
            } else {
                stopped[s] = 1;
                out[i] = -1;
            }
        }
        """, compared(127, _streams, [
            ('Across counter wrap', [(0,0),(1,255),(0,255),(0,1)], 255),
            ('Repeated early record', [(3,1),(3,1),(3,0),(3,2)], 0),
            ('Repeat after delivery', [(1,4),(1,4),(1,5),(2,4)], 4),
            ('Gap while holding', [(0,8),(0,9),(0,7),(1,7),(1,8)], 7),
            ('Already wrapped', [(2,255),(2,254),(2,0),(2,1)], 254)], _reordered), vector=True)
