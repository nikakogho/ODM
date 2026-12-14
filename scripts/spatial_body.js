'use strict';
// Only the standing reference is shared between the two models.
const m=require('../desk/rig-model'),c=require('../desk/carried'),f=require('../desk/fixed');
const {dimensions}=require('./pack_motion'),{shifted}=require('./pack_height');
const {profiles}=require('../project/rig-profiles');
function geometry(p){
  const g=m.shape(p,m.standing()),scale=p.stature/640;
  const [a,b]=shifted(c.boxes(g,'trunk',f.scale(p)),p,dimensions.turned,1);
  const mid=m.mix(a.center,b.center,.5);
  const hip=m.mix(g.sides[0].thigh.o,g.sides[1].thigh.o,.5);
  const from=o=>m.mul(m.sub(mid,o),scale);
  if([a,b].some(box=>box.axes.some((v,i)=>Math.abs(v[i]-1)>1e-10))||
    Math.abs(mid[0])>1e-9||m.len(m.sub(b.center,a.center))!==b.center[0]-a.center[0])
    throw Error('Standing frame changed');
  return {id:p.id,hip:from(hip),waist:from(g.spine.o),halfSpacingMm:(b.center[0]-mid[0])*scale};
}
if(require.main===module)process.stdout.write(JSON.stringify(profiles.map(geometry)));
module.exports={geometry};
