'use strict';
// Strengthen the vertex screen with witnesses along the actual mesh edges.
const fs=require('node:fs'),assert=require('node:assert/strict');
const s=require('./nine_stagger');

function read(file,count){
  const bytes=fs.readFileSync(file);
  assert.equal(bytes.length,count*72);
  const values=new Float64Array(bytes.buffer,bytes.byteOffset,bytes.length/8);
  assert.equal(values[0],bytes.readDoubleLE(0));
  return values;
}
function vertices(values,count){
  const set=new Map();
  for(let i=0;i<count*9;i+=3){
    const x=values[i],y=values[i+1],z=values[i+2];
    if(z>=.1&&z<=84.8&&Math.abs(x)<=151.5&&y>=10&&y<=428.4){
      set.set(x+','+y+','+z,[x,y,z]);
    }
  }
  return [...set.values()];
}
function samples(values,step=2){
  // Subsample real edge points. Bins are only for thinning the cloud.
  // Every retained witness remains at its unrounded coordinates.
  const bins=new Map();
  function add(x,y,z){
    if(z<.1||z>84.8||Math.abs(x)>151.5||y<10||y>428.4)return;
    const band=z<30.1?Math.floor((z-.1)/2):z<=54.8?15:15+Math.ceil((z-54.8)/2);
    const key=(Math.floor(2*(x+152))*32+Math.floor(y/16))*32+band;
    const old=bins.get(key);
    if(!old)bins.set(key,[[x,y,z],[x,y,z]]);
    else if(y<old[0][1])old[0]=[x,y,z];
    else if(y>old[1][1])old[1]=[x,y,z];
  }
  for(let i=0;i<values.length;i+=9){
    for(let j=0;j<9;j+=3){
      const a=i+j,b=i+(j+3)%9;
      const x=values[a],y=values[a+1],z=values[a+2];
      const dx=values[b]-x,dy=values[b+1]-y,dz=values[b+2]-z;
      const n=Math.max(1,Math.ceil(Math.hypot(dx,dy,dz)/step));
      for(let k=0;k<n;k++)add(x+k/n*dx,y+k/n*dy,z+k/n*dz);
    }
  }
  return [...bins.values()].flat();
}

function screen(points,dx=1,dz=2){
  const cells=s.allowed(points,{dx,dz});
  const projection=s.project(cells);
  const {upper,pair}=s.farthest(projection);
  return {upper,pair,cells:cells.length};
}
function bothSides(cells){
  // Uniform 1 mm strips are exactly symmetric about x=0. A centre must
  // survive each motion at the same height, strip and forward shift.
  const lookup=new Map();
  for(const {x,y,z} of cells){
    assert.equal(x[1]-x[0],1);
    const key=x[0]+','+z[0];
    if(!lookup.has(key))lookup.set(key,[]);
    lookup.get(key).push(y);
  }
  const kept=[];
  for(const {x,y,z} of cells){
    for(const other of lookup.get(-x[1]+','+z[0])||[]){
      const a=Math.max(y[0],other[0]),b=Math.min(y[1],other[1]);
      if(a<=b)kept.push({x,y:[a,b],z});
    }
  }
  return kept;
}

function checkPair(values,pair,margin){
  for(const [x,y,z] of pair){
    assert.ok(Math.abs(x)+margin<=76.5&&y-margin>=85&&y+margin<=353.4&&
      z>=margin&&z+margin<=30);
  }
  const [a,b]=pair;
  assert.ok(Math.hypot(a[0]-b[0],a[1]-b[1])>150+2*margin);
  return pair.map(([x,y,z])=>hit(values,x,y,z,margin));
}

function run({file,count,prior}){
  const values=read(file,count);
  const start=screen(vertices(values,prior));
  const full=vertices(values,count);
  const all=screen(full);
  const points=samples(values);
  const cells=s.allowed([...full,...points],{dx:1,dz:2});
  const edges=s.farthest(s.project(cells));
  const mirrored=s.farthest(s.project(bothSides(cells)));
  const trial=[[-9,88,2],[36,235,1]];
  const reflected=trial.map(([x,y,z])=>[-x,y,z]);
  const base=[[-76.5,353.4,0],[76.5,353.4,0]];
  const prismControl=require('./nine_pair_control').verify(values,trial);
  return {start,all,edges,mirrored,prismControl,vertices:full.length,samples:points.length,trial,
    controlHits:checkPair(values,base,0),hits:checkPair(values,trial,0),
    expandedHits:checkPair(values,trial,1),reflectedHits:checkPair(values,reflected,0)};
}
if(require.main===module)process.stdout.write(JSON.stringify(run(JSON.parse(fs.readFileSync(0,'utf8')))));

// Clip each triangle to the axial extent of a closed cylinder. A hit occurs
// when the remaining polygon projects onto any part of the circular face.
function clip(poly,z,sign){
  const out=[];
  for(const [i,a] of poly.entries()){
    const b=poly[(i+1)%poly.length];
    const u=(a[2]-z)*sign>=0,v=(b[2]-z)*sign>=0;
    if(u)out.push(a);
    if(u!==v){
      const t=(z-a[2])/(b[2]-a[2]);
      out.push([a[0]+t*(b[0]-a[0]),a[1]+t*(b[1]-a[1]),z]);
    }
  }
  return out;
}

function distance2(poly,x,y){
  let low=Infinity,pos=false,neg=false;
  for(const [i,a] of poly.entries()){
    const b=poly[(i+1)%poly.length];
    const dx=b[0]-a[0],dy=b[1]-a[1],u=x-a[0],v=y-a[1];
    const cross=dx*v-dy*u;
    if(cross>0)pos=true;
    if(cross<0)neg=true;
    const length=dx*dx+dy*dy;
    const t=length?Math.min(1,Math.max(0,(dx*u+dy*v)/length)):0;
    low=Math.min(low,(u-t*dx)**2+(v-t*dy)**2);
  }
  if(pos!==neg&&poly.length>=3)return 0;
  return low;
}

function hit(a,x,y,z,margin=0){
  const r=75+margin,lo=z-margin,hi=z+54.9+margin;
  for(let i=0;i<a.length;i+=9){
    if(Math.min(a[i+2],a[i+5],a[i+8])>hi||Math.max(a[i+2],a[i+5],a[i+8])<lo||
       Math.min(a[i],a[i+3],a[i+6])>x+r||Math.max(a[i],a[i+3],a[i+6])<x-r||
       Math.min(a[i+1],a[i+4],a[i+7])>y+r||Math.max(a[i+1],a[i+4],a[i+7])<y-r)continue;
    const poly=[[a[i],a[i+1],a[i+2]],[a[i+3],a[i+4],a[i+5]],[a[i+6],a[i+7],a[i+8]]];
    if(distance2(clip(clip(poly,lo,1),hi,-1),x,y)<=r*r+1e-7)return true;
  }
  return false;
}
module.exports={bothSides,checkPair,hit,clip,distance2,screen,samples,vertices,read,run};
