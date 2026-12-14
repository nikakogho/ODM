'use strict';
const gear=require('../desk/fixed'),carried=require('../desk/carried'),m=require('../desk/rig-model');
const {profiles}=require('../project/rig-profiles');
function sample(p){
  const g=m.shape(p,m.standing()),size=gear.scale(p);
  const boxes=carried.boxes(g,'pelvis',size);
  return boxes.map(b=>b.half.map(v=>2*v*p.stature/640));
}
if(require.main===module)process.stdout.write(JSON.stringify(profiles.map(sample)));
module.exports={sample};
