'use strict';
// Vary only how the extra height is split above and below the original block.
const fs=require('node:fs'),m=require('../desk/rig-model'),fixed=require('../desk/fixed');
const {profiles}=require('../project/rig-profiles'),{poses}=require('../project/rig-poses');
const front=require('./belt_front'),space=require('../desk/pack-size');
const {dimensions,hits}=require('./pack_motion');
function shifted(base,p,mm,share){
  if(![0,.5,1].includes(share))throw Error('Invalid fraction');
  return space.resize(base,p,mm).map((box,i)=>{
    const amount=(box.half[1]-base[i].half[1])*share;
    return {...box,center:m.add(box.center,m.mul(box.axes[1],amount))};
  });
}
function run(p,frames,n){
  const ref=front.reference(p,n),read=q=>front.scenes(p,q,n,ref,[13.5])['13.5'];
  const stand=read(m.standing()),neutral=fixed.reference(p,stand);
  return frames.map(q=>{
    const scene=q.id==='stand'?stand:read(q),out={};
    for(const mode of ['pivot','trunk']){
      const base=space.base(p,q,scene,neutral,mode);
      out[mode]={};
      for(const k of ['turned','smallest','leastDepth'])
        out[mode][k]=[0,.5,1].map(t=>hits(scene,shifted(base,p,dimensions[k],t)));
    }
    return out;
  });
}
if(require.main===module){
  const {mode,tasks,n,frames}=JSON.parse(fs.readFileSync(0,'utf8'));
  process.stdout.write(JSON.stringify(tasks.map(t=>mode==='recorded'?
    run(profiles.find(p=>p.id===t.id),frames.slice(t.start,t.end),n):
    run(t,[m.standing(),...['right-step','left-bent'].map(id=>poses.find(q=>q.id===id))],n))));
}
module.exports={shifted,run};
