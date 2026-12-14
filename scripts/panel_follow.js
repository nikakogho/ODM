'use strict';
// Compare the actual displacement implied by the panel fit to the illustrative shifts.
const fs=require('node:fs'),m=require('../desk/rig-model'),c=require('../desk/carried');
const fixed=require('../desk/fixed'),front=require('./belt_front'),bands=require('../desk/rig-bands');
const {profiles}=require('../project/rig-profiles'),{poses}=require('../project/rig-poses');
const {dimensions}=require('./pack_motion'),{shifted}=require('./pack_height');
const {windows}=require('./rise_windows'),{rotate}=require('./pack_rear');

function run(p,frames,n){
  const ref=front.reference(p,n),read=q=>front.scenes(p,q,n,ref,[13.5])['13.5'];
  const stand=read(m.standing()),neutral=fixed.reference(p,stand),scale=p.stature/640;
  const rest=shifted(fixed.follow(neutral,neutral.points,fixed.scale(p),true),p,dimensions.turned,1);
  const target=neutral.points.interior.map(v=>c.local(rest[0],v));
  return frames.map(q=>{
    const scene=q.id==='stand'?stand:read(q),sample=fixed.sample(scene);
    const pair=turnOnly=>shifted(fixed.follow(neutral,sample,fixed.scale(p),turnOnly),p,dimensions.turned,1);
    const a=pair(true),b=pair(false);
    const delta=c.local(a[0],b[0].center);
    if(!(m.len(m.sub(delta,c.local(a[1],b[1].center)))<=1e-7))throw Error('Nonrigid motion');
    const parts=[...scene.body,...scene.panels,...scene.zones.filter(bands.primary)];
    const row={delta:delta.map(v=>v*scale)};
    for(const [label,t] of [['turn',0],['half',.5],['follow',1]]){
      const boxes=a.map((v,i)=>({...v,center:m.mix(v.center,b[i].center,t)}));
      const err=sample.interior.map((v,i)=>m.len(m.sub(c.local(boxes[0],v),target[i]))*scale);
      const rms=Math.sqrt(err.reduce((sum,x)=>sum+x*x,0)/err.length);
      const depth=boxes.map(rotate),hits=[];
      for(const part of parts)for(const box of depth)
        for(const [lo,hi] of windows(box,part,scale))hits.push([part.name,lo,hi]);
      row[label]={rms,hits};
    }
    return row;
  });
}
if(require.main===module){
  const {tasks,n,id,frames}=JSON.parse(fs.readFileSync(0,'utf8'));
  const input=frames.map(q=>q==='standing'?m.standing():typeof q==='string'?poses.find(p=>p.id===q):q);
  const rows=tasks?tasks.map(p=>run(p,input,n)):run(profiles.find(p=>p.id===id),input,n);
  process.stdout.write(JSON.stringify(rows));
}
module.exports={run};
