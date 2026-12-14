'use strict';
// Standing only. Test two explicit choices for the common front-to-back origin.
const m=require('../desk/rig-model'),c=require('../desk/carried'),f=require('../desk/fixed');
const {dimensions}=require('./pack_motion'),{shifted}=require('./pack_height');
const {profiles}=require('../project/rig-profiles');
function depth(p){
  const g=m.shape(p,m.standing()),mm=p.stature/640;
  const [a,b]=shifted(c.boxes(g,'trunk',f.scale(p)),p,dimensions.turned,1);
  const mid=m.mix(a.center,b.center,.5);
  const hip=m.mix(g.sides[0].thigh.o,g.sides[1].thigh.o,.5);
  if(m.len(m.sub(a.axes[2],[0,0,1]))>1e-9||Math.abs(a.center[2]-b.center[2])>1e-9)
    throw Error('Standing axis changed');
  return {id:p.id,waist:(g.spine.o[2]-mid[2])*mm,hip:(hip[2]-mid[2])*mm};
}
if(require.main===module)process.stdout.write(JSON.stringify(profiles.map(depth)));
module.exports={depth};
