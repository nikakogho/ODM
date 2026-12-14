'use strict';
const test=require('node:test'),assert=require('node:assert/strict');
const {pair}=require('./leg_gap_survey'),{profiles}=require('../project/rig-profiles');
const {standing,rightStep,either,byMass}=require('../project/leg-gap-survey');
const {overall,byMass:original}=require('../project/rig-coverage');

test('preserve the original two-pose counts in each mass group',()=>{
  assert.equal(either.n,5428);
  assert.equal(either.current.harness.total,overall.paired.either);
  assert.equal(byMass.length,original.length);
  for(const [i,r] of byMass.entries()){
    assert.equal(r.n,original[i].n);
    assert.equal(r.current.harness.total,original[i].paired.either);
    assert.equal(r.minKg,original[i].minKg);
    assert.equal(r.maxKgInclusive,original[i].maxKgInclusive);
  }
});

test('paired flags reconcile at both heights across all records',()=>{
  for(const key of ['current','quarter','quarterMatched','half','halfMatched']){
    for(const kind of ['harness','gear']){
      const union=either[key][kind],a=standing[key][kind],b=rightStep[key][kind];
      assert.ok(union.total>=Math.max(a.total,b.total)&&union.total<=a.total+b.total);
      assert.equal(union.total,either.current[kind].total+union.added-union.cleared);
      for(const field of ['total','added','cleared'])
        assert.equal(union[field],byMass.reduce((s,r)=>s+r[key][kind][field],0));
    }
  }
  for(const key of ['quarter','half']){
    const matched=either[key+'Matched'];
    assert.equal(matched.vsFixed.total,matched.harness.total);
    assert.equal(matched.vsFixed.total,either[key].harness.total+matched.vsFixed.added-matched.vsFixed.cleared);
  }
});

test('survey uses dimensions alone and reproduces the right-step example',()=>{
  const {id,label,massKg,...dims}=profiles.find(p=>p.id==='heavy');
  assert.throws(()=>pair({...dims,thigh:0}));
  const example=pair(dims);
  assert.ok(example.rightStep.current.pelvis);
  assert.equal(example.rightStep.halfMatched.pelvis,false);
});
