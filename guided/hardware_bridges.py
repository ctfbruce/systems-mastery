"""Blank hardware follow-ups. Every case checks an observable trace."""
from random import Random
from textwrap import dedent, indent

from .hardware_depth import compared, exercise


THEORY = {
    'H107': 'A slow load can block retirement of a completed add. Draw a two-slot buffer '
            'with both instructions present. What happens if the add encounters a fault '
            'while the load is still running?',
    'H112': 'A compiler can emit two loops for the same source line and choose between them '
            'at runtime. Trace a short call and a long call through the guards before '
            'interpreting the timing table.',
    'H120': 'Publishing a value lets the consumer start reading. Releasing the slot lets the '
            'producer overwrite it. Trace the two counters while a reader pauses with the '
            'oldest slot of a full ring.',
    'H127': 'A write can make progress without freeing a reply slot. Track one slow client '
            'from the first partial send until the worker has to stop. Which requests are still '
            'outside the service?',
}


def _retirement(rows, slots):
    # Derive the earliest valid dates from constraints. The C answer simulates cycles.
    finish, retire = [], []
    dispatch = -1
    for i, (dep, latency, fault) in enumerate(rows):
        dispatch = max(dispatch + 1, retire[i-slots] if i >= slots else 0)
        finish.append(latency + max(dispatch, finish[dep] if dep >= 0 else 0))
        tick = max(finish[-1], retire[i-1] if i else 0, retire[i-2]+1 if i >= 2 else 0)
        retire.append(tick)
        if fault:
            return retire[:-1] + [-tick] + [0] * (len(rows)-i-1)
    return retire


def _schedule(r):
    ops = [(r.choice([-1, r.randrange(-1,i)]), r.randint(1,8), 0) for i in range(20)]
    if r.randrange(2):
        i = r.randint(3,18)
        ops[i] = (*ops[i][:2], 1)
    return ops, r.randint(1,4)


def _measurements(rows, minimum):
    samples = []
    for n, gap, base, trial, valid in rows:
        # Follow the listing in whole steps, including a possible scalar cleanup.
        packed = 0
        while gap >= 32 and n >= 8:
            packed += 1
            n -= 8
        if packed >= minimum and valid and base and trial:
            samples.append((base,trial))
        yield 1000 * sum(b for b,_ in samples) // sum(t for _,t in samples) if samples else -1


def _log(r):
    return [(r.randint(1,96),4*r.randrange(4,16),r.randrange(1,500),r.randrange(1,500),
             r.randrange(2)) for _ in range(20)], r.randint(1,5)


def _state_lab(skill, title, minutes, prompt, api, answer, harness, traces, hints, explain):
    cases = []
    for label, header, actions, observations in traces:
        trace = [' '.join(map(str, [len(actions), *header]))]
        trace.extend(' '.join(map(str, row)) for row in actions)
        expected = '\n'.join(' '.join(map(str, row)) for row in observations)
        if len(observations) != len(actions):
            raise ValueError('Incomplete state trace in ' + label)
        cases.append((label, '\n'.join(trace), expected))
    declaration = api.strip().splitlines()[-1].removesuffix(';')
    solution = declaration + ' {\n' + indent(dedent(answer).strip(), '    ') + '\n}\n'
    return dict(skill=skill, evidence={skill: ['implementation']}, title=title, minutes=minutes,
                kind='code', difficulty='Advanced', prompt=prompt, prelude=api.strip()+'\n',
                solution=solution, harness='#include <stdio.h>\n'+harness, privateChecks=True,
                cases=cases, examples=cases[:1], hints=hints, explain=explain)


def _handoffs():
    # The oracle owns a FIFO of slot IDs. Slots keep their old contents after release.
    rng = Random(12041)
    examples = [
        ('Reader waits for publication', 0, [9,-1,0,-1,-1,-2]),
        ('No second reservation', 5, [1,2,0,0,-2,3,0,-1,-2,-1,-2]),
        ('Full until release', 6, [1,0,2,0,3,0,4,0,5,-1,5,-2,5,0,-1]),
        ('Publish while a reader holds a slot', 7, [6,0,-1,8,0,-2,-1,-2]),
        ('Reused values in distinct slots', 2, [3,0,3,0,3,0,-1,-2,-1]),
        ('Several counter wraps', 0, [9,0,-1,-2]*16),
        ('Nothing to release', 3, [-2,-1,0,-2])]
    for k in range(6):
        examples.append((f'Schedule {k+1}', rng.randrange(8),
                         [rng.choice([-2,-1,0,0,1,2,91]) for _ in range(40)]))
    for label, start, actions in examples:
        slots = [0] * 4
        fifo = []
        reserved = None
        reading = False
        producer = consumer = start
        observations = []
        for op in actions:
            result = 0
            if op > 0 and reserved is None and len(fifo) < 4:
                reserved = producer % 4
                slots[reserved] = op
                result = 1
            elif op == 0 and reserved is not None:
                fifo.append(reserved)
                reserved = None
                producer += 1
                result = 1
            elif op == -1 and fifo and not reading:
                reading = True
                result = slots[fifo[0]]
            elif op == -2 and reading:
                fifo.pop(0)
                consumer += 1
                reading = False
                result = 1
            observations.append((result,producer%8,consumer%8,int(reserved is not None),int(reading),*slots))
        yield label, (start,), [(op,) for op in actions], observations


def _load():
    rng = Random(12742)
    examples = [
        ('One byte left to write', 2, 1, [(4,0,0),(0,1,0),(0,2,6),(0,1,1),(0,2,7)]),
        ('Stalled writer and a burst', 3, 2, [(5,0,0),(5,2,0),(0,2,0),(0,3,8),(0,3,20)]),
        ('No unused credit carries over', 1, 1, [(0,5,30),(2,9,20),(2,9,8),(0,9,6)]),
        ('Several replies in one tick', 5, 4, [(5,0,0),(1,4,0),(0,4,18),(0,3,10),(0,0,14)]),
        ('One idle tick', 1, 1, [(0,0,0)])]
    for k in range(8):
        examples.append((f'Backlog {k+1}', rng.randint(1,5), rng.randint(1,5),
                         [(rng.randrange(5),rng.randrange(6),rng.randrange(20)) for _ in range(24)]))
    for label, workers, slots, ticks in examples:
        unread = queued = done = 0
        replies = []
        observations = []
        for arrivals, service, drain in ticks:
            while replies and drain:
                take = min(replies[0], drain)
                replies[0] -= take
                drain -= take
                if replies[0] == 0:
                    replies.pop(0)
                    done += 1
            while queued and service and len(replies) < slots:
                queued -= 1
                service -= 1
                replies.append(7)
            unread += arrivals
            while queued < workers and unread:
                queued += 1
                unread -= 1
            observations.append((unread, queued, sum(replies), done))
        yield label, (workers, slots), ticks, observations


def tasks():
    retirement = exercise('H107.5', 'Retire a bounded instruction window', 34, 'slots', 'dep latency fault',
        """Add finite storage and precise faults to a dependency schedule. A reorder buffer holds 1…4 instructions in dispatch order. Begin at cycle 0 with an empty buffer. In each cycle perform these actions in order.

1. Retire at most two completed instructions from the head. If the oldest has not finished, stop retiring this cycle. A completed fault at the head stops the machine immediately, discarding all younger instructions. A younger fault must wait its turn.
2. If space is available, dispatch the next row. Dispatch at most one row per cycle. A slot freed this cycle can be used immediately.

An instruction starts as soon as it has both been dispatched and its input is ready. Any number may start together. Its completion cycle is start plus latency (1…8). Completion is visible for both retirement and dependent work in that same cycle. Dep is the index of an earlier row, or −1 for an input ready at cycle 0. Fault is 0 or 1.

Report each successful retirement cycle. For the fault that stops the machine, report the negative cycle at which it reaches the head and could retire. Report 0 for every younger instruction. No instruction can finish at cycle 0.""",
        ['A later instruction finishes at cycle 2 behind a load finishing at cycle 5. How long does its slot stay occupied?',
         'Separate completion dates from retirement dates. Count dispatched rows that have yet to retire when deciding whether to dispatch.'],
        'Slots become free at retirement. Finishing early can unblock a dependent operation without making a result architecturally visible. A fault becomes visible only when it is next in order.',
        """
        int finished[128], next = 0, head = 0;
        for (int i = 0; i < n; ++i) out[i] = 0;
        for (int cycle = 0; head < n; ++cycle) {
            for (int k = 0; k < 2 && head < next && finished[head] <= cycle; ++k) {
                if (fault[head]) { out[head] = -cycle; return; }
                out[head++] = cycle;
            }
            if (next < n && next - head < slots) {
                int d = dep[next];
                int start = d >= 0 && finished[d] > cycle ? finished[d] : cycle;
                finished[next] = start + latency[next];
                ++next;
            }
        }
        """, compared(7107, _retirement, [
            ('Late fault waits behind a load', [(-1,5,0),(-1,1,1),(-1,1,0)], 3),
            ('Two retirements per cycle', [(-1,6,0)] + [(-1,1,0)]*5, 4),
            ('Reuse the only slot', [(-1,3,0),(-1,1,0),(1,2,0)], 1),
            ('Two dependents', [(-1,4,0),(0,3,0),(0,1,0),(1,2,0)], 4),
            ('Older fault takes priority', [(-1,7,1),(-1,1,1)], 2),
            ('Fault is third at completion', [(-1,5,0),(-1,2,0),(-1,1,1)], 4),
            ('Wrap a small window', [(-1,6,0),(-1,1,0)]*12, 2)], _schedule), vector=True)
    retirement['evidence']['H107.6'] = ['implementation']
    yield 'retire', retirement

    yield 'listing', exercise('H112.3', 'Check which timings reached the packed loop', 25,
        'minimum', 'count gap base trial valid',
        """An optimisation report mentions vectorisation. Use this simplified x86-64 listing to check which timed calls actually ran the packed loop. Here `ecx` starts with count elements and `esi` holds the nonnegative separation gap in bytes. The code uses AT&T operand order. After `cmp $K, %reg`, `jb` jumps if the register is below K and `jae` jumps if it is at least K. The scalar path processes all remaining elements and returns.

```asm
    cmp $32, %esi
    jb .Lscalar
    cmp $8, %ecx
    jb .Lscalar
.Lpacked:
    vpaddd (%rdi), %ymm1, %ymm1
    add $32, %rdi
    sub $8, %ecx
    cmp $8, %ecx
    jae .Lpacked
.Lscalar:
```

Keep a timing pair only if its result was verified (valid = 1), both elapsed times are positive and the packed instruction executed at least minimum times. The timings in nanoseconds include scalar cleanup. After each row report 1000 times the sum of kept baseline times divided by the sum of kept trial times, rounded down. Report −1 until a pair qualifies.

Minimum is 1…16. Counts are 0…4096, gap is 0…65536 and times are 0…1,000,000,000. Valid is a bit. This exercise interprets a fixed listing and measurements. A different binary needs its own inspection.""",
        ['Trace the branches for a separation of 31 bytes, then again at 32. Does a long input always execute the packed loop?',
         'Count complete iterations only after both guards. Add verified elapsed times to two cumulative totals before dividing.'],
        'A packed instruction in a listing does not show which path a call took. The guards decide whether it executes, and all of the cleanup time belongs in a measured comparison.',
        """
        long long original = 0, changed = 0;
        for (int i = 0; i < n; ++i) {
            int packed = gap[i] >= 32 ? count[i] / 8 : 0;
            if (valid[i] && base[i] && trial[i] && packed >= minimum) {
                original += base[i];
                changed += trial[i];
            }
            out[i] = changed ? original * 1000 / changed : -1;
        }
        """, compared(7112, _measurements, [
            ('Both guards matter', [(32,31,200,100,1),(8,32,90,60,1),(15,64,10,40,1)], 1),
            ('Enough complete iterations', [(15,32,15,5,1),(16,32,18,8,1),(17,32,85,1,0)], 2),
            ('Discard invalid timings', [(64,32,500,0,1),(64,32,0,1,1),(64,32,800,1,0)], 1),
            ('Wide totals', [(128,32,10**9,1,1)]*5, 16),
            ('Short input', [(0,32,5,1,1),(7,48,4,1,1)], 1)], _log), vector=True)

    handoff = _state_lab('H120.3', 'Separate ring publication from slot reuse', 30,
        """Implement `act` on a four-slot ring with one producer and one consumer. Each call represents one ordered action. This sequential model lets you inspect ownership between actions. It contains no concurrent accesses.

The two counters run from 0 to 7 and wrap to 0. Produced points to the next producer position, consumed to the next consumer position. A position uses the slot at its counter modulo four. The forward distance from consumed to produced counts published slots, including one the consumer is reading. Both flags are bits. Never move or clear a stored value. Only a successful reservation writes a slot.

- Positive action (1…99) reserves and writes that value at the producer position. Require no pending reservation and fewer than four published slots. Set pending. The consumer cannot read the new item yet.
- Action 0 publishes the pending item, advances produced once and clears pending. Require a reservation.
- Action −1 claims the oldest published item. Require a published item and no active read. Set reading and return that item. Keep its slot occupied.
- Action −2 completes an active read. Advance consumed once and clear reading. Require an active read.

Return 1 for a successful action other than a claim. Reject unavailable actions with 0 and preserve all state. Run takes n (1…64), a starting counter (0…7) and n actions. Both counters start at this value. All other fields start at zero. After each call the driver prints the result, produced, consumed, pending, reading and the four physical slots in index order.""",
        """
struct ring { int produced, consumed, pending, reading, slot[4]; };
int act(struct ring *r, int action);
""",
        """
        int used = (r->produced - r->consumed + 8) % 8;
        if (action > 0) {
            if (r->pending || used == 4) return 0;
            r->slot[r->produced % 4] = action;
            r->pending = 1;
        } else if (action == 0) {
            if (!r->pending) return 0;
            r->produced = (r->produced + 1) % 8;
            r->pending = 0;
        } else if (action == -1) {
            if (r->reading || !used) return 0;
            r->reading = 1;
            return r->slot[r->consumed % 4];
        } else {
            if (!r->reading) return 0;
            r->consumed = (r->consumed + 1) % 8;
            r->reading = 0;
        }
        return 1;
        """, r"""
int main(void) {
    int n, start;
    if (scanf("%d%d", &n, &start) != 2 || n < 1 || n > 64 || start < 0 || start > 7) return 2;
    struct ring r = {.produced = start, .consumed = start};
    for (int i = 0; i < n; ++i) {
        int action;
        if (scanf("%d", &action) != 1 || action < -2 || action > 99) return 2;
        int result = act(&r, action);
        printf("%d %d %d %d %d", result, r.produced, r.consumed, r.pending, r.reading);
        for (int j = 0; j < 4; ++j) printf(" %d", r.slot[j]);
        puts("");
    }
}""", _handoffs(),
        ['Pause after writing a slot but before publishing it. Which counter still has its old value?',
         'A claim can leave a full ring full. Only completing that read changes the consumer counter. Use modulo eight for occupancy and modulo four for indexing.'],
        'The write must finish before publication, and the read must finish before reuse. An actual concurrent implementation also needs synchronisation for both handoffs. This trace tests state transitions and physical storage.')
    handoff['evidence']['H120.4'] = ['implementation']
    yield 'handoff', handoff

    yield 'overload', _state_lab('H127.4', 'Bound a feed service under stalled writes', 30,
        """After the parser, each validly framed request generates one seven-byte reply, even if the business rule rejects it. Model a bounded service in `tick`. All counters start at zero. Process each tick in this exact order.

1. The socket accepts up to wire bytes from previously queued replies, oldest first. Add one to done for each reply whose last byte leaves. A partial reply still occupies an entire reply slot.
2. The worker may process up to work previously admitted jobs. Stop when the job queue is empty or no reply slot is free. Each processed job leaves the queue and adds one complete reply to the write queue.
3. Add arrivals to unread requests waiting outside the service. Admit as many unread requests as fit in the job queue. Leave excess unread. Do not discard requests.

Unused capacity to work or write expires each tick. The job queue holds at most jobs_cap requests and the write queue holds at most slots replies. Bytes from distinct replies never interleave. For example, draining six of seven bytes leaves one byte queued and zero free slots in a one-slot writer.

Run takes n (1…32), jobs_cap and slots (both 1…5) followed by n rows of arrivals, work and wire. Each row value is 0…30. After each tick the driver prints the external unread count, queued jobs, remaining reply bytes and cumulative completed replies (done). This model tests bounded admission and reply accounting. Use a real loopback service to measure latency.""",
        """
struct service { int unread, jobs, bytes, done; };
void tick(struct service *s, int jobs_cap, int slots, int arrivals, int work, int wire);
""",
        """
        int held = (s->bytes + 6) / 7;
        s->bytes = wire < s->bytes ? s->bytes - wire : 0;
        int left = (s->bytes + 6) / 7;
        s->done += held - left;

        int run = work < s->jobs ? work : s->jobs;
        if (run > slots - left) run = slots - left;
        s->jobs -= run;
        s->bytes += 7 * run;

        s->unread += arrivals;
        int room = jobs_cap - s->jobs;
        int take = room < s->unread ? room : s->unread;
        s->unread -= take;
        s->jobs += take;
        """, r"""
int main(void) {
    int n, cap, slots;
    if (scanf("%d%d%d", &n, &cap, &slots) != 3 || n < 1 || n > 32 ||
        cap < 1 || cap > 5 || slots < 1 || slots > 5) return 2;
    struct service s = {0};
    for (int i = 0; i < n; ++i) {
        int arrivals, work, wire;
        if (scanf("%d%d%d", &arrivals, &work, &wire) != 3 || arrivals < 0 || arrivals > 30 ||
            work < 0 || work > 30 || wire < 0 || wire > 30) return 2;
        tick(&s, cap, slots, arrivals, work, wire);
        printf("%d %d %d %d\n", s.unread, s.jobs, s.bytes, s.done);
    }
}""", _load(),
        ['If the socket accepts a single byte per tick, when does a reply stop occupying its slot?',
         'Compute the number of occupied slots before and after draining. The difference counts complete replies. Admit new work last.'],
        'Partial sends consume byte capacity before freeing a slot. Every arrival belongs to exactly one category after each tick, whether unread, queued, awaiting a complete send or done.')
