"""A single practical per day. Only work exercised by the program is replaceable."""
from textwrap import dedent


def line(*values):
    return ' '.join(map(str, values))+'\n'


def cases(rows, model):
    return [(f'Fixture {i}', line(*row), line(*model(*row))) for i,row in enumerate(rows,1)]


def check(day, title, minutes, replaces, prompt, tests, solution, first, question, prediction,
          second, *, starter='', harness=''):
    return dict(id=f'placement-{day}', day=day, title=title, minutes=minutes, type='Diagnostic',
                kind='code', requires=[], replaces=replaces.split(), prompt=dedent(prompt).strip(),
                cases=tests, solution=dedent(solution).strip()+'\n', starter=dedent(starter).lstrip(),
                harness=dedent(harness).strip(), hints=[first,second], question=question,
                prediction=prediction, explain=second)


def ticket(before, delta):
    proposal=before+delta
    ok=0<=proposal<=100
    return before, proposal, proposal if ok else before, int(not ok)


def ledger(text):
    level=fail=0
    moves=list(map(int,text.split()))
    log=[]
    for change in moves:
        _,_,level,refused=ticket(level,change)
        fail+=refused
        log.append(line(level,fail))
    return ''.join(log)+line(len(moves),sum(moves))


def trip(cap,start,*moves):
    positions=[start]
    for i,move in enumerate(moves,1):
        new=positions[-1]+move
        if not 0<=new<=cap:
            return start,cap,i
        positions.append(new)
    return start,cap,0


def audio(at,*samples):
    return [samples[at] if 0<=at<len(samples) else 'OUT',*reversed(samples)]


def fields(s):
    start=0
    out=''
    for piece in s.split('|'):
        out+=line(start,len(piece))
        start+=len(piece)+1
    return out


def available(a,b):
    valid=set(a)&set(b)
    return line(len(valid),min(valid,default=-1),max(valid,default=-1))


PAIRS=[(0,0),(7,3),(99,2),(100,0),(16,-17),(26,-26),(0,100),(100,-100),
       (100,100),(0,-100),(88,12),(99,-1),(2,-1),(1,100)]
BATCHES=[(3,2,6),(0,-1,5),(9,2,10),(4,-4,5),(5,1,6),(1,0,1),(0,0,1),
         (5,-6,5),(50,-1,100),(100,100,100),(0,-100,100),(0,100,100),(3,3,5)]
STREAMS=['','   \n','0','-1','1 0 -1','20 90 -8','18 -19 -19 0 82 1','100 0 1 -100',
         '42\n\t-42\n-42','-100 100 100 -100','1 '*100]
TRIPS=[(5,3),(2,1,0),(5,0,-1),(2,1,0,1,1,-2,3),(2,2,0,-2,2),(50,50,1,1),
       (3,0,1,2,-3,-1),(5,3,-3,6,8),(1,0,1,-1,0,1),(100,0,*([1]*100)),(99,0,*([1]*100))]
CLIPS=[(-1,), (0,), (0,19),(1,19),(2,19,-42,5),(-1,0,1),(2,1,7),
       (7,*range(8)),(8,*range(8)),(-100,999,-999),(100,12,13),(1,3,3,9,-2),(1,20,40,60),(0,-1,10,100)]
RECORDS=['A','a|b','abc|d|ef','|','a||9','|Z|','aa|bbb|','||z', 'F'*64,'|'*64,'q|'*32]
LISTS=[([],[]),([5],[]),([],[0]),([1],[1]),([1,3],[0,2]),([63,0],[0,63]),
       ([2,7,3,11],[3,2,8,7]),([11,17],[17,2,1]),([0,1],[63,0]),(list(range(64)),list(range(63,-1,-1)))]

CHECKS=[
    check(1,'The battery receipt',7,'first-score two-counts admit-one',
          """
          A battery holds 100 units. Read two integers, the old charge (0–100) and a signed request (−100 to 100). A request either fits in full or has no effect. Both endpoints are legal.

          Print four integers on one line, separated by spaces. Give the old charge, the raw proposal, the charge after the decision and a rejection flag (1 for refused, 0 for accepted).

          For `92 12` print `92 104 92 1`. Write a complete C17 program.
          """,cases(PAIRS,ticket),"""
          #include <stdio.h>
          int main(void) {
              int old, change;
              if (scanf("%d%d", &old, &change) != 2) return 1;
              int proposed = old + change;
              int refused = proposed < 0 || proposed > 100;
              printf("%d %d %d %d\\n", old, proposed, refused ? old : proposed, refused);
          }
          """,
          'Keep your bank statement in ink. Write a proposed withdrawal in pencil. Which of those numbers do you still need if the withdrawal fails?',
          'A tank holds 6 litres and contains 4. A pump requests another 3. Give the old amount, proposal, final amount and refusal flag.',
          '4 7 4 1',
          'The proposal can leave the legal range. The stored quantity cannot. Preserve the original through the decision, then choose the right value to print.'),
    check(2,'The library cart',7,'gate-policy commit-count',
          """
          A library cart has a capacity of 1–100 books. The count must stay between zero and capacity, including both endpoints. The initial count is valid. Accept a signed change in [−100,100] only if it fits in full. Implement both functions in the editor. Arguments are initial count, signed change and capacity, in that order.

          `allowed` returns 1 if the new count would be legal, otherwise 0. `after` returns the actual count after the request. Have it call your first function. Print nothing. The driver checks both return values.

          Try input accepts three integers. For `5 2 6`, expect `0 5`.
          """,cases(BATCHES,lambda x,y,z: (int(0<=x+y<=z), x+y if 0<=x+y<=z else x)),"""
          int allowed(int n, int change, int capacity) {
              int proposal = n + change;
              return proposal >= 0 && proposal <= capacity;
          }
          int after(int n, int change, int capacity) {
              if (allowed(n, change, capacity)) return n + change;
              return n;
          }
          """,
          'A function gets its own copy of each integer. It can send a result back. A caller who throws that result away still owns the same integer.',
          'Start with n = 4. Call after(n, 2, 6) and discard its result. Now call after(n, 1, 6) and keep the result in m. Give n and m.',
          '4 5',
          'The first call returned 6 and nobody kept it. The second received 4. Separate the yes/no rule from the value the caller chooses to keep.',
          starter="""
          int allowed(int n, int change, int capacity) {

          }

          int after(int n, int change, int capacity) {

          }
          """, harness="""
          #include <stdio.h>
          int main(void) {
              int n, d, cap;
              if (scanf("%d%d%d", &n, &d, &cap) != 3) return 1;
              printf("%d %d\\n", allowed(n,d,cap), after(n,d,cap));
          }
          """),
    check(3,'Two ledgers, one stream',9,'stream-total gate-log',
          """
          Start with 0 credits. Read up to 100 signed requests (−100 to 100) until EOF. Apply each in full only if the balance stays in [0,100]. After every request print the balance and the cumulative number of refusals.

          Then print one final line giving the number of requests and their raw sum, including refused ones. Separate each pair with one space. Input `3 -5` gives three lines.
          ```text
          3 0
          3 1
          2 -2
          ```
          """,[(f'Stream {i}',s,ledger(s)) for i,s in enumerate(STREAMS)],"""
          #include <stdio.h>
          int main(void) {
              int balance = 0, misses = 0, count = 0, total = 0, d;
              while (scanf("%d", &d) == 1) {
                  count++;
                  total += d;
                  if (balance + d < 0 || balance + d > 100) misses++;
                  else balance += d;
                  printf("%d %d\\n", balance, misses);
              }
              printf("%d %d\\n", count, total);
          }
          """,
          'Imagine a receipt printer at the door and a second one at closing time. Zero is a real request. EOF is the absence of another request.',
          'For input 0 −1 3, what is the final summary line? Use an ordinary minus sign for negative answers.',
          '3 2',
          'All three requests arrived. Refusal affects the balance only. Keep lifetime totals outside the loop and count successful conversions, including zero.'),
    check(4,'The first spill',7,'route-header first-refusal',
          """
          The first two integers describe a jar. Read its capacity (1–100) and initial contents (0 to capacity). Up to 100 changes (−100 through 100) follow until EOF. Count them from stop 1. Even zero counts. Reject any change that would leave the jar outside [0, capacity].

          Print the original contents, capacity and index of the first rejected change, or 0 for no rejection. Separate them with spaces. Input `4 2 1 2` gives `2 4 2`.
          """,cases(TRIPS,trip),"""
          #include <stdio.h>
          int main(void) {
              int cap, start, d, step = 0, first = 0;
              if (scanf("%d%d", &cap, &start) != 2) return 1;
              int n = start;
              while (scanf("%d", &d) == 1) {
                  step++;
                  n += d;
                  if (n < 0 || n > cap) {
                      first = step;
                      break;
                  }
              }
              printf("%d %d %d\\n", start, cap, first);
          }
          """,
          'Draw one fence between the header and the changes. Give each request an index before deciding what it does.',
          'The file reads 2 2 0 −1 2 3. Give the original contents, capacity and first refusal index.',
          '2 2 3',
          'Zero spent a stop. Removing one left 1. The next request for two exceeds the limit. Once the first failure is known, no later change can affect the answer.'),
    check(5,'Rewind the sample',8,'safe-lookup rewind',
          """
          Read a position (−100 to 100), a length n (0–8), and n integers (−999 to 999). Store them in an eight-element array. Print the element at that zero-based position, or OUT if outside the recorded sample. On the same line append every recorded element in reverse order. Separate tokens with one space.

          Input `1 3 20 40 60` gives `40 60 40 20`. For `0 0` print only `OUT`.
          """,[(f'Clip {i}',line(x,len(s),*s),line(*audio(x,*s))) for i,(x,*s) in enumerate(CLIPS)],"""
          #include <stdio.h>
          int main(void) {
              int a[8], pos, n;
              if (scanf("%d%d", &pos, &n) != 2) return 1;
              for (int i = 0; i < n; ++i)
                  if (scanf("%d", &a[i]) != 1) return 1;
              if (pos >= 0 && pos < n) printf("%d", a[pos]);
              else printf("OUT");
              for (int i = n; i > 0; --i) printf(" %d", a[i-1]);
              putchar('\\n');
          }
          """,
          'Draw eight boxes. Shade only boxes with a reading. The label of the last shaded box differs from the number of shaded boxes.',
          'Input is 2 2 41 17. Predict the entire output line.',
          'OUT 17 41',
          'Two elements have indices 0 and 1. The spare boxes exist, but none belongs to the recording. A backwards walk can start at the gap beyond the last reading and step left before each read.'),
    check(6,'The missing columns',10,'field-trace field-boundaries',
          """
          Read one line of 1–64 ASCII letters, digits and vertical bars. The final newline is optional. Each bar separates two fields. Empty fields count. Store the zero-based start and length for each field, then print each pair on its own line separated by a space.

          For `A||cd` print
          ```text
          0 1
          2 0
          3 2
          ```
          """,[(f'Row {i}',s+('\n' if i%2 else ''),fields(s)) for i,s in enumerate(RECORDS)],"""
          #include <stdio.h>
          int main(void) {
              int c, pos = 0, first = 0, n = 0, starts[65], lengths[65];
              do {
                  c = getchar();
                  if (c == '|' || c == EOF || c == '\\n') {
                      starts[n] = first;
                      lengths[n++] = pos - first;
                      first = pos + 1;
                  }
                  ++pos;
              } while (c != EOF && c != '\\n');
              for (int i = 0; i < n; ++i) printf("%d %d\\n", starts[i], lengths[i]);
          }
          """,
          'Draw positions in the gaps between bytes. A field can start and end at the very same gap.',
          'The input is |abc|. Give the start and length of the final field.',
          '5 0',
          'The last separator is at index 4. Its right-hand gap is 5, also the end of the record. Every separator creates another field. Count the maximum number of pairs before sizing the arrays.'),
    check(7,'The dispatch desk',10,'sparse-mask',
          """
          Read counts n and m (0–64), then n online logical CPU IDs and m allowed IDs. IDs are 0–63, distinct within each list, in arbitrary order. These are captured data, no machine access required.

          Print the count, lowest ID and highest ID of the CPUs in both sets. If none, print `0 -1 -1`. Use one space between values. Input `3 2 1 5 7 7 1` gives `2 1 7`.
          """,[(f'Mask {i}',line(len(a),len(b),*a,*b),available(a,b)) for i,(a,b) in enumerate(LISTS)],"""
          #include <stdio.h>
          int main(void) {
              int n, m, id, online[64] = {0}, count = 0, lo = -1, hi = -1;
              if (scanf("%d%d", &n, &m) != 2) return 1;
              for (int i = 0; i < n; ++i) {
                  if (scanf("%d", &id) != 1) return 1;
                  online[id] = 1;
              }
              for (int i = 0; i < m; ++i) {
                  if (scanf("%d", &id) != 1) return 1;
                  if (!online[id]) continue;
                  ++count;
                  if (lo < 0 || id < lo) lo = id;
                  if (id > hi) hi = id;
              }
              printf("%d %d %d\\n", count, lo, hi);
          }
          """,
          'Give every possible label its own box. Mark the boxes in the first list. Which marks can the second list actually use?',
          'Online IDs are 2, 4, 7. Allowed IDs arrive as 7, 0, 2. Give the count, minimum and maximum.',
          '2 2 7',
          'The two lists may be out of order. Compare extrema only among eligible labels. The machine can have a CPU that this thread may never use.')
]


def entries(tasks):
    for t in CHECKS:
        skills=[tasks[k]['skill'] for k in t['replaces']]
        if t['day']==6:
            skills.append('C102.4')  # Separators at either end can create empty fields.
        yield dict(t,skill=skills[0],evidence={k:['implementation'] for k in skills})
