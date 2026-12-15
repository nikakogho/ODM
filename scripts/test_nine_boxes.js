'use strict';
const {test}=require('node:test'),assert=require('node:assert/strict');
const trial=require('./nine_boxes'),model=require('../desk/rig-model'),curve=require('../desk/belt-curve');
const {profiles}=require('../project/rig-profiles'),{poses}=require('../project/rig-poses');
const cargo=require('../desk/divided-boxes'),saved=require('../project/nine-boxes');

test('touching faces, penetration and placement relative to the rear plane',()=>{
  const a={index:0,centre:[0,0,0],mm:[10,12,10]};
  const b={...a,index:1,centre:[0,12,0]};
  assert.deepEqual(trial.collisionPairs([a,b]),[]);
  b.centre[1]-=.1;
  assert.deepEqual(trial.collisionPairs(trial.place([a,b],135)),[[0,1]]);
  assert.equal(a.centre[2],0);
  for(const k of ['flat','stack'])assert.deepEqual(trial.layout(k),saved.layouts[k].items);
});

test('torso rotation and stature preserve millimetres and the original adjustment',()=>{
  const q=poses.find(q=>q.id==='left-turn');
  for(const p of profiles){
    const plane=trial.setting(p);
    assert.equal(plane,saved.planesMm[p.id]);
    const g=model.shape(p,q);
    for(const name of ['flat','stack']){
      const items=trial.place(trial.layout(name),plane);
      for(const b of cargo.boxes(p,q,items)){
        const v=items[b.index],d=model.sub(b.center,g.spine.o);
        for(const [k,axis] of b.axes.entries()){
          assert.ok(Math.abs(model.dot(d,axis)*p.stature/640-v.centre[k])<1e-7);
          assert.ok(Math.abs(b.half[k]*2*p.stature/640-v.mm[k])<1e-7);
        }
      }
    }
  }
});

test('recover the left turn exception in both layouts with the current shared chest edge',()=>{
  const p=profiles.find(p=>p.id==='heavy'),q=poses.find(q=>q.id==='left-turn');
  for(const n of [28,56]){
    const w=curve.reference(p,n);
    for(const drop of [.25,.5]){
      const scene=trial.drawing(p,q,n,w,drop);
      for(const k of ['flat','stack']){
        const items=trial.place(trial.layout(k),trial.setting(p));
        assert.deepEqual(trial.check(p,q,scene,items),{body:[],harness:[[1,'Waist']]});
      }
    }
  }
});
