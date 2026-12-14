'use strict';
const {test}=require('node:test'),assert=require('node:assert/strict');
const m=require('../desk/rig-model'),fixed=require('../desk/fixed'),c=require('../desk/carried');
const {profiles}=require('../project/rig-profiles'),{poses}=require('../project/rig-poses');
const front=require('./belt_front'),space=require('../desk/pack-size');
const {dimensions,hits}=require('./pack_motion'),rise=require('./rise_windows');

test('open boundaries retain a single exact touch and clipped interior',()=>{
  assert.deepEqual(rise.merge([[0,2],[-2,0],[1,3]]),[[-2,0],[0,3]]);
  const box={half:[1,1,1],center:[0,0,0],axes:[[1,0,0],[0,1,0],[0,0,1]]};
  const tri=(...positions)=>({positions,indices:[0,1,2]});
  assert.deepEqual(rise.windows(box,tri(1,2,0,1,1,1,1,3,1),1),[]);
  const s=rise.windows(box,tri(-5,4,-4,5,4,-4,0,4,6),2);
  assert.deepEqual(s,[[2*(4-1+1e-7),2*(4+1-1e-7)]]);
});

test('swept ranges match direct mesh clipping for oblique triangles',()=>{
  let seed=206;
  const rnd=()=>((seed=(1664525*seed+1013904223)>>>0)/4294967296);
  const box={half:[3,5,4],center:[2,1,0],axes:[[.8,.6,0],[-.6,.8,0],[0,0,1]]};
  for(let i=0;i<1000;i++){
    const mesh={positions:Array.from({length:9},()=>rnd()*50-20),indices:[0,1,2]};
    const ranges=rise.windows(box,mesh,2.7);
    for(const dz of [0,rnd()*70,rise.MAX]){
      const moved={...box,center:m.add(box.center,m.mul(box.axes[1],dz/2.7))};
      assert.equal(ranges.some(([l,h])=>l<dz&&dz<h),c.crosses(moved,mesh));
    }
  }
});

test('intermediate positions match direct inspection on complete meshes',()=>{
  const qs=[m.standing(),...poses];
  for(const n of [28,56])for(const p of [profiles[0],profiles.at(-1)]){
    const rows=rise.run(p,qs,n);
    const ref=front.reference(p,n),read=q=>front.scenes(p,q,n,ref,[13.5])['13.5'];
    const neutral=fixed.reference(p,read(m.standing()));
    for(const [i,q] of qs.entries()){
      const scene=read(q);
      for(const mode of ['pivot','trunk']){
        const base=space.resize(space.base(p,q,scene,neutral,mode),p,dimensions.turned);
        for(const mm of [0,37,69.65,80,90,100,110,120,130,139.3]){
          const boxes=base.map(b=>({...b,center:m.add(b.center,m.mul(b.axes[1],mm*640/p.stature))}));
          const direct=hits(scene,boxes);
          assert.deepEqual([...new Set(rows[i][mode].filter(([,l,h])=>l<mm&&mm<h).map(r=>r[0]))].sort(),
            [...direct.body,...direct.harness].sort());
        }
      }
    }
  }
});
