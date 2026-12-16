# Linux · What just happened?

If a program misbehaves, your first job is to invent two plausible explanations. Your second job is to find a cheap experiment on which they disagree. A good lab note lets a friend settle the argument without trusting you.

## Start here

Follow the prerequisites in the table. The [C lane](../../syllabi/c.md) supplies the C-numbered prerequisites. Open a lecture, make a prediction on paper, try the experiment, then expand the hints one by one. Keep one row per run with **prediction → command or program → evidence → explanation → what would change your mind**. Keep the first wrong prediction. That's the useful bit.

Use Bash on Linux as an ordinary user. Start each local exercise in a **new, empty, private scratch directory**. From this directory run

```bash
export LESSONS="$PWD"
work=$(mktemp -d) && cd "$work" && pwd
```

Check where you landed first. Change directories back to `"$LESSONS"` when finished. Keep only your own notes, programs and reproducible fixtures. Examples assume a writable, executable scratch filesystem. If your scratch mount is `noexec`, use a private directory on an appropriate lab filesystem. Leave mount settings alone.

**Lab boundaries.** Anything labelled **Guest** belongs in a disposable isolated Linux VM with a clean snapshot, bounded resources, private virtual devices, no shared host mounts or external traffic. Extra users, privileges, kernel changes, tracing and pressure tests stay there. If you lack the fixture, work the given case on paper and mark the live measurement open. A correct prediction and an observed result are distinct achievements. Use [Linux 6.12 x86-64](https://github.com/torvalds/linux/tree/v6.12) for source walks. Match your own running version, architecture, libc and kernel configuration before claiming a path was used.

**Keep it sharp.** Give the surprise round to a friend without the title, or cover the page above it. Start with a blank scratchpad. Record time to first **correct explanation**, whether you needed a hint and whether your experiment could distinguish a competing explanation. Revisit a missed idea tomorrow with changed numbers or a different program. Revisit a clean solve later in an unfamiliar setting. Lab time, setup delays and compilation are separate from recall time.

## Which machine do I need?

The app supplies isolated compiler checks and a small command-line guest. Later chapters also describe **separate lab environments**. The course does not install an operating system, create lab users, hand out an ext4 image or provide a full kernel development VM. The following table tells you which results you can get today. For the longer projects, finish one checkpoint per sitting.

| Route | Check before starting | A useful result without that environment |
|---|---|---|
| L103–104, L110 | Disposable guest with distinct ordinary users and group memberships. For ACLs check the tools and scratch filesystem. For services confirm systemd runs as PID 1. | Predict every row of the directory/ACL tests or the four service trials. State one observation that would contradict your prediction. |
| L106–112 | The L106 editor uses real file descriptors inside private scratch. The standalone probes also use procfs, child processes, sockets and threads. PTY and tracing variations need a guest. | Run the descriptor editor tests. For each unavailable experiment draw the handles or synchronization edges and mark the missing observation. |
| L113 | An isolated build VM with source at v6.12, an x86-64 static toolchain and QEMU. The inner diskless guest runs a tiny init. | Compare the two archive manifests and identify the earliest failing step. |
| L114–124, L131–132 | A separate full guest with matching kernel build output. Check trace event formats, module policy, test framework and CPU count for the chosen experiment. | Work the supplied event ledgers or allocator models. L131 has a graded user-copy model. It cannot prove kernel synchronization. |
| L125–130 | Private scratch filesystems and cloned image files for the relevant guest labs. Check the declared layout and features before interpreting any bytes. | Run the standalone directory, completion or extent model. Keep unmeasured durability and recovery claims open. |
| L133–137 | Private network topology, delegated guest control groups or nested virtualization as the chosen lab requires. The KVM monitor needs a lab that exposes KVM. | Reconstruct the route, exit ledger or one bottleneck using the printed data. Change one event and check your diagnosis again. |

For a live run save the snapshot identifier, guest kernel release, source revision and build configuration where applicable, one exact command, a finite timeout and the smallest input with its expected result. First run a known-good control. If the control fails, record a setup problem before diagnosing your implementation. For a paper run label your result **predicted**. Keep the executable checkpoint, the guest observation and the explanation separate.

## Verification notes

The library displays these lecture sources. The checks below run independently of the app and learner progress. Host probes are small, local checks. A guest blueprint, trace prediction or paper exercise is never evidence that a VM ran.

- Run `python3 verify.py` for structure, local links and the 260 subskill mappings against the course map. Run `python3 verify.py --probes` as an ordinary user for the small Linux probes. The latter uses a temporary directory, Bash, GNU coreutils, Python 3, a C17 compiler, pthreads, local Unix sockets and procfs. It never invokes guest labs.
- Local checks passed for L101, L102, L105 through L109, L111, L112, L116, L120 through L122, L125, L127, L128, L131, L132 and L134 on x86-64 Linux. These cover the companion programs and selected shell observations. L106 injects transfer failures, L107 distinguishes two child exits of 127, L108 checks edge and level readiness, L111 stops startup at every worker index, L112 forces a false wake and L116 compares drift and counts timer expirations. L120 compares private and shared pages with a live child, L121 tests aligned arena arithmetic and L122 simulates a 16-page buddy allocator. L125 walks a symlink cycle safely. L127 checks completion accounting in a model without creating a live ring. L128 exercises a synthetic extent-tree fragment, excluding full image recovery. L131 and L132 check in-memory models of a bounded byte stream and split virtqueue. L134 checks 512 partitions of a ten-byte stream without opening a network socket.
- L110's guest worker compiled and linked against the systemd runtime library. It was never installed or executed. L113's tiny init passed a syntax check only. L103 and L104, all guest traces, and all privileged labs remain unexecuted.

## Route

<!-- lane index -->

**37 of 37 lectures drafted.** Each includes three cold checks and an answer key. The route indexes 260 subskills. A lecture bundles related skills into larger labs, so the index does not imply an individual automated grader for every skill. The numbers follow the subskills in the [syllabus](../../syllabi/linux.md), in order.

| Unit | Bring | Practice |
|---|---|---|
| [L101 · Investigate a machine from the shell](L101.md) | none | 1. Find your bearings · 2. Resolve a command · 3. Pass arguments intact · 4. Separate streams · 5. Inspect a pipeline · 6. Count available CPUs · 7. Ask the right manual |
| [L102 · Names, inodes and file contents](L102.md) | L101 | 1. Walk path components · 2. Identify an object · 3. Follow a symbolic link · 4. Remove a name · 5. Measure sparse data · 6. Watch timestamps |
| [L103 · Users, groups and ordinary permissions](L103.md) | L102 | 1. Resolve credentials · 2. Select the mode class · 3. Separate search from listing · 4. Check every ancestor · 5. Apply a creation mask · 6. Separate writing from unlinking · 7. Share a project directory · 8. Test the sticky bit |
| [L104 · ACLs and process authority](L104.md) | L103 | 1. Read an access ACL · 2. Apply the ACL mask · 3. Test inheritance · 4. Distinguish credential IDs · 5. Read capability sets · 6. Drop a privilege · 7. Locate the decision |
| [L105 · From an ELF file to a syscall](L105.md) | L101, C111 | 1. Inspect the executable · 2. Find startup code · 3. Follow a library call · 4. Decode the x86-64 ABI · 5. Translate errors · 6. Find a fast path · 7. Follow kernel entry |
| [L106 · Descriptor tables and open files](L106.md) | L102, L105, C113 | 1. Draw the references · 2. Track file position · 3. Use positional I/O · 4. Split flags by owner · 5. Handle partial transfers · 6. Reuse a number · 7. Follow a read |
| [L107 · Fork, exec and the last wait](L107.md) | L106 | 1. Fork a process · 2. Trace inherited objects · 3. Replace an image · 4. Report launch failure · 5. Decode wait status · 6. Observe a zombie · 7. Read the lifecycle |
| [L108 · Pipes, local sockets and readiness](L108.md) | L107 | 1. Predict pipe EOF · 2. Test write atomicity · 3. Create backpressure · 4. Compare socket types · 5. Pass a descriptor · 6. Share a mapping · 7. Drain an event loop |
| [L109 · Signals, jobs and terminals](L109.md) | L107 | 1. Inspect a session · 2. Mask and deliver · 3. Queue real-time signals · 4. Keep handlers small · 5. Avoid a lost wakeup · 6. Handle interruption · 7. Run a foreground job |
| [L110 · PID 1, services and the journal](L110.md) | L109, L103 | 1. Locate the supervisor · 2. Define a service · 3. Read dependency edges · 4. Prove readiness · 5. Follow one invocation · 6. Bound retries · 7. Stop a process tree |
| [L111 · Threads and shared process state](L111.md) | L109, C117 | 1. Identify tasks · 2. Map storage · 3. Decode clone flags · 4. Share descriptors deliberately · 5. Route signals · 6. Own thread lifetime · 7. Inspect teardown |
| [L112 · Futexes and blocked locks](L112.md) | L111, C118 | 1. Separate fast and slow paths · 2. Force a stale expectation · 3. Force a queued wait · 4. Recheck a predicate · 5. Publish data safely · 6. Read the kernel protocol · 7. Compare scopes |
| [L113 · Build and debug a guest kernel](L113.md) | L101, C111 | 1. Navigate the source · 2. Build out of tree · 3. Construct early userspace · 4. Walk boot · 5. Make a visible change · 6. Stop on source · 7. Recover a failed boot |
| [L114 · Trace one operation through the kernel](L114.md) | L113, L105 | 1. Choose an instrument · 2. Read event layouts · 3. Join entry and return · 4. Track asynchronous work · 5. Check trace integrity · 6. Add instrumentation · 7. Test a kernel helper |
| [L115 · Build, load and retire a kernel module](L115.md) | L114 | 1. Match the build · 2. Use Kbuild · 3. Control initialization · 4. Unwind partial setup · 5. Observe lifecycle · 6. Diagnose a rejected load · 7. Submit a tested patch |
| [L116 · Timekeeping, sleep and deadlines](L116.md) | L109, L114 | 1. Select a clock · 2. Measure resolution · 3. Schedule periodic work · 4. Handle interruption · 5. Account for overdue ticks · 6. Trace timer expiry |
| [L117 · Run queues and scheduling decisions](L117.md) | L116, L112 | 1. Classify task states · 2. Reconstruct a wakeup · 3. Work through EEVDF · 4. Change CPU share · 5. Track migration · 6. Diagnose inversion · 7. Check a scheduling claim |
| [L118 · Kernel execution contexts and locks](L118.md) | L115, L111 | 1. Classify context · 2. Protect a state transition · 3. Shorten an atomic section · 4. Order multiple locks · 5. Wait on a condition · 6. Defer work · 7. Check memory ordering |
| [L119 · Reference counts and RCU](L119.md) | L118, L112 | 1. Draw a lifetime · 2. Start with ownership · 3. Publish immutable versions · 4. Bound a read section · 5. Wait for readers · 6. Queue retirement · 7. Retain beyond lookup |
| [L120 · Virtual addresses, faults and TLBs](L120.md) | L114, L111 | 1. Read a memory map · 2. Walk a page table · 3. Separate reserve from touch · 4. Follow a fault · 5. Force copy-on-write · 6. Invalidate translations · 7. Classify fault outcomes |
| [L121 · What malloc owns](L121.md) | L120, C107 | 1. Record an allocation trace · 2. Find backing requests · 3. Build a small arena · 4. Split and coalesce · 5. Measure fragmentation · 6. See retained memory · 7. Study thread-local reuse |
| [L122 · Physical pages and the buddy allocator](L122.md) | L120 | 1. Map memory topology · 2. Decode buddy orders · 3. Split a block · 4. Merge buddies · 5. Follow allocation · 6. Observe a real request · 7. Explain fragmentation |
| [L123 · Kernel allocation and SLUB](L123.md) | L122, L118 | 1. Choose an API · 2. Respect sleep constraints · 3. Trace SLUB · 4. Inspect a cache · 5. Exercise failure paths · 6. Check lifetime |
| [L124 · Reclaim, pressure and memory budgets](L124.md) | L121, L122 | 1. Read memory accounts · 2. Separate page types · 3. Trace reclaim · 4. Measure pressure · 5. Test reuse distance · 6. Read a failure record |
| [L125 · Mounts and the virtual filesystem](L125.md) | L104, L106, L114 | 1. Read a mount tree · 2. Cover a directory · 3. Compare a bind mount · 4. Walk the lookup code · 5. Separate VFS objects · 6. Inspect a negative lookup · 7. Implement a directory walker |
| [L126 · Page cache, writeback and block requests](L126.md) | L125, L120 | 1. Measure cache residency · 2. Find readahead · 3. Trace dirty data · 4. Track block work · 5. Compare sync policies · 6. Check direct I/O · 7. Calculate queue depth |
| [L127 · Asynchronous files and completion ownership](L127.md) | L126 | 1. Separate two choices · 2. Track ring ownership · 3. Tag each operation · 4. Handle partial results · 5. Bound outstanding work · 6. Race cancellation · 7. Drain on shutdown · 8. Compare equal work |
| [L128 · Read an ext4 image by hand](L128.md) | L102, L113, C113 | 1. Read a superblock · 2. Locate a block group · 3. Decode an inode · 4. Walk directory records · 5. Follow extents · 6. Read allocation bitmaps · 7. Reject unsupported layouts |
| [L129 · Journaling and interrupted updates](L129.md) | L126, L128 | 1. Draw an update · 2. Read a transaction · 3. Follow a sync request · 4. Order an application save · 5. Make recovery reproducible · 6. Inspect replay · 7. Validate recovered state |
| [L130 · Temporary files, overlays and snapshots](L130.md) | L129 | 1. Bound a tmpfs · 2. Compare lifetimes · 3. Assemble an overlay · 4. Observe copy-up · 5. Explain whiteouts · 6. Take a snapshot · 7. Test the snapshot boundary |
| [L131 · Write a pollable kernel device](L131.md) | L125, L123 | 1. Register a device · 2. Own per-open state · 3. Copy safely · 4. Bound the queue · 5. Sleep and wake · 6. Advertise readiness · 7. Tear down safely |
| [L132 · Interrupts, DMA and virtqueues](L132.md) | L131, L126 | 1. Discover a virtual device · 2. Map interrupt context · 3. Draw DMA addresses · 4. Track ownership · 5. Publish descriptors · 6. Follow completion · 7. Test batching |
| [L133 · From a service name to a connected socket](L133.md) | L108, L114 | 1. Read the private topology · 2. Choose a route · 3. Resolve the next hop · 4. Follow the local resolver · 5. Read a DNS exchange · 6. Try all addresses · 7. Diagnose a bind address |
| [L134 · Sockets, packets and congestion](L134.md) | L108, L114, L133 | 1. Trace a route · 2. Follow a receive path · 3. Account for UDP loss · 4. Detect truncation · 5. Observe TCP startup · 6. Test TCP framing · 7. Separate flow from congestion · 8. Inspect processing load |
| [L135 · Namespaces, cgroups and containers](L135.md) | L104, L117, L124 | 1. Inventory namespaces · 2. Create a PID namespace · 3. Isolate mounts · 4. Map user IDs · 5. Separate networks · 6. Budget CPU time · 7. Bound memory safely · 8. Trace kernel ownership |
| [L136 · KVM and the boundary of a virtual CPU](L136.md) | L120, L118 | 1. Locate the layers · 2. Create a VM · 3. Prepare a vCPU · 4. Translate twice · 5. Handle guest I/O · 6. Account for hidden exits · 7. Trace an interrupt |
| [L137 · Own a kernel performance investigation](L137.md) | L129, L134, L135, L110 | 1. Freeze the symptom · 2. Build a baseline · 3. Generate competing hypotheses · 4. Trace a single outlier · 5. Isolate the cause · 6. Patch the right layer · 7. Review correctness · 8. Defend the result |
