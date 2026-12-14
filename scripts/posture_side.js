'use strict';
const m=require('../desk/rig-model'),front=require('./belt_front'),side=require('../desk/side-boxes');
const {dimensions,hits}=require('./pack_motion'),{profiles}=require('../project/rig-profiles');
const {poses}=require('../project/rig-poses');
const shapes=['smallest','turned'];
function check(p,n=28){
  const stand=m.standing(),g=m.shape(p,stand);
  const boxes=side.make(p,stand,dimensions.smallest);
  const mid=m.mix(boxes[0].center,boxes[1].center,.5);
  const from=o=>m.mul(m.sub(mid,o),p.stature/640);
  const hip=from(m.mix(g.sides[0].thigh.o,g.sides[1].thigh.o,.5)),waist=from(g.spine.o);
  const ref=front.reference(p,n);
  const rows=[stand,...poses].map(q=>{
    const scene=front.scenes(p,q,n,ref,[13.5])['13.5'];
    const result={pose:q===stand?'stand':q.id};
    for(const key of shapes){
      const pair=side.make(p,q,dimensions[key]);
      if(m.len(m.sub(m.mix(pair[0].center,pair[1].center,.5),mid))>1e-9)
        throw Error('Side centres moved');
      result[key]=hits(scene,pair);
    }
    return result;
  });
  return {id:p.id,hip,waist,rows};
}
if(require.main===module)process.stdout.write(JSON.stringify(profiles.map(p=>check(p))));
module.exports={check};
