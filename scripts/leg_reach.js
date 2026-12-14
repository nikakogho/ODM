'use strict';
const m=require('../desk/rig-model'),{profiles}=require('../project/rig-profiles');
function reach(p){
  const scale=p.stature/640,legs=m.shape(p,m.standing()).sides;
  const vectors=legs.map(v=>m.mul(m.sub(v.foot.o,v.thigh.o),scale));
  const lengths=legs.map(v=>scale*(m.len(m.sub(v.foot.o,v.shin.o))+m.len(m.sub(v.shin.o,v.thigh.o))));
  return {vectors,lengths};
}
process.stdout.write(JSON.stringify(Object.fromEntries(profiles.map(p=>[p.id,reach(p)]))));
