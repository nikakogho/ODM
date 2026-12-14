'use strict';
const test=require('node:test'),assert=require('node:assert/strict');
const m=require('../desk/rig-model'),legs=require('../desk/leg-audit'),view=require('../desk/thigh-view');
const choice=require('./thigh_choice'),cmp=require('./hip_replay'),{rotate}=require('./hip_cases');
const {profiles}=require('../project/rig-profiles'),{poses}=require('../project/rig-poses');
const replay=require('../project/hip-replay'),survey=require('../project/thigh-choice');
const {standing}=require('../desk/thigh-choice');
test('the standing choice uses the displayed band and body meshes at both heights',()=>{
  for(const p of profiles)for(const [key,d] of [['closer',-2],['standing',0],['wider',2]]){
    const a=standing(p,1.2,d);
    for(const [name,drop] of [['lower',.25],['lowest',.5]]){
      const {bands,thighs,left,right}=view.section(p,key,1.2,drop);
      assert.deepEqual(a[name],{bands,thighs,body:!!(left.length||right.length)});
      assert.doesNotMatch(view.figure(p,key,1.2,drop),/NaN|undefined/);
    }
    if(key==='standing')assert.ok(!a.change);
  }
  assert.ok(standing(profiles[0],1.2,-2).change);
});
test('turning the thigh keeps knee, hip and shin locations fixed',()=>{
  for(const q of poses){
    const g=m.shape(profiles[0],q),turned=rotate(g,[.21,-.37]);
    for(const [i,s] of g.sides.entries()){
      const v=turned.sides[i];
      assert.equal(v.shin,s.shin);
      assert.equal(v.thigh.o,s.thigh.o);
      assert.ok(m.len(m.sub(v.thigh.point(0,-148,0),s.thigh.point(0,-148,0)))<1e-7);
      assert.ok(m.len(m.sub(v.thigh.x,s.thigh.x))>.1);
    }
  }
});
test('leg-only scores agree with the current full-body scenes',()=>{
  for(const n of [28,56])for(const p of [profiles[0],profiles.at(-1)])for(const q of [m.standing(),poses[2],poses.at(-1)]){
    const fast=cmp.check(p,q,n),weights=require('../desk/belt-curve').reference(p,n);
    for(const [k,d] of [['lower',.25],['lowest',.5]]){
      const v=legs.inspect(choice.scene(p,q,n,weights,d).current);
      assert.equal(v.bands,fast[k].bands);
      assert.equal(!!(v.left.length||v.right.length),fast[k].body);
      assert.equal(v.thighs,fast[k].thighs);
    }
  }
});
test('clip totals and paired changes retain newly introduced flags',()=>{
  for(const n of [28,56]){
    const s=survey[n];
    assert.equal(s.moving.n,16*survey.selection.baseline.switches);
    assert.equal(s.moving.pairs.added,0);
    assert.equal(s.survey.either.cleared,223);
    for(const k of ['waist','constant','separate','mirrored']){
      const row=replay[n].pooled[k];
      for(const h of ['original','lower','lowest']){
        const v=row[h];
        assert.equal(v.any,row.lower.any+v.vsLower.added-v.vsLower.cleared);
        assert.equal(v.any,Object.values(replay[n].byClip).reduce((sum,r)=>sum+r[k][h].any,0));
      }
    }
  }
  const hand=require('../project/thigh-hand').pooled,cases=require('../project/hip-cases').pooled;
  assert.equal(cases.n,replay[28].pooled.waist.lower.any);
  assert.equal(hand.original.original.total,cases.pairs['L / L hand'].persistent);
  assert.equal(hand.original.midpoint.total,0);
  assert.equal(hand.lowerStress.every,0);
});
