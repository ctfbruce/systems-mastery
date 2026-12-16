// Pure model checks. Run with node tests/traces.cjs, no browser or profile.
'use strict';
const fs = require('node:fs');
const vm = require('node:vm');
const assert = require('node:assert/strict');
const script = fs.readFileSync(require.resolve('../web/traces.js'), 'utf8');
const {steps, handles, lines} = vm.runInNewContext(script + '\ntraces');

// Exhaust all 16,382 combinations of end point and closed landings.
// A recursive oracle visits paths without sharing partial results.
let paths = 0;
for (let n=0;n<=12;n++) {
  for (let mask=0;mask<2**(n+1);mask++) {
    const closed = Array.from({length:n+1},(_,i)=>i).filter(i=>mask & (1<<i)).join(',');
    const frames=steps.compute({n,closed});
    let calls=0;
    function ways(i) {
      calls++;
      if (i<0 || (mask & (1<<i))) return 0;
      return i===0 ? 1 : ways(i-1) + ways(i-3);
    }
    const end=frames.at(-1);
    assert.equal(end.table[n],ways(n));
    assert.equal(end.calls[n],calls);
    for (let i=0;i<=n;i++) {
      const read=frames[2*i+1],write=frames[2*i+2];
      assert.equal(read.table[i],null);
      if (i>=3) assert.equal(read.buffer[i%3].i,i-3);
      assert.equal(write.buffer[i%3].x,end.table[i]);
      assert.equal(write.buffer[i%3].i,i);
    }
    paths++;
  }
}
assert.throws(()=>steps.compute({n:2,closed:'3'}));
assert.throws(()=>steps.compute({n:13,closed:''}));

const fd=ops=>handles.compute({bytes:'ABCDEFG',ops});
const events=fd('a b c @b5 b -a +d d');
assert.equal(events.map(f=>f.out).join('/'),'/A/AB/ABA/ABAF/ABAFC/ABAFC/ABAFC/ABAFCA');
assert.equal(events[4].desc[0].offset,2);
assert.equal(events[5].desc[0].offset,3);
assert.ok('a' in events[5].f && !('a' in events[6].f));
assert.equal(events[8].desc.length,3);
const flags=fd('!a ~b =ad !b -a -b d @d99 -d d');
assert.equal(flags[3].f.d,flags[3].f.a);
assert.equal(flags[3].clo.a,true);
assert.equal(!!flags[3].clo.d,false);
assert.equal(!!flags[3].clo.b,false);
assert.equal(flags[3].desc[flags[3].f.d].nb,true);
assert.equal(flags[8].desc[0].offset,1);
assert.match(flags[9].why,/released/);
assert.match(flags[10].why,/Bad descriptor/);
assert.equal(flags[10].out,'A');
assert.throws(()=>fd('=ab'));
assert.throws(()=>fd('+b'));
assert.throws(()=>fd('g'));

const mes=(layout,ops)=>lines.compute({layout,ops});
const base='Ar Br Aw Aw Bw Be Ar';
const shared=mes('near',base);
assert.equal(shared.map(x=>x.states[0].join('')).join('/'),'II/EI/SS/MI/MI/IM/II/EI');
assert.equal(shared.map(x=>x.values.join('')).join('/'),'00/00/00/10/20/21/21/21');
assert.equal(shared.map(x=>x.mem.join('')).join('/'),'00/00/00/00/00/00/21/21');
assert.equal(shared.at(-1).invalidations,2);
assert.equal(shared.at(-1).transfers,1);
assert.equal(mes('same',base).at(-1).values.join(','),'3,0');
assert.equal(mes('split',base).at(-1).invalidations,0);
assert.equal(mes('near','Aw Br').at(-1).mem.join(','),'1,0');
assert.throws(()=>mes('near','Ac'));

// For every five-operation sequence and layout, a dirty word has one owner.
// Evicting both cores must commit every increment to the correct word.
let sequences=0;
function visit(ops) {
  if (ops.length<5) {
    for (const op of ['Ar','Br','Aw','Bw','Ae','Be']) visit([...ops,op]);
    return;
  }
  for (const layout of ['near','same','split']) {
    const frames=mes(layout,[...ops,'Ae','Be'].join(' '));
    const expected=[0,0];
    for (const op of ops) if (op[1]==='w') expected[+(layout!=='same' && op[0]==='B')]++;
    for (const f of frames) {
      for (const line of f.states) {
        if (line.some(s=>s==='M'||s==='E')) assert.ok(line.includes('I'));
      }
      for (const i of [0,1]) {
        if (f.values[i]!==f.mem[i]) assert.ok(f.states[layout==='split'?i:0].includes('M'));
      }
      if (layout==='split') assert.equal(f.invalidations,0);
    }
    assert.equal(frames.at(-1).mem.join(','),expected.join(','));
    sequences++;
  }
}
visit([]);
console.log('Trace checks passed for',paths,'route problems, descriptor aliases and',sequences,'coherence sequences.');

