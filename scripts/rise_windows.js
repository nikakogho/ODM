'use strict';
// For vertical translation only, clip each triangle once against the side faces.
// Each nonempty clipped polygon has a continuous projection on the height axis.
const fs=require('node:fs'),m=require('../desk/rig-model'),bands=require('../desk/rig-bands');
const fixed=require('../desk/fixed'),space=require('../desk/pack-size'),front=require('./belt_front');
const {profiles}=require('../project/rig-profiles'),{poses}=require('../project/rig-poses');
const {dimensions}=require('./pack_motion');
const EPS=1e-7,MAX=(dimensions.turned[1]-dimensions.viewer[1])/2;

function clip(vertices,axis,sign,r){
  const out=[];
  let prev=vertices.at(-1),a=sign*prev[axis]-r;
  for(const v of vertices){
    const b=sign*v[axis]-r;
    if((a<0)!==(b<0))out.push(m.mix(prev,v,a/(a-b)));
    if(b<0)out.push(v);
    prev=v;a=b;
  }
  return out;
}
function windows(box,part,scale){
  const p=part.positions,f=part.indices,points=[],mask=[],intervals=[];
  const rx=box.half[0]-EPS,ry=box.half[1]-EPS,rz=box.half[2]-EPS;
  const [a,b,c]=box.axes,o=box.center;
  let common=63;
  for(let i=0;i<p.length;i+=3){
    const dx=p[i]-o[0],dy=p[i+1]-o[1],dz=p[i+2]-o[2];
    const x=a[0]*dx+a[1]*dy+a[2]*dz;
    const y=b[0]*dx+b[1]*dy+b[2]*dz;
    const z=c[0]*dx+c[1]*dy+c[2]*dz;
    const code=(x>=rx?1:x<=-rx?2:0)|(z>=rz?4:z<=-rz?8:0)|(y>=ry+MAX/scale?16:y<=-ry?32:0);
    points.push([x,y,z]);mask.push(code);common&=code;
  }
  if(common)return [];
  for(let i=0;i<f.length;i+=3){
    const u=f[i],v=f[i+1],w=f[i+2];
    if(mask[u]&mask[v]&mask[w])continue;
    const any=mask[u]|mask[v]|mask[w];
    let poly=[points[u],points[v],points[w]];
    if(any&1)poly=clip(poly,0,1,rx);
    if(poly.length&&any&2)poly=clip(poly,0,-1,rx);
    if(poly.length&&any&4)poly=clip(poly,2,1,rz);
    if(poly.length&&any&8)poly=clip(poly,2,-1,rz);
    if(!poly.length)continue;
    let low=Infinity,high=-Infinity;
    for(const pt of poly){low=Math.min(low,pt[1]);high=Math.max(high,pt[1]);}
    const l=(low-ry)*scale,h=(high+ry)*scale;
    if(l<MAX&&h>0)intervals.push([l,h]);
  }
  return merge(intervals);
}
function merge(intervals){
  const out=[];
  for(const range of intervals.sort((a,b)=>a[0]-b[0])){
    const prev=out.at(-1);
    if(prev&&range[0]<prev[1])prev[1]=Math.max(prev[1],range[1]);
    else out.push(range.slice());
  }
  return out;
}
function run(p,frames,n){
  const ref=front.reference(p,n),read=q=>front.scenes(p,q,n,ref,[13.5])['13.5'];
  const stand=read(m.standing()),neutral=fixed.reference(p,stand);
  return frames.map(q=>{
    const scene=q.id==='stand'?stand:read(q);
    const parts=[...scene.body,...scene.panels,...scene.zones.filter(bands.primary)];
    const out={};
    for(const mode of ['pivot','trunk']){
      const pair=space.resize(space.base(p,q,scene,neutral,mode),p,dimensions.turned);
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
  const {tasks,n,id,frames}=JSON.parse(fs.readFileSync(0,'utf8'));
  const survey=[m.standing(),...['right-step','left-bent'].map(k=>poses.find(q=>q.id===k))];
  const rows=tasks?tasks.map(p=>run(p,survey,n)):run(profiles.find(p=>p.id===id),frames,n);
  process.stdout.write(JSON.stringify(rows));
}
module.exports={run,merge,windows,MAX};
