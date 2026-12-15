'use strict';
const test=require('node:test'),assert=require('node:assert/strict');
const {run,bounds,overlaps}=require('./nine_split');
const {profiles}=require('../project/rig-profiles');
const {poses}=require('../project/rig-poses');
const trial=require('./nine_boxes'),front=require('./nine_front'),curve=require('../desk/belt-curve');


test('inner check retains the original centres, depth and every other box',()=>{
  const {inner}=require('./nine_core');
  const outer=front.layout(profiles[0],0),core=inner(outer);
  for(const [i,v] of core.entries()){
    assert.deepEqual(v.centre,outer[i].centre);
    if(v.key==='brake'){
      assert.equal(v.mm[2],outer[i].mm[2]);
      assert.ok(Math.abs(Math.hypot(...v.mm.slice(0,2))-150)<1e-8);
    }else assert.deepEqual(v,outer[i]);
  }
});
test('bounds keep contacts at both extremes of a rotated local frame',()=>{
  const spine={o:[20,10,0],x:[0,0,-1],y:[0,1,0],z:[1,0,0]};
  const s=bounds({positions:[25,13,-1,15,8,2]},spine,2);
  assert.deepEqual(s.lo,[-4,-4,-10]);
  assert.deepEqual(s.hi,[2,6,10]);
  for(const z of [-11,11])assert.ok(overlaps(s,{centre:[0,0,z],mm:[2,2,2]}));
  for(const z of [-12,12])assert.ok(!overlaps(s,{centre:[0,0,z],mm:[2,2,2]}));
  assert.throws(()=>bounds({positions:[NaN,1,1]},spine,2));
});

test('two-sided sparse results match unfiltered geometry in both directions',()=>{
  for(const id of ['short','middle'])for(const n of [28,56]){
    const p=profiles.find(v=>v.id===id),w=curve.reference(p,n);
    const expected=[];
    for(const [i,q] of poses.entries()){
      const scene=trial.drawing(p,q,n,w,.5);
      const pair=[0,30].map(mm=>trial.check(p,q,scene,front.layout(p,mm)));
      if(pair.some(r=>r.body.length||r.harness.length))expected.push([i,...pair]);
    }
    const result=run({id,n,frames:poses});
    assert.deepEqual(result,{count:poses.length,hits:expected});
    assert.equal(result.hits.length,id==='short'?1:0);
  }
});
