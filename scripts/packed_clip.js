'use strict';
// Exact projected footprint of each selected rear box, including the allowance.
const {mesh}=require('./front_scan'),{clip}=require('./divided_space');
const front=require('./belt_front'),m=require('../desk/rig-model');
const {profiles}=require('../project/rig-profiles');
function cut(box,a,b,c){
  const [l,r,d,u]=box.rect;
  if(Math.min(a[2],b[2],c[2])>=box.limit||
     Math.min(a[0],b[0],c[0])>r||Math.max(a[0],b[0],c[0])<l||
     Math.min(a[1],b[1],c[1])>u||Math.max(a[1],b[1],c[1])<d)return;
  const strip=clip(clip([a,b,c],0,1,l),0,-1,r);
  for(const p of clip(clip(strip,1,1,d),1,-1,u))box.limit=Math.min(box.limit,p[2]);
}
function depths(n,frames,boxes){
  const p=profiles.find(v=>v.id==='short'),ref=front.reference(p,n);
  for(const q of [m.standing(),...require('../project/rig-poses').poses,...frames]){
    for(const {pts,indices:f} of mesh(p,n,q,ref)){
      for(let i=0;i<f.length;i+=3){
        const a=pts[f[i]],b=pts[f[i+1]],c=pts[f[i+2]];
        if(Math.min(a[2],b[2],c[2])>=-60||Math.max(a[1],b[1],c[1])<200)continue;
        for(const box of boxes)cut(box,a,b,c);
      }
    }
  }
  return boxes.map(b=>b.limit);
}
if(require.main===module){
  const {n,frames,boxes}=JSON.parse(require('node:fs').readFileSync(0,'utf8'));
  if(boxes.some(b=>b.rect[2]<200||b.limit!==-60))throw Error('Changed region');
  process.stdout.write(JSON.stringify(depths(n,frames,boxes)));
}
module.exports={cut};
