'use strict';
// Signed distance to a plane is linear over each triangle, so vertex minima suffice.
const model=require('../desk/rig-model');
const {profiles}=require('../project/rig-profiles');
const {poses}=require('../project/rig-poses');

function feet(profile,n){
  const g=model.shape(profile,model.standing());
  const parts=model.figure(g,n).body;
  return ['L foot','R foot'].map(name=>{
    const p=parts.find(v=>v.name===name);
    const points=[];
    for(let i=0;i<p.positions.length;i+=3){
      const v=p.positions.slice(i,i+3);
      points.push(model.mul(model.sub(v,g.spine.o),profile.stature/640));
    }
    if(points.length!==6*n||points.flat().some(v=>!Number.isFinite(v)))throw Error('Foot mesh changed');
    return points;
  });
}
function offsets(profile){
  // All foot frames keep the same axes. Verify before using translation alone.
  const base=model.shape(profile,model.standing());
  return Object.fromEntries(poses.map(pose=>{
    const g=model.shape(profile,pose);
    const shifts=g.sides.map((s,i)=>{
      const old=base.sides[i].foot;
      if(['x','y','z'].some(k=>model.len(model.sub(old[k],s.foot[k]))>1e-12)||
         model.len(model.sub(base.spine.o,g.spine.o))>1e-12)throw Error('Pose changed axes or origin');
      return model.mul(model.sub(s.foot.o,old.o),profile.stature/640);
    });
    return [pose.id,shifts];
  }));
}
if(require.main===module){
  const output=Object.fromEntries(profiles.map(p=>[p.id,{viewer:feet(p,32),dense:feet(p,64),offsets:offsets(p)}]));
  process.stdout.write(JSON.stringify(output));
}
module.exports={feet,offsets};
