'use strict';
const {test}=require('node:test'),assert=require('node:assert/strict');
const m=require('../desk/rig-model'),fixed=require('../desk/fixed'),space=require('../desk/pack-size');
const {profiles}=require('../project/rig-profiles'),{poses}=require('../project/rig-poses');
const front=require('./belt_front'),frames=require('./pack_frames'),height=require('./pack_height');
const {dimensions}=require('./pack_motion');
const close=(a,b)=>assert.ok(Math.abs(a-b)<1e-7,a+' vs '+b);

test('complete run uses the same collisions and axes as the sample',()=>{
  const qs=[m.standing(),...poses],p=profiles.find(p=>p.id==='middle');
  const frame=frames.run(p,qs,28),reference=height.run(p,qs,28);
  for(const m of ['pivot','trunk'])for(const [i,row] of frame.entries()){
    const [viewer,centre,bottom,mid,top]=row[m];
    for(const [k,observed] of [[0,centre],[2,bottom]]){
      const {body,harness}=reference[i][m].turned[k];
      assert.deepEqual(observed,body.concat(harness).sort());
    }
    if(!i){
      assert.deepEqual(viewer,[]);
      [0,0,-84.1].forEach((v,j)=>close(mid[j],v));
      [0,139.3,-84.1].forEach((v,j)=>close(top[j],v));
    }
  }
});
test('paired midpoint matches the bin spacing used for the mass comparison',()=>{
  const p=profiles.find(p=>p.id==='middle'),q=m.standing(),grid=front.reference(p,28);
  const scene=front.scenes(p,q,28,grid,[13.5])['13.5'],ref=fixed.reference(p,scene);
  const half=require('../project/pack-distribution').halfSpacingMm;
  const base=space.base(p,q,scene,ref,'pivot');
  const boxes=height.shifted(base,p,dimensions.turned,1);
  for(const b of boxes)close(m.len(m.sub(b.center,frames.centre(boxes)))*p.stature/640,half);
});
