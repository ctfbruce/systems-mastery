# Linux from the inside

> Supplementary lab notes for the [full syllabus](../syllabi/linux.md). Two-digit labels and time estimates apply to this practice collection. Use the three-digit topics in the [skill map](../skill-map.html) for the current route.

How many cores can your program use? Why did a reader hang after the writer exited? Did the guest really leave the CPU every time your virtual machine monitor woke up? You’ll answer each question with a small C program, a trip through the kernel source and an experiment that could prove you wrong.

Start L01 immediately and fit L02 around early C practice. L04 can come before L03. All three work unprivileged, without a VM. Spend the first month getting comfortable in C.

## How to practise

Use the Linux 6.12 source tree for the paths below. Record `uname -r` where you measure. A trace from another release tells you what happened there. Check its matching source before attributing a particular branch to it.

The L01 probe below sketches the first exercise. The full lab packets will include editable probes, small harnesses and reference traces. This syllabus gives the tasks and checks.

Each sitting should leave something runnable or inspectable. Predict an outcome on paper, make the smallest reproducer, change one input, then annotate the trace with the branch you think decided it. Finish by answering a surprise question with the source closed. If two explanations still fit, name the observation that would separate them.

For a pass, hand over the C source or patch, one command to reproduce, the observations, and a short explanation of why the control differs. Retry missed reasoning the next day. A week later, attempt **Transfer** from a blank editor. A month later, mix it with another unit. Record independent and hinted solves separately. After a hint, earn an independent pass on a changed input.

From L03 onward, do kernel builds, privileged tracing, resource controls and device experiments in an isolated lab. Boot changes only in a disposable QEMU guest with a writable overlay, serial console, private loopback, and no host mounts, physical disks or external networking. Keep a known-good image and a way to stop a stuck guest. Use a matching unstripped `vmlinux` for debugging. Guest timings describe the guest under those conditions.

## L01 · How many CPUs do you get?

**8 h · Start now. Finish after C01.**

Take a pair of logical CPU IDs from [H01](hardware.md) or choose two rows from `lscpu -e`. Are both available to this particular thread? Compare `/sys/devices/system/cpu/online` with `Cpus_allowed_list` in `/proc/self/status`. Read the topology exports in `drivers/base/topology.c` and find `sched_getaffinity` in `kernel/sched/syscalls.c`.

Add a loop to this C probe. Print every allowed CPU ID, even when the IDs have gaps. Build with `cc -std=c17 -Wall -Wextra allowed.c -o allowed`. Run it once, then launch a second copy with `taskset -c N ./allowed`, replacing `N` with an already allowed CPU. The zero in [the affinity call](https://man7.org/linux/man-pages/man2/sched_getaffinity.2.html) means the calling thread.

```c
#define _GNU_SOURCE
#include <sched.h>
#include <stdio.h>

int main(void) {
    cpu_set_t allowed;
    if (sched_getaffinity(0, sizeof allowed, &allowed) == -1) {
        perror("sched_getaffinity");
        return 1;
    }
    /* Visit IDs 0 through CPU_SETSIZE - 1. Test CPU_ISSET(id, &allowed). */
}
```

If the fixed mask is too small, practise the loop with the IDs 1, 4 and 9. Revisit dynamic CPU sets after C05.

**Pass.** Reconcile the two masks with the visible topology. Count distinct package/core pairs where exported. Say what a VM might hide. If already restricted, solve a second, wider mask on paper.

**Transfer.** Two workers report one allowed CPU each. What else must you know before predicting whether they share a core?

## L02 · Why an empty pipe can keep you waiting

**12 h · L01 and C03.**

Before C09, use a one-page call guide and a template for pipe setup and cleanup. You write the reads, predictions and checks.

Follow a nonzero `read` through `ksys_read` and `vfs_read` in `fs/read_write.c` into `pipe_read` in `fs/pipe.c`. Find the branches for available bytes, remaining writers and nonblocking mode. Compare your prediction with [pipe semantics](https://man7.org/linux/man-pages/man7/pipe.7.html).

### A worked progression

1. **Start small, 2 h.** Use one process. Make only the read end nonblocking. Predict the result of reading one byte from an empty pipe while the write end is open. Print the return value. Save `errno` immediately on error. Close the writer and retry.
2. **Break your rule, 3 h.** Duplicate the write end. Write one byte and close the original. Record three reads following the diagram below. Cover the answer column before running.

   ```text
   Action                         Buffered   Open write descriptors   Read result
   write 'Q', close original          1                1              1 byte, Q
   read again                         0                1              -1, EAGAIN
   close duplicate, read again        0                0              0, EOF
   ```

3. **Find the decision, 3 h.** Trace your own probe with `strace -e trace=read,write,close,dup` if available. Otherwise log each call yourself. Match descriptor numbers to the diagram. Explain why duplicating a descriptor needn’t create a second kernel writer object.
4. **Make it fail on demand, 4 h.** Use the parent/child protocol below. Keep the data read end nonblocking as in step 1. A blocking read here could leave the parent waiting for data while the child waits for CLOSE. Read the [fork manual](https://man7.org/linux/man-pages/man2/fork.2.html) for the return values. Write the C probe and assertions for both phases. In the control run the child closes the data writer before sending READY and only acknowledges CLOSE when it arrives. No sleeps.

   ```text
   Before fork, make three pipes for data, commands and acknowledgements.
   Both processes close unused ends. Leave the control channels blocking.
   Parent                                  Child
   close data writer                       keep data writer open
   wait for READY                 <------- send READY
   read empty data pipe
   send CLOSE                     -------> wait for CLOSE
   wait for DONE                  <------- close data writer, send DONE
   read empty data pipe again              exit
   reap child with waitpid
   ```

**If stuck.** First draw every descriptor after duplication or fork. Next inspect your process’s `/proc/self/fd`. Finally look for the writer-count test in `pipe_read`. An unexpected zero means you should inventory writers. Unexpected data means you should inventory queued bytes. If the harness hangs, return to the single-process case and reconstruct one control message at a time.

**Pass.** Predict all three reads, reproduce the difference between the two child runs and explain why stale `errno` after a successful call can fool you.

**Transfer.** Close every writer while two bytes remain. Predict three one-byte reads. Then repeat with a zero-length first read. Which zero proves EOF?

## L03 · Boot the kernel you changed

**16 h · C04 and C07.**

Trace `start_kernel` to `run_init_process` in `init/main.c`. Find where boot work moves to a new task. Build a debug kernel and minimal initramfs from a lab configuration. Add a unique log message immediately before an init attempt. Write a tiny C init that prints its PID, starts a test child and reaps it.

**Pass.** Identify your build on the serial console. Stop at the changed line with a guest debugger and explain the stack. Select a missing init path on a disposable boot, diagnose the failure from the console, then recover with the good image.

**Transfer.** The init file exists but its requested interpreter is missing. Find a way to distinguish the two failures despite identical error numbers.

## L04 · Who owns the file after exec?

**14 h · L02 and C05.**

Reuse L02’s control messages. Before C09, use the planned open, exec and error-handling examples to learn one call at a time.

Read `copy_process` in `kernel/fork.c`, then follow `do_close_on_exec` from `fs/exec.c` into `fs/file.c`. Draw a task, descriptor table, open file description and inode. Mark which objects survive a successful exec.

Write a C launcher and helper. Fork, pass a regular file through exec, and coordinate alternating reads. Repeat with close-on-exec and with the helper independently reopening the path.

**Pass.** Predict the exact byte sequence, descriptor availability and child exit status in all three runs. Reap every child, including on exec failure. Explain what happens if a descriptor number gets reused.

**Transfer.** Duplicate a descriptor and change the file offset through its twin. Which properties can you change independently?

## L05 · Runnable doesn’t mean running

**16 h · L03, L04 and C10.**

Start at `try_to_wake_up` in `kernel/sched/core.c`. In `kernel/sched/fair.c`, work through `pick_eevdf` with three candidate tasks. Explain eligibility and virtual deadlines. Use the [tracing guide](https://docs.kernel.org/6.12/trace/ftrace.html) to choose a trace clock and check for dropped events.

Wake a blocked C reader repeatedly. Add a competing worker on the same guest CPU. Pair each successful wakeup with the next switch into that thread. Compare the delay distributions with and without competition.

**Pass.** Hand-check five pairs, account for unmatched events and separate blocked time from runnable delay. Explain why a long delay alone cannot identify a scheduler bug.

**Transfer.** Allow migration. Reconstruct one wakeup and switch on different CPUs, or explain why the timestamps cannot be compared.

## L06 · What did fork really copy?

**18 h · L03, L04 and C06.**

Trace `handle_mm_fault`, `do_wp_page` and `wp_page_copy` in `mm/memory.c`. Draw a virtual memory area, a page-table entry and a physical page before and after a write.

Populate a private anonymous mapping in C. Fork and keep the parent alive. Have the child read, then rewrite a chosen fraction of pages. Sample per-mapping `smaps` and minor fault deltas at synchronized boundaries. Repeat with a shared mapping. Record page sizes.

**TLB shootdown drill.** In a two-vCPU x86 guest, use a synchronized harness with one thread pinned to each CPU. Thread B touches a writable page, then spins on a separate page. Thread A makes the first page read-only with `mprotect`. Follow `change_protection` in `mm/mprotect.c` to `flush_tlb_mm_range` in `arch/x86/mm/tlb.c`. Compare `tlb:tlb_flush` events with a single-thread control.

**Pass.** Predict parent-visible bytes and explain private dirty memory. Bound unrelated faults with an empty loop. Explain why changing a page-table entry alone can leave B with stale permissions. Distinguish a remote invalidation request from evidence that the other CPU handled it.

**Transfer.** Let the parent exit first. Does a write-protection fault still imply a copy? Identify the decision in the source.

## L07 · Who may sleep, and when may you free?

**24 h · L05 and C11.**

Spend eight hours on each problem. First, force both orderings of a predicate change and a futex wait in a C harness. Read `futex_wait_setup` in `kernel/futex/waitwake.c`. Explain the recheck. Second, protect a small guest configuration object with a mutex and use lockdep to review ordering. Identify where a sleeping lock would be illegal.

Third, replace the read path with [read-copy-update](https://docs.kernel.org/6.12/RCU/whatisRCU.html). Serialize writers. Publish immutable versions, copy fields inside the read section and reclaim old storage after a grace period. Trace `synchronize_rcu` in `kernel/rcu/tree.c`.

**Pass.** Demonstrate both futex schedules with bounded waits. Stress concurrent updates and reject torn version/checksum pairs. Account for every allocation after shutdown. Give a lifetime argument for a reader interrupted halfway through.

**Transfer.** A caller wants to retain the object after leaving the read section. Design the ownership handoff and test concurrent replacement.

## L08 · Give your kernel object a file descriptor

**18 h · L03, L04, C08 and C09.**

Follow `do_dentry_open` in `fs/open.c` through `misc_open` in `drivers/char/misc.c`. Map pathname, dentry, inode, file and operations table. Implement a guest-only miscellaneous device exposing a fixed text snapshot per open. Handle partial reads, file positions, failed user copies, release and allocation failure.

**Pass.** A C reader reconstructs the same snapshot with one-byte and large reads. Duplicate descriptors share progress. A new open starts fresh. Add a kernel unit test for the offset calculation at and beyond EOF.

**Transfer.** Back the device with L07’s changing state. Guarantee one coherent snapshot across several reads without holding an RCU read lock across a user copy.

## L09 · Where did my write finish?

**16 h · L06 and L08.**

Trace `vfs_fsync_range` in `fs/sync.c`, writeback in `mm/page-writeback.c` and request dispatch in `block/blk-mq.c`. Draw the boundaries between page cache, filesystem, block queue and virtual device.

On a scratch guest filesystem, write numbered records from C. Compare buffered writes, per-record sync and batched sync. Align syscall spans with writeback and block issue/completion events. Record the virtual disk cache settings.

**Pass.** Reconcile bytes written and recovered, explain merged requests and identify exactly what the trace establishes about durability. A clean reboot cannot demonstrate power-loss safety.

**Transfer.** Save by replacing a file with a temporary copy. Which directory operations must enter your reasoning, and how would you check their order?

## L10 · A packet vanished. Which queue?

**16 h · L05 and L08.**

Follow loopback UDP through `net/ipv4/ip_input.c` into `udp_queue_rcv_skb` and `udp_recvmsg` in `net/ipv4/udp.c`. Draw the socket buffer’s lifetime and the point at which a sleeper can wake.

Send a finite numbered burst between guest C processes. Gate the receiver, vary its receive buffer and compare application sequence gaps with per-socket drops. Include a slow, paced control. Log send errors separately.

**Pass.** Explain one missing sequence or establish that the run lost nothing. Reconcile sent, queued, received and dropped counts at a defined boundary. Identify one cost loopback cannot measure.

**Transfer.** Every datagram arrives but the last bytes disappear. Design a test separating receive truncation from queue loss. Then draw a second packet path starting at a physical network card. Mark the receive descriptors, DMA into memory, interrupt notification and NAPI polling. Which of those stages did your loopback test actually exercise? Use a driver source walk for the parts you cannot observe.

## L11 · A container’s view and its budget

**18 h · L05, L06 and L08.**

Read `kernel/nsproxy.c` and `kernel/cgroup/cgroup.c` alongside the [cgroup v2 guide](https://docs.kernel.org/6.12/admin-guide/cgroup-v2.html). Inside the guest, write a C launcher that creates PID and private mount namespaces, starts a reaper and mounts a matching procfs. Put a bounded worker in a dedicated CPU cgroup.

**Pass.** Match the same worker’s two PIDs. Compare unrestricted and quota-limited runs with identical affinity. Explain elapsed time using CPU usage and throttling deltas. Remove the worker, mounts and cgroup cleanly.

**Transfer.** Your worker sees four CPUs and consumes half a CPU. Distinguish a quota, a sleeping worker and competition using two independent observations.

## L12 · Who handled the guest instruction?

**22 h · L06, L07, L08 and L11.**

Use an isolated x86 lab with KVM access. Follow [the KVM API](https://docs.kernel.org/6.12/virt/kvm/api.html) to create a tiny C virtual machine monitor. Register guest RAM, set up one vCPU and run a fixed guest that emits a byte to an unhandled I/O port, continues, then halts.

Compare `trace_kvm_exit` in the appropriate `arch/x86/kvm/{svm,vmx}` backend with `trace_kvm_userspace_exit` in `virt/kvm/kvm_main.c`. Record each return from `KVM_RUN` and annotate a guest virtual to guest physical to host physical translation.

**Pass.** Verify the byte, re-entry and halt. Account for an exit handled entirely inside KVM using a controlled instruction such as CPUID. Show why counting monitor wakeups alone misses work. Without KVM access, practise on a recorded trace and leave the live pass open.

**Transfer.** A guest runs slower after its monitor gets a CPU quota. Combine L05 and L11 with exit traces to distinguish additional guest exits from delayed host scheduling. Defend your diagnosis against a second explanation.
