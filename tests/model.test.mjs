import {test} from 'node:test';
import assert from 'node:assert/strict';
import {decode,matches,regionLabel,externalRegion} from '../web/model.mjs';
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
