'use strict';
// The prior 1 mm search puts every rear face at or behind -150 mm.
// A point in front of that plane blocks any box whose front passes it.
const {mesh}=require('./front_scan'),front=require('./belt_front'),m=require('../desk/rig-model');
const {profiles}=require('../project/rig-profiles');
const width=1240,height=2280;
function stamp(grid,x,y,z){
  if(z<=-149.99||z>=0)return;
  x=Math.abs(x)*4;y=(y+150)*4;
  if(x>=width||y<0||y>=height||Math.abs(x-Math.round(x))<1e-6||Math.abs(y-Math.round(y))<1e-6)return;
  const k=Math.floor(y)*width+Math.floor(x);
  grid[k]=Math.min(grid[k],Math.ceil(z*100+1e-6));
}
function fill(grid,a,b,c){
  if(Math.max(a[2],b[2],c[2])<=-149.99||Math.min(a[2],b[2],c[2])>=0||
    Math.min(a[1],b[1],c[1])>=420||Math.max(a[1],b[1],c[1])<=-150)return;
  const ux=b[0]-a[0],uy=b[1]-a[1],uz=b[2]-a[2];
  const vx=c[0]-a[0],vy=c[1]-a[1],vz=c[2]-a[2];
  const scale=Math.max(Math.abs(ux),Math.abs(uy),Math.abs(uz),Math.abs(vx),Math.abs(vy),Math.abs(vz));
  const n=scale<14?3:scale<28?6:12;
  for(let i=0;i<=n;i++)for(let j=0;j<=n-i;j++){
    const u=i/n,v=j/n;
    stamp(grid,a[0]+ux*u+vx*v,a[1]+uy*u+vy*v,a[2]+uz*u+vz*v);
  }
}
function measure(id,n,frames){
  const p=profiles.find(x=>x.id===id),ref=front.reference(p,n);
  const grid=new Int16Array(width*height).fill(32767);
  for(const q of [m.standing(),...require('../project/rig-poses').poses,...frames]){
    for(const {pts,indices:f} of mesh(p,n,q,ref)){
      for(let i=0;i<f.length;i+=3)fill(grid,pts[f[i]],pts[f[i+1]],pts[f[i+2]]);
    }
  }
  return grid;
}
if(require.main===module){
  const {id,n,frames}=JSON.parse(require('node:fs').readFileSync(0,'utf8'));
  process.stdout.write(Buffer.from(measure(id,n,frames).buffer));
}
module.exports={fill,stamp,width,height};
