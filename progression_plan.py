"""Recommended study order, independent of learner state and installed courses.

Each group is a short sequence, with its reason at the point of the handoff.
A cpu pair denotes an inclusive, optional range in the companion CPU course.
No core topic depends on a CPU level or on completion of a whole phase.
"""

# Add to syllabus edges when planning a route to a particular goal. These
# account for the actual exercises (sometimes harder than the reading alone).
# Consecutive items in PHASES need not be prerequisites of one another.
EXTRA_BEFORE = {
    # A kernel model uses just the C covered so far, even when it previews a
    # skill whose full Linux investigation needs a working guest kernel.
    'K101': ['C101'],
    'K102': ['C102'],
    'K103': ['C103'],
    'K104': ['C104'],
    'K105': ['C104', 'K104'],
    'K106': ['C105', 'C104'],
    'K107': ['C106', 'C105'],

    # Return to the prediction in a full Linux investigation. Learners
    # coming from outside the models can still start the real lab directly.
    'L105': ['K101', 'K107'],
    'L106': ['K102'],
    'L117': ['K103'],
    'L122': ['K104'],
    'L120': ['K105'],
    'L132': ['K106'],

    # Array parameters, wide sums, comparator callbacks and links to links.
    'A101': ['C103'],
    'A103': ['C106'],
    'A106': ['C115'],
    'A107': ['C108'],
    'A108': ['C108'],
    'A120': ['A116', 'C115'],
    'A129': ['A126'],
    'A130': ['C115'],

    # The early machine and permission checks use indexed tables and masks.
    'L101': ['C102'],
    'H102': ['C102', 'L101'],
    'H101': ['C104'],
    'L103': ['C104'],
    'L104': ['C104'],

    # A real build, a ring, a nonblocking byte stream and a shutdown protocol.
    'C111': ['L101'],
    'C114': ['A107', 'A110'],
    'C116': ['L106'],
    'C117': ['C114'],
    'C119': ['C114'],
    'C121': ['H105'],
    'C123': ['L108', 'L109'],

    # Check retirement against the interpreter and branches against the model.
    'S109': ['H103'],
    'S110': ['H106'],
    'S111': ['H108'],
    'H105': ['C111', 'H104'],
    'H107': ['C114', 'H104'],
    'H109': ['C108'],
    'H122': ['C117', 'L108'],

    # Process startup, lock-order cycles, allocator accounting and incident work.
    'L108': ['C116'],
    'L113': ['L107'],
    'L118': ['A113'],
    'L121': ['C119'],
    'L137': ['A105', 'C123'],

    # The companion course supplies its own internal level and part edges.
    'P001': ['S102'],
    'P005': ['S108'],
    'P009': ['S109'],
    'P014': ['S111'],
    'P019': ['H110', 'L108'],
    'P022': ['L120'],
    'P028': ['H109', 'H117'],
    'P032': ['C116', 'L113', 'L117', 'L120'],
    'P033': ['H107'],
    'P038': ['H108', 'H117'],
    'P042': ['H104'],
    'P043': ['H116', 'H117', 'H118'],
    'P048': ['L136'],
    'P049': ['L117'],
    'P050': ['C118', 'H117'],
    'P051': ['C105', 'L135'],
    'P053': ['C104', 'C120'],
}


PHASES = [
    dict(id='first-programs', title='Trace a request', purpose=(
        'Write small C programs and use them to predict what a kernel will do with the next request.'),
        groups=[
            dict(ids=['C101', 'K101'], why=(
                'Trace one accepted request and one refusal. Reuse the same branches and functions '
                'to dispatch two system calls in a model.')),
            dict(ids=['C102', 'K102'], why=(
                'An array can remember several requests. Give two descriptors the same offset '
                'and predict which byte the second read sees.')),
            dict(ids=['L101', 'H102'], why=(
                'Use the shell to collect CPU IDs. Compare the CPUs a process can use with the '
                'cores those IDs actually share.')),
            dict(ids=['C103', 'K103'], why=(
                'Pointers let a function change its caller’s state. Use them to record who ran '
                'and how much work remains after each turn on one CPU.')),
            dict(ids=['A101'], why=(
                'Scan a trace just once. Decide which facts about the longest run must survive '
                'when the next byte arrives.')),
        ]),

    dict(id='bits', title='Follow a bit from C to a circuit', purpose=(
        'Decode packed data, then build the logic that computes a result and holds it between clock edges.'),
        groups=[
            dict(ids=['C104', 'K104', 'K105'], why=(
                'Decode fields in a command, mark free page frames with bits and split a virtual '
                'address into the indices and offset needed to find a byte.')),
            dict(ids=['H101', 'S101', 'S102'], why=(
                'Draw what happens when a sum needs one extra bit. Build a one-bit adder in '
                'SystemVerilog, then wire four bits into an arithmetic unit.')),
            dict(cpu=[1, 4], why=(
                'Rebuild the gates from NAND. Trace the carry through a wider adder and test '
                'selection, comparison and shifts one operation at a time.')),
            dict(ids=['S103'], why=(
                'Give the adder a register to build a counter. Predict the next value at '
                'each rising edge, including an edge that resets the count.')),
            dict(ids=['L102', 'L103', 'L104'], why=(
                'Follow a filename to its object. Apply the same bit masks to access decisions '
                'and check how a named user’s effective permissions change.')),
        ]),

    dict(id='buffers', title='Keep buffers within bounds', purpose=(
        'Decide which bytes are valid, who owns them and how much work each pass over them costs.'),
        groups=[
            dict(ids=['C105', 'K106'], why=(
                'A zero byte can be data. Track explicit lengths, then use one bit per '
                'device buffer to record which completions still need processing.')),
            dict(ids=['C106', 'K107'], why=(
                'An overflow can make an invalid range look small. Check a segment’s file '
                'and memory bounds before copying bytes into a program image.')),
            dict(ids=['C107', 'C108', 'C109'], why=(
                'Grow one buffer, then allocate a table. Trace which pointers survive a resize '
                'and which typed reads the C object model permits.')),
            dict(ids=['A102', 'A103', 'A104'], why=(
                'Count the cost of rescanning a range. Replace it with prefix sums or a moving '
                'window and find an input that breaks the window rule.')),
        ]),

    dict(id='checks', title='Find the first wrong result', purpose=(
        'Use a small failing input to locate a defect in C, in a circuit or at a system call boundary.'),
        groups=[
            dict(ids=['C110', 'C111', 'C112'], why=(
                'Specify what a decoder should leave unchanged on failure. Catch the first bad '
                'write in a debugger and test whether the regression check detects it.')),
            dict(ids=['S104', 'S105', 'S106'], why=(
                'Read a clock trace, then send a byte over several edges. Use the testing method '
                'from C to build a monitor that reports the first broken interface rule.')),
            dict(ids=['C113', 'L105', 'L106'], why=(
                'Read records through a C stream, trace the system calls and test which '
                'descriptors share an offset. Compare the result with the early model.')),
        ]),

    dict(id='queues', title='Choose the next item', purpose=(
        'Choose a data structure by the operations it must support, then implement the same queue in C and hardware.'),
        groups=[
            dict(ids=['C115', 'A105', 'A106'], why=(
                'Pass a comparison or a yes-or-no test to a function. Sort a batch, then find '
                'the first matching position without scanning it all.')),
            dict(ids=['A107', 'A108'], why=(
                'A lookup can lead directly to a node. Practise changing the link that owns it '
                'before combining a table and a list in a cache.')),
            dict(ids=['A109', 'A110'], why=(
                'Compare arrival order with deadline order. Work out when a queue suffices '
                'and when you need a heap to select the next event.')),
            dict(ids=['C114', 'S107', 'S108'], why=(
                'Trace wraparound in a C ring. Build reusable circuit components, then replay '
                'the queue trace with a push and a pop on the same edge.')),
            dict(cpu=[5, 8], why=(
                'Use clocked state and ready/valid transfers to build a register bank and a '
                'queue. Decide fairly between simultaneous requests.')),
        ]),

    dict(id='processor', title='Run a loop on your processor', purpose=(
        'Keep one reference trace and check that overlapping instructions still produce the right register updates.'),
        groups=[
            dict(ids=['H103', 'S109'], why=(
                'Run a counted loop in a C interpreter first. Use its arithmetic and branch '
                'trace to check the clocked processor one instruction at a time.')),
            dict(cpu=[9, 13], why=(
                'Carry the fetch, decode and execute steps over to RV64I. Include memory '
                'accesses and check where each load places its bytes.')),
            dict(ids=['H104', 'H105'], why=(
                'Inspect the assembly your compiler generated. Confirm that a timed loop '
                'still performs the work you intended to measure.')),
            dict(ids=['H106', 'S110'], why=(
                'Predict a dependency stall on paper. Feed a dependent pair to the pipeline '
                'and check for a lost, duplicated or wrong-path write.')),
            dict(ids=['H107', 'H108', 'S111'], why=(
                'Track what can retire after a bad prediction. Model a two-bit predictor, '
                'then build a checker that catches a counter wrapping at the limit.')),
            dict(cpu=[14, 18], why=(
                'Check the level 14 tool setup. Extend the pipeline to five stages, handle '
                'variable instruction lengths and test prediction against resolved branches.')),
        ]),

    dict(id='processes', title='Start and supervise a process', purpose=(
        'Follow a program from launch to exit, then investigate what happens inside a disposable guest kernel.'),
        groups=[
            dict(ids=['L107', 'C116', 'L108'], why=(
                'Trace which pipe ends survive a fork. Handle short writes before connecting '
                'a slow reader and checking when it can see end-of-file.')),
            dict(ids=['L109', 'L110'], why=(
                'Collect child exits and handle interruption in a launcher. Compare its '
                'shutdown and readiness rules with those of a supervised service.')),
            dict(ids=['A111', 'A112', 'A113'], why=(
                'Draw a process tree, then consider a service with several prerequisites. '
                'Use traversal to produce a legal start order or exhibit a cycle.')),
            dict(ids=['L113', 'L114', 'L115'], why=(
                'Use your understanding of exec and PID 1 to diagnose guest startup. Trace '
                'one read before adding and unloading a small module in that guest.')),
        ]),

    dict(id='locality', title='Measure the cost of a memory access', purpose=(
        'Change a library’s storage layout and determine which costs explain the result.'),
        groups=[
            dict(ids=['C119', 'C120'], why=(
                'Group allocations by lifetime. Hide the storage behind an interface so you '
                'can change the layout without rewriting the client.')),
            dict(ids=['H109', 'H110'], why=(
                'Label the same address trace by cache line and by page. Distinguish a '
                'cache miss, a translation miss and a fault.')),
            dict(cpu=[19, 21], why=(
                'Track outstanding instruction fetches through translation and a memory bus. '
                'Map a serial device into that address space and trace one byte.')),
            dict(ids=['H111', 'C121', 'C122'], why=(
                'Profile the original program before changing its layout. Apply the same '
                'baseline discipline to a relay that repeats a byte after a short write.')),
        ]),

    dict(id='threads', title='Hand work between threads', purpose=(
        'Build a bounded event processor and account for every record when a worker stalls or shuts down.'),
        groups=[
            dict(ids=['C117', 'L111'], why=(
                'Protect the ring with a mutex. Identify which state belongs to each worker '
                'and which objects stay shared until the last thread exits.')),
            dict(ids=['C118', 'L112'], why=(
                'Publish a slot with atomics, then put a waiting peer to sleep. Trace a '
                'notification that arrives just before the peer tries to block.')),
            dict(ids=['H116', 'H117'], why=(
                'Track ownership of a shared cache line. Separately justify when the C '
                'consumer may read the payload and the producer may overwrite it.')),
            dict(ids=['H120', 'H121'], why=(
                'Extend one slot into a ring. Compare its fixed storage with a concurrent '
                'table where a removed node may still have a reader.')),
            dict(ids=['C123'], why=(
                'Connect the tested decoder, pipe and queue. Trigger shutdown while the '
                'queue is full and reconcile every accepted and refused record.')),
        ]),

    dict(id='scheduling', title='Explain why a task waited', purpose=(
        'Separate policy choices, time spent ready to run and time spent blocked on another task.'),
        groups=[
            dict(ids=['A114', 'A115', 'A116'], why=(
                'Reuse graph traversal to study connectivity and path cost. '
                'Test when taking the cheapest available choice can be justified.')),
            dict(ids=['L116', 'L117'], why=(
                'Return to the four-task scheduler model. Measure timer expiry and actual '
                'dispatch separately to explain a missed deadline.')),
            dict(ids=['L118', 'L119'], why=(
                'Draw the lock acquisition graph and check it for cycles. Then trace how '
                'a reader can still hold a reference after a writer removes a registry entry.')),
            dict(ids=['L120'], why=(
                'A memory access can block too. Revisit the page walk and separate a cached '
                'translation from a fault requiring kernel work.')),
            dict(cpu=[22, 27], why=(
                'Implement trap entry, interrupt delivery and privilege checks. Extend the '
                'earlier page walk to three levels and test stale translations.')),
        ]),

    dict(id='budgets', title='Work within a memory budget', purpose=(
        'Explain where memory went and decide how much state is worth keeping for the next query.'),
        groups=[
            dict(ids=['L121', 'L122'], why=(
                'Compare live C objects with their backing pages. Use a buddy allocator '
                'to show why enough free bytes may still leave a large request unsatisfied.')),
            dict(ids=['L123', 'L124'], why=(
                'Build a bounded kernel pool and account for every slot. Compare its live '
                'objects with reclaim activity when a service comes under pressure.')),
            dict(cpu=[28, 32], why=(
                'Connect cache refills and atomic operations to a working system. Check '
                'the level 32 console in C on the host before attempting a Linux boot.')),
            dict(ids=['A117', 'A118'], why=(
                'Search a log split across buffers, then handle changing range totals. '
                'Measure the memory each index needs to avoid a full rescan.')),
            dict(ids=['A119', 'A120', 'A121'], why=(
                'Reuse answers to repeated subproblems. Add rewards to the earlier greedy '
                'schedule, then impose a fixed capacity and trace which choices still fit.')),
        ]),

    dict(id='parallelism', title='Scale a computation', purpose=(
        'Identify independent work, preserve the required order and measure where parallel speedup stops.'),
        groups=[
            dict(ids=['H112', 'H113', 'H114'], why=(
                'Vectorise a scalar loop and check the leftover elements. Set an error '
                'budget before changing the order of floating-point operations.')),
            dict(cpu=[33, 37], why=(
                'Revisit the reorder buffer. Assign physical registers, dispatch two '
                'instructions and trace which operands are ready for execution.')),
            dict(ids=['A122', 'A123', 'A124'], why=(
                'Draw the dependencies of a grid, a subsequence and an interval table. '
                'Mark which entries you can compute together without reading unfinished results.')),
            dict(cpu=[38, 42], why=(
                'Recover from a bad branch or load without publishing a wrong store. At '
                'level 42, assemble the short RISC-V loop with RISC-V binutils before booting it.')),
            dict(ids=['H115', 'H118', 'H119'], why=(
                'Map workers to memory, split the computation and time a heat simulation. '
                'Check a second grid size to expose a layout that only worked by chance.')),
            dict(cpu=[43, 47], why=(
                'Follow one shared line across cores, then add prefetching and event '
                'counters to test a prediction about that traffic.')),
        ]),

    dict(id='storage', title='Follow a write to a device', purpose=(
        'Trace a file update through the kernel and determine what survives interruption.'),
        groups=[
            dict(ids=['L125', 'L126', 'L127'], why=(
                'Resolve the pathname, identify the cached pages and track the resulting '
                'requests. Keep buffers alive even when completions arrive out of order.')),
            dict(ids=['L128', 'L129', 'L130'], why=(
                'Decode a scratch filesystem image. Use that view to predict what journal '
                'recovery, a temporary mount or a snapshot can restore.')),
            dict(ids=['L131', 'L132'], why=(
                'Build a pollable device in the guest. Compare its interrupt and DMA '
                'completion trace with the first C model of buffer ownership.')),
        ]),

    dict(id='isolation', title='Track state across boundaries', purpose=(
        'Decide which state a computation needs to carry forward and which state a guest is allowed to observe.'),
        groups=[
            dict(ids=['A125', 'A126'], why=(
                'Specify exactly what must cross a tree edge or the frontier of a grid. '
                'Use the smaller dimension to keep the number of states manageable.')),
            dict(ids=['A127', 'A128'], why=(
                'Carry just enough matching history to exclude a forbidden string. Then '
                'check an optimised recurrence against every state of a small slow version.')),
            dict(ids=['L135', 'L136'], why=(
                'Apply the earlier scheduling and memory budgets to an isolated process. '
                'Trace how a virtual CPU handles an address that needs a second translation.')),
            dict(cpu=[48, 50], why=(
                'Trace a guest fault through both translations. Write the hypervisor in '
                'small RISC-V assembly parts, then follow one shared line under SMP Linux.')),
            dict(cpu=[51, 52], why=(
                'Use C to track what was measured at startup and which data crosses '
                'the protected service boundary.')),
        ]),

    dict(id='delivery', title='Defend a working system', purpose=(
        'Deliver a service under load, diagnose an unfamiliar failure and explain your choices on unseen problems.'),
        groups=[
            dict(ids=['H122', 'L133', 'H123'], why=(
                'Replay a numbered stream over local IPC. Locate each step needed to '
                'connect to a service before implementing the same protocol over TCP.')),
            dict(ids=['H124', 'L134'], why=(
                'Add slow clients and a stalled frame. Trace both endpoints to distinguish '
                'an overloaded event loop from a delay in the network stack.')),
            dict(ids=['H125', 'H126'], why=(
                'Account for packets from the device queue to the receiver. Measure '
                'latency from scheduled arrival so overload cannot hide missing work.')),
            dict(ids=['H127', 'L137'], why=(
                'Test the feed handler on an unseen load, then investigate a separate '
                'kernel incident. Defend each repair with a counterexample and a replay.')),
            dict(cpu=[53, 54], why=(
                'These final checks use Python. Practise parsing bytes and JSON before '
                'verifying an enclave report and evaluating the full simulated release.')),
            dict(ids=['A129', 'A130'], why=(
                'Remove the topic labels. Start with a small independent checker, then '
                'take the six timed rounds on separate days and record the first mistake.')),
        ]),
]
