# Build a processor in SystemVerilog

Start with a switch and a lamp. If the switch moves from zero to one, what will the lamp do? Change one connection in the first module, run the simulation and compare the output with your prediction. You can begin here without a board or any C experience.

Each topic has six short builds. Predict one row of a truth table or one clock edge before each run. When a check fails, find the first unexpected output. On a clocked circuit, draw the value stored just before that edge and the input the circuit sampled. Fix one thing and run again.

You will run a loop on a processor you wired and keep a pipeline correct through stalls. In the final lab you switch sides. Write the checker and see if it spots a faulty branch predictor. Come back to each return problem with a fresh file. Pick an input that would catch a plausible mistake and explain what the simulator can still miss.

## S101 · From one wire to a full adder

**Requires** none

**Goal** Change a wire, predict a row and build an adder whose entire input space fits on paper.

- **Connecting a port** — Route a switch to a lamp with one continuous assignment. → The lamp follows the switch through both positions.
- **Inverting a bit** — Light a warning when a door sensor reads zero. → Flipping the sensor flips the lamp in the opposite direction.
- **Two conditions** — Permit motion only with both keys turned. → Of the four key pairs, only 11 opens the gate.
- **Exclusive choice** — Raise a flag when two sensors disagree. → Only 01 and 10 light the flag.
- **Half adder** — Count two lit wires with a low bit and a carry. → On 11 the two outputs encode two.
- **Full adder cell** — Count a third input using two partial sums. → All eight rows satisfy `2*carry + sum = a + b + cin`.

**Challenge** Make a one-bit full adder. Find a row that catches a missing carry-in path and one that catches a lost carry from the first two inputs.

**Return** Connect two such cells on paper. Add binary 11 and 01 and explain which wire has weight four.

## S102 · Four wires and an ALU

**Requires** S101

**Goal** Carry a result through slicing, widening and selection without dropping a bit.

- **Selecting a slice** — Read the high pair of a four-bit word. → The word 1101 gives 11.
- **Joining fields** — Exchange the two pairs of a word by concatenation. → The word 1101 becomes 0111.
- **Choosing a bus** — Use a one-bit selector to route one of two words. → Opposite input patterns reveal a backwards selector.
- **Keeping the carry** — Widen an addition and split the five-bit result. → Fifteen plus one gives zero and a carry.
- **Decoding an operation** — Select a bitwise operation with a fully assigned combinational case. → Each operation gives the right result even when the previous operation differed.
- **Four-operation ALU** — Combine addition, AND, XOR and pass-through with a carry flag. → Arithmetic keeps its fifth bit and every other operation clears the flag.

**Challenge** Build the arithmetic logic unit and find one input pair for which all four operation results are different.

**Return** Replace pass-through with a one-bit rotate left. Predict where the high bit lands and decide whether the carry flag should report it.

## S103 · A clock, a timer and a dimmer

**Requires** S102

**Goal** Trace a register through rising edges and turn a counter into a repeating light pattern.

- **Sampling on an edge** — Capture a bit with a nonblocking assignment. → Each post-edge sample matches the bit offered for that edge.
- **Synchronous reset** — Give reset first choice over incoming data. → Reset wins even when the data bit is high.
- **Holding a value** — Load a word only on enabled edges. → Changes at the input during a pause leave the stored word untouched.
- **Wrapping counter** — Advance a two-bit phase on enabled edges. → The next enabled step after three is zero.
- **One-cycle timer** — Announce each completed group of four enabled ticks. → A pause at three delays the pulse and a pause after it clears the pulse.
- **Pulse-width modulation** — Compare a running phase against a brightness setting. → Settings zero through four give that many high samples per four-step period.

**Challenge** Drive a dimmer across a full period at each setting. Include fully dark, fully bright and a reset in the middle of a period.

**Return** Draw an eight-step version at setting five and explain how many bits the setting needs to include full brightness.

## S104 · Reading traces and catching stalls

**Requires** S103

**Goal** Use the first wrong sample to distinguish delayed data, a rejected transfer and a timeout.

- **Stage alignment** — Repair a two-register delay by tracing old and new values. → A single high input appears at the second register one edge later.
- **Transfer condition** — Accept an offer only when valid and ready coincide. → Neither signal by itself counts as progress.
- **Payload capture** — Save only the last accepted word. → A stalled offer cannot overwrite a previous transfer.
- **Sticky event flag** — Remember an event until it is acknowledged. → A new event wins over a simultaneous acknowledgement.
- **Saturating age** — Count consecutive waits and stop at three. → A fourth wait cannot wrap back to zero.
- **Stall watchdog** — Detect three missed transfers in a row and clear on progress or idle. → The alarm starts on the third stalled edge, holds on longer stalls and clears on recovery.

**Challenge** Build the watchdog and label every sample in a trace with two short stalls, one long stall and a successful transfer.

**Return** Change the rule so a timeout remains visible until acknowledged. Choose the winner when a new timeout and acknowledgement coincide.

## S105 · A state machine that sends a byte

**Requires** S104

**Goal** Turn a single request into a timed serial frame while keeping later requests out of the current byte.

- **Remembering busy** — Move between idle and sending states on start and finish. → A held request cannot restart an active operation.
- **Capturing a request** — Latch a byte only when starting from idle. → Later changes on the data input leave the accepted byte intact.
- **Low bit first** — Shift a stored byte to expose one bit at a time. → The first two bits of 0x96 are zero then one.
- **Last-bit decision** — Count eight enabled data edges from index zero. → A pause preserves the index and the completion pulse lands on the eighth step.
- **Framing a serial line** — Sequence idle, start, data and stop symbols with named states. → A one-bit payload sits between a low start and a high stop.
- **UART transmitter** — Send a captured byte as an 8N1 frame at one clock per bit. → The line sends one start, eight low-bit-first data bits and one stop while ignoring requests made when busy.

**Challenge** Send two distinct bytes with a request in the middle of the first frame. Account for every sampled line bit and every busy edge.

**Return** Insert an even parity bit before stop. Predict the extra bit for 0x01 and 0x03 and update the busy duration.

## S106 · Catch the first broken promise

**Requires** S105

**Goal** Turn an English interface rule into a monitor and find the shortest trace that breaks it.

- **Mutual exclusion** — Raise an alarm when two clients get the same port. → Neither idle nor a single grant triggers the alarm.
- **Conditional checks** — Guard a grant check with a request assumption and expose a separate coverage bit. → A silent checker and a checker that actually watched a grant are distinguishable.
- **One edge later** — Save the previous request and check for a reply one tick later. → A reply arriving only on the request edge misses the deadline.
- **Reset cancels a promise** — Clear a pending obligation when reset arrives. → Reset wins even when a reply is overdue or a new request is present.
- **Held payload** — Compare a stalled offer with the following offer. → A changed byte on the accepting edge or a withdrawn valid signal is caught.
- **A recording monitor** — Keep a sticky fault and a separate record of a completed transfer. → A later good transfer preserves the fault until reset.

**Challenge** Monitor a producer that must hold its data through backpressure. Give the shortest failing trace and a passing trace that actually waits before transferring.

**Return** Change the deadline to two edges. Separate a missing reply from one cancelled by a reset and explain the limits of a finite simulation.

## S107 · Build a circuit that scales

**Requires** S106

**Goal** Describe a family of circuits with a width parameter and inspect the wiring at a tiny width.

- **Replicate a bit** — Gate a bus with one enable bit. → Every bit of the input gets its own copy of the enable.
- **Parameterised width** — Derive the sign extension of a narrow field from its declared width. → The most negative field and an all-ones field both retain their signs.
- **Generated wiring** — Use a generate loop to reverse a bus. → Each walking one appears at its mirror position.
- **Adjacent stages** — Connect a running parity calculation with one wire per boundary. → Every prefix has the right parity, including the first and last.
- **Carry through ones** — Generate the carry wires for adding one. → A run of low ones passes the carry exactly to its first zero.
- **Reusable incrementer** — Wire sum bits and the final carry for two differently sized counters. → Both widths wrap to zero and signal carry at their own maxima.

**Challenge** Complete one incrementer design at two widths. Sketch the hardware left when the generate loops are expanded.

**Return** Let the input carry choose between incrementing and holding. Check a one-bit instance and a non-power-of-two width.

## S108 · From carry chains to queues

**Requires** S107

**Goal** Combine small local decisions into a carry network and a queue that preserves order under pressure.

- **Generate or propagate** — Classify a pair of operand bits and predict the outgoing carry. → Test all eight combinations including a forced carry with no carry in.
- **Group carries** — Fold adjacent bit decisions into a two-bit group. → A carry from the low bit survives precisely when the high bit propagates it or generates its own.
- **Queue occupancy** — Count accepted pushes and pops, keeping the count on simultaneous transfers. → A replacement leaves the count unchanged.
- **Ready when full** — Let a full queue accept a replacement on a real pop. → An empty queue cannot pop a freshly offered item on the same edge.
- **Oldest item first** — Shift a second resident to the front on a pop. → Two distinct values leave in arrival order even across a stall.
- **Two-slot FIFO** — Combine admission, occupancy and storage. → Replacing the head of a full queue retains the old tail before the new item.

**Challenge** Drain a two-slot queue while offering fresh data on every edge. Compare the contents with a handwritten queue after every transfer, including reset.

**Return** Replace shifting with circular read and write indices. Use a trace that visits equal indices once while full and once while empty.

## S109 · A processor that runs a loop

**Requires** S108

**Goal** Build a clocked processor for a small arithmetic and branch subset of the H103 teaching machine.

- **Instruction slices** — Decode opcode, destination and source from one 16-bit instruction. → Neighbouring fields can change independently.
- **Signed immediates** — Extend the low six bits to a 32-bit addend. → Patterns 31, 32 and 63 represent 31, −32 and −1.
- **Register zero** — Write an addressed register and observe the selected register after the edge. → A write to zero disappears and other registers retain their values.
- **Arithmetic writeback** — Execute immediate and register adds using old operands. → A register can double itself and additions wrap at 32 bits.
- **Branch in instruction units** — Select the next byte address from a branch test and a signed displacement. → A taken offset of −2 at byte 12 lands at byte 10.
- **Fetch and retire** — Connect a small instruction ROM, arithmetic, branch and halt. → A countdown loop writes the expected sum and stops at the halt instruction.

**Challenge** Trace the PC, counter and running sum after each edge of the loop. Compare the retired instructions with the same arithmetic subset in H103.

**Return** Load a different loop bound and predict both the final sum and the number of taken branches. Add a zero-trip guard.

## S110 · Keep a pipeline honest

**Requires** S109

**Goal** Overlap execution and writeback while preserving the instruction order seen by the programmer.

- **Valid work** — Carry a validity bit with a result and distinguish a bubble from a real zero. → A bubble produces no committed update.
- **Read after write** — Compare a new source with a pending destination. → An invalid producer or a write to register zero creates no dependency.
- **Forward the newest value** — Bypass a pending result to a dependent addition. → Back-to-back increments use the latest value.
- **Freeze under pressure** — Keep a pending instruction through a stall. → Release commits the held result exactly once.
- **Squash younger work** — Cancel an incoming wrong-path operation while the older result retires. → The cancelled destination never receives a write.
- **Two-stage arithmetic pipeline** — Combine forwarding, stalls and squashes in a clocked instruction stream. → The committed register sequence matches a sequential model despite bubbles and interruptions.

**Challenge** Run a dependent chain through a two-stage machine with a stall and a wrong-path operation. Annotate each accepted instruction and every committed register change.

**Return** Replace bypassing with a one-cycle interlock. Compare the committed sequence and count the extra cycles on dependent and independent streams.

## S111 · Test the checker

**Requires** S110

**Goal** Build a testbench that finds a fault in a two-bit branch predictor and tells you which situations it has actually tried.

- **Transactions as packed records** — Name the old confidence and the observed branch direction in a packed struct. → A three-bit word decodes into the intended two fields for every pattern.
- **Reference function** — Write a side-effect-free model of a saturating update. → Moving up from three or down from zero keeps the same value.
- **Stimulus sweep** — Derive all eight old-state and direction combinations from a trial number. → The first and last trials exercise opposite limits.
- **Checking a delayed response** — Carry the expected confidence across a clock edge and compare next cycle. → A wrong response raises a flag exactly when due and an idle cycle creates no obligation.
- **Tracking coverage** — Accumulate an eight-bit mask of observed transactions. → Repeats leave the mask unchanged and a missing combination stays visible.
- **Self-checking scoreboard** — Compare a stream against a reference, remember any mismatch and track exercised cases. → Complete coverage and a failing comparison can occur together. Reset clears both records.

**Challenge** Build the scoreboard for a one-cycle response. Run a correct device and one that wraps at three through the same sweep. Predict which trial first tells them apart.

**Return** Change the response delay to two clocks. Trace two consecutive valid requests, a gap and a reset while a reply is pending.
