'use strict';
const {test}=require('node:test'),assert=require('node:assert/strict');
const m=require('../desk/rig-model'),fixed=require('../desk/fixed');
const {profiles}=require('../project/rig-profiles'),{poses}=require('../project/rig-poses');
const front=require('./belt_front'),space=require('../desk/pack-size');
const {dimensions,hits}=require('./pack_motion'),rear=require('./pack_rear');
const {shifted}=require('./pack_height');

test('the second sweep changes only depth in the block frame',()=>{
  const p=profiles.find(v=>v.id==='middle'),qs=[m.standing(),...poses],n=28;
  const ref=front.reference(p,n),read=q=>front.scenes(p,q,n,ref,[13.5])['13.5'];
  const neutral=fixed.reference(p,read(m.standing()));
  const result=rear.run(p,qs,n);
  for(const [i,q] of qs.entries()){
    const scene=read(q);
    for(const mode of ['pivot','trunk']){
      const boxes=shifted(space.base(p,q,scene,neutral,mode),p,dimensions.turned,1);
      for(const mm of [0,5,10,20,40,60,90,120]){
        const moved=boxes.map(b=>({...b,center:m.add(b.center,m.mul(b.axes[2],-mm*640/p.stature))}));
        const direct=hits(scene,moved);
        assert.deepEqual(result[i][mode].filter(([,a,b])=>a<mm&&mm<b).map(v=>v[0]).sort(),
                         [...direct.body,...direct.harness].sort());
      }
    }
  }
});
