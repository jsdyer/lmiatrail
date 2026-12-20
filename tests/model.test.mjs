import {test} from 'node:test';
import assert from 'node:assert/strict';
import {orderedRows,decode,matches,regionLabel,externalRegion} from '../web/model.mjs';
const rows=decode({labels:[['Quebec','Ontario'],['Low Wage'],['Québec Café','Example Inc.'],['Montréal, QC','Toronto, ON'],['63200-Cooks','(blank)']],records:[[0,0,0,0,0,1,1],[1,0,1,1,1,1,4]]},'2026Q2');
test('searches across occupation, city and employer without accents or case',()=>{
  assert.equal(matches(rows,{terms:'cafe MONTREAL NOC 63200'}).length,1);
  assert.equal(matches(rows,{province:'Ontario',terms:'cooks'}).length,0);
  assert.equal(matches(rows,{noc:'63200'})[0].employer,'Québec Café');
});
test('keeps missing occupations and source counts intact',()=>{
  assert.deepEqual(matches(rows,{}).map(r=>r.positions),[4,1]);
  assert.equal(rows[1].title,'Occupation unspecified by ESDC');
  assert.equal(regionLabel(externalRegion),'Head office outside Canada');
});

import {quarterTotals, rank, groupName} from '../web/model.mjs';
test('paired counts preserve empty quarters and distinguish assessments from positions',()=>{
  assert.deepEqual(quarterTotals(rows,['2026Q2','2026Q3']),[
    {quarter:'2026Q2',rows:2,positions:5,lmias:2},
    {quarter:'2026Q3',rows:0,positions:0,lmias:0}
  ]);
  assert.throws(()=>quarterTotals(rows,['2026Q1']));
});
test('rank exact labels by all positions before pagination',()=>{
  const many=[...rows,...Array.from({length:30},()=>({...rows[0],address:'New address'}))];
  assert.deepEqual(rank(many,'employer'),[['Québec Café',31],['Example Inc.',4]]);
  assert.deepEqual(rank(many,'stream'),[['Low Wage',35]]);
  assert.deepEqual(rank(many,'occupation')[0],['Cooks (63200)',31]);
  assert.equal(groupName({...rows[1],province:externalRegion},'region'),'Head office outside Canada');
  assert.throws(()=>rank(rows,'search'));
});

test('changing row order preserves the matched set and default order',()=>{
  const input=[{employer:'Zulu',quarter:'2025Q3'}, {employer:'Able',quarter:'2025Q4'}];
  assert.equal(orderedRows(input,'quarter')[0].quarter,'2025Q4');
  assert.equal(orderedRows(input,'employer')[0].employer,'Able');
  assert.equal(orderedRows(input,'positions')[0].employer,'Zulu');
});
