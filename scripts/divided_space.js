'use strict';
// Conservative map of clear centred rectangles within the torso frame.
// Slice triangles by height and depth, keep the nearest absolute x in each cell.
const m=require('../desk/rig-model'),bands=require('../desk/rig-bands'),front=require('./belt_front');
const {profiles}=require('../project/rig-profiles'),{poses}=require('../project/rig-poses');
const step=10,y0=-150,z0=-420,ny=62,nz=84;
function clip(points,k,sign,value){
  if(!points.length)return [];
  let a=points.at(-1),d=sign*(a[k]-value);
  const out=[];
  for(const b of points){
    const e=sign*(b[k]-value);
    if((d<0)!==(e<0))out.push(m.mix(a,b,d/(d-e)));
    if(e>=0)out.push(b);
    a=b;d=e;
  }
  return out;
}
function mark(grid,points){
  let min=Infinity,max=-Infinity;
  for(const p of points){min=Math.min(min,p[1]);max=Math.max(max,p[1])}
  const last=Math.min(ny-1,Math.floor((max-y0)/step));
  for(let i=Math.max(0,Math.floor((min-y0)/step));i<=last;i++){
    const a=y0+i*step;
    const slice=clip(clip(points,1,1,a),1,-1,a+step);
    let low=Infinity,high=-Infinity;
    for(const p of slice){low=Math.min(low,p[2]);high=Math.max(high,p[2])}
    const end=Math.min(nz-1,Math.floor((high-z0)/step));
    for(let j=Math.max(0,Math.floor((low-z0)/step));j<=end;j++){
      if(!grid[i][j])continue;
      const b=z0+j*step;
      const cell=clip(clip(slice,2,1,b),2,-1,b+step);
      let left=Infinity,right=-Infinity;
      for(const p of cell){left=Math.min(left,p[0]);right=Math.max(right,p[0])}
      if(cell.length)grid[i][j]=Math.min(grid[i][j],Math.floor(Math.max(0,left,-right)));
    }
  }
}
function measure(grid,p,q,scene){
  const g=m.shape(p,q),spine=g.spine,mm=p.stature/640;
  for(const part of [...scene.body,...scene.panels,...scene.zones.filter(bands.primary)]){
    const verts=[],v=part.positions;
    for(let i=0;i<v.length;i+=3){
      const d=m.sub([v[i],v[i+1],v[i+2]],spine.o);
      verts.push([spine.x,spine.y,spine.z].map(axis=>mm*m.dot(d,axis)));
    }
    const f=part.indices;
    for(let i=0;i<f.length;i+=3){
      const a=verts[f[i]],b=verts[f[i+1]],c=verts[f[i+2]];
      if(Math.max(a[1],b[1],c[1])<y0||Math.min(a[1],b[1],c[1])>=y0+ny*step)continue;
      mark(grid,[a,b,c]);
    }
  }
}
function build(selected=profiles,n=28,frames=[m.standing(),...poses]){
  const grid=Array.from({length:ny},()=>Array(nz).fill(500));
  for(const p of selected){
    const ref=front.reference(p,n);
    for(const q of frames)measure(grid,p,q,front.scenes(p,q,n,ref,[13.5])['13.5']);
  }
  return {step,y0,z0,grid,n,profiles:selected.length,poses:frames.length};
}
if(require.main===module)process.stdout.write(JSON.stringify(build()));
module.exports={build,clip,mark,measure};
