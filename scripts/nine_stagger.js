'use strict';
// Overestimate the available space by removing only proven interior vertex hits.
const fs=require('node:fs'),assert=require('node:assert/strict');
const model=require('../desk/rig-model'),curve=require('../desk/belt-curve');
const trial=require('./nine_boxes'),front=require('./nine_front'),column=require('./nine_column');
const bands=require('../desk/rig-bands');
const {profiles}=require('../project/rig-profiles'),{poses}=require('../project/rig-poses');

function vertices(p,frames,n,plane,armsOnly=false){
  const w=curve.reference(p,n),points=[];
  for(const q of frames){
    const s=model.shape(p,q).spine;
    const scene=trial.drawing(p,q,n,w,.5);
    for(const part of [...scene.body,...scene.panels,...scene.zones.filter(bands.primary)]){
      if(armsOnly&&!/ (arm|forearm|hand|thumb)$/.test(part.name))continue;
      const v=part.positions;
      for(let i=0;i<v.length;i+=3){
        const d=model.mul(model.sub(v.slice(i,i+3),s.o),p.stature/640);
        const z=model.dot(d,s.z)-plane;
        if(z<.1||z>101.02)continue;
        const x=model.dot(d,s.x),y=model.dot(d,s.y);
        if(Math.abs(x)<=151.5&&y>=10&&y<=428.4)points.push([x,y,z]);
      }
    }
  }
  return points;
}

function complement(spans,lo,hi){
  const result=[];
  for(const [a,b] of column.merge(spans)){
    if(a>lo)result.push([lo,Math.min(a,hi)]);
    lo=Math.max(lo,b);
    if(lo>=hi)return result;
  }
  if(lo<hi)result.push([lo,hi]);
  return result;
}

function allowed(points,{width=150,height=150,depth=54.9,round=true,dx=3,dz=5}={}){
  const cells=[],half=(303-width)/2,low=10+height/2,high=428.4-height/2;
  const nx=Math.ceil(2*half/dx),nz=Math.ceil(30/dz);
  for(let i=0;i<nx;i++){
    const x0=2*half*i/nx-half,x1=2*half*(i+1)/nx-half;
    const layers=Array.from({length:nz},()=>[]);
    for(const [x,y,z] of points){
      const far=Math.max(Math.abs(x-x0),Math.abs(x-x1));
      if(far>=width/2-.1)continue;
      const radius=round?Math.sqrt((width/2-.1)**2-far**2):height/2-.1;
      const a=Math.max(low,y-radius),b=Math.min(high,y+radius);
      if(a>=b)continue;
      const interval=[a,b];
      for(let j=0;j<nz;j++){
        if(z>=30*(j+1)/nz+.1&&z<=30*j/nz+depth-.1){
          const layer=layers[j];
          if(layer.length&&layer[0][0]<=a&&b<=layer[0][1])continue;
          layer.push(interval);
          if(layer.length===256)layers[j]=column.merge(layer);
        }
      }
    }
    for(const [j,spans] of layers.entries()){
      for(const [a,b] of complement(spans,low,high)){
        cells.push({x:[x0,x1],y:[a,b],z:[30*j/nz,30*(j+1)/nz]});
      }
    }
  }
  return cells;
}

function distance(a,b){
  return Math.max(Math.abs(a[0]-b[1]),Math.abs(a[1]-b[0]));
}

function farthest(cells){
  let upper=0,pair=null;
  for(const [i,a] of cells.entries()){
    for(let j=i;j<cells.length;j++){
      const b=cells[j],d=Math.hypot(distance(a.x,b.x),distance(a.y,b.y));
      if(d>upper){upper=d;pair=[a,b];}
    }
  }
  return {upper,pair};
}

// Project out depth. All three solids necessarily overlap in depth.
// Keep any portion of a height interval that survives at even one depth.
function project(cells){
  const groups=new Map(),out=[];
  for(const {x,y} of cells){
    if(!groups.has(x[0]))groups.set(x[0],{x,spans:[]});
    groups.get(x[0]).spans.push(y);
  }
  for(const {x,spans} of groups.values()){
    for(const y of column.merge(spans))out.push({x,y});
  }
  return out;
}

function corners(a,b,hw,hh){
  return Math.hypot(Math.max(0,distance(a.x,b.x)-hw),Math.max(0,distance(a.y,b.y)-hh));
}

function pack(brakes,powers,width,height,round=true,limit=24,gap=0){
  const counts={visited:0,unresolved:0};
  function apart(a,b,battery){
    const w=battery?width/2:0,h=battery?height/2:0,r=(battery?75:150)+gap;
    if(round)return corners(a,b,w,h)>=r-1e-7;
    return distance(a.x,b.x)>=r+w-1e-7||distance(a.y,b.y)>=r+h-1e-7;
  }
  function visit(boxes,level){
    counts.visited++;
    const [a,b,p]=boxes;
    if(!apart(a,b,false)||!apart(a,p,true)||!apart(b,p,true))return null;
    if(level===limit){
      counts.unresolved++;
      return boxes;
    }
    let length=-1,index,axis;
    for(let i=0;i<3;i++)for(const k of ['x','y']){
      const [u,v]=boxes[i][k];
      if(v-u>length){length=v-u;index=i;axis=k;}
    }
    const [lo,hi]=boxes[index][axis],mid=(lo+hi)/2;
    for(const part of [[lo,mid],[mid,hi]]){
      const child=boxes.slice();
      child[index]={...child[index],[axis]:part};
      const result=visit(child,level+1);
      if(result)return result;
    }
    return null;
  }
  for(const p of powers){
    const options=brakes.filter(b=>apart(b,p,true));
    for(const [i,a] of options.entries())for(let j=i;j<options.length;j++){
      const survivor=visit([a,options[j],p],0);
      if(survivor)return {...counts,survivor};
    }
  }
  return {...counts,survivor:null};
}
function run({n,first,second,extra,control}){
  const p=profiles.find(v=>v.id==='short'),items=front.layout(p,0);
  const plane=items[7].centre[2]-27.45;
  for(const i of [7,8]){
    assert.deepEqual(items[i].mm,[150,150,54.9]);
    assert.equal(items[i].centre[2],plane+27.45);
  }
  assert.deepEqual(items[4].mm,[76.2,152.4,71.12]);
  assert.equal(items[4].centre[2],plane+35.56);
  const arms=vertices(p,first,n,plane,true);
  const spans=column.merge(arms.map(v=>column.exclude(...v,30)).filter(Boolean));
  assert.deepEqual(spans,control);
  const points=vertices(p,[model.standing(),...poses,...first,...second,...extra],n,plane);
  const step={dx:1,dz:2};
  const brakes=project(allowed(points,step));
  const {upper}=farthest(brakes);
  const checks=[];
  for(const [width,height] of [[76.2,152.4],[152.4,76.2]]){
    const powers=project(allowed(points,{...step,width,height,depth:71.12,round:false}));
    const result=pack(brakes,powers,width,height,true,36);
    const withGap=result.survivor?pack(brakes,powers,width,height,true,36,3):null;
    checks.push({width,height,regions:powers.length,...result,withGap});
  }
  return {control:spans,points:points.length,brakeRegions:brakes.length,upper,checks};
}
if(require.main===module)process.stdout.write(JSON.stringify(run(JSON.parse(fs.readFileSync(0,'utf8')))));
module.exports={vertices,complement,allowed,distance,farthest,project,pack};
