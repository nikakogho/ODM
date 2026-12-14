'use strict';
const test=require('node:test'),assert=require('node:assert/strict');
const model=require('../desk/rig-model'),bands=require('../desk/rig-bands');
const {audit}=require('./rig_audit'),arms=require('./arm_sections');
const {profiles}=require('../project/rig-profiles'),{poses}=require('../project/rig-poses');
const {chart}=require('../desk/arm-view');
const data=require('../project/arm-sections');
const motion=require('../project/chest-motion');

test('arm controls preserve shoulder origins, mesh scale and upper arm length',()=>{
  for(const p of profiles){
    const q=model.standing(),g=model.shape(p,q);
    assert.deepEqual(arms.standing(0),q);
    for(const degrees of [-5,0,5]){
      const next=model.shape(p,arms.standing(degrees)),scene=model.figure(next);
      for(const [i,{side,arm}] of next.sides.entries()){
        const mesh=scene.body.find(v=>v.name===side+' arm');
        assert.deepEqual(arm.o,g.sides[i].arm.o);
        assert.ok(Math.abs(model.len(model.sub(arm.o,next.sides[i].fore.o))-112)<1e-9);
        assert.ok(Math.abs(arms.ringLength(mesh,arm)-28*46*Math.sin(Math.PI/28))<1e-7);
        assert.ok(Math.abs(Math.abs(arm.y[0])-Math.sin(Math.atan(.26)+degrees*Math.PI/180))<1e-9);
      }
    }
  }
});

test('only the chest band and its stripe change, including in motion',()=>{
  const p=profiles[0];
  for(const pose of [model.standing(),...poses]){
    const before=bands.simulate(p,pose),after=bands.simulate(p,pose,{taper:true});
    assert.deepEqual(before.body,after.body);
    assert.deepEqual(before.panels,after.panels);
    assert.deepEqual(before.scores,after.scores);
    for(const [i,v] of before.zones.entries()){
      if(v.name.startsWith('Chest'))assert.notDeepEqual(v.positions,after.zones[i].positions);
      else assert.deepEqual(v,after.zones[i]);
    }
  }
});

test('isolating upper arms agrees with whole chest inspection for the same standing drawings',()=>{
  for(const p of profiles){
    const row=arms.check({...p,flexed:345},.20);
    for(const [key,degrees] of [['closer',-5],['original',0],['wider',5]]){
      for(const taper of [true,false]){
        const scene=bands.simulate(p,arms.standing(degrees),{taper});
        const hit=audit(scene.zones.filter(v=>v.name==='Chest'),scene.body).body.length>0;
        assert.equal(hit,taper?row[key].original.taper:row[key].original.hit);
      }
    }
  }
});

test('pair counts and dashboard chart agree in each cell',()=>{
  assert.equal(data.n,5428);
  assert.equal(data.cells.original.original.hits,1839);
  for(const [pose,values] of Object.entries(data.cells)){
    for(const [size,v] of Object.entries(values)){
      assert.equal(v.hits,values.original.hits+v.vsOriginalSize.added-v.vsOriginalSize.cleared);
      assert.equal(v.hits,data.cells.original[size].hits+v.vsOriginalPose.added-v.vsOriginalPose.cleared);
      assert.equal(v.tapered,v.hits+v.taperAdded-v.taperCleared);
      assert.ok(chart(data,size,true).includes('value="'+v.tapered+'" max="5428"'));
      assert.equal(v.taperAdded,0);
      assert.deepEqual(data.taperedOther[pose],{body:0,fold:0,degenerate:0});
      assert.ok(v.hitsInside<=v.inside&&v.hitsInside<=v.hits);
      assert.ok(chart(data,size).includes('value="'+v.hits+'" max="5428"'));
    }
  }
});

test('whole-harness outcomes reconcile by build and recording',()=>{
  const all=motion.sampled;
  assert.equal(all.n,8606);
  assert.equal(all.harness.original,1389);
  assert.equal(all.chest.original,285);
  for(const [k,v] of Object.entries(all)){
    if(k==='n')continue;
    assert.equal(v.tapered,v.original+v.added-v.cleared);
    for(const group of [motion.byBuild,motion.byClip])for(const field of Object.keys(v))
      assert.equal(v[field],Object.values(group).reduce((s,t)=>s+t[k][field],0));
  }
});
