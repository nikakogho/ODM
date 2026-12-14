'use strict';
// Add interior triangle witnesses to the existing 1 mm vertex mask.
// Each sample is a convex combination of the original three vertices.
const {mesh}=require('./front_scan'),front=require('./belt_front'),m=require('../desk/rig-model');
const {stamp,buffer}=require('./flank_map'),{profiles}=require('../project/rig-profiles');
function fill(bits,a,b,c){
  if(Math.min(a[2],b[2],c[2])>=-40||Math.max(a[2],b[2],c[2])<=-240||
     Math.min(a[1],b[1],c[1])>=420||Math.max(a[1],b[1],c[1])<=-150)return;
  const ux=b[0]-a[0],uy=b[1]-a[1],uz=b[2]-a[2];
  const vx=c[0]-a[0],vy=c[1]-a[1],vz=c[2]-a[2];
  const scale=Math.max(Math.abs(ux),Math.abs(uy),Math.abs(uz),Math.abs(vx),Math.abs(vy),Math.abs(vz));
  const n=scale<12?2:scale<30?4:8;
  for(let i=0;i<n;i++)for(let j=0;j<n-i;j++){
    const u=(i+.333)/n,v=(j+.333)/n;
    stamp(bits,a[0]+ux*u+vx*v,a[1]+uy*u+vy*v,a[2]+uz*u+vz*v);
  }
}
function render(id,n,frames){
  const bits=buffer(),p=profiles.find(v=>v.id===id),ref=front.reference(p,n);
  for(const q of [m.standing(),...require('../project/rig-poses').poses,...frames]){
    for(const {pts,indices:f} of mesh(p,n,q,ref)){
      for(let i=0;i<f.length;i+=3)fill(bits,pts[f[i]],pts[f[i+1]],pts[f[i+2]]);
    }
  }
  return bits;
}
if(require.main===module){
  const {id,n,frames}=JSON.parse(require('node:fs').readFileSync(0,'utf8'));
  process.stdout.write(render(id,n,frames));
}
module.exports={fill,render};
