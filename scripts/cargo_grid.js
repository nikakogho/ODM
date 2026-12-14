'use strict';
// Union of triangle bounding boxes on a folded torso grid for the selection poses.
const m=require('../desk/rig-model'),bands=require('../desk/rig-bands'),front=require('./belt_front');
const {profiles}=require('../project/rig-profiles'),{poses}=require('../project/rig-poses');
const size=[31,57,77],offset=[0,-150,-420],step=10;
function stamp(mask,a,b,c){
  const lo=[],hi=[];
  for(let i=0;i<3;i++){
    let l=Math.min(a[i],b[i],c[i]),h=Math.max(a[i],b[i],c[i]);
    if(i===0){const peak=Math.max(-l,h);l=Math.max(0,l,-h);h=peak}
    lo[i]=Math.max(0,Math.floor((l-offset[i])/step));
    hi[i]=Math.min(size[i]-1,Math.floor((h-offset[i])/step));
    if(lo[i]>hi[i])return;
  }
  for(let x=lo[0];x<=hi[0];x++)for(let y=lo[1];y<=hi[1];y++){
    const k=(x*size[1]+y)*size[2];
    mask.fill(1,k+lo[2],k+hi[2]+1);
  }
}
function union(ids,meshes,frames){
  const mask=Buffer.alloc(size.reduce((a,b)=>a*b));
  for(const id of ids)for(const n of meshes){
    const p=profiles.find(p=>p.id===id),ref=front.reference(p,n),scale=p.stature/640;
    for(const q of frames||[m.standing(),...poses]){
      const scene=front.scenes(p,q,n,ref,[13.5])['13.5'],s=m.shape(p,q).spine;
      for(const part of [...scene.body,...scene.panels,...scene.zones.filter(bands.primary)]){
        const a=part.positions,f=part.indices,points=[];
        for(let i=0;i<a.length;i+=3){
          const d=m.sub([a[i],a[i+1],a[i+2]],s.o);
          points.push([s.x,s.y,s.z].map(v=>m.dot(d,v)*scale));
        }
        for(let i=0;i<f.length;i+=3)stamp(mask,points[f[i]],points[f[i+1]],points[f[i+2]]);
      }
    }
  }
  return mask;
}
if(require.main===module){
  const {ids,meshes,frames}=JSON.parse(require('node:fs').readFileSync(0,'utf8'));
  if(poses.length!==16)throw Error('Changed selection');
  process.stdout.write(union(ids,meshes,frames));
}
module.exports={union,stamp};
