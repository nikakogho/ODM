'use strict';
const test=require('node:test'),assert=require('node:assert/strict');
const m=require('../desk/rig-model'),front=require('./belt_front'),bands=require('../desk/rig-bands');
const {poses}=require('../project/rig-poses'),{profiles}=require('../project/rig-profiles');
const {proof}=require('../project/shift-study'),{cover}=require('./shift_cover');
test('standing and posed witnesses lie on the stated triangle edges in world coordinates',()=>{
  for(const record of proof){
    const p=profiles.find(v=>v.id===record.profile),n=record.mesh,ref=front.reference(p,n);
    const cache=new Map();
    for(const [index,part,i,j,t,box,...pos] of record.points){
      const pose=[m.standing(),...poses][index];
      if(!cache.has(index)){
        const s=front.scenes(p,pose,n,ref,[13.5])['13.5'];
        cache.set(index,[...s.body,...s.panels,...s.zones.filter(bands.primary)]);
      }
      const {positions:v,indices:f}=cache.get(index)[part];
      assert.ok([0,1,4,5].includes(box));
      assert.ok(i===j?f.includes(i):f.some((a,k)=>a===i&&f[k%3===2?k-2:k+1]===j));
      const actual=m.shape(p,pose).spine.point(...pos.map(x=>x*640/p.stature));
      for(let k=0;k<3;k++){
        const expected=(1-t)*v[3*i+k]+t*v[3*j+k];
        assert.ok(Math.abs(expected-actual[k])<1e-9);
      }
    }
  }
});
test('reject degenerate range and preserve an uncovered sliver',()=>{
  assert.throws(()=>cover([],[0,0,0],[0,0,1]));
  const rectangles=[{bottom:0,top:2,near:-2,far:.48},{bottom:0,top:2,near:.49,far:2}];
  assert.equal(cover(rectangles,[0,0,0],[0,2,1]).max,.49);
});
