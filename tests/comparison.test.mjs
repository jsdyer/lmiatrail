import {test} from 'node:test';
import assert from 'node:assert/strict';
import {comparisonState} from '../web/comparison.mjs';

const snapshot = {
  config:{quarter:'2026Q2',pairs:{sea:['72602','94142'],extra:['10101','72602']}},
  periods:{'2026Q2':{},'2025Q3':{}},
  jobs:{
    '72602':{title:'Deck officers, water transport',totals:{'2026Q2':[25,36,7],'2025Q3':[33,41,10]}},
    '94142':{title:'Fish and seafood plant workers',totals:{'2026Q2':[25,471,23],'2025Q3':[24,419,23]}},
    '10101':{title:'Extra occupation',totals:{'2026Q2':[0,0,1]}}
  }
};
const read = hash => comparisonState(new URLSearchParams(hash),snapshot);

test('the same approval count can cover different totals of positions',()=>{
  const positions=read('');
  assert.deepEqual(positions.rows.map(r=>r.percentage),[3600/471,100]);
  assert.match(positions.heading,/25 approvals each/);
  assert.equal(positions.hash,'#pair=sea&when=2026Q2');
  const approvals=read('pair=sea&count=lmias');
  assert.deepEqual(approvals.rows.map(r=>r.percentage),[100,100]);
  assert.deepEqual(read(approvals.hash.slice(1)),approvals);
});
test('any two distinct codes can be shared and the question follows the selected quarter',()=>{
  const custom=read('pair=94142-72602&when=2025Q3');
  assert.equal(custom.hash,'#pair=94142-72602&when=2025Q3');
  assert.equal(custom.rows[0].percentage,100);
  assert.doesNotMatch(custom.heading,/each/);
});
test('an absent record is distinguishable from a published zero',()=>{
  assert.equal(read('pair=extra').rows[0].values[1],0);
  const missing=read('pair=extra&when=2025Q3');
  assert.equal(missing.rows[0].values,undefined);
  assert.equal(missing.rows[1].percentage,100);
  assert.doesNotMatch(missing.heading,/each/);
});
test('invalid and duplicate codes or unknown periods never become chart labels',()=>{
  for(const value of ['72602-72602','<i>','constructor','__proto__','10101-99999','94142']) {
    assert.deepEqual(read('pair='+value+'&when=constructor&count=foo'),read(''));
  }
});
