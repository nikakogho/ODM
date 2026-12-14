'use strict';
// Keep a witness from either side of the torso. Mirrored partners always
// occupy matching absolute x intervals. Empty cells do not prove clearance.
const m=require('../desk/rig-model'),bands=require('../desk/rig-bands'),front=require('./belt_front');
const {profiles}=require('../project/rig-profiles');
function stamp(grid,shape,step,x,y,z){
  const [nx,ny,nz]=shape;
  x=Math.abs(x);
  y+=150;
  z-=100;
  if(x>=nx*step||y<0||y>=ny*step||z<0||z>=nz*step)return;
  const i=Math.floor(x/step),j=Math.floor(y/step),k=Math.floor(z/step);
  const idx=(i*ny+j)*nz+k;
  if(grid[idx])return;
  // Drop vertices on or extremely close to cell faces. This can only
  // remove constraints from the optimistic bound.
  for(const d of [x,y,z])if(Math.abs(d-step*Math.round(d/step))<1e-5)return;
  grid[idx]=1;
}
function build(p,n,frames,step){
  const shape=[310,570,250].map(d=>d/step);
  if(!shape.every(k=>Number.isInteger(k)&&k>0))throw Error('Grid size');
  const grid=Buffer.alloc(shape.reduce((a,b)=>a*b)),ref=front.reference(p,n);
  const scale=p.stature/640;
  for(const q of frames){
    const scene=front.scenes(p,q,n,ref,[13.5])['13.5'],s=m.shape(p,q).spine;
    for(const part of [...scene.body,...scene.panels,...scene.zones.filter(bands.primary)]){
      const a=part.positions;
      // Only vertices used by a triangle are evidence of a surface.
      const seen=new Uint8Array(a.length/3);
      for(const v of part.indices){
        if(seen[v])continue;
        seen[v]=1;
        const i=v*3,d=m.sub([a[i],a[i+1],a[i+2]],s.o);
        stamp(grid,shape,step,scale*m.dot(d,s.x),scale*m.dot(d,s.y),scale*m.dot(d,s.z));
      }
    }
  }
  return grid;
}
if(require.main===module){
  const {id,n,frames,step}=JSON.parse(require('node:fs').readFileSync(0,'utf8'));
  const poses=frames||[m.standing(),...require('../project/rig-poses').poses];
  process.stdout.write(build(profiles.find(p=>p.id===id),n,poses,step));
}
module.exports={build,stamp};
