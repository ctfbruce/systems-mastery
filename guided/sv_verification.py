"""S111. Check a delayed branch-counter update and record which inputs ran."""

from itertools import product

from .sv_advanced import _step


# A hand-written table, independent of the arithmetic in the learner's model.
# Each pair lists the results on not taken, then taken.
_ANSWERS = (0, 1, 0, 2, 1, 3, 2, 3)
_FIELDS = [('prior', 2), ('taken', 1)]
_REQUEST = [('rst', 1), ('valid', 1), *_FIELDS]
_COVERAGE = [('seen', 8), ('complete', 1)]
_MODEL = """
    function automatic logic [1:0] update(
        input logic [1:0] state_in, input logic went
    );
        if (went)
            update = (state_in == 3) ? state_in : state_in + 2'd1;
        else
            update = (state_in == 0) ? state_in : state_in - 2'd1;
    endfunction
"""


def _sweep():
    trial = 0
    for rst, advance in [(1, 1), (0, 0), *[(0, 1)] * 7, (0, 0), (0, 1),
                         (0, 1), (0, 0), (0, 1), (1, 0), (0, 1)]:
        trial = 0 if rst else (trial + advance) % 8
        yield rst, advance, trial, *divmod(trial, 2)


def _responses():
    # The first few edges tell a story. Send A and B, then check B in a gap.
    events = [(1, 0, 0, 0), (0, 1, 2, 0), (0, 1, 3, 2), (0, 0, 1, 0),
              (0, 0, 0, 3), (0, 1, 1, 0), (1, 1, 3, 0), (0, 0, 0, 2)]
    for wanted, reply in product(range(4), repeat=2):
        events.extend([(0, 1, wanted, 0), (0, 1, wanted, reply), (0, 0, 0, reply)])
    due = None
    for rst, valid, want, reply in events:
        yield rst, valid, want, reply, int(not rst and due is not None and reply != due)
        due = want if valid and not rst else None


def _coverage():
    # Leave every possible hole in turn. An invalid request cannot fill it.
    for missing in range(8):
        yield 1, 1, *divmod(missing, 2), 0, 0
        visited = set()
        for trial in [5, 5, 0, 1, 2, 3, 4, 6, 7, missing]:
            valid = int(trial != missing)
            if valid:
                visited.add(trial)
            yield 0, valid, *divmod(trial, 2), sum(2**n for n in visited), 0
        yield 0, 1, *divmod(missing, 2), 255, 1
        yield 0, 0, 0, 0, 255, 1


def _streams():
    # Hold the stimulus fixed. Only the final reply changes between these runs.
    for wrap in (False, True):
        yield 1, 0, 0, 0, 0
        for trial in range(8):
            reply = _ANSWERS[trial - 1] if trial else 0
            yield 0, 1, *divmod(trial, 2), reply
        yield 0, 0, 0, 0, 0 if wrap else 3

    # A fresh checker for every possible request/reply pair. Follow with a
    # correct reply and a gap so a one-cycle fault flag cannot pass as sticky.
    for trial, reply in product(range(8), range(4)):
        yield 1, 1, 3, 1, 0
        yield 0, 1, *divmod(trial, 2), 0
        yield 0, 1, 1, 1, reply
        yield 0, 0, 0, 1, 2
        yield 0, 0, 3, 1, 0

    # Reset must defeat a bad response and cancel the newly offered request.
    yield 1, 0, 0, 0, 0
    yield 0, 1, 3, 1, 0
    yield 1, 1, 2, 1, 0
    yield 0, 0, 1, 0, 2  # differs from both reset zero and a stale 3
    yield 0, 1, 0, 0, 2
    yield 0, 0, 3, 1, 0


def _scoreboard():
    seen = failed = 0
    due = None
    for rst, valid, prior, taken, reply in _streams():
        if rst:
            seen = failed = 0
            due = None
        else:
            if due is not None and due != reply:
                failed = 1
            trial = 2 * prior + taken
            if valid:
                seen |= 1 << trial
            due = _ANSWERS[trial] if valid else None
        yield rst, valid, prior, taken, reply, failed, seen, int(seen == 255)


UNITS = [dict(
    topic='S111', title='Test the checker',
    intro='A branch predictor has passed seven trials. One more input can expose a bug. '
          'Build a small testbench that remembers what it tried and checks every reply.',
    lessons=[
        _step('S111.1', 'Give the bits names',
              'A processor guesses which way a branch will go. After it learns the outcome, it updates '
              'a two-bit counter. A transaction here holds the old counter and the actual outcome. '
              'In a packed struct the first field occupies the high bits.',
              'Use a packed struct so `prior` gets bits 2 and 1 of `word` and `taken` gets bit 0. '
              'What would the three bits `101` mean?',
              ['Read the struct from top to bottom as a word from left to right.',
               'Move the two-bit field above the one-bit field. Keep the assignments.'],
              'Word 5 describes counter 2 and a taken branch. A field name keeps this meaning '
              'visible wherever the transaction travels.',
              [('word', 3)], _FIELDS, [(i, *divmod(i, 2)) for i in range(8)],
              """
              typedef struct packed {
                  logic [1:0] before_count;
                  logic direction;
              } transaction_t;
              transaction_t tx;
              assign tx = word;
              assign prior = tx.before_count;
              assign taken = tx.direction;
              """,
              [('logic [1:0] before_count;\n        logic direction;',
                'logic direction;\n        logic [1:0] before_count;')]),

        _step('S111.2', 'Stop at both ends',
              'The counter ranges from 0 to 3. A taken branch moves one step up and a branch '
              'that falls through moves one step down. At either end, another step outward stays put. '
              'A reference function predicts the result using only the request.',
              'Drive `want` with a function that moves `prior` up one for `taken=1` or down one otherwise. '
              'Stop at 3 and 0. Predict the result for `prior=3` and `taken=1` before running.',
              ['Two bits can hold 0 through 3. What survives if 4 is stored in two bits?',
               'Guard each step with a conditional expression. At the upper limit keep 3 '
               'when moving up. At the lower limit keep 0 when moving down.'],
              'Ordinary two-bit arithmetic wraps from 3 to 0. The reference must deliberately '
              'preserve 3 there. It reads no response from the device being checked.',
              _FIELDS, [('want', 2)],
              [(*divmod(i, 2), answer) for i, answer in enumerate(_ANSWERS)],
              _MODEL + """
    assign want = update(prior, taken);
              """,
              [('(state_in == 3) ? state_in : ', ''), ('(state_in == 0) ? state_in : ', '')]),

        _step('S111.3', 'Visit every request',
              'Four counter values and two outcomes give eight trials. Count from 000 through 111. '
              'The low bit changes every step. The other two bits change every second step.',
              'Repair the sweep. Reset selects trial 0. On each rising edge with `advance=1` '
              'increment by one, wrapping after 7. Hold on pauses. Take `prior` from the high pair '
              'and `taken` from the low bit. Which requests do trials 0 and 7 test?',
              ['The trial register is three bits wide. Let its width handle the wrap.',
               'A step of two skips half the inputs. Use the high pair for the old counter.'],
              'Trials 0 and 7 ask the counter to step past its lower and upper limits. '
              'A sweep of only even trials would miss every taken branch.',
              [('rst', 1), ('advance', 1)], [('trial', 3), *_FIELDS], _sweep(),
              """
              always_ff @(posedge clk) begin
                  if (rst) trial <= 0;
                  else if (advance) trial <= trial + 3'd1;
              end
              assign prior = trial[2:1];
              assign taken = trial[0];
              """, [("trial + 3'd1", "trial + 3'd2"), ('trial[2:1]', 'trial[1:0]')], seq=True),

        _step('S111.4', 'Check the reply in the gap',
              'A valid request on edge A supplies `want`. Its reply arrives at the very next edge B, '
              'even if B has no request. The supplied registers remember A. '
              'The case inequality operator `!==` also detects an unknown bit against a known value.',
              'For each valid request compare its `want` with `reply` at the next rising edge. '
              'Raise `bad` only when a reply is due and incorrect. Reset clears all state and ignores '
              'requests and replies. Try two requests followed by an idle edge.',
              ['Think of `valid` as scheduling a check one edge in the future.',
               'Compare `reply` with the saved value. Guard the comparison with the saved valid bit. '
               'Nonblocking assignments let you read both old values on this edge.'],
              'Two consecutive requests can create two consecutive checks. The second comparison '
              'still happens on an otherwise idle edge. A later clean edge clears this flag.',
              [('rst', 1), ('valid', 1), ('want', 2), ('reply', 2)], [('bad', 1)], _responses(),
              """
              logic pending;
              logic [1:0] expected;
              always_ff @(posedge clk) begin
                  if (rst) begin
                      pending <= 0;
                      expected <= 0;
                      bad <= 0;
                  end else begin
                      pending <= valid;
                      expected <= want;
                      bad <= pending && (reply !== expected);
                  end
              end
              """, [('pending && (reply !== expected)', 'valid && (reply !== want)')], seq=True),

        _step('S111.5', 'Find the missing case',
              'Eight requests could all be copies of the same one. Give each distinct transaction '
              'a bit in `seen`. The pair `{prior, taken}` selects that bit. '
              'For example, `prior=2` and `taken=1` sets bit 5, worth 32.',
              'On each valid edge set the bit of `seen` indexed by `{prior, taken}`. Keep every mark '
              'until synchronous reset. Raise `complete` when all eight bits are high. '
              'Predict the mask after trials 5, 5, 0.',
              ['OR a new mark into the old mask. Marking the same bit twice changes nothing.',
               'Use reduction AND to ask whether every bit in the updated mask is 1.'],
              'The mask is 33. Two different trials ran. With 255 you have covered all requests '
              'but you still need the replies to judge the device.',
              _REQUEST, _COVERAGE, _coverage(),
              """
              wire [2:0] slot = {prior, taken};
              always_ff @(posedge clk) begin
                  if (rst) seen <= 0;
                  else if (valid) seen <= seen | (8'b1 << slot);
              end
              assign complete = &seen;
              """, [("seen | (8'b1 << slot)", "8'b1 << slot"), ('&seen', '|seen')], seq=True),

        _step('S111.6', 'Catch a predictor that wraps',
              'A scoreboard pairs each expected result with the device reply. Two runs send the same '
              'eight trials. One device wraps at the top. Look at the edge after the last request. '
              'What can you say when all coverage bits are set but one answer is still pending?',
              'On each valid edge mark `seen` at index `{prior, taken}`. Set `complete` when all bits are set. '
              'Predict one step up from `prior` if taken or down otherwise, stopping at 3 and 0. '
              'Compare `reply` next edge even in a gap. Hold `failed` after any mismatch. '
              'On reset, clear all records and ignore requests and replies.',
              ['Reuse the reference function. On one edge you can check the old prediction, '
               'record new coverage and store the next prediction.',
               'Save `valid` and `update(prior, taken)`. OR a pending mismatch into `failed`. '
               'OR the one-hot mark for the current valid request into `seen`.'],
              'The final request is trial 7. Its correct reply is 3. The bad device returns 0 '
              'on the drain edge. Both runs reach the same coverage mask. Only one comparison fails.',
              [*_REQUEST, ('reply', 2)], [('failed', 1), *_COVERAGE], _scoreboard(),
              _MODEL + """
    wire [2:0] slot = {prior, taken};
    logic pending;
    logic [1:0] expected;

    always_ff @(posedge clk) begin
        if (rst) begin
            pending <= 0;
            expected <= 0;
            failed <= 0;
            seen <= 0;
        end else begin
            pending <= valid;
            expected <= update(prior, taken);
            failed <= failed || (pending && (reply !== expected));
            if (valid) seen <= seen | (8'b1 << slot);
        end
    end
    assign complete = &seen;
              """,
              [('pending <= valid;', 'pending <= 0; // save the obligation'),
               ('expected <= update(prior, taken);', 'expected <= 0; // predict the reply'),
               ('failed <= failed || (pending && (reply !== expected));',
                'failed <= 0; // remember a mismatch'),
               ("if (valid) seen <= seen | (8'b1 << slot);",
                'if (valid) seen <= 0; // mark the request')], seq=True)
    ]
)]
