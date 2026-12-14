'use strict';
// For each projected 2 mm square, store a conservative rear surface in mm.
// Only a square entirely outside one triangle edge can be skipped.
const fs=require('node:fs'),m=require('../desk/rig-model'),front=require('./belt_front');
const {mesh}=require('./front_scan'),{profiles}=require('../project/rig-profiles');
const step=2,width=155,height=285;
function stamp(grid,a,b,c){
  const z=Math.min(a[2],b[2],c[2]);
  if(z>=-60)return;
  const x0=Math.max(-width,Math.floor(Math.min(a[0],b[0],c[0])/step));
  const x1=Math.min(width-1,Math.floor(Math.max(a[0],b[0],c[0])/step));
  const y0=Math.max(0,Math.floor((Math.min(a[1],b[1],c[1])+150)/step));
  const y1=Math.min(height-1,Math.floor((Math.max(a[1],b[1],c[1])+150)/step));
  if(x0>x1||y0>y1)return;
  const u=b[0]-a[0],v=b[1]-a[1],s=c[0]-a[0],t=c[1]-a[1];
  const determinant=u*t-v*s,sign=Math.sign(determinant),flat=Math.abs(determinant)<1e-5;
  const dz1=b[2]-a[2],dz2=c[2]-a[2];
  const dx=flat?0:(t*dz1-v*dz2)/determinant,dy=flat?0:(u*dz2-s*dz1)/determinant;
  const base=a[2]-step/2*(Math.abs(dx)+Math.abs(dy));
  const r1=step/2*(Math.abs(u)+Math.abs(v))+1e-6;
  const r2=step/2*(Math.abs(s)+Math.abs(t))+1e-6;
  const r3=step/2*(Math.abs(s-u)+Math.abs(t-v))+1e-6;
  for(let j=y0;j<=y1;j++){
    const y=step*(j+.5)-150-a[1];
    for(let i=x0;i<=x1;i++){
      const pos=j*width+(i<0?-i-1:i);
      if(grid[pos]<=z)continue;
      const x=step*(i+.5)-a[0];
      if(!flat&&(sign*(u*y-v*x)< -r1||sign*(t*x-s*y)< -r2||
                sign*((s-u)*(y-v)-(t-v)*(x-u))< -r3))continue;
      // The minimum over the full triangle and that over the full square
      // both bound the minimum over the intersection from below.
      const minimum=flat?z:Math.max(z,base+dx*x+dy*y);
      grid[pos]=Math.min(grid[pos],Math.floor(minimum-1e-5));
    }
  }
}
function surface(id,n,frames){
  const grid=new Int16Array(width*height).fill(-60);
  const p=profiles.find(v=>v.id===id),ref=front.reference(p,n);
  for(const q of [m.standing(),...require('../project/rig-poses').poses,...frames]){
    for(const {pts,indices:f} of mesh(p,n,q,ref)){
      for(let i=0;i<f.length;i+=3)stamp(grid,pts[f[i]],pts[f[i+1]],pts[f[i+2]]);
    }
  }
  return grid;
}
if(require.main===module){
  const {id,n,frames}=JSON.parse(fs.readFileSync(0,'utf8'));
  process.stdout.write(Buffer.from(surface(id,n,frames).buffer));
}
module.exports={stamp,width,height,surface};
