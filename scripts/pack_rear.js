'use strict';
// Reorder box coordinates so the interval calculation sweeps along local rear.
const fs=require('node:fs'),m=require('../desk/rig-model'),bands=require('../desk/rig-bands');
const fixed=require('../desk/fixed'),space=require('../desk/pack-size'),front=require('./belt_front');
const {dimensions}=require('./pack_motion'),{shifted}=require('./pack_height');
const {poses}=require('../project/rig-poses'),{merge,windows}=require('./rise_windows');
function rotate(box){
  const [x,y,z]=box.axes,[a,b,c]=box.half;
  return {...box,axes:[x,m.mul(z,-1),y],half:[a,c,b]};
}
function run(p,frames,n){
  const ref=front.reference(p,n),read=q=>front.scenes(p,q,n,ref,[13.5])['13.5'];
  const stand=read(m.standing()),neutral=fixed.reference(p,stand);
  return frames.map(q=>{
    const scene=q.id==='stand'?stand:read(q);
    const parts=[...scene.body,...scene.panels,...scene.zones.filter(bands.primary)];
    const out={};
    for(const mode of ['pivot','trunk']){
      const pair=shifted(space.base(p,q,scene,neutral,mode),p,dimensions.turned,1).map(rotate);
      out[mode]=[];
      for(const part of parts){
        const both=pair.flatMap(box=>windows(box,part,p.stature/640));
        for(const [l,h] of merge(both))out[mode].push([part.name,l,h]);
      }
    }
    return out;
  });
}
if(require.main===module){
  const {tasks,n,frames}=JSON.parse(fs.readFileSync(0,'utf8'));
  const input=frames.map(q=>q==='standing'?m.standing():typeof q==='string'?poses.find(p=>p.id===q):q);
  process.stdout.write(JSON.stringify(tasks.map(p=>run(p,input,n))));
}
module.exports={rotate,run};
