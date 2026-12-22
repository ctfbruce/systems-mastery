"""Fade the worked examples into complete circuit blocks before independent builds.

Keep ports, reference implementations, traces and evidence in the source lessons.
Only the learner-facing fields below change in the new guided revision.
"""
from textwrap import dedent, indent

from . import sv_begin, sv_advanced, sv_verification


_LESSONS = {
    lesson['skill']: lesson
    for unit in sv_begin.UNITS + sv_advanced.UNITS + sv_verification.UNITS
    for lesson in unit['lessons']
}
SUPPORTED = {}


def _block(skill, minutes, body, *, prompt=None, hints=None, theory=None):
    """Reuse the exact port list. Keep reset and idle behavior runnable on the first try."""
    lesson = _LESSONS[skill]
    ports, end, _ = lesson['starter'].partition('\n);')
    if not end or not ports.startswith('module dut('):
        raise ValueError(f'Check the module header for {skill}')
    margin = ports.splitlines()[1].split('input')[0]
    starter = ports + end + '\n' + indent(dedent(body).strip(), margin) + '\nendmodule\n'
    changes = dict(starter=starter, minutes=minutes)
    if prompt is not None:
        changes['prompt'] = prompt
    if hints is not None:
        changes['hints'] = hints
    if theory is not None:
        changes['theory'] = theory
    SUPPORTED['step-' + skill.lower().replace('.', '-')] = changes


# From selecting slices to describing a whole combinational block.
_block('S102.4', 4, """
    logic [4:0] total;
    assign total = {1'b0, a} + {1'b0, b};
    assign y = 4'd0;
    assign carry = 1'b0;
""", hints=[
    "`y` needs four adjacent bits from `total`. Count their positions from zero on the right.",
    "Use a range ending at zero for `y`. The one bit outside that range is `total[4]`.",
])

_block('S102.5', 6, """
    always_comb begin
      case (op)
        2'd0: y = a & b;
        // Add the other operations here.
        default: y = a;
      endcase
    end
""", prompt=(
    "Select the bitwise operation with `op`. Use 0 for AND, 1 for OR, 2 for XOR and 3 for inverting "
    "`a`. Give `y` a value for every code. Predict code 2 on 1010 and 0011."
), hints=[
    "Use the AND line as a pattern. Write one branch each for `2'd1` and `2'd2`.",
    "Use `|` for OR and `^` for XOR. Once codes 0 through 2 have branches, `default` can invert `a` with `~`.",
])

_block('S102.6', 9, """
    always_comb begin
      carry = 1'b0;
      y = a;
      // Select the operations here. These defaults handle code 3.
    end
""")

# Leave the clock boundary visible while the learner implements the update rules.
_block('S103.4', 4, """
    always_ff @(posedge clk) begin
      if (rst) phase <= 2'd0;
      // Add the enabled update.
    end
""", hints=[
    "Keep reset first. An `else if` can enable the update only when `en` is high.",
    "Use `phase + 2'd1` as the new value. With no assignment on a pause the register holds its value.",
])

_block('S103.5', 6, """
    always_ff @(posedge clk) begin
      if (rst) begin
        phase <= 2'd0;
        pulse <= 1'b0;
      end else begin
        // Advance the counter and report each wrap.
        pulse <= 1'b0;
      end
    end
""", hints=[
    "Only `phase` holds on a pause. Assign `pulse` on every edge so a pause can turn it off.",
    "Keep the enabled increment. For the pulse, combine `en` with a test for old `phase == 2'd3`.",
])

_block('S103.6', 8, """
    always_ff @(posedge clk) begin
      phase <= 2'd0;
    end
    assign led = 1'b0;
""")

_block('S104.4', 5, """
    always_ff @(posedge clk) begin
      if (rst) pending <= 1'b0;
      // Decide which event wins.
    end
""", hints=[
    "Rank reset, arrival and acknowledgement by priority. Only the highest active branch will run.",
    "After reset, put `else if (arrived)` before `else if (ack)`. A register holds when no branch assigns it.",
])

_block('S104.5', 6, """
    always_ff @(posedge clk) begin
      if (rst) age <= 2'd0;
      // Handle both the end of a wait and another stalled edge.
    end
""", hints=[
    "Either reset or a low `stalled` input should take you back to zero. One condition can cover both.",
    "Use `rst | !stalled` for clearing. Allow the increment only when the old age is below `2'd3`.",
])

_block('S104.6', 9, """
    logic stalled;
    assign stalled = 1'b0;
    always_ff @(posedge clk) begin
      age <= 2'd0;
    end
    assign alarm = 1'b0;
""", prompt=(
    "Count consecutive rising edges with `valid` high and `ready` low. Stop `age` at three. Raise "
    "`alarm` from the third stalled edge onward. Reset, idle or a transfer clears both. Predict the "
    "alarm for four stalls and a transfer."
), hints=[
    "First wire `stalled` and build the saturating counter. Look for ages 1, 2, 3, 3, 0.",
    "Use `valid & !ready` for waiting. Clear on reset or the end of a wait. A continuous comparison "
    "of `age` with `2'd3` lets the alarm see the updated count.",
])

_block('S105.4', 6, """
    always_ff @(posedge clk) begin
      index <= 3'd0;
      done <= 1'b0;
    end
""", hints=[
    "Reuse the timer pulse from S103, this time with eight bit positions. Reset takes priority over `en`.",
    "Advance the three-bit index only when enabled. On every non-reset edge, set `done` from `en` AND "
    "the test for old index 7.",
])

_block('S105.5', 9, """
    localparam logic [1:0] IDLE = 0, START = 1, DATA = 2, STOP = 3;
    logic [1:0] state;
    logic saved;

    always_ff @(posedge clk) begin
      if (rst) state <= IDLE;
      else case (state)
        IDLE: if (start) begin
          // Capture the bit and start the frame.
          state <= IDLE;
        end
        // Add the next two transitions.
        default: state <= IDLE;
      endcase
    end
    assign busy = (state != IDLE);
    assign tx = (state == START) ? 1'b0 :
                (state == DATA) ? saved : 1'b1;
""", prompt=(
    "On an idle `start` capture `data` and drive `tx` low for START. Send the saved bit for DATA, "
    "then a high STOP, each for one clock. Keep `busy` high for all three periods and ignore starts "
    "while busy. Return to idle with `tx` high. Reset returns to idle from any state. "
    "For a zero bit, how long is the low stretch?"
), hints=[
    "The output wires translate state into line levels. Write the sequence of states first, then "
    "decide when `saved` must capture the input.",
    "In the idle start branch, update `saved` and enter START together. Add cases for START going "
    "to DATA and DATA going to STOP. The default handles STOP.",
])

_block('S105.6', 14, """
    localparam logic [1:0] IDLE = 0, START = 1, DATA = 2, STOP = 3;
    logic [1:0] state;
    logic [7:0] saved;
    logic [2:0] index;

    always_ff @(posedge clk) begin
      if (rst) state <= IDLE;
      // Capture a byte, frame it and advance through its bits.
    end
    assign busy = (state != IDLE);
    assign tx = (state == START) ? 1'b0 :
                (state == DATA) ? saved[0] : 1'b1;
""", theory=(
    "A UART (universal asynchronous receiver/transmitter) sends bits over a serial line. Here one "
    "clock equals one bit period. 8N1 means eight data bits, no parity and one stop bit. Reuse the "
    "single-bit frame and spend eight periods in DATA. The output wire reads the low bit of `saved`. "
    "During DATA, `index` names the bit on the wire right now."
), hints=[
    "Accept a byte only in IDLE. Capture it, clear `index` and enter START together. Move from START "
    "to DATA without shifting so the first DATA period shows bit zero.",
    "Inside DATA, enter STOP when `index` is 7. Otherwise shift `saved` right once with `>> 1` and "
    "increment `index`. Let STOP return to IDLE on its own edge.",
])

# Independent state updates, then a complete multi-edge monitor.
_block('S106.4', 6, """
    logic pending;
    always_ff @(posedge clk) begin
        if (rst) begin
            late <= 0;
            pending <= 0;
        end else begin
            // Save a new obligation while checking the old one.
            late <= 0;
        end
    end
""", prompt=(
    "Raise `late` on each rising edge where the previous edge had a request and the current edge "
    "lacks an acknowledgement. Reset clears `late` and cancels all requests up to and including "
    "the reset edge. Which edge first reports a fault if `req` stays high and `ack` low after reset?"
), theory=(
    "The logical AND operator `&&` gives a one-bit verdict. Both conditions must hold. Here you "
    "need a request remembered from the last edge and no acknowledgement now. A reset cancels "
    "both an old request and one arriving on the reset edge."
), hints=[
    "Use `pending` to remember whether a request arrived on the last edge, regardless of the old acknowledgement.",
    "Save `req` each non-reset edge. In the same block, test the old `pending` together with the current `!ack`.",
])

_block('S106.5', 8, """
    logic waiting;
    logic [7:0] saved;
    always_ff @(posedge clk) begin
        if (rst) begin
            waiting <= 0;
            saved <= 0;
            bad <= 0;
        end else begin
            // Record the current offer and check the previous one.
            bad <= 0;
        end
    end
""", theory=(
    "After an offer finds `ready=0` it must stay valid with the same byte at the next edge. "
    "Even a receiver that wakes up now is entitled to the old byte. Logical OR (`||`) detects "
    "either kind of failure. Put the two alternatives in parentheses before combining them with `&&`."
), hints=[
    "Remember `data` and whether `valid && !ready` held. Every new stalled edge creates a new check.",
    "Use old `waiting` to enable the check, even if `ready` is high now. Either `!valid` or "
    "`data != saved` breaks the promise. Write a fresh verdict each edge.",
])

_block('S106.6', 11, """
    logic waiting;
    logic [7:0] saved;

    always_ff @(posedge clk) begin
        if (rst) begin
            waiting <= 0;
            saved <= 0;
            bad <= 0;
            seen <= 0;
        end
        // Store the history and update both sticky flags.
    end
""", hints=[
    "Rebuild the one-edge check using `waiting` and `saved`. A transfer tests the current `valid` "
    "and `ready` independently. Both events can occur together.",
    "For each flag, OR its old value with this edge's event. The saved wait and byte must still "
    "update on every normal edge.",
])

# First one generated cell, then the whole chain.
_block('S107.4', 7, """
    logic [4:0] p;
    assign p[0] = 0;
    for (genvar i = 0; i < 4; i++) begin : parity
        // Drive the next boundary from this bit and the previous boundary.
        assign p[i+1] = 0;
    end
    assign odd = 4'b0;
""", hints=[
    "A one at position 0 alone makes every output bit high. Each cell must see the parity leaving "
    "the cell to its right.",
    "Combine `p[i]` and `x[i]` with XOR. Output bit 0 reads `p[1]`, so the four outputs form a "
    "slice ending at index 1.",
])

_block('S107.5', 9, """
    logic [5:0] c;
    assign c[0] = 0;
    // Generate the five carry links.
    assign carries = 5'b0;
""", hints=[
    "Seed `c[0]` with the one you want to add. Generate one cell for each input bit with "
    "`for (genvar i = 0; i < 5; i++)`.",
    "A carry leaves cell `i` only when `c[i]` and `x[i]` are both high. Drive `c[i+1]` and expose "
    "the five outgoing carries, excluding the seed.",
])

_block('S108.4', 6, """
    assign pop = 1'b0;
    assign push = 1'b0;
""")

_block('S108.5', 11, """
    logic [7:0] head, tail;
    assign front = count == 0 ? 0 : head;
    always_ff @(posedge clk) begin
        if (rst) begin
            count <= 0;
            head <= 0;
            tail <= 0;
        end else begin
            count <= count + push - pop;
            // Move the older byte if needed and store each arrival.
        end
    end
""", theory=(
    "`push` and `pop` now name accepted actions. Start with two bytes, A at the head and B at the "
    "tail. When A leaves, B moves to the front even if C arrives. Nonblocking assignments can "
    "read old B and store C together. If A was alone, C becomes the front immediately."
), prompt=(
    "Store two bytes in arrival order. `pop` and `push` are already accepted actions. Remove the "
    "oldest byte on a pop, then append `data` on a push. Show the new count and front, using zero "
    "for an empty front. Reset empties the queue. Starting full, predict the front after both actions."
), hints=[
    "On a pop with two bytes queued, copy the old tail into the head. A push can also happen on "
    "that edge, so handle it in a separate `if`.",
    "On a push, count the old bytes left after any pop. If `count - pop` is zero, write `data` "
    "to the head. Otherwise write it to the tail.",
])

_block('S108.6', 16, """
    logic [7:0] head, tail;
    assign front = count == 0 ? 0 : head;
    wire pop = 1'b0;
    wire push = 1'b0;

    // Event outputs describe the edge just taken.
    always_ff @(posedge clk) begin
        if (rst) begin
            accepted <= 0;
            popped <= 0;
            sent <= 0;
        end else begin
            accepted <= push;
            popped <= pop;
            sent <= pop ? head : 0;
        end
    end

    always_ff @(posedge clk) begin
        if (rst) begin
            count <= 0;
            head <= 0;
            tail <= 0;
        end
        // Update queue contents on accepted actions.
    end
""", hints=[
    "Derive `pop` first, then allow `push` when the queue has space or a pop frees space. The "
    "event registers already report these decisions with the departing byte.",
    "Adjust `count` by pushes minus pops. On a full pop move the tail forward. Separately, place "
    "a push in the head if no old bytes remain and in the tail otherwise.",
])

# The final units leave the register file and reset loop in place.
_block('S109.3', 7, """
    logic [31:0] regs [0:7];
    assign value = 0;

    always_ff @(posedge clk) begin
        if (rst) begin
            for (int i = 0; i < 8; i++) regs[i] <= 0;
        end
        // Add one guarded write.
    end
""", theory=(
    "`logic [31:0] regs [0:7]` holds eight words of 32 bits each. The reset loop uses `int i` "
    "as a word number. All eight writes take effect on the same edge. Use an index such as "
    "`regs[3]` to read one word. A continuous read also sees a write that just took effect."
), hints=[
    "Use `regs[probe]` as a continuous read. The probe can select a different word from the write address.",
    "Write `regs[dst]` only on a non-reset edge with `en` high and `dst != 0`.",
])

_block('S109.4', 11, """
    wire [3:0] op = inst[15:12];
    wire [2:0] d = inst[11:9];
    wire [2:0] s = inst[8:6];
    wire [31:0] imm = {{26{inst[5]}}, inst[5:0]};
    logic [31:0] regs [0:7];

    assign value = regs[probe];
    always_ff @(posedge clk) begin
        if (rst) begin
            for (int i = 0; i < 8; i++) regs[i] <= 0;
        end
        // Write the instruction result, protecting r0.
    end
""", prompt=(
    "Read `op, d, s, imm` as 4, 3, 3 and 6 bits, high first. Execute one instruction per rising edge. "
    "For op 0 write `r[s]` plus the signed immediate into `r[d]`. For op 1 write `r[s]` plus old "
    "`r[d]` into `r[d]`. Keep 32 bits. Reset clears all eight words. Keep r0 zero. Show the probed "
    "register after the edge. Can r1 double itself?"
), hints=[
    "Guard both writes with `d != 0`. In each addition read `regs[s]` and choose the other operand "
    "using `op`.",
    "Use nonblocking writes to `regs[d]`. Add `imm` for ADDI and the old `regs[d]` for ADD. "
    "Even when the two register numbers match, both reads see the old value.",
])

_block('S109.5', 7, """
    wire [15:0] disp = 16'd0;
    assign next_pc = pc;
""", theory=(
    "The program counter (PC) counts bytes. A branch offset counts two-byte instructions relative to "
    "the next PC. To preserve a negative offset, extend it to 16 bits by copying the sign bit into "
    "the ten new positions before doubling it."
), hints=[
    "Start from `pc + 16'd2` for both paths. The extra displacement is zero unless `take` is high.",
    "Concatenate `{10{offset[5]}}` with the original six bits to make `disp`. A left shift by one "
    "then converts the instruction count to bytes.",
])

_block('S109.6', 20, sv_advanced._FIELDS + """
    assign counter = regs[1];
    assign total = regs[2];

    always_ff @(posedge clk) begin
        if (rst) begin
            pc <= 0;
            halted <= 0;
            for (int i = 0; i < 8; i++) regs[i] <= 0;
        end else if (!halted) begin
            // Execute the decoded instruction here.
        end
    end
""", theory=(
    "Program memory supplies `inst` before every rising edge. The starter decodes the fields "
    "and handles reset. Write the execution logic. First predict one edge by hand. At PC 6, "
    "`0x423d` is a branch testing r1 with offset −3. The next address is 8 if r1 is zero "
    "and 8 + 2 × (−3) = 2 otherwise. Check both paths, then check what happens after HALT."
))

_block('S110.3', 8, """
    wire hazard = 1'b0;
    wire [31:0] operand = old_data;
    assign sum = operand;
""", hints=[
    "The pending write matters only if its destination equals `src` and that register can be written.",
    "Use `hazard ? new_data : old_data` as the operand. Sign-extend `imm` by copying bit 5 into "
    "the 26 high positions before adding.",
])

_block('S110.4', 9, """
    logic pending;
    logic [7:0] saved;

    always_ff @(posedge clk) begin
        if (rst) begin
            pending <= 0;
            saved <= 0;
            wrote <= 0;
            value <= 0;
        end
        // Distinguish a stall from a free edge.
    end
""", hints=[
    "During a stall clear only `wrote` and `value`. With no assignments, the two internal registers hold.",
    "On a free edge copy old `pending` to `wrote` and use it to choose `saved` or zero. Capture "
    "`valid` and `data` in the same block.",
])

_block('S110.5', 9, """
    logic pending;
    logic [7:0] saved;

    always_ff @(posedge clk) begin
        if (rst) begin
            pending <= 0;
            saved <= 0;
            wrote <= 0;
            value <= 0;
        end
        // Retire the older operation and decide what enters the slot.
    end
""", hints=[
    "Try a valid byte 5, then a killed byte 8, then an idle edge. The last two output values should "
    "be 5 and 0.",
    "Report the old `pending` and its byte as before. For the next edge remember `valid && !kill` "
    "alongside the incoming data.",
])

_block('S110.6', 20, """
    logic [31:0] regs [0:7];
    logic pending;
    logic [2:0] pd;
    logic [31:0] saved;
    wire [31:0] delta = {{26{imm[5]}}, imm};
    // Select the operand here, forwarding when needed.

    always_ff @(posedge clk) begin
        if (rst) begin
            for (int i = 0; i < 8; i++) regs[i] <= 0;
            pending <= 0;
            pd <= 0;
            saved <= 0;
            wrote <= 0;
            dst <= 0;
            result <= 0;
        end
        // Hold on stalls. Otherwise retire and capture together.
    end
""", prompt=(
    "Compute `r[d] = r[s] + signed six-bit imm` modulo 2³². On a free edge write the pending result "
    "to its register and capture the incoming instruction. Forward a pending result when it supplies "
    "the source. Accept only valid, un-killed instructions with a nonzero destination. A kill leaves "
    "the older write intact.\n\n"
    "A stall freezes both stages and prevents any write. Report `wrote`, `dst` and `result` for "
    "each write, all zero otherwise. Reset overrides stalls and clears all state."
), hints=[
    "First implement retirement. On a free edge use old `pending`, `pd` and `saved` to report and "
    "commit the write. A stall clears just the three event outputs.",
    "If `pending && pd == s`, read `saved` instead of `regs[s]`. Store that operand plus `delta` "
    "alongside `d`. Set the next pending bit only for `valid && !kill && d != 0`.",
])

# Build the request generator, checker and coverage monitor before combining them.
_block('S111.3', 7, """
    always_ff @(posedge clk) begin
        if (rst) trial <= 0;
    end
    assign prior = 0;
    assign taken = 0;
""", prompt=(
    "Reset selects trial 0. On each rising edge with `advance=1` increment `trial` by one, wrapping "
    "after 7. Hold on pauses. Take `prior` from the high pair and `taken` from the low bit. Which "
    "requests do trials 0 and 7 test?"
), hints=[
    "Advance a three-bit register on enabled edges. Its width handles the wrap from seven to zero.",
    "Connect the outputs continuously so they reflect the updated trial. The high pair is `trial[2:1]`.",
])

_block('S111.4', 9, """
    logic pending;
    logic [1:0] expected;

    always_ff @(posedge clk) begin
        if (rst) begin
            pending <= 0;
            expected <= 0;
            bad <= 0;
        end
        // Schedule the new check while resolving the previous one.
    end
""", theory=(
    "A valid request on edge A supplies `want`. Its reply arrives at the very next edge B, even "
    "if B has no request. Remember A in two registers. The case inequality operator `!==` also "
    "detects an unknown bit against a known value."
))

_block('S111.5', 9, """
    wire [2:0] slot = {prior, taken};
    always_ff @(posedge clk) begin
        if (rst) seen <= 0;
    end
    assign complete = 1'b0;
""", theory=(
    "Eight requests could all be copies of the same one. Give each distinct request a bit in "
    "`seen`. For example, `prior=2` and `taken=1` select bit 5, worth 32. A single `&` placed "
    "before a vector combines all its bits with AND. This is called reduction AND."
), hints=[
    "OR a new mark into the old mask only on valid edges. Marking the same bit twice changes nothing.",
    "Shift `8'b1` left by `slot` to make the mark. A continuous reduction AND, `&seen`, reports "
    "when the updated mask is full.",
])

_block('S111.6', 16, sv_verification._MODEL + """
    logic pending;
    logic [1:0] expected;

    always_ff @(posedge clk) begin
        if (rst) begin
            pending <= 0;
            expected <= 0;
            failed <= 0;
            seen <= 0;
        end
        // Check the due reply and record the current request.
    end
    assign complete = 1'b0;
""")
