'use strict';
const {test}=require('node:test'),assert=require('node:assert/strict');
const m=require('../desk/rig-model'),fixed=require('../desk/fixed'),c=require('../desk/carried');
const {profiles}=require('../project/rig-profiles'),{poses}=require('../project/rig-poses');
const {dimensions,run}=require('./pack_motion'),{shifted}=require('./pack_height');
const front=require('./belt_front'),space=require('../desk/pack-size');
const close=(x,y)=>assert.ok(Math.abs(x-y)<1e-7,x+' vs '+y);

test('fixed block sizes and common near and inner faces across differing frames',()=>{
  for(const p of [profiles[0],profiles.at(-1)]){
    const ref=front.reference(p,28),read=q=>front.scenes(p,q,28,ref,[13.5])['13.5'];
    const neutral=fixed.reference(p,read(m.standing()));
    for(const q of [m.standing(),poses.find(p=>p.id==='left-bent')]){
      const scene=read(q);
      for(const mode of ['pivot','trunk']){
        const base=space.base(p,q,scene,neutral,mode);
        for(const [k,mm] of Object.entries(dimensions)){
          const moved=space.resize(base,p,mm);
          for(const [i,b] of moved.entries()){
            const original=base[i],s=i?1:-1;
            const shift=c.local(original,b.center);
            close(shift[0]-s*b.half[0],-s*original.half[0]);
            close(shift[1],0);
            close(shift[2]+b.half[2],original.half[2]);
            if(k==='viewer')close(m.len(shift),0);
            for(let j=0;j<3;j++)close(b.half[j]*p.stature/320,mm[j]);
            const bottom=shifted(base,p,mm,1)[i];
            close(c.local(original,bottom.center)[1]-b.half[1],-original.half[1]);
            const half=shifted(base,p,mm,.5)[i];
            close(m.len(m.sub(half.center,m.mix(b.center,bottom.center,.5))),0);
          }
        }
        assert.throws(()=>space.resize(base,p,[1,-2,3]));
      }
    }
  }
});

test('the middle build distinguishes the bent-elbow pose from the right step',()=>{
  const p=profiles.find(v=>v.id==='middle');
  const [stand,step,bent]=run(p,[m.standing(),...['right-step','left-bent'].map(k=>poses.find(p=>p.id===k))],28);
  for(const result of [stand,step])for(const v of Object.values(result.pivot))
    assert.deepEqual(v,{body:[],harness:[]});
  assert.deepEqual(bent.pivot.viewer.body,[]);
  for(const k of ['smallest','turned','leastDepth'])assert.deepEqual(bent.pivot[k].body,['L thigh']);
});
