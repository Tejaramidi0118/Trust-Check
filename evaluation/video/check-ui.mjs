import { readFileSync } from 'node:fs';
import assert from 'node:assert/strict';
import { summarizeVideo } from '../../src/lib/videoCheck.ts';

const low = Array(16).fill(-3);
const high = Array(16).fill(4);
assert.equal(summarizeVideo(low).percentage, 0);
assert.equal(summarizeVideo(high).percentage, 100);
assert.equal(summarizeVideo([0, ...high.slice(1)]).percentage, 94);
assert.equal(summarizeVideo([...low.slice(0,8), ...high.slice(8)]).label, 'Inconclusive');
assert.equal(summarizeVideo([4, ...low.slice(1)]).label, 'Inconclusive');
assert.throws(() => summarizeVideo([]));
assert.throws(() => summarizeVideo([NaN, ...low.slice(1)]));
const rows = readFileSync(new URL('mixed.jsonl', import.meta.url), 'utf8').trim().split('\n').map(JSON.parse);
const report = {};
for (const label of ['real','fake']) {
  const cases = rows.filter(row => row.group === 'fresh' && row.label === label);
  assert.equal(cases.length, 24);
  report[label] = {};
  for (const row of cases) {
    const summary = summarizeVideo(row.scores);
    report[label][summary.label] = (report[label][summary.label] ?? 0) + 1;
  }
}
console.log(JSON.stringify(report,null,2));
