"""Self-contained C17 lecture exercises. Only reviewed modules are imported."""
from random import Random
from textwrap import dedent, fill, indent


def differential(seed, oracle, examples, draw, count=8):
    """Freeze small, reproducible Python comparisons into ordinary test cases."""
    rng = Random(seed)
    seen = set()
    for label, rows, *args in examples:
        seen.add((tuple(rows), *args))
        yield label, rows, oracle(rows, *args), *args
    for _ in range(10 * count):
        rows, *args = draw(rng)
        key = (tuple(rows), *args)
        if key in seen:
            continue
        seen.add(key)
        number = len(seen) - len(examples)
        yield f'Cross-check {number}', rows, oracle(rows, *args), *args
        if number == count:
            return
    raise ValueError(f'Insufficient distinct inputs for seed {seed}')


def lab(skill, title, minutes, params, columns, prompt, hint, next_hint,
        explain, body, cases, *, vector=False, minimum=0, limit=128,
        dimension='implementation', helpers=''):
    """A row is an integer or a tuple. Each column becomes one read-only array.

    Cases have the form (label, rows, expected, *parameters). Only the first
    is a public example. The driver contains no answer key.
    """
    topic = skill[:4]
    args, fields = params.split(), columns.split()
    tests = []
    for label, rows, expected, *values in cases:
        n = len(rows)
        if not (minimum <= n <= limit) or len(values) != len(args):
            raise ValueError(f'{topic} · bad header in {label}')
        lines = [[n, *values]]
        for row in rows:
            record = [row] if isinstance(row, int) else row
            if len(record) != len(fields):
                raise ValueError(f'{topic} · bad record in {label}')
            lines.append(record)
        if any(type(x) is not int or not -2**31 <= x < 2**31 for row in lines for x in row):
            raise ValueError(f'{topic} · input overflow in {label}')
        outputs = list(expected) if vector else [expected]
        if len(outputs) != (n if vector else 1) or any(
                type(x) is not int or not -2**63 <= x < 2**63 for x in outputs):
            raise ValueError(f'{topic} · bad result in {label}')
        if len(fields) == 1:
            # Single-column streams use whitespace, so long byte examples
            # can fit on screen without hiding the editor below them.
            lines = [lines[0]] + [rows[i:i+8] for i in range(0, n, 8)]
        stdin = '\n'.join(' '.join(map(str, row)) for row in lines)
        tests.append((label, stdin, '\n'.join(map(str, outputs))))

    head = ['n', *args]
    names = [*head, *fields]
    decl = ['int ' + k for k in head] + [f'const int {k}[]' for k in fields]
    result = 'long long'
    if vector:
        names.append('out')
        decl.append('long long out[]')
        result = 'void'
    signature = f"{result} solve(" + decl[0]
    for parameter in decl[1:]:
        length = len(signature.rsplit('\n', 1)[-1]) + len(parameter) + 2
        signature += (',\n    ' if length > 72 else ', ') + parameter
    signature += ')'
    prelude = ('#include <limits.h>\n#include <stdint.h>\n#include <stdlib.h>\n'
               '#include <string.h>\n' + signature + ';\n')
    ignored = fill(' '.join(f'(void){k};' for k in names), width=68, subsequent_indent='    ')
    end = '' if vector else '    return 0;\n'
    starter = signature + ' {\n    ' + ignored + '\n    /* Your code here. */\n' + end + '}\n'
    solution = (dedent(helpers).strip() + '\n\n' if helpers else '') + signature + ' {\n'
    solution += indent(dedent(body).strip(), '    ') + '\n}\n'

    def read(keys, index=''):
        fmt = ' '.join(['%d'] * len(keys))
        pointers = ', '.join('&' + k + index for k in keys)
        return f'if (scanf("{fmt}", {pointers}) != {len(keys)}) return 2;'

    call = 'solve(' + ', '.join(names) + ')'
    output = f'printf("%lld\\n", {call});'
    if vector:
        output = f'''long long out[{limit}];
    for (int i = 0; i < n; ++i) out[i] = LLONG_MIN;
    {call};
    for (int i = 0; i < n; ++i) printf("%lld\\n", out[i]);'''
    driver = f'''#include <stdio.h>
int main(void) {{
    int {', '.join(head)};
    int {', '.join(f'{k}[{limit}] = {{0}}' for k in fields)};
    {read(head)}
    if (n < {minimum} || n > {limit}) return 2;
    for (int i = 0; i < n; ++i) {{
        {read(fields, '[i]')}
    }}
    {output}
    return 0;
}}
'''
    records = f"n values for `{columns}`" if len(fields) == 1 else f"n rows of `{columns}`"
    run = (f"Run takes `{' '.join(head)}` followed by {records}. "
           f"Use {minimum} ≤ n ≤ {limit}. Array indices start at zero. ")
    run += ('Fill `out[0..n)` with one result per row.' if vector else
            'Return one integer. The driver prints it.')
    return dict(id='lab-' + topic.lower(), lecture=topic, skill=skill, evidence={skill: [dimension]},
                title=title, minutes=minutes, kind='code', type='Function',
                difficulty='Foundation' if minutes <= 15 else 'Intermediate' if minutes < 35 else 'Advanced',
                prompt=prompt + '\n\n' + run, starter=starter, solution=solution, prelude=prelude,
                harness=driver, privateChecks=True, cases=tests, examples=tests[:1],
                hints=[hint, next_hint], explain=explain)


def tasks():
    from . import algorithms, hardware, linux
    yield from algorithms.tasks()
    yield from linux.tasks()
    yield from hardware.tasks()
