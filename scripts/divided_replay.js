'use strict';
const fs=require('node:fs'),m=require('../desk/rig-model'),bands=require('../desk/rig-bands');
const front=require('./belt_front'),cargo=require('../desk/divided-boxes'),c=require('../desk/carried');
const {profiles}=require('../project/rig-profiles'),{poses}=require('../project/rig-poses');
function bounds(part){
  const lo=[Infinity,Infinity,Infinity],hi=lo.map(v=>-v);
  for(let i=0;i<part.positions.length;i++){
    const k=i%3,v=part.positions[i];
    if(v<lo[k])lo[k]=v;
    if(v>hi[k])hi[k]=v;
  }
  return {lo,hi,part};
}
function hit(b,v){
  for(let k=0;k<3;k++)if(b.center[k]+b.half[k]<v.lo[k]||b.center[k]-b.half[k]>v.hi[k])return false;
  return c.crosses(b,v.part);
}
function index(p,q,parts){
  const s=m.shape(p,q).spine,axes=[s.x,s.y,s.z];
  return parts.map(part=>{
    const a=part.positions,positions=[];
    for(let i=0;i<a.length;i+=3){
      const d=m.sub([a[i],a[i+1],a[i+2]],s.o);
      positions.push(...axes.map(v=>m.dot(d,v)));
    }
    return bounds({name:part.name,indices:part.indices,positions});
  });
}
function run(p,frames,n,layouts,direct=false){
  const ref=front.reference(p,n);
  const boxes=layouts.map(items=>cargo.boxes(p,m.standing(),items).map(b=>({...b,center:m.sub(b.center,[0,57,0])})));
  return frames.map(q=>{
    const scene=front.scenes(p,q,n,ref,[13.5])['13.5'];
    const parts=[...scene.body,...scene.panels,...scene.zones.filter(bands.primary)];
    const mapped=index(p,q,parts);
    return boxes.map((group,i)=>{
      const hits=group.flatMap(b=>mapped.filter(v=>hit(b,v)).map(v=>[b.index,v.part.name]));
      if(direct){
        const raw=cargo.boxes(p,q,layouts[i]).flatMap(b=>parts.filter(v=>c.crosses(b,v)).map(v=>[b.index,v.name]));
        if(JSON.stringify(raw)!==JSON.stringify(hits))throw Error('Changed coordinate results');
      }
      return hits;
    });
  });
}
if(require.main===module){
  const {id,n,frames,layouts,direct}=JSON.parse(fs.readFileSync(0,'utf8'));
  process.stdout.write(JSON.stringify(run(profiles.find(p=>p.id===id),frames||[m.standing(),...poses],n,layouts,direct)));
}
module.exports={run};
