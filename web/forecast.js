'use strict';

// Each row gives the title, setup, prediction, explanation, extension and debrief.
const warmups = [
  [
    'Would you split the party?',
    'Draw six seats on paper. Colour in four. At this little theatre, each group enters or leaves together. A request that would put the count below zero or above six leaves every seat as it was.',
    'Three friends arrive, two people leave, then four friends arrive. Before moving your pencil, predict the seat count after each request. How many groups get turned away?',
    'The counts are 4, 2 and 6. The first group needs three seats and only two are free. Turning them away leaves the count at four. The last group fits exactly. One refusal.',
    'Play it out with coins or scraps of paper. Now let the two people leave before the first group arrives. Draw both histories side by side. Which decision changes first, and does the final count change?',
    'Describe one test that would catch a program that seats part of a group. Which number should stay unchanged when that test runs?'
  ],
  [
    'Hire a gatekeeper',
    'Draw a line down the middle of a page. On one side, a clerk owns the guest list. On the other, a gatekeeper sees a copy of the count and answers yes or no. Only the clerk can edit the list.',
    'There are seven names and room for nine. The gatekeeper approves two arrivals. The clerk forgets to record them. A different visitor asks to enter alone. What does the gatekeeper say now? What would a correctly updated list have produced?',
    'The forgotten update leaves seven names on paper. The gatekeeper sees room and says yes. With nine recorded, the same rule says no. A correct decision can still be used incorrectly.',
    'Write four slips with changes +2, +1, −7 and −8. Keep the list between zero and nine names. Ask the gatekeeper about each separately from seven names. Then process them in order, updating the list after each approval. Circle every answer that changed.',
    'Which part of your program decides, which part changes the count, and where could you test the decision without printing anything?'
  ],
  [
    'Did zero end the show?',
    'Start at two occupants with a limit of four. Refuse any change that would take the count outside zero through four. Put one change on each slip of paper. Zero is a real request that moves nobody. Running out of slips is a separate event.',
    'Process +2, 0, +1, −3 and +1. Predict the count after every slip, the largest count and the number of refusals. What would a clerk who stopped at zero report instead?',
    'The counts are 4, 4, 4, 1 and 2. The peak is four and one request fails. A clerk who stops at zero reports four at the end and misses the refusal. Both clerks report the same peak.',
    'Remove every slip. What should the count, peak and refusal tally be if the initial state counts toward the peak? Now put back just one slip. Which values have to survive between requests?',
    'How does your loop distinguish a successfully read zero from end of input? Give a trace where checking only the peak would miss a bug.'
  ],
  [
    'Can the final total lie?',
    'A game holds at most five tokens in a jar. It starts with one. Each move must fit in full, including removals. One clerk rejects impossible moves. Another clerk moves as many tokens as possible, stopping at zero or five.',
    'For moves +6, +2 and +2, write down both histories. Can a test that looks only at the final number tell which clerk followed the rule?',
    'The first clerk records 1, 3, 5. The second records 5, 5, 5. Both finish with five tokens. The first move already exposes the error if you inspect it, or simply end the test there.',
    'Make your own pair of traces with a removal as the first disagreement. Cover the ending and ask which single earlier observation would settle the matter. Write the shortest failing input you can.',
    'Which assumption in your program would break if the limit changed? Describe a tiny input that would detect that mistake even if yesterday’s examples all passed.'
  ],
  [
    'Start counting at the door',
    'Write ZIP,40 on six scraps of paper, one character per scrap, including the comma. Label the first position zero. A position tells you how many steps you moved from the first scrap.',
    'Which position holds the comma? Which holds the final zero digit? Put the scraps into a row of ten boxes. How many boxes contain message characters, and how many boxes are available altogether?',
    'The comma is at 3 and the zero digit is at 5. The message uses six boxes. There are ten boxes of storage. Starting at zero makes the last occupied position one less than the number of characters.',
    'Replace ZIP with the first two letters of your name. Label every position again. Cover the message and have someone read the labels backwards, or try it yourself. Which number changed because you made the message shorter?',
    'Give an example of a position that is inside the storage but outside the message. When you counted logical CPUs, why was the largest label alone insufficient?'
  ],
  [
    'Mark the boundaries',
    'Write PEAR,04,Z on paper and draw a vertical line in every gap, including before the P and after the Z. Label those lines starting at zero. Put your pencil on the gap just before each field.',
    'For each field, give its starting position and how many characters it contains. Can you reach the end of the final field without finding a third comma?',
    'PEAR starts at 0 and has length 4. The two digits start at 5 and have length 2. Z starts at 8 and has length 1. The final gap at 9 closes that field. No extra comma is needed.',
    'Remove the two digits but keep both commas. Redraw the gaps. How would you represent the empty middle field? Then swap the two nonempty fields and check that your rule still works.',
    'How do you close the last field without reading an extra byte? Describe the evidence you used to decide whether two logical CPUs share a core.'
  ],
  [
    'Four places, two engines',
    'Sketch two cores. The first exposes logical CPUs 1 and 5. The second exposes 3 and 7. All four are online. Draw a small paper token for one thread that Linux may place only on CPUs 1 and 3.',
    'How many logical CPUs are online? How many placements are allowed for the thread? How many distinct cores could it reach? How many CPUs can this one thread actually execute on at the same instant?',
    'Four logical CPUs are online. Two placements are allowed. Those placements reach two distinct cores. The one thread runs on at most one CPU at an instant, even when it can move between them.',
    'Move the two permission marks to 1 and 5. Redraw the possible placements and find the answer that changed. Record a prediction about your own machine to check in today’s lab.',
    'Explain one difference between your host observation and the paper model, or one question neither settles. Then describe the smallest test you devised for the final program and the incorrect behaviour it catches.'
  ]
];
