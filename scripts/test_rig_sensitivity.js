const test=require('node:test'),assert=require('node:assert/strict');
const {run}=require('./rig_sensitivity');
const report=require('../project/rig-sensitivity');
test('all combinations of hypothesized arm and thigh contours retain the ordering',()=>{
  assert.equal(new Set(report.map(r=>[r.factor,r.ratio].join(':'))).size,9);
  for(const r of report){
    assert.equal(r.n,208);
    assert.ok(r.inward<=r.base&&r.base<=r.outward);
    assert.equal(r.inward,r.base+r.added-r.removed);
    assert.equal(r.added,0);
  }
  assert.equal(report.filter(r=>r.inward===r.base).length,1);
});
test('sensitivity comparison reproduces',()=>assert.deepEqual(run(),report));
