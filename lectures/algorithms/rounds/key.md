# Examiner's booklet

Keep this page closed before a first attempt. Open only the completed round. A student may solve a problem in another way. Accept any method meeting the contract with a defensible proof, independent tests and the stated bounds. These are private practice cases by convention. Someone who has seen them needs fresh ones for a blind measurement.

## 01

<details>
<summary>After the attempt · checks, argument and repair</summary>

**Cases.** Empty, H, and TTT all return [0,0). TH gives [0,2). HTH has two length-two options and must return [0,2). HHTHTTHTH returns [0,8). One million Hs must finish without overrunning the last array slot. Five hundred thousand Ts followed by that many Hs should recover the entire log.

**Reference.** Charge +1 for H, −1 for T. A slice is balanced iff its end-boundary reading equals its start-boundary reading. Readings are in [−n,n]. Store the first boundary per reading in a flat array of `2n+1` signed 32-bit entries initialised to −1. The offset by n maps zero to n. Record zero at boundary 0 before scanning.

```text
meter = 0
best = [0,0)
for i in [0,n)
    update meter using input[i]
    old = first[n+meter]
    if old absent: first[n+meter] = i+1
    else: offer [old,i+1) to best by length then earliest start
```

An earlier equal reading is at least as good for every future end. The array costs 8,000,004 bytes at the limit. Check allocation before initialising. Do the signed shift by n in a proven wide signed type or after a checked conversion. Interpreting a negative meter as an unsigned index without reasoning is a common failure.

**Independent checker.** Enumerate starts, count H and T separately while extending each end. Compare all binary logs of lengths 0 through 10. Require a deliberately chosen tie, a reason for keeping the first occurrence and a bound including table initialisation.

**Repair.** Reimplement with an input iterator exposing one byte at a time and a known n. Find the first example where overwriting the saved position changes the result.

</details>

## 02

<details>
<summary>After the attempt · checks, argument and repair</summary>

**Cases.** Find marker 00 01 00 in 00 01 00 01 00 at offsets 0 and 2 in every split, including empty calls. Marker FF in FF FF FF produces 0,1,2. For marker AAA on AAAAA fail the sink at the second call. Exactly two calls may occur. End after only AA reports no match. Reject initial lengths 0 and 4097. Try a 4096-byte equal marker across single-byte packets.

**Reference.** Maintain the longest matched proper prefix length and a border table as in [A117](../A117.md). The table's maximum border length is 4095. Each entry fits a uint16_t. A local match length may temporarily reach 4096. Use a 64-bit consumed count.

```text
for byte in current borrowed packet
    while matched > 0 and marker[matched] != byte
        matched = border[matched-1]
    if marker[matched] == byte: matched += 1
    consumed += 1
    if matched == m
        if sink(consumed-m) fails: set FAILED and return error
        matched = border[m-1]
```

The table costs 8192 bytes. A borrowed marker pointer, mode, lengths, consumed count, padding and constant scalar temporaries can fit comfortably in the remaining 2048. Ask for `sizeof` on the submitted state and explicit scratch accounting. No whole packet or second marker copy. Require linear amortised work by charging all decreases of matched to previous increases. Failed and ended transitions are terminal until init.

**Independent checker.** Flatten tiny packet lists outside the submission, compare candidate bytes directly at every legal start and split at every possible boundary. Include multiple empty packets between real packets. Make the sink fail at each possible report in turn.

**Repair.** Replace the sink with a counter limited to the first two outputs. Trace the matcher immediately after a successful overlapping report and after a rejected report.

</details>

## 03

<details>
<summary>After the attempt · checks, argument and repair</summary>

**Cases.** Opening roads cost 0 in ordinary mode and 2 in changed mode with two passes. With zero passes both cost 12. One pass costs 6. A chain with tolls 9,0,8 and two passes costs zero even in changed mode. A chain with tolls 9,8 costs 8 in changed mode. With no edges, identical endpoints need an empty route and different endpoints are unreachable. Test a zero cycle, two roads with the same endpoints and a forced heap failure.

**Reference.** Keep a state for vertex, passes already spent and whether the last traversal was waived. It is enough to omit that bit in the original mode, or permit the waiver regardless of its value. Two visits to the same state allow the same legal future edge and price sequences. A higher price thus cannot improve the final bill.

```text
seed (source,0,false) at cost 0
pop cheapest current offer, skipping stale prices
for each outgoing edge u→v with price w
    offer (v,used,false) at price+w
    if used<K and (ordinary or previous was paid)
        offer (v,used+1,true) at price
```

Interpret the initial previous traversal as paid. All transition prices are nonnegative, so a current minimum removal at any target state is safe by [A115](../A115.md). Update predecessor (prior state,edge ID,waived) only on strict improvement. Reconstruct by state to distinguish repeated physical vertices. At most `2(K+1)V` states and `4(K+1)E` directed transitions. With lazy heap entries, reserve O(V′+E′) storage and O(V′+(E′+1) log(E′+2)) time in those expanded counts. A simple expanded path prices fewer than 70,000 paid edges at up to 10⁶ each. A 32-bit price is unsafe. Check push failure, destroy resources and report separately from unreachable.

**Independent checker.** For tiny instances enumerate walks up to V′−1 edges, carrying the actual waiver history and independently pricing every traversal. A repeated expanded state can be removed without increasing cost. Use a small V′ and low outdegree or a separate full-edge relaxation table. Verify every emitted step, start/end and waiver legality.

**Repair.** At vertex X arrange two equal-used arrivals, a cheaper waived final edge and a slightly dearer paid one. Add a costly road from X. Explain why collapsing their final bits can now lose the optimum.

</details>

## 04

<details>
<summary>After the attempt · checks, argument and repair</summary>

**Cases.** Empty gives no days. [3,3] twice requires one day, 3. [1,3] and [3,5] share day 3. [1,3], [3,5], [4,4] need two. The two extreme signed singleton intervals need both extreme days. One invalid final interval must cause a clean rejection before any output.

**Reference.** Validate, then sort by increasing right endpoint. Avoid subtracting signed endpoints in a comparator. A portable comparator returns `(a.end>b.end)−(a.end<b.end)`. Use a presence flag for the previous inspection so even the smallest representable day remains valid.

```text
for each [l,r] in sorted order
    if no day chosen yet or l > last_day
        emit r
        last_day = r
```

If a previous date exists it is no later than r. When l≤last_day that inspection therefore suffices. Each request forcing a new choice starts strictly after the previous forcing request ended. These forcing intervals are pairwise disjoint even with inclusive endpoints. Any legal solution needs a different day for each. We use exactly that many. This lower-bound proof also certifies the increasing output. Time O(n log(n+1)) and scratch as given.

**Independent checker.** On tiny integer day ranges, enumerate all sets of days in increasing size. Check every input interval against the emitted set. Include tied ends, nested windows and intervals touching at a single day. Check rejected input separately.

**Repair.** Switch to integer half-open windows. Which day should replace r? What becomes of a singleton written [3,3)?

</details>

## 05

<details>
<summary>After the attempt · checks, argument and repair</summary>

**Cases.** Empty with q=0 gives cost zero and one empty arrangement. Positive length with q=0 and q>n are impossible. A single reel for RB has cost one and two colours tying. For RRR with q=2 unrestricted costs zero. Alternating costs one with two optima, cut 1 with BR or cut 2 with RB. For RBRRBBR with q=3 both modes have a unique optimum of cost one, cuts 4,6 and RBR. Alternating RBRB at q=3 costs one with two solutions.

**Reference.** Prefix red counts give a constant-time mismatch cost for either final colour on any slice. F(g,j,c) describes exactly g nonempty reels covering the first j frames and ending in colour c. Pair a minimum cost with its number of attaining configurations. Seed the first reel directly at its mismatch cost and count one **per** colour and end j>0. This avoids a fictitious previous colour counted twice.

```text
for g from 2 through q
    for j from g through n
        for colour c
            for cut i in [g−1,j)
                for previous colour d allowed before c
                    offer F(g−1,i,d).cost + mismatch(c,i,j)
                    with F(g−1,i,d).count ways
```

All colours d are allowed originally. Only the other colour is allowed in changed mode. Ignore unreachable predecessors. On a cheaper offer replace both fields and store one parent (i,d). On equality add counts modulo the given modulus. Never infer reachability from a count reduced modulo the modulus. The last cut and colour split configurations into disjoint cases. Merge the two final colours by the same rule. Backtrack, reverse and verify colouring, nonempty lengths and mismatches.

At the maximum sizes a rectangular table has `21×501×2=21,042` cells. At 16 bytes per cell this is 336,672 bytes plus prefix and output storage. Work O(qn²+n+1). Treat empty and impossible cases before building the first row.

**Independent checker.** Enumerate the q−1 internal cuts then all binary strings of length q for the colours. Reject disallowed repetitions and price each frame directly. Check every binary input through length eight, tie counts and an actual witness. Bound tiny instances to avoid combinatorial growth.

**Repair.** Compare storing “last colour” with allowing the best unrestricted prefix. Show the exact invalid transition on RRR.

</details>

## 06

<details>
<summary>After the attempt · checks, argument and repair</summary>

**Cases.** No sources, all empty sources, one source with timestamp 0 and maximum uint64_t, equal timestamps from 512 sources. Let source zero emit (2,A),(2,B),(4,C), source one (2,D),(3,E), source two empty. Expect A,B,D,E,C. Test early END, ERROR on initialisation and midway, sink failure on the second record, and a local descent 5,4. Check callback counts and no subsequent calls to exhausted sources.

**Reference.** Read one record per source in increasing source ID order, stopping immediately on the first error. Keep one head per nonempty source in a binary min-heap keyed by timestamp then source ID, never by payload. Bottom-up initialisation is linear. A hidden reading cannot precede its own source head. Thus the smallest current head can safely be emitted. Only one record per source is eligible, preserving local order. Reading a whole source before consulting other heads would wrongly put C before D above.

```text
while heap nonempty
    old = root copied by value
    emit old, returning immediately on sink error
    advance old.source exactly once
    on input error: return input error
    on END: replace root with last remaining heap element and shrink
    on success:
        if new timestamp < old timestamp: return order error
        replace root with new record for old.source
    if heap still nonempty: sift root down
```

Handle the final singleton safely. Compare timestamps relationally, avoiding signed casts of large unsigned differences. A layout with uint64_t time, uint32_t payload and uint32_t source often uses 16 bytes. Check the actual ABI. At that size 512 entries cost 8192 bytes plus the size field and constant scratch. A nonrecursive sift simplifies stack accounting. Total O(s+N log(s+1)) work. Count and identify distinct statuses. No callback after the first observed error.

**Independent checker.** Tag small generated logs by local index and sort all records by the full three-part key outside the merger. Compare the entire result and the callback log. For error injection, require all successful sink outputs in their exact order and no retry of a failing record.

**Repair.** Suppose a source may now say “try again later” without a timestamp guarantee. Construct a case where a buffered event cannot safely be emitted yet.

</details>
