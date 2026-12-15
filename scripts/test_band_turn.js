'use strict';
const {test}=require('node:test'),assert=require('node:assert/strict');
const trial=require('./band_turn'),prior=require('./chest_turn');
const {profiles}=require('../project/rig-profiles'),{poses}=require('../project/rig-poses');
const model=require('../desk/rig-model'),curve=require('../desk/belt-curve');
const thigh=require('./thigh_choice'), {standing}=require('../desk/thigh-choice');

test('freeze the standing choice and match the earlier step on both meshes',()=>{
  const q=poses.find(p=>p.id==='right-step');
  for(const p of [profiles[0],profiles.at(-1)]){
    const rows=trial.screen(p,[q]),old=prior.screen(p,[]);
    assert.equal(rows.change,standing(p).change);
    for(const n of [28,56]){
      const [rest,step,repeated]=rows[n];
      assert.deepEqual(step,repeated);
      assert.deepEqual(step.rule.flags,old[n][0].direct);
      assert.deepEqual(step.rule.pairs,old[n][0].bodyPairs);
      const {current,g}=thigh.scene(p,model.standing(),n,curve.reference(p,n),.5);
      assert.deepEqual(rest.lower.flags,prior.inspect(prior.pair(current,g).direct).flags);
      assert.equal(rest.rule.thighs,rest.lower.thighs);
    }
  }
});
