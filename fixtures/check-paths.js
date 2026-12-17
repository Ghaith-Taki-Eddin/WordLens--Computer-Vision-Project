'use strict';

const assert = require('node:assert/strict');
const { straight } = require('../android/app/src/main/assets/vision.js');
const cases = require('./WordLens-Tests/cases.json');

let count = 0;
assert.equal(cases.length, 64);
for (const { id, truth, n, words, answers } of cases) {
  assert.equal(truth.length, n, id);
  for (const row of truth) assert.equal([...row].length, n, id);
  const cells = [...truth.join('')].map(ch => ({ ch }));
  const hits = straight(cells, n, n, words, false);
  assert.equal(hits.length, answers.length, id);
  for (const [i, hit] of hits.entries()) {
    assert.equal(hit.word, answers[i].word, id);
    assert.deepEqual(hit.paths, [answers[i].path], id + ' ' + hit.word);
    count++;
  }
}
console.log('Verified ' + count + ' straight paths on ' + cases.length + ' transcribed grids.');
