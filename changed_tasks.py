"""Delayed challenges. Keep the changing state and the judge outside the editor."""
from pathlib import Path

CHECKS=Path(__file__).parent / 'content' / 'returns'


def tasks():
    for stem, source, title, minutes, prompt, cases, hints, explain, evidence in [
        ('echo','bench-c107','The last few samples',30,
         """A tape owns a growable array of uint32_t samples. Implement echo(t, first, count). Append a reversed copy of the original half-open range [first, first + count). Preserve the entire old prefix. Accept an empty range at any valid boundary, including the end. Return true on success.

The input tape is valid with len ≤ cap, and an empty tape may have a null pointer. Reject invalid ranges, unrepresentable lengths or byte sizes, and allocation failures. Every failure must preserve the pointer, capacity, length and live data. Check arithmetic before touching the array. The judge includes synthetic lengths for impossible requests.

If more room is needed, grow once to exactly the new length using resize_samples(old, bytes). This supplied function works like realloc and may move the storage. Use no other allocation. Keep capacity unchanged when there is room. Use constant additional space.

Input is length, capacity (0–64), first, count and a 0 or 1 flag forcing allocation failure. The original samples start at 10 and increase by one. Output is success, length, capacity and live values.""",
         [('The buffer moves','4 4 1 3 0','1 7 7 10 11 12 13 13 12 11'),
          ('Existing space','4 8 0 2 1','1 6 8 10 11 12 13 11 10'),
          ('One too many','4 8 2 3 0','0 4 8 10 11 12 13'),
          ('Empty boundary','0 0 0 0 0','1 0 0'),
          ('Allocation refused','3 3 0 1 1','0 3 3 10 11 12'),
          ('Small tapes and allocation failures','sweep','ok'),
          ('Length and byte limits','limits','ok')],
         ['If first is legal, how many samples remain after it?',
          'After a successful resize, which values are safe to keep across the call?'],
         'Validate the range by subtraction. Bound the resulting element count before scaling to bytes. Keep indices across growth and read through the new pointer. Publish the final length after copying.',
         {'C107.2':['implementation'],'C107.3':['implementation'],'C107.4':['implementation']}),
        ('span','line-cross','A batch at the edge',15,
         """Repair touched so it counts the distinct lines containing a byte range. The first argument is an unsigned 64-bit address, bytes is 0…4096, and line is 32, 64 or 128 bytes. The last byte of a nonempty request fits in uint64_t, even when it is UINT64_MAX. An empty range touches no lines. Use constant time and no allocation.

Input is start, bytes, line in decimal. The driver prints the number of distinct lines.""",
         [('A short range','1 8 64','1'),('Two lines','63 2 64','2'),
          ('No data','0 0 32','0'),('Many lines','31 130 32','6'),
          ('Across a 32-bit carry','4294967295 2 64','2'),
          ('High address','18446744073709551615 1 128','1'),
          ('Offsets, exact boundaries and long spans','sweep','ok')],
         ['Can a range with a nonzero offset still fit on one line?',
          'Where is the final included byte when the range is not empty?'],
         'The last included byte is one position before the exclusive end. Handle zero length first. Subtract line numbers, then count both endpoints.',
         {'H116.5':['diagnosis']}),
    ]:
        prelude,harness=(CHECKS / (stem+'.c')).read_text().split('#include "answer.c"')
        yield dict(id='changed-'+stem,skill=next(iter(evidence)),kind='code',
                   type='Debugging' if stem=='span' else 'Function',minutes=minutes,
                   title=title,prompt=prompt,difficulty='Intermediate',requires=[source],
                   transferFrom=source,privateChecks=True,prelude=prelude,harness=harness,
                   starter=(CHECKS / (stem+'.start.c')).read_text(),
                   solution=(CHECKS / (stem+'.answer.c')).read_text(),cases=cases,
                   examples=cases[:1],evidence=evidence,hints=hints,explain=explain)
