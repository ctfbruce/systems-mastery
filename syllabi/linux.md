# Linux from a shell prompt to a kernel patch

Pick a question, predict the answer, change one variable and keep the evidence. For each challenge, leave a reproducer and a prediction someone else can check. Attempt the return problem later from a blank file. Use Linux 6.12 on x86-64 as the source-reading reference. Record the running kernel, libc and configuration before mapping observations to source.

Start unprivileged in a private work directory. Use disposable, bounded QEMU labs for extra users, privileged operations, kernel changes, tracing and resource pressure. Use private networks and scratch images only, with no host mounts, physical devices or external traffic. Keep a clean boot image. A trace exercise can proceed from a saved recording when facilities are unavailable. Leave the corresponding live check open.

## L101 · Investigate a machine from the shell

**Requires** none

**Goal** Turn an unfamiliar terminal into a reproducible report about the environment your program sees.

- **Find your bearings** — Record the shell, working directory, user, kernel release, architecture and distribution. → Identify which two version numbers describe different layers.
- **Resolve a command** — Compare a shell builtin and a standalone executable using `type -a` and `command -v`. → Predict which implementation a fresh shell selects.
- **Pass arguments intact** — Print each argument of a script on its own numbered line. → Spaces, an empty argument and a literal asterisk survive a quoted round trip.
- **Separate streams** — Capture a successful listing and one missing path with both orders of `2>&1` and output redirection. → Account for every line and the exit status.
- **Inspect a pipeline** — Run a failing first stage followed by a successful consumer in Bash. → Predict the overall status with and without `pipefail` and capture `PIPESTATUS` immediately.
- **Count available CPUs** — Compare online IDs, package/core pairs and the current affinity mask. Restrict a child with `taskset`. → The child sees the selected subset while its parent retains its mask.
- **Ask the right manual** — Compare the shell command, C library and system-call entries for similarly named operations. → Retrieve a documented error case and reproduce it on a scratch file.

**Challenge** Write a shell report that survives paths containing spaces, missing optional tools and sparse CPU IDs. A second reader must be able to identify the unavailable facts and reproduce the rest.

**Return** Run the report with a minimal environment. Explain each changed line and eliminate accidental dependencies on shell startup files.

## L102 · Names, inodes and file contents

**Requires** L101

**Goal** Predict which file an operation reaches and which bytes survive a name change.

- **Walk path components** — Trace a relative path containing a symlink and `..` with `namei`. → Explain a difference between the shell’s logical path and physical resolution.
- **Identify an object** — Compare device and inode numbers for a file, a copy and a hard link. → Only the hard link identifies the same object as the original.
- **Follow a symbolic link** — Move a relative symlink into another directory. → Predict its new target and distinguish inspecting the link from inspecting its target.
- **Remove a name** — Keep a file open through a shell descriptor and unlink its last name. → Reading the descriptor still yields the original bytes while pathname lookup fails.
- **Measure sparse data** — Create a modest file with a hole and a final marker byte. → Reconcile logical length, allocated blocks and zero-filled reads in the hole.
- **Watch timestamps** — Change contents, mode and a directory entry separately. → Identify the affected inode for each operation and distinguish metadata change time from birth time.

**Challenge** Build a directory containing six names for three underlying regular files, plus a seventh entry for a dangling symlink. Produce an object graph that still explains the results after replacing one name by rename.

**Return** Place a second directory on another scratch filesystem. Explain why a hard link, a symlink and a move can behave differently across the boundary.

## L103 · Users, groups and ordinary permissions

**Requires** L102

**Goal** Decide whether a specified user can traverse, list, read, modify, replace or remove a file.

- **Resolve credentials** — In a two-user guest, compare numeric UID, primary GID and supplementary groups with `id` and process status. → A fresh login and an existing shell expose when changed memberships take effect.
- **Select the mode class** — Give a file owner fewer permissions than its group. → Predict the owner’s result without combining owner and group bits.
- **Separate search from listing** — Alternate search-only and read-only permissions on a directory. → Test a known child path and a directory listing independently.
- **Check every ancestor** — Deny search on a grandparent of a readable file. → Find the first failing path component and restore only the necessary bit.
- **Apply a creation mask** — Create files requesting 0666 and directories requesting 0777 under masks 0022 and 0027 without a default ACL. → All four observed modes match a bitwise calculation.
- **Separate writing from unlinking** — Give a second user directory write and search but no file write permission. → Predict direct editing and replacement separately.
- **Share a project directory** — Set group inheritance on a guest directory and vary the creator’s primary group. → New files inherit the expected group and their own creation permissions.
- **Test the sticky bit** — Repeat a cross-user removal in an otherwise writable shared directory. → Account for file owner, directory owner and unrelated user independently.

**Challenge** Design a shared workspace in which two collaborators can add and edit group files but cannot unlink one another’s entries. Verify a matrix of operations and demonstrate why unlink protection alone cannot preserve file contents.

**Return** A program saves via temporary file and rename. Predict why a direct append works while the save fails. Propose a policy consistent with both users’ requirements.

## L104 · ACLs and process authority

**Requires** L103

**Goal** Explain a permission result that cannot be decided from the nine mode bits alone.

- **Read an access ACL** — Add a named user entry to a guest file using the [ACL rules](https://man7.org/linux/man-pages/man5/acl.5.html). → Predict the named user’s access before testing.
- **Apply the ACL mask** — Restrict the mask on an otherwise writable named entry. → Match effective access, `getfacl` output and displayed group-class bits.
- **Test inheritance** — Compare creation with and without a default directory ACL under the same umask. → Account for the requested mode bounding inherited permissions.
- **Distinguish credential IDs** — Decode real, effective, saved and filesystem IDs in a process status record. → Identify which values participate in ordinary file access.
- **Read capability sets** — Compare permitted, effective, inheritable, bounding and ambient masks for two lab processes using [capabilities(7)](https://man7.org/linux/man-pages/man7/capabilities.7.html). → Explain why a bit in the bounding set alone grants no operation.
- **Drop a privilege** — In a guest fixture, compare the same ownership change before and after dropping the effective ownership-changing capability. → The unprivileged operation fails with the predicted error and the file stays unchanged.
- **Locate the decision** — Read `inode_permission` in `fs/namei.c`, the ACL checks in `fs/posix_acl.c` and the security hook. → Mark the first check sufficient to deny each recorded operation.

**Challenge** Repair access for one named collaborator without granting write access to everyone else. Verify both existing and newly created files with positive and negative controls.

**Return** A later group-mode change alters a named user’s access. Predict the effective permissions before running `chmod` and produce the smallest repair.

## L105 · From an ELF file to a syscall

**Requires** L101, C111

**Goal** Locate the boundary between a C call, its library implementation and the kernel.

- **Inspect the executable** — Match ELF load segments, entry address and interpreter to the mappings of a paused process. → Account for relocation when the executable is position independent.
- **Find startup code** — Stop at the application’s `_start` and then `main`. → Recover the argument vector and identify code that ran before the first C statement.
- **Follow a library call** — Compare buffered output, explicit flush and direct `write` using a file destination. → Match output bytes to actual syscalls rather than source-line counts.
- **Decode the x86-64 ABI** — Stop on entry to a four-argument syscall. → Recover its number, arguments and fourth argument register, then contrast that register with the C calling convention.
- **Translate errors** — Trace a failing open at syscall return and after the libc wrapper. → Match the raw negative result to the C return and saved `errno`.
- **Find a fast path** — Compare a clock read through libc with an explicit syscall. → Annotate the vDSO mapping and report which path this run actually used.
- **Follow kernel entry** — Locate `do_syscall_64` in `arch/x86/entry/common.c` and the generated dispatch for one operation. → Connect its observed number to the implementing function.

**Challenge** Explain a program that prints three messages, reads the clock and makes fewer visible syscalls than expected. Change buffering and the clock interface independently and predict the new trace.

**Return** Repeat under a terminal and a pipe. Separate changes caused by libc policy from changes in the kernel’s I/O path.

## L106 · Descriptor tables and open files

**Requires** L102, L105, C113

**Goal** Predict offsets, flags and object lifetime across independent opens, duplication and closure.

- **Draw the references** — Open the same file twice and duplicate one descriptor. → Draw three descriptor entries, two open file descriptions and one inode.
- **Track file position** — Alternate one-byte reads across the descriptors. → Predict every byte and confirm the offsets in `/proc/self/fdinfo`.
- **Use positional I/O** — Insert `pread` halfway through the sequence. → The next ordinary read resumes at the prior shared offset.
- **Split flags by owner** — Change `O_NONBLOCK` and `FD_CLOEXEC` on a duplicate. → Explain the different observations on its twin.
- **Handle partial transfers** — Feed a copier short reads, interrupted calls and a sink that accepts small writes. → Its output checksum matches and it terminates on permanent errors.
- **Reuse a number** — Close a file and arrange for a different open to take the same descriptor number. → Identify why a stale integer can name a live but unrelated file.
- **Follow a read** — Trace `ksys_read` through `vfs_read` in `fs/read_write.c`. → Mark the point at which the target’s operations select the implementation.

**Challenge** Build a C tool that tails an open log while another process renames it and creates a replacement. Demonstrate separate follow-by-name and follow-by-object policies with identifiable records.

**Return** Rotate the log by truncating it in place. Detect the change and explain which observations cannot guarantee that no intermediate record was lost.

## L107 · Fork, exec and the last wait

**Requires** L106

**Goal** Explain what a new process inherits, what an executable replaces and who collects the result.

- **Fork a process** — Log parent and child IDs and modify a private variable in each. → Verify both final values without assuming execution order.
- **Trace inherited objects** — Alternate parent and child reads on an inherited descriptor. → Predict the shared offset and contrast it with independent variables.
- **Replace an image** — Exec a helper with chosen arguments, environment and close-on-exec flags. → PID persists, the helper reports its new arguments and only intended descriptors survive.
- **Report launch failure** — Distinguish failure to exec from a helper that successfully starts and exits 127. → A close-on-exec status channel separates the two outcomes.
- **Decode wait status** — Collect normal exit, termination by a signal and stopped-child reports using the proper wait macros. → No status is interpreted using an inapplicable macro.
- **Observe a zombie** — Bound the interval between child exit and reaping. → Capture the zombie state before the wait and verify no waitable child remains afterwards.
- **Read the lifecycle** — Link `copy_process`, `do_execveat_common` and `do_wait` across `kernel/fork.c`, `fs/exec.c` and `kernel/exit.c`. → Mark where each observed state becomes possible.

**Challenge** Write a launcher that runs a list of commands with a concurrency limit, reports launch and exit failures separately, and reaps every child even after one command fails.

**Return** In a guest, make the launcher a child subreaper. Show who receives responsibility for an orphaned grandchild and when that responsibility ends.

## L108 · Pipes, local sockets and readiness

**Requires** L107

**Goal** Choose an IPC mechanism by tracing byte ownership, message boundaries, queue pressure and wakeups.

- **Predict pipe EOF** — Keep a duplicate writer open in a child, drain queued data and try a nonblocking read. → Observe `EAGAIN` before the final writer closes and zero afterwards on a positive-length read.
- **Test write atomicity** — Use two tagged writers and the pipe’s reported `PIPE_BUF` bound. → Intact small writes survive arbitrary reader chunking. Record any larger-write interleaving without requiring it.
- **Create backpressure** — Pause a consumer, fill a nonblocking pipe and resume after readiness. → Deliver each numbered record exactly once despite partial writes.
- **Compare socket types** — Send two short messages through stream and sequenced-packet socket pairs. → Explain why only one interface preserves the record boundary.
- **Pass a descriptor** — Transfer a regular file over a Unix socket with `SCM_RIGHTS`. → The receiver continues at the shared file position after the sender closes its descriptor.
- **Share a mapping** — Give two processes a shared page and pipe notifications. → The receiver observes a complete message after notification without receiving its payload through the pipe.
- **Drain an event loop** — Compare level-triggered and edge-triggered epoll with a partially drained socket. → The corrected nonblocking loop processes all bytes, EOF and hangup without spinning.

**Challenge** Implement a bounded local record relay. Force a slow consumer and a producer that disconnects mid-record. Every accepted complete record must be delivered once, and a truncated tail must be reported.

**Return** Pass a replacement producer socket into the running relay. Force descriptor-number reuse and prove that queued events cannot attach an old record to the new stream.

## L109 · Signals, jobs and terminals

**Requires** L107

**Goal** Control process lifetimes and terminal ownership without relying on lucky timing.

- **Inspect a session** — Map PID, parent, process group, session and foreground terminal group for a private shell pipeline. → Identify precisely which processes receive a terminal interrupt.
- **Mask and deliver** — Block a standard signal, send it several times and inspect pending signals. → Explain why the eventual handler count need not equal the sends.
- **Queue real-time signals** — Queue a bounded sequence with payloads using one real-time signal. → Recover every successfully queued payload in order.
- **Keep handlers small** — Use a nonblocking self-pipe notification, save and restore `errno` and leave child handling to the main loop. → A full pipe cannot block the handler and the loop collects all waitable children despite coalesced notifications.
- **Avoid a lost wakeup** — Replace a flag check followed by a separate sleep with an atomic mask-and-wait operation. → A forced arrival at the old gap no longer strands the process.
- **Handle interruption** — Compare a blocking pipe read with and without restart behavior. → Classify observed partial progress, `EINTR` and restart correctly.
- **Run a foreground job** — Use a private pseudo-terminal to stop, continue and reap a child group. → Terminal control returns to the launcher on success and failure.

**Challenge** Build a small job runner that forwards an interrupt to the foreground group, handles multiple nearly simultaneous child exits and leaves no zombies or stranded terminal.

**Return** Replace asynchronous notification with `signalfd` and a polling loop. Explain why one readable notification can correspond to several waitable children.

## L110 · PID 1, services and the journal

**Requires** L109, L103

**Goal** Explain why a guest service is unavailable even when its executable runs correctly from a shell.

- **Locate the supervisor** — In a disposable systemd guest, trace a lab worker’s ancestry, unit and cgroup. → Match its PID to the unit’s main process and distinguish a helper from the supervisor.
- **Define a service** — Run a small foreground C worker as a dedicated guest account with an explicit working directory. → Its logged IDs, directory and arguments match the unit, including after a restart.
- **Read dependency edges** — Compare an ordering-only dependency with a requirement plus ordering using a supplied pair of test units. → Predict which units enter the job transaction and what happens if the prerequisite fails to start.
- **Prove readiness** — Gate a worker’s initialization and compare simple startup with [notification-based readiness](https://man7.org/linux/man-pages/man5/systemd.service.5.html) using a supplied notification helper. → A dependent probe waits for the intended readiness event only in the correctly ordered notification case.
- **Follow one invocation** — Restrict the guest journal to the current boot, unit and invocation ID. → Recover the first failing message, exit code or termination signal and subsequent restart without mixing attempts.
- **Bound retries** — Configure a finite start limit and an on-failure restart policy for a worker with selectable exit status. → Explain the observed retry count and distinguish a deliberate stop from a failing exit.
- **Stop a process tree** — Give the worker a child and a bounded graceful shutdown path. → The parent reaps the child, the unit’s cgroup drains and the journal reveals whether forced termination was needed.

**Challenge** Repair a service that succeeds interactively but fails under its unit and occasionally starts consumers too soon. Produce a minimal unit change, verify readiness with a held initialization barrier and preserve the dedicated account.

**Return** A worker restarts under the same unit name and a later boot reuses its PID. Reconstruct the two incidents from journal fields and identify what evidence a volatile journal would lose.

## L111 · Threads and shared process state

**Requires** L109, C117

**Goal** Determine which state is private to a task and which belongs to its thread group or shared objects.

- **Identify tasks** — Print PID, kernel TID and opaque pthread identity for three workers. → Match the TIDs to `/proc/self/task` without treating pthread handles as kernel IDs.
- **Map storage** — Record stack, thread-local, heap and global addresses across live workers. → Distinguish separate instances from separate address spaces.
- **Decode clone flags** — Trace pthread creation and follow `copy_mm`, `copy_files`, `copy_fs` and `copy_sighand` in `kernel/fork.c`. → Predict sharing for each recorded flag combination.
- **Share descriptors deliberately** — Hand off one descriptor at a barrier and have another worker close it. → A later use fails predictably when no intervening open can reuse the number.
- **Route signals** — Block a test signal before creating workers and designate a synchronous waiter. → Process-directed notifications go to the intended waiter while targeted signals remain attributable.
- **Own thread lifetime** — Compare joined and detached workers with explicit completion records. → No worker reads a creator’s expired stack object and all joinable threads are collected.
- **Inspect teardown** — Trace the final worker exit and process exit separately. → Explain why returning from `main` may terminate unfinished workers.

**Challenge** Build a worker group that tolerates failure partway through creation. Verify startup, orderly shutdown, shared descriptor ownership and cleanup for every failing worker index.

**Return** Add per-worker CPU affinity and signal masks. Explain which attributes an additional worker inherits when a worker creates it.

## L112 · Futexes and blocked locks

**Requires** L111, C118

**Goal** Derive a correct blocking protocol from the value check, queueing operation and wakeup.

- **Separate fast and slow paths** — Trace uncontended and deliberately contended pthread mutex use. → Attribute futex calls to the relevant lock or to other thread-library activity.
- **Force a stale expectation** — Change an aligned 32-bit futex word before a worker enters the wait. → The value mismatch returns immediately with `EAGAIN`.
- **Force a queued wait** — Use a bounded harness to observe a waiter before publishing new state. → A wake reports a queued task or the waiter independently observes the changed value.
- **Recheck a predicate** — Wake a worker with its predicate still false. → The worker returns to waiting without consuming an item.
- **Publish data safely** — Draw the happens-before edges from a payload write through a release store to an acquire load reading that value. Recreate it with C atomics. → Explain which operation publishes bytes and which merely prevents needless sleeping.
- **Read the kernel protocol** — Follow `futex_wait_setup` and `futex_wake` in `kernel/futex/waitwake.c`. → Identify where a changed value and a concurrent wake can each be detected.
- **Compare scopes** — Repeat on a shared mapping across processes with the proper shared futex operation. → Wake a peer through a different virtual address for the same shared word.

**Challenge** Write a bounded one-slot producer and consumer with a futex-backed wait loop. Force early notification, spurious wake, interruption and shutdown with an empty slot. Every run must terminate with an exact record count.

**Return** Add a second consumer. Explain why a wake count is insufficient to establish ownership of an item and prove that only one worker claims each sequence number.

## L113 · Build and debug a guest kernel

**Requires** L101, C111

**Goal** Boot a kernel you can identify, modify, debug and recover.

- **Navigate the source** — Follow one driver from Kconfig through its Makefile to the linked object. → Predict the effect of built-in, modular and disabled configurations.
- **Build out of tree** — Use a bounded build environment and a lab configuration with a unique local version. → Identify the boot image, unstripped `vmlinux`, symbol map and effective configuration.
- **Construct early userspace** — Assemble a minimal initramfs with a supplied static C init, console and child helper. → PID 1 prints its identity, launches the helper and reports its wait result.
- **Walk boot** — Trace `start_kernel`, `rest_init` and `run_init_process` in `init/main.c`. → Distinguish the initial task, the init task and the first userspace image.
- **Make a visible change** — Add a log immediately before one init attempt. → A serial recording identifies the modified build and attempted path in the expected order.
- **Stop on source** — Attach GDB to the local guest debugger using matching symbols and a lab boot with predictable addresses. → Inspect the changed line, arguments and calling frames.
- **Recover a failed boot** — Select a missing init inside a disposable image. → Locate the failed attempt, explain any fallback and restore the known-good image without altering the host.

**Challenge** Diagnose two images that both report a missing executable. One lacks the program and the other lacks its requested interpreter. Identify the distinct causes and boot both repaired images.

**Return** A stale image boots beside newly built symbols. Detect the mismatch before trusting a breakpoint, then verify the exact rebuilt image.

## L114 · Trace one operation through the kernel

**Requires** L113, L105

**Goal** Connect a userspace action to kernel execution while accounting for missing observations and measurement cost.

- **Choose an instrument** — Compare syscall tracing, static tracepoints, function graph tracing and sampling on one short program. → State one question each measurement can answer.
- **Read event layouts** — Inspect the guest’s event format files and set a filter using the [event tracing guide](https://docs.kernel.org/6.12/trace/events.html). → Only the chosen operation appears in a controlled sample.
- **Join entry and return** — Pair syscall records by task, operation and sequence. → Handle interleaved workers and explicitly count incomplete pairs.
- **Track asynchronous work** — Follow an event from the initiating task into a worker context. → Show a causal identifier or mark the association uncertain.
- **Check trace integrity** — Compare clocks, per-CPU buffer statistics and an application count. → Detect a deliberately truncated recording before reporting percentiles.
- **Add instrumentation** — Patch a guest-only helper with a tracepoint carrying a sequence and outcome. → Enabling it reveals the expected records without changing application output.
- **Test a kernel helper** — Extract a pure calculation, add KUnit boundary cases and force one incorrect expectation locally. → Identify the failed assertion then restore an all-passing suite.

**Challenge** Produce a timeline for a single short read including application, syscall, kernel and return. Compare trace-on and trace-off runs and report what time remains unattributed.

**Return** Given a mixed recording from two processes that reuse the same descriptor number, reconstruct each operation without joining their events accidentally.

## L115 · Build, load and retire a kernel module

**Requires** L114

**Goal** Deliver a small guest-only module whose successful and failed initialization paths both leave a known resource state.

- **Match the build** — Compare guest release, configuration, module support and symbol versions with the lab kernel’s output tree. → Identify the matching artifacts and explain why prepared headers alone may lack symbol version data.
- **Use Kbuild** — Follow the [external module guide](https://docs.kernel.org/6.12/kbuild/modules.html) to build a two-file module using `obj-m` and a component list. → Locate the final module, inspect its metadata and map one imported symbol to the kernel build.
- **Control initialization** — Add a read-only integer parameter and reject values outside a small fixed range before acquiring resources. → Valid loads report the requested value in guest sysfs and rejected loads leave no registered module.
- **Unwind partial setup** — Allocate a bounded table and a separate summary buffer. Add a guest test hook that returns an error after either successful acquisition. → Each failure releases exactly its acquired resources in reverse order without relying on the exit callback.
- **Observe lifecycle** — Record distinct initialization and removal events with a build marker. → Successful loads and normal removals pair exactly, while failed initialization produces no later exit event.
- **Diagnose a rejected load** — Compare saved logs for incompatible build metadata, unresolved symbols and a signing-policy rejection. → Choose a matching build or approved signed artifact for each applicable case and keep guest policy intact.
- **Submit a tested patch** — Extract the table calculation into a pure helper. Add KUnit coverage for empty, maximum and rejected inputs and fix one seeded boundary error. → The old implementation fails the targeted case and the patch passes it with unchanged valid outputs.

**Challenge** Hand another learner the module source, Kbuild file, patch and a guest-only lifecycle script. A clean build, repeated load and removal, and every injected failure must finish with balanced acquisitions and no residual module state.

**Return** Rename one source file and change the parameter limit. Rebuild from a clean output directory and show that a fresh artifact with both changes is loaded.

## L116 · Timekeeping, sleep and deadlines

**Requires** L109, L114

**Goal** Separate clock semantics, timer expiry and the time at which a program actually runs.

- **Select a clock** — Compare real time, monotonic time and per-thread CPU time around a sleep and a busy loop. → Predict which intervals include time asleep.
- **Measure resolution** — Compare `clock_getres` with the distribution of consecutive observed reads. → Distinguish nominal resolution from read cost and sampling gaps.
- **Schedule periodic work** — Write relative-sleep and absolute-deadline loops with identical work. → Report cumulative phase error against the original schedule.
- **Handle interruption** — Deliver a controlled signal during a timed wait. → Retry against the intended deadline without extending it by a second full interval.
- **Account for overdue ticks** — Delay a periodic timerfd consumer deliberately. → Reconcile elapsed deadlines, read count and returned expiration totals.
- **Trace timer expiry** — Connect hrtimer events to `kernel/time/hrtimer.c` and the next wakeup. → Mark expiry and resumed execution as distinct timestamps.

**Challenge** Build a periodic sampler that reports late iterations and missed periods without drifting. Inject an overlong callback and show how the loop returns to its original phase.

**Return** Repeat the measurement when the process spends most of its time descheduled. Decide whether a CPU-time budget or a wall-clock deadline better fits the work.

## L117 · Run queues and scheduling decisions

**Requires** L116, L112

**Goal** Explain a latency spike from task state, eligibility, CPU placement and scheduling evidence.

- **Classify task states** — Capture sleeping, runnable, running and exited workers using task state plus switch events. → Avoid treating every runnable sample as on-CPU time.
- **Reconstruct a wakeup** — Pair a waiter’s wakeup with its next switch onto a CPU. → Split blocked time, run-queue delay and execution time across five hand-checked intervals.
- **Work through EEVDF** — Use three weighted tasks with supplied eligibility, virtual deadlines and no current task. → Pick the earliest eligible deadline and explain how a current task can change the answer under `RUN_TO_PARITY` in `kernel/sched/fair.c`.
- **Change CPU share** — Run fixed-work competitors on one guest CPU with equal and unequal nice levels. → Compare actual CPU time against relative weight predictions over several windows.
- **Track migration** — Allow two CPUs and trace a migration. → Reconstruct a cross-CPU wakeup using comparable timestamps or identify the missing evidence.
- **Diagnose inversion** — Use a finite lab schedule with a low-priority lock holder and competing work. → Show who delayed lock release and distinguish that interval from lock handoff.
- **Check a scheduling claim** — Compare a pinned run with an unrestricted control. → Explain any benefit or regression with placement and queue evidence.

**Challenge** Diagnose three slow workers receiving identical requests. One waits for input, one waits on a lock and one is runnable behind other work. Attribute each delay using event evidence.

**Return** Introduce an imposed CPU budget. Separate throttled time from ordinary scheduling contention and quantify any overlap.

## L118 · Kernel execution contexts and locks

**Requires** L115, L111

**Goal** Choose synchronization according to who can interrupt, sleep, migrate or destroy the protected object.

- **Classify context** — Trace process, hard interrupt, softirq and workqueue callbacks on the non-RT lab kernel. → Mark where sleeping is legal and which paths can interrupt one another.
- **Protect a state transition** — Implement a guest helper with a mutex around a compound update. → Concurrent readers see matching version and payload fields.
- **Shorten an atomic section** — Move blocking work out of a spinlocked critical section. → Enumerate every operation under the lock and justify its context requirements.
- **Order multiple locks** — Draw dependencies from two update paths and interpret a saved [lockdep](https://docs.kernel.org/6.12/locking/lockdep-design.html) cycle. → A corrected ordering removes the conflicting edge on both paths.
- **Wait on a condition** — Implement a wait queue with a tested predicate and interruptible shutdown. → Both wake-before-wait and wait-before-wake complete.
- **Defer work** — Hand off input to a workqueue and stop admission before teardown. → Drain or cancel outstanding callbacks before freeing their storage.
- **Check memory ordering** — Model a flag and data publication with the Linux kernel memory model in `tools/memory-model`. → Explain how acquire and release change the permitted observation.

**Challenge** Create a guest-only event counter updated from a timer and read from a sleeping worker. Stop it during activity and reconcile accepted, processed and explicitly discarded events with no outstanding callback.

**Return** Run one producer per CPU. Locate a contention point and explain how migration affects a proposed per-CPU design.

## L119 · Reference counts and RCU

**Requires** L118, L112

**Goal** Establish when a removed kernel object may safely be reclaimed while readers continue.

- **Draw a lifetime** — Label allocation, publication, lookup, removal, last reference and free for a configuration object. → Identify which transitions can overlap.
- **Start with ownership** — Implement a locked lookup that returns a counted reference. → Removing an entry while a caller holds it delays destruction exactly until the final release.
- **Publish immutable versions** — Serialize writers and replace a pointer with `rcu_assign_pointer`. → Readers using `rcu_dereference` observe complete version and checksum pairs.
- **Bound a read section** — Copy the result into private storage before releasing the read lock. → No later operation dereferences an unprotected pointer.
- **Wait for readers** — Follow `synchronize_rcu` in `kernel/rcu/tree.c` and draw overlapping reader intervals. → Identify the pre-existing readers covered by the grace period.
- **Queue retirement** — Replace synchronous waiting with deferred callbacks. → Account for pending callbacks and drain them before guest module removal.
- **Retain beyond lookup** — Combine a protected lookup with a successful conditional reference acquisition using the [RCU guide](https://docs.kernel.org/6.12/RCU/whatisRCU.html). → A caller either owns a live object or retries.

**Challenge** Implement a read-mostly kernel registry and exercise concurrent replacement, deletion and shutdown. Prove the lifetime of a reader interrupted during lookup and balance the allocation ledger after all callbacks complete.

**Return** Make configuration values variable length. Preserve a coherent snapshot across a sleeping operation without extending an ordinary RCU read section across that operation.

## L120 · Virtual addresses, faults and TLBs

**Requires** L114, L111

**Goal** Trace a virtual address from its mapping through a fault, translation and permission change.

- **Read a memory map** — Locate text, data, stack, heap and anonymous mappings in `maps` and `smaps`. → Place sampled addresses in ranges and explain their permissions.
- **Walk a page table** — Split a supplied four-level x86-64 address into indices and offset. → Recover a physical address from sample entries and stop correctly at a huge-page leaf.
- **Separate reserve from touch** — Map a bounded region, read selected pages and then write them. → Reconcile mapping length, resident bytes and minor faults without assuming one allocation per read.
- **Follow a fault** — Trace `do_user_addr_fault`, `handle_mm_fault` and `do_wp_page` in the x86 and generic MM paths. → Identify the branch for an absent page versus a present protected page.
- **Force copy-on-write** — Keep parent and child alive while the child rewrites selected populated private pages. → Verify each process’s bytes and compare private dirty memory with a shared control.
- **Invalidate translations** — Warm a page on one pinned worker and change permissions on another while the first spins on a separate page. → Distinguish a remote flush request from receipt using `tlb:tlb_flush` and `arch/x86/mm/tlb.c`.
- **Classify fault outcomes** — Compare demand-zero access, prohibited access and a file mapping beyond a truncated file’s new end in isolated child cases. → Identify which resume and which produce a signal.

**Challenge** Explain why two equal-size mappings show different fault counts and resident sizes. Reproduce the difference by changing only access order or sharing and state how huge pages affect the interpretation.

**Return** Let the parent exit before the child’s write. Determine which evidence would distinguish a copied page from reuse of an exclusive page.

## L121 · What malloc owns

**Requires** L120, C107

**Goal** Separate the lifetime of a C allocation from the lifetime of its backing pages.

- **Record an allocation trace** — Log requested sizes, lifetimes and live-byte totals with fixed storage for the log. → Instrumentation avoids recursive allocation and returns to zero live requests.
- **Find backing requests** — Compare small and large allocation patterns against `brk`, `mmap` and `munmap` traces. → Identify reuse without assuming a fixed libc threshold.
- **Build a small arena** — Serve aligned requests from a bounded mapping and check size arithmetic. → Reject overflow and exhaustion without advancing the cursor.
- **Split and coalesce** — Implement a free list over the arena and free adjacent blocks in both orders. → Recover a large request that neither block alone could satisfy.
- **Measure fragmentation** — Track requested bytes, occupied bytes, total free space and largest usable span. → Distinguish padding overhead from unusable scattered space.
- **See retained memory** — Touch pages, free objects and compare allocator statistics with resident size. → Explain why a successful free need not lower RSS immediately.
- **Study thread-local reuse** — Allocate on one worker and release on another with an explicit ownership handoff. → Separate application leaks from observed library caching using live-object counts.

**Challenge** Replay the same allocation workload through libc and your arena. Check payload sentinels, alignment, peak live bytes and failed requests before comparing resident memory.

**Return** A service has zero leaked objects but keeps growing after bursts. Construct two competing explanations and separate them with allocation traces and mapping data.

## L122 · Physical pages and the buddy allocator

**Requires** L120

**Goal** Explain why free memory in aggregate does not promise a usable contiguous allocation.

- **Map memory topology** — Read guest nodes, zones and watermarks from `/proc/zoneinfo`. → Identify which free-page totals are relevant to a supplied request.
- **Decode buddy orders** — Convert `/proc/buddyinfo` rows to bytes using the guest page size. → Calculate available blocks at and above a chosen order.
- **Split a block** — Implement a small C model of aligned power-of-two allocation. → A request for three pages consumes an order-two block in the model.
- **Merge buddies** — Free equal-size neighbors including a pair that are adjacent but not buddies. → Only the correctly aligned pair merges.
- **Follow allocation** — Trace `__alloc_pages_noprof` and `get_page_from_freelist` in `mm/page_alloc.c`. → Identify where constraints, fallback and slow-path decisions enter.
- **Observe a real request** — Use bounded guest allocation events to compare order-zero and higher-order requests. → Attribute order and flags without equating each allocation with a buddy-list removal.
- **Explain fragmentation** — Build two model states with equal free bytes and different largest blocks. → Predict a request that succeeds in only one state.

**Challenge** Implement a buddy allocator simulator with conservation, alignment and disjointness assertions. Reproduce a failed high-order request and show the exact coalescing sequence that restores it.

**Return** Introduce a single immovable page into each candidate large block. Determine when compaction could recover a contiguous run and when it cannot.

## L123 · Kernel allocation and SLUB

**Requires** L122, L118

**Goal** Allocate kernel objects with the right size, context, lifetime and failure behavior.

- **Choose an API** — Compare `kmalloc`, `kzalloc`, `kcalloc`, `vmalloc` and page allocation using the [allocation guide](https://docs.kernel.org/6.12/core-api/memory-allocation.html). → Select a valid size check and matching release for each.
- **Respect sleep constraints** — Review allocation sites in process and atomic contexts. → Explain which may enter reclaim and how each handles failure.
- **Trace SLUB** — Follow `slab_alloc_node` into the refill path in `mm/slub.c`. → Label object reuse, a partial slab and the point where new pages are needed.
- **Inspect a cache** — Create a dedicated fixed-size object cache in the guest lab. → Reconcile requested object bytes, slot size and backing pages while accounting for possible cache merging.
- **Exercise failure paths** — Make a test allocator return failure on each successive allocation. → The guest helper unwinds every previously acquired resource exactly once.
- **Check lifetime** — Stress cross-CPU allocation and release with bounded batches and debug instrumentation. → All live counters drain before cache destruction and no invalid-access report remains.

**Challenge** Implement a guest request pool with a strict capacity and queue-full response. Pass deterministic tests for exhaustion, partial initialization and shutdown during a burst.

**Return** A completion callback cannot sleep. Move necessary allocations earlier and justify a reserve size that lets every admitted request finish.

## L124 · Reclaim, pressure and memory budgets

**Requires** L121, L122

**Goal** Distinguish a leak, cache growth, reclaim work and a memory limit using bounded evidence.

- **Read memory accounts** — Compare per-process RSS and PSS with guest memory totals. → Show where summing RSS double-counts shared mappings.
- **Separate page types** — Run equal-size anonymous and file-backed workloads in a small guest cgroup. → Reconcile changes in `memory.stat` with the access pattern.
- **Trace reclaim** — Follow `shrink_folio_list` in `mm/vmscan.c` and compare background with direct reclaim events. → Identify whose execution pays the observed cost.
- **Measure pressure** — Set a soft pressure threshold below a bounded workload and keep ample guest headroom. → Compare `memory.events`, PSI and request latency with a no-pressure control.
- **Test reuse distance** — Repeat a finite file scan below and above the working-set budget. → Record refaults and distinguish cache hits from renewed storage reads.
- **Read a failure record** — Classify saved allocation failure, cgroup OOM and global OOM logs. → Identify the limiting scope without triggering a live OOM.

**Challenge** Diagnose a service whose tail latency rises while live allocation bytes remain stable. Correlate pressure, reclaim and refault samples and test a smaller working set as a control.

**Return** Two processes share file-backed pages but have separate budgets. Explain why a charge and a resident mapping can be attributed to different processes or groups.

## L125 · Mounts and the virtual filesystem

**Requires** L104, L106, L114

**Goal** Trace a pathname through a mount tree to a filesystem object and an open file.

- **Read a mount tree** — Decode mount IDs, parent IDs, filesystem roots and mount points from `/proc/self/mountinfo`. → Reconstruct the route to one nested directory.
- **Cover a directory** — Mount a scratch tmpfs over a populated guest directory while holding an old descriptor. → Explain the two views before and after unmounting.
- **Compare a bind mount** — Reach the same inode through two mount points. → Match object identity while distinguishing mount IDs and per-mount restrictions.
- **Walk the lookup code** — Follow `do_filp_open` through `fs/namei.c` to `do_dentry_open` in `fs/open.c`. → Mark component resolution, permission checks and file creation.
- **Separate VFS objects** — Draw mount, superblock, dentry, inode and file relationships for hard links and repeated opens. → Predict which objects can be shared.
- **Inspect a negative lookup** — Trace repeated lookup of a missing name and then create it. → Explain how a cached absence can stop being valid.
- **Implement a directory walker** — Use directory-relative operations and avoid following symlinks. → Traverse a renamed subtree, report inaccessible entries and terminate on a symlink cycle.

**Challenge** Build a C tool that identifies the mount and object beneath each component of a path. Test it on a bind mount, hard link, covered directory and inaccessible ancestor.

**Return** A file was deleted but the filesystem still reports its space in use. Identify the retaining reference and show what changed after the last close.

## L126 · Page cache, writeback and block requests

**Requires** L125, L120

**Goal** Attribute a read or write to the layers that actually handled its bytes.

- **Measure cache residency** — Compare first and repeated reads of a new scratch dataset with residency and block traces. → Classify hits only when the observations support them.
- **Find readahead** — Read sequential and shuffled blocks with identical requested bytes. → Compare useful bytes with fetched bytes and identify speculative reads.
- **Trace dirty data** — Follow buffered writes through `mm/filemap.c` and `mm/page-writeback.c`. → Distinguish the write return from later dirty-page processing.
- **Track block work** — Follow a request through `block/blk-mq.c` and the guest block driver. → Identify queueing, issue and completion with possible split or merged requests.
- **Compare sync policies** — Write numbered records using no explicit sync, per-record sync and batching. → Reconcile bytes, sync calls and observed flushes without assuming a one-to-one mapping.
- **Check direct I/O** — Query supported alignment rules on the scratch filesystem and compare an aligned request with an unsupported shape. → Report actual fallback or error behavior.
- **Calculate queue depth** — Integrate the number of outstanding block requests across a complete trace interval. → Explain the result using arrivals, completions and boundary requests.

**Challenge** A one-byte update triggers substantially more storage traffic than its payload. Locate amplification in page-cache, filesystem and block traces and quantify the effect of batching.

**Return** Re-run with two writers and overlapping offsets. Mark which physical requests can be attributed uniquely and which represent combined work.

## L127 · Asynchronous files and completion ownership

**Requires** L126

**Goal** Keep asynchronous I/O correct when completion order changes, cancellation races with success or a request transfers fewer bytes than expected.

- **Separate two choices** — Classify buffered versus direct access independently of synchronous versus asynchronous submission. → Show a buffered file read through both `pread` and [io_uring](https://man7.org/linux/man-pages/man7/io_uring.7.html) with identical offsets and bytes.
- **Track ring ownership** — Draw submission entries, outstanding requests, completion entries and application buffers for a small liburing reader. → Mark the earliest safe reuse point for each object.
- **Tag each operation** — Submit several single-shot positional reads with distinct request IDs and one buffer each. → Recovered file regions match the baseline even when a test adapter presents results in reverse order.
- **Handle partial results** — Request a range spanning EOF and replay a short positive result plus an injected negative completion. → Advance only by transferred bytes, terminate on EOF and decode negative completion results directly.
- **Bound outstanding work** — Use a ring smaller than the request list and an explicit admission limit. → Every accepted request reaches one terminal completion and peak live buffers remain within the limit.
- **Race cancellation** — Give a pending pipe poll and its [cancellation request](https://man7.org/linux/man-pages/man3/io_uring_prep_cancel64.3.html) separate IDs. Compare cancellation before and after readiness. → Reap both completions and distinguish successful cancellation, an absent target and an already progressing operation when observed.
- **Drain on shutdown** — Stop accepting requests, attempt cancellation of outstanding work and continue consuming completions. → No application buffer is released solely because the cancellation request returned.
- **Compare equal work** — Replay a fixed file trace with one and several requests in flight under documented cache conditions. → Report throughput, latency and CPU time for identical verified byte ranges without presuming a speedup.

**Challenge** Build a bounded asynchronous file checksum pipeline. Verify empty files, final partial blocks, permuted completions and shutdown halfway through. A cancelled run must report incomplete input and account for every admitted request.

**Return** Tag slots with generations and feed a saved late completion into the accounting model after slot reuse. Detect the inconsistency and explain why a tag alone cannot protect a buffer reused before the original operation finishes.

## L128 · Read an ext4 image by hand

**Requires** L102, L113, C113

**Goal** Recover a known file from an unmounted scratch image using a small read-only decoder.

- **Read a superblock** — Decode the ext4 magic, little-endian fields, block size and feature flags from a lab image. → Match an independent filesystem inspection tool.
- **Locate a block group** — Use a supplied inode number and inodes per group to find its group and table index. → Derive the correct byte offset using the group descriptor.
- **Decode an inode** — Parse mode, size, link count, timestamps and flags using `Documentation/filesystems/ext4/inodes.rst`. → Match the guest’s recorded metadata before unmount.
- **Walk directory records** — Iterate a small linear directory using each record length. → Recover names and inode numbers without assuming NUL termination.
- **Follow extents** — Decode a leaf extent tree using the [inode block layout](https://docs.kernel.org/6.12/filesystems/ext4/ifork.html). → Translate logical blocks into physical image offsets and distinguish holes and unwritten extents.
- **Read allocation bitmaps** — Check selected file and metadata blocks against group allocation data. → Explain why a filesystem’s free bytes differ from apparent file sizes.
- **Reject unsupported layouts** — Validate ranges and features before reading and use a truncated test copy. → Produce a clear error with no out-of-bounds read or invented data.

**Challenge** Given a clean ext4 image with a specified simple feature set, recover a sparse regular file by pathname. The recovered length and checksum must match the recorded original without mounting the image.

**Return** Add a file whose extent tree has an index level. Explain which new metadata blocks must be visited before extracting the same logical range.

## L129 · Journaling and interrupted updates

**Requires** L126, L128

**Goal** Determine which file states are allowed when an update is interrupted at a known boundary.

- **Draw an update** — Enumerate data, inode, directory and allocation changes for temporary-file replacement. → Separate consistency of the filesystem from freshness of application bytes.
- **Read a transaction** — Locate descriptor, payload and commit blocks in a captured JBD2 transaction using `Documentation/filesystems/ext4/journal.rst`. → Match sequence numbers and distinguish journal byte order from ext4 metadata.
- **Follow a sync request** — Trace `ext4_sync_file` in `fs/ext4/fsync.c` to commit handling. → Identify the relevant transaction and any required storage ordering.
- **Order an application save** — Compare file sync, rename and directory sync with one step omitted at a time. → Predict which completed boundary supports each durability claim.
- **Make recovery reproducible** — Preserve a stopped guest’s scratch image before any mount and recover only a clone. → Keep checksums and a record of the interruption point and virtual disk policy.
- **Inspect replay** — Follow `jbd2_journal_recover` in `fs/jbd2/recovery.c` across scan, revoke and replay. → Explain why a revoked block must be excluded.
- **Validate recovered state** — Compare filenames, record checksums and offline filesystem checks before and after recovery. → Classify each observed state against the storage model.

**Challenge** Implement a restartable settings store and interrupt the disposable guest around each save boundary. Demonstrate a coherent old or new record under the stated assumptions and explain why a finite run cannot prove hardware power-loss safety.

**Return** Replace two related files. Show why independent renames can expose mixed versions and design a single publication point for a matched pair.

## L130 · Temporary files, overlays and snapshots

**Requires** L129

**Goal** Predict which backing store changes, which view observes a write and what a rollback can recover.

- **Bound a tmpfs** — In a disposable guest, use a tiny [tmpfs](https://docs.kernel.org/6.12/filesystems/tmpfs.html) with explicit size and inode limits. → Distinguish exhaustion by a few populated files from exhaustion by many empty files using block and inode reports.
- **Compare lifetimes** — Put the same marker in tmpfs and on a synced scratch disk. Remove all references, unmount and create a fresh tmpfs. → Explain the different marker results and why swap eligibility is a separate question.
- **Assemble an overlay** — Use a prepared lower tree, a clean upper directory and an empty work directory on the upper filesystem. → Predict which names appear in the merged view when upper and lower entries collide.
- **Observe copy-up** — Modify a lower-only file through the merged [OverlayFS](https://docs.kernel.org/6.12/filesystems/overlayfs.html) view with metadata-only copy-up disabled. → Compare contents after unmount and verify that the original lower file remains unchanged.
- **Explain whiteouts** — Remove a lower-only name through the merged view, then remount with the same upper directory. → The name stays absent until a fresh upper layer is used, while the lower object remains present.
- **Take a snapshot** — Make a read-only [Btrfs subvolume snapshot](https://btrfs.readthedocs.io/en/latest/Subvolumes.html) on a separate scratch image and change the original. → Verify independent file contents and explain why shared storage leaves a common failure domain.
- **Test the snapshot boundary** — Place one record inside a nested subvolume and another in its parent before snapshotting the parent. → Identify which record is recoverable from that snapshot alone.

**Challenge** Choose storage for disposable scratch data, a resettable software installation and persistent user records. Perform a reset and verify exact file checksums, expected deletions and the survival of user data.

**Return** A service updates related records in two subvolumes. Interrupt the sequence between snapshots, identify the inconsistent pair and design a quiescence protocol that yields a matched recovery point.

## L131 · Write a pollable kernel device

**Requires** L125, L123

**Goal** Deliver a bounded event stream from guest kernel code to a C client with a precise lifetime contract.

- **Register a device** — Follow `misc_open` in `drivers/char/misc.c` into a guest-only driver. → Trace registration, open, release and deregistration for a single client.
- **Own per-open state** — Store a cursor in the private file state. → Independent opens start independently while duplicate descriptors share progress.
- **Copy safely** — Implement short reads with checked user copies and a test double that simulates partial progress. → No byte is reported as delivered before it was copied.
- **Bound the queue** — Implement a fixed-capacity ring with an explicit overflow policy. → Wraparound, full and empty states pass kernel unit tests.
- **Sleep and wake** — Add blocking and nonblocking reads using a wait queue. → Empty reads block or return `EAGAIN` according to mode and interrupted waits preserve the queue.
- **Advertise readiness** — Add a poll callback that registers the waiter and rechecks state. → An epoll reader never strands a queued record at the registration boundary.
- **Tear down safely** — Stop producers, notify readers and release resources after the final owner. → Repeated open, close and shutdown leaves no blocked task or allocated record.

**Challenge** Build the device and a C client that validates monotonically numbered events. Under a slow reader, delivered records plus explicit drops and pending records must equal accepted input.

**Return** Support two readers with a specified broadcast or competing-consumer policy. Test the policy at wraparound and when one reader exits unexpectedly.

## L132 · Interrupts, DMA and virtqueues

**Requires** L131, L126

**Goal** Explain how a queued request reaches a virtual device and how completion returns ownership to software.

- **Discover a virtual device** — Match a guest virtio block device to its bus, bound driver, queue and interrupt entries in sysfs and procfs. → Identify the exact device receiving test traffic.
- **Map interrupt context** — Correlate interrupt entry and exit with completion work. → Distinguish hard interrupt time from deferred processing and task wakeup.
- **Draw DMA addresses** — Label CPU virtual, physical and device-visible addresses using the [DMA mapping guide](https://docs.kernel.org/6.12/core-api/dma-api-howto.html). → Explain where translation or a bounce buffer could intervene.
- **Track ownership** — Review a streaming DMA mapping and an internally coherent ring. → Specify direction, error checks, synchronization and when each buffer may be reused.
- **Publish descriptors** — Implement a C model of a split virtqueue with descriptors, available and used indices. → Wrap the indices repeatedly without reusing live buffers or publishing incomplete entries.
- **Follow completion** — Trace `vring_interrupt` in `drivers/virtio/virtio_ring.c` to `virtblk_done` in `drivers/block/virtio_blk.c`. → Match completed requests with released descriptor chains.
- **Test batching** — Vary finite request batches on the scratch disk. → Explain observed differences between request counts, notifications and interrupts.

**Challenge** Add guest instrumentation that traces one request from admission to buffer release. Check that no request is completed twice or freed before the final ownership transition.

**Return** Suppress one notification in the queue model. Design a recheck protocol that prevents the consumer from sleeping past already published work.

## L133 · From a service name to a connected socket

**Requires** L108, L114

**Goal** Locate a connection failure in name resolution, routing, neighbor discovery, listening or connection setup.

- **Read the private topology** — Use a supplied isolated guest setup with client, router and server network namespaces, virtual Ethernet pairs and a local DNS fixture. → Match each interface to its peer and identify the two separate loopback devices used by client and server.
- **Choose a route** — Predict source address, outgoing interface and next hop for an on-link peer and a routed service. → Both predictions match the client namespace’s route lookup.
- **Resolve the next hop** — Observe neighbor entries before and after a connection on a fresh IPv4 fixture. → Identify the router’s link-layer address for the remote service and distinguish it from the service’s IP address.
- **Follow the local resolver** — Compare a numeric address, a hosts-file entry and a DNS-only name under the fixture’s explicit [NSS order](https://man7.org/linux/man-pages/man5/nsswitch.conf.5.html). → Explain which lookups generate a DNS query and when a direct DNS diagnostic disagrees with the application.
- **Read a DNS exchange** — Match a private test name’s query and reply by ID, name and type. → Distinguish an address answer, a nonexistent name and a name without the requested record type.
- **Try all addresses** — Write a C client using [getaddrinfo](https://man7.org/linux/man-pages/man3/getaddrinfo.3.html) and a fresh socket per candidate. → A supplied list with an unreachable first endpoint and a working second one succeeds within a bounded deadline and leaks no descriptors.
- **Diagnose a bind address** — Compare a listener on server loopback with one on its lab-facing address. → Verify which client connects and classify name-resolution errors separately from `connect` errors.

**Challenge** Diagnose three indistinguishable application messages caused by a missing DNS name, a missing route and an absent listener. Locate the earliest failing step in each case and verify the repair without external traffic.

**Return** The local resolver returns both IPv6 and IPv4 but only one path works. Log candidate order, per-address failure and total delay, then demonstrate a bounded fallback without hardcoding the working family.

## L134 · Sockets, packets and congestion

**Requires** L108, L114, L133

**Goal** Determine where the kernel queued, delayed or discarded a local test message.

- **Trace a route** — Compare loopback and a private virtual Ethernet pair inside the lab. → Identify interfaces, addresses, route and any neighbor lookup without external traffic.
- **Follow a receive path** — Trace an incoming packet through `net/core/dev.c`, IP input and `udp_queue_rcv_skb` in `net/ipv4/udp.c`. → Mark ownership and wakeup boundaries.
- **Account for UDP loss** — Send a bounded numbered burst while delaying the receiver. → Compare sequence gaps with send errors, receive queue limits and socket drop counters.
- **Detect truncation** — Repeat with an undersized receive buffer in the application and inspect message flags. → Distinguish truncated datagrams from missing ones.
- **Observe TCP startup** — Capture one lab connection and compare sequence numbers, acknowledgments and socket state. → Identify handshake completion and application accept independently.
- **Test TCP framing** — Fragment a length-prefixed record across writes and combine others. → The C receiver reconstructs records under arbitrary read boundaries and detects a truncated tail.
- **Separate flow from congestion** — Compare a stopped reader with controlled delay on the private link. → Use advertised receive window, congestion window and retransmission evidence to distinguish plausible causes.
- **Inspect processing load** — Correlate a finite burst with softirq counters, socket backlog and receiver scheduling. → Identify a queue whose occupancy changed or state what remains unobserved.

**Challenge** Diagnose a slow request/response service from both endpoints. Distinguish transport delay, a descheduled reader and application queueing by reconstructing one request on a common clock.

**Return** Compare a trace containing aggregated packets with application byte counts. Explain which packet-rate claims require a different observation point.

## L135 · Namespaces, cgroups and containers

**Requires** L104, L117, L124

**Goal** Build a small guest launcher that separates what a worker can see, what it may do and how much it can consume.

- **Inventory namespaces** — Compare namespace links for related guest tasks. → Identify which PID, mount, user, IPC and network views are shared.
- **Create a PID namespace** — Launch a bounded child with its own reaper and matching private procfs. → Map its inner PID to the outer PID and collect orphan exits.
- **Isolate mounts** — Create a private mount tree and add a scratch filesystem. → The added mount appears only in the intended namespace.
- **Map user IDs** — Interpret a lab UID and GID mapping alongside capability sets. → Explain why a process with inside UID zero can still lack authority over an outside object.
- **Separate networks** — Compare a private network namespace with the lab’s outer namespace. → Interface lists and routes change independently of filesystem visibility.
- **Budget CPU time** — Apply two [cgroup v2](https://docs.kernel.org/6.12/admin-guide/cgroup-v2.html) CPU budgets with identical affinity. → Reconcile CPU use, elapsed time and `cpu.stat` throttling deltas.
- **Bound memory safely** — Run a finite workload with a pressure threshold and separate hard ceiling well within guest capacity. → Attribute reclaim and pressure to the intended group and clean it up.
- **Trace kernel ownership** — Follow namespace creation in `kernel/nsproxy.c` and group membership in `kernel/cgroup/cgroup.c`. → Locate evidence for one visibility rule and one accounting rule.

**Challenge** Implement the launcher and compare the same worker inside and outside its constraints. Report a verified isolation matrix, CPU and memory accounting, and teardown with no remaining tasks or mounts.

**Return** A service sees four CPUs but completes half a CPU’s work. Distinguish throttling, sleeping and competition using independent measurements.

## L136 · KVM and the boundary of a virtual CPU

**Requires** L120, L118

**Goal** Explain a guest instruction’s execution, address translation and return path through KVM and a userspace monitor.

- **Locate the layers** — Identify guest kernel, virtual CPU, monitor thread, KVM and lab host scheduler in a supplied trace. → Assign each timestamp and identifier to the correct layer.
- **Create a VM** — In an isolated KVM-enabled lab use the [KVM API](https://docs.kernel.org/6.12/virt/kvm/api.html) to check the API, create a VM and register guest RAM. → Validate every return value and release partial resources on failure.
- **Prepare a vCPU** — Map the run structure, set a known x86 execution state and load a tiny fixed guest. → Read back initial registers and verify entry bytes.
- **Translate twice** — Walk a sample guest virtual address to a guest physical address and then through a supplied second-stage mapping. → Distinguish the monitor’s userspace mapping from a host physical address.
- **Handle guest I/O** — Run a guest that emits a byte to an unhandled I/O port, continues and halts. → Validate exit direction, width, count, payload, re-entry and halt.
- **Account for hidden exits** — Compare architecture-specific `trace_kvm_exit` events with `trace_kvm_userspace_exit` in `virt/kvm/kvm_main.c`. → Find an exit serviced entirely inside KVM.
- **Trace an interrupt** — Follow a saved timer interrupt from virtual device to guest handler and return. → Mark any interval spent waiting for the vCPU thread to run.

**Challenge** Build the monitor and reconstruct every visible exit of a short guest. Prove why a count of monitor wakeups alone cannot measure virtualization cost. If KVM is unavailable, complete the trace analysis and keep the live check pending.

**Return** Run equivalent guest work under two monitor CPU budgets. Distinguish a higher exit rate from a longer delay before re-entry.

## L137 · Own a kernel performance investigation

**Requires** L129, L134, L135, L110

**Goal** Diagnose a reproducible cross-subsystem incident, repair the responsible layer and defend the evidence.

- **Freeze the symptom** — Use a bounded local C service that accepts numbered records, persists batches and sends replies. → Define exactly what each acknowledged record promises after a restart.
- **Build a baseline** — Preserve input schedule, kernel build, filesystem options, cgroup limits and workload seed. → A second run reproduces the workload and accounts for every request, including timeouts.
- **Generate competing hypotheses** — Predict distinct signs of storage stalls, memory pressure, scheduler delay and socket backlog. → Name a disconfirming observation for each before collecting traces.
- **Trace a single outlier** — Join application markers to wakeups, block completions and socket events. → Account for the request’s elapsed time without summing overlapping intervals twice.
- **Isolate the cause** — Change one constraint and restore it in a second run. → The proposed mechanism predicts both the symptom and an independent kernel counter.
- **Patch the right layer** — Repair the application, configuration or guest kernel helper and add a regression for the diagnosed failure. → The original reproducer still finds the old behavior and the repaired version passes.
- **Review correctness** — Check permission failures, partial records, cancellation and a captured interrupted-save case. → No improvement depends on silently reducing the durability or delivery promise.
- **Defend the result** — Hand over the smallest reproducer, patch, measurements and remaining uncertainty. → Another learner can reproduce the diagnosis without being told which constraint changed.

**Challenge** Take a fresh incident with an unknown cause. Submit a trace-based explanation, a minimal repair and one counterexample to a plausible wrong explanation. Pass only if the repaired service preserves its contract on unseen inputs.

**Return** Repeat with two interacting causes. Quantify what each explains independently, identify overlap and state which additional observation would resolve any remaining ambiguity.
