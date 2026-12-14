'use strict';
const {test}=require('node:test');
const assert=require('node:assert/strict');
const {pair}=require('./rig_coverage');
const {score}=require('./rig_bands');
const {simulate,shoulders}=require('../desk/rig-bands');
const {standing,shape}=require('../desk/rig-model');
const {profiles}=require('../project/rig-profiles.json');
const {poses}=require('../project/rig-poses.json');

test('reused standing edges agree with fresh references for both full inspections',()=>{
  const right=poses.find(q=>q.id==='right-step');
  assert.equal(right.label,'Right knee raised');
  let opposite=0;
  for(const {id,label,n,massKg,...p} of profiles){
    const result=pair(p);
    for(const [key,pose] of [['standing',standing()],['rightStep',right]]){
      const scene=simulate(p,pose);
      const moved=shoulders(scene,shape(p,pose),-1);
      assert.deepEqual(result[key],score(moved));
      assert.equal(result[key].flags.any,Object.entries(result[key].flags)
        .some(([name,value])=>name!=='any'&&value));
      opposite+=Number(result[key].flags.opposite);
    }
    assert.equal(result.standing.growth,0);
    assert.equal(result.standing.shortening,0);
    assert.ok(result.rightStep.growth>0);
  }
  assert.ok(opposite>0);
});

test('non-numeric labels and invalid dimensions cannot enter the worker',()=>{
  assert.throws(()=>pair(profiles[0]),/positive dimensions/);
  assert.throws(()=>pair({chestWidth:0}),/positive dimensions/);
});
