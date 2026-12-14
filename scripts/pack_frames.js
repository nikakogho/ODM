'use strict';
const fs=require('node:fs'),m=require('../desk/rig-model'),fixed=require('../desk/fixed');
const {profiles}=require('../project/rig-profiles'),front=require('./belt_front'),space=require('../desk/pack-size');
const {dimensions,hits}=require('./pack_motion'),{shifted}=require('./pack_height');
const centre=boxes=>m.mix(boxes[0].center,boxes[1].center,.5);
function sample(p,q,scene,ref){
  const result={};
  for(const mode of ['pivot','trunk']){
    const base=space.base(p,q,scene,ref,mode);
    const mid=shifted(base,p,dimensions.turned,0),top=shifted(base,p,dimensions.turned,1);
    const measure=boxes=>{
      const h=hits(scene,boxes);
      return [...h.body,...h.harness].sort();
    };
    const diff=pair=>m.mul(m.sub(centre(pair),centre(base)),p.stature/640);
    result[mode]=[measure(base),measure(mid),measure(top),diff(mid),diff(top)];
  }
  return result;
}
function run(p,frames,n){
  const ref=front.reference(p,n),read=q=>front.scenes(p,q,n,ref,[13.5])['13.5'];
  const neutral=fixed.reference(p,read(m.standing()));
  return frames.map(q=>sample(p,q,read(q),neutral));
}
if(require.main===module){
  const {id,n,frames}=JSON.parse(fs.readFileSync(0,'utf8'));
  process.stdout.write(JSON.stringify(run(profiles.find(p=>p.id===id),frames,n)));
}
module.exports={centre,sample,run};
