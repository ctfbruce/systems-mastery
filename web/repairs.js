'use strict';

// A smaller problem on fresh data. These are plain text in the practice panel.
const taskRepairs = {
  // Day 1
  'first-score': [
    'Change the sign',
    'Suppose floor is an integer set to 4. What does printf("Level %d\\n", floor) display? Which single character in the declaration int floor = 4; would you edit to display Level 7?',
    'The output is Level 4 followed by a newline. Change 4 to 7 in the declaration. The %d slot prints the value of floor.'
  ],
  'first-diagnostic': [
    'Find the missing piece',
    'A lift goes down two floors from floor nine. Read these statements on paper. int floor = 9 + 2; printf("%d\\n", floor) Which edit lets the program compile? Which makes the number correct?',
    'Add a semicolon after the closing parenthesis. That fixes the syntax. The result is still 11. Subtraction gives the intended floor 7.'
  ],
  'two-counts': [
    'Two readings on one line',
    'A thermometer reads 6 degrees. The forecast predicts a change of −4. Name two variables to keep the original and the forecast together. What should their values be?',
    'Keep 6 in a variable called now. Store 6 + (−4) in a second variable called later. Printing now followed by later gives 6 2. Overwriting now too soon loses the first reading.'
  ],
  'whole-parties': [
    'One spare hook',
    'Four hooks hold three coats. A guest offers two more coats together. The attendant must accept both or neither. Then another guest takes one coat home. How many hooks are occupied after each visit?',
    'Three, then two. The first visit would require five hooks and leaves all three coats untouched. The next visit starts from three.'
  ],
  'admit-one': [
    'Two edges of a lift',
    'A lift holds at most four people. For each independent test, start with one passenger. Try changes of −2, −1, +3 and +4. Write the proposed count and mark each proposal legal or illegal.',
    '−1 is illegal, 0 is legal, 4 is legal and 5 is illegal. In both illegal cases the lift still carries one passenger. A refusal flag should distinguish those cases from the two legal moves.'
  ],
  'free-rows': [
    'Pack six at a time',
    'A carton holds six eggs. Draw the full cartons and leftovers for 11 eggs, then for 12. Which of the two numbers changes when the last slot fills?',
    'Both change. Eleven gives one full carton and five loose eggs. Twelve gives two cartons and none loose. Multiply the full count by six and add the leftovers to check each drawing.'
  ],

  // Day 2
  'copy-or-change': [
    'Borrow a number',
    'Trace int next(int x) { x = x + 1; return x; } with a equal to 4. Which box receives 5 when the caller writes int b = next(a); and what if the caller then assigns next(a) to a?',
    'The first call puts 5 in b and leaves a at 4. The second call again receives 4. This time the caller writes the returned 5 into a.'
  ],
  'gate-policy': [
    'Probe one boundary',
    'A shelf holds six books and already has four. Try adding one, two and three. For which proposed count do the tests proposed < 6 and proposed <= 6 disagree?',
    'Only at six. Both tests accept five and reject seven. To distinguish the tests, put the proposal exactly on the boundary.'
  ],
  'commit-count': [
    'Approval is a different number',
    'A bank balance is 8. A helper returns 1 if a withdrawal is allowed and 0 otherwise. Overdrafts are forbidden. For withdrawals of 3 and 9, each starting from 8, give the helper result and the resulting balance.',
    'Withdrawing 3 gives approval 1 and balance 5. Withdrawing 9 gives approval 0 and balance 8. The caller uses the approval to choose between two balances.'
  ],
  'guard-order': [
    'Trace only what runs',
    'On paper, take n equal to zero. Does C evaluate the second comparison in n != 0 && 12 / n > 2? What if the two comparisons trade places?',
    'In the first expression the left comparison is false, so C skips the division. Reversing them tries to divide by zero before the check can help. That has undefined behaviour.'
  ],
  'crew-size': [
    'Spread the load',
    'Give three couriers 6 parcels, then try again with 7. Keep the loads as even as possible. Draw each distribution and find the heaviest bag. What changes when a parcel is left over?',
    'The loads are 2, 2, 2 and then 3, 2, 2. The heaviest load rises only when there is a remainder. With zero couriers, stop before attempting division.'
  ],
  'two-parties': [
    'Order changes the answer',
    'A box holds four balls. It starts with three. Apply +2 then −1, refusing moves that do not fit. Reset the box and reverse the order. Keep one row per move.',
    'The first order leaves three after the refusal, then two. Reversing gives two, then four, with no refusal. The second decision needs the actual state left by the first.'
  ],

  // Day 3
  'read-or-stop': [
    'What did the call return?',
    'Input contains a single integer 0 followed by end of input. On two successive calls to scanf("%d", &x), write the return value and whether a new x was supplied.',
    'The first call returns 1 and writes zero. The second returns EOF and supplies nothing. Only the first pass has a fresh integer to process.'
  ],
  'stream-total': [
    'Count the quiet reading',
    'Start a tally and a sum at zero. Read −2, 0 and +2. After which read does only the tally change? What would an empty stream leave behind?',
    'The pairs are (1, −2), (2, −2) and (3, 0). Reading zero changes just the tally. Empty input leaves both initial zeros in place.'
  ],
  'gate-log': [
    'One line per slip',
    'A two-seat boat starts empty. Process +1, +2 and −1. After every slip write a line with occupants and refusals so far. Include the slip that fails.',
    'The three lines read 1 0, then 1 1, then 0 1. Even the failed move produces a line. A print inside only the successful branch loses that line.'
  ],
  'early-divergence': [
    'Stop at the first difference',
    'Two scores after four rounds are 1, 4, 4, 8 and 1, 4, 5, 8. Cross out the last round of both records. Can you shorten them again and still prove that something went wrong?',
    'Three rounds suffice because 4 and 5 differ there. The first two rounds agree. Looking at round four alone would hide the earlier error.'
  ],
  'broken-tally': [
    'What survives the loop?',
    'A clerk tallies damaged parcels. The first is damaged, the second intact. Trace a clerk who starts a new tally at each parcel, then one who starts it only at the beginning.',
    'The first clerk ends with zero. The second ends with one. Put the initial zero where execution reaches it once for the whole batch.'
  ],
  'peak-report': [
    'Which height belongs on the record?',
    'An elevator starts at floor 2 and serves floors 0 through 5. Requests name a destination. It receives 4, 8 and 1, ignoring unavailable floors. Write the highest floor actually visited after each request.',
    'The running maximum is 4, 4, 4. Floor 8 was requested but never reached. Finishing at floor 1 does not erase the visit to floor 4.'
  ],

  // Day 4
  'route-header': [
    'Separate the header',
    'A jar record begins with its limit and starting count, followed by changes. Draw a divider in 6 4 -2 1. How many updates follow the divider? Where does the count finish?',
    'The divider goes after 6 4. Start at four, move to two, then to three. The limit of six never enters the stream of changes.'
  ],
  'retire-the-constant': [
    'Make the limit matter',
    'A helper always compares the proposed count with 9, regardless of the limit you pass in. Try a proposal of 5 first with limit 4, then with limit 6. What should differ?',
    'The first proposal must fail and the second must pass. A fixed comparison with 9 accepts both. Follow the limit from the input to the comparison.'
  ],
  'first-refusal': [
    'Protect an early answer',
    'A machine reports OK, FAIL, OK, FAIL. Number the readings from one. When do you first know the answer to “which reading failed first?” What if every reading says OK?',
    'At reading 2 the answer becomes permanent. Updating it at the next failure would report 4. If none fails, keep the initial “none yet” value.'
  ],
  'last-bus': [
    'Count observations, even after a refusal',
    'A rack starts full with two bikes. Each request adds or removes bikes in full if possible. After +1, 0 and −1, record whether the rack is full. Count only observations made after requests.',
    'Full, full, then partly empty. The refused arrival leaves the rack full. The zero request keeps it full too. The opening state by itself provides no observation.'
  ],
  'test-the-driver': [
    'Find a test that tells two rules apart',
    'One counter records every landing on floor zero. Another records only moves from a different floor to zero. Start on floor zero. Which single request distinguishes them, “stay” or “go to floor one”?',
    'Staying at zero gives one landing under the first rule and none under the second. Moving to one leaves both counters at zero. A useful test must change the observed result.'
  ],

  // Day 5
  'byte-map': [
    'A digit and a marker',
    'Draw the array declared by char tag[5] = "0X"; and mark the first digit, the X and the first zero byte. How many storage slots remain after that marker?',
    'The digit occupies index 0, X occupies index 1 and the end marker is at index 2. Two slots remain. A printed zero and the zero byte play different roles.'
  ],
  'safe-lookup': [
    'Test before touching',
    'A five-slot array holds the message CAT followed by a zero byte. Which positions among −1, 0, 2, 3 and 5 may you use to print one message character?',
    'Positions 0 and 2 select C and T. Position 3 is inside the array but past the message. Positions −1 and 5 lie outside the array. Make the decision before indexing.'
  ],
  rewind: [
    'Walk the written slots',
    'An array has space for four readings, but only 8 and 6 have arrived, in that order. Write the indices to visit in reverse. Which index would you start with if nothing arrived?',
    'Visit 1, then 0. The next slot, 2, was never filled. With no readings there is no valid starting index, so the loop must skip its body.'
  ],
  'comma-scout': [
    'Remember the first bell',
    'In AB!C!D, mark the positions of the exclamation marks from zero. After each mark, record the length of the first field and the number of marks seen so far.',
    'The marks sit at positions 2 and 4. The two pairs are (2, 1) and (2, 2). The first field stops growing at the first mark. The tally keeps changing.'
  ],
  'count-the-rows': [
    'Fold matching labels together',
    'CPU 2 reports package 0 and core 4. CPU 8 reports package 1 and core 4. CPU 9 reports package 0 and core 4. Count rows, then distinct package and core pairs.',
    'There are three logical IDs and two distinct pairs. CPUs 2 and 9 have matching pairs. CPU 8 repeats the core number in a different package.'
  ],

  // Day 6
  'field-trace': [
    'The gap belongs to neither field',
    'Draw Q,AB and label the five gaps around its four bytes from zero. Which gaps enclose AB? Convert those boundaries into a start and a length.',
    'AB starts at gap 2 and ends at gap 4. Its length is 4 minus 2, so the pair is (2, 2). Gap 4 is beyond the last data byte.'
  ],
  'field-boundaries': [
    'Close the final field',
    'Walk M,N using a pencil. Which boundary closes M? Which one closes N? Now remove M and the comma. What event still closes N?',
    'The comma at index 1 closes M. The end at boundary 3 closes N. In the one-byte message N, boundary 1 still closes it. There is no need to read an extra byte.'
  ],
  'sibling-test': [
    'Read a compressed list',
    'CPU 2 reports sibling list 2-3. CPU 3 reports 2-3. CPU 4 reports 4,9. Which other CPU shares the reported core of CPU 2? Check both directions.',
    'The range includes 2 and 3. Each lists the other, so 3 is the sibling. Nothing about these labels tells us how quickly a particular workload will run.'
  ],
  'pair-kind': [
    'What do missing labels hide?',
    'Two distinct CPU IDs have unknown core labels. Their package labels are 0 and 1. Can they share a core? Now replace both known packages with −1. What can you still conclude?',
    'Different known packages establish separate cores. After erasing both labels the relationship is unknown. Two copies of a missing-value marker do not establish a shared package.'
  ],

  // Day 7
  'allowed-list': [
    'Count the holes',
    'Suppose online reads 1-3,8 and allowed reads 2,8. Expand each list by hand. How many possible placements does this give one thread? How many can it use at an instant?',
    'Online contains 1, 2, 3 and 8. The thread has two possible placements, 2 and 8. It can run on at most one of them at any instant.'
  ],
  'sparse-mask': [
    'Scan by label',
    'Draw eight boxes numbered 0 through 7. Mark 6, 1 and 3 in blue and 6, 5 and 1 in red. Which labels have both colours? Did the smallest one arrive first?',
    'Boxes 1 and 6 have both colours. The smallest is 1, even though 6 arrived first in both lists. Reading boxes in label order removes the input-order surprise.'
  ],
  'one-worker': [
    'Follow the parent',
    'A shell may use CPUs 2 and 7. It starts a child restricted to CPU 7. After that child exits, the original shell starts an ordinary second child. Which mask should the second child inherit?',
    'The second child inherits 2 and 7 from the original shell. The first child changed its own placement without rewriting its parent’s mask.'
  ],
  ferry: [
    'One decision for two counters',
    'A cupboard holds at most three cups and two plates. It currently contains one cup and two plates. A single delivery brings a cup and a plate and must fit in full. What remains? Could the next visitor remove two cups?',
    'The plates would overflow, so the whole delivery stays outside. One cup and two plates remain. Removing two cups would fail. Updating the cups early changes that later decision.'
  ]
};
