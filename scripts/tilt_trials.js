'use strict';
const fs=require('node:fs'),m=require('../desk/rig-model'),bands=require('../desk/rig-bands');
const fixed=require('../desk/fixed'),space=require('../desk/pack-size'),front=require('./belt_front');
const {dimensions}=require('./pack_motion'),{shifted}=require('./pack_height');
const {profiles}=require('../project/rig-profiles'),{poses}=require('../project/rig-poses');
const {windows}=require('./rise_windows'),{rotate}=require('./pack_rear');
const {change,radius,pad}=require('./box_shift'),c=require('../desk/carried');
const labels=['pitch','yaw','roll'];
// Work only on triangles close enough to reach even the enlarged pair.
// Use the local frame of the unperturbed pair. Retain whole triangles for clipping.
function nearby(pair,part,scale,padding){
  const origin=m.mix(pair[0].center,pair[1].center,.5),[a,b,c]=pair[0].axes;
  const [x,y,z]=pair[0].half;
  const X=x+m.len(m.sub(pair[0].center,pair[1].center))/2+padding/scale;
  const Y=y+padding/scale,Z=z+padding/scale;
  const p=part.positions,mask=[],indices=[],f=part.indices;
  let common=63;
  for(let i=0;i<p.length;i+=3){
    const dx=p[i]-origin[0],dy=p[i+1]-origin[1],dz=p[i+2]-origin[2];
    const u=a[0]*dx+a[1]*dy+a[2]*dz,v=b[0]*dx+b[1]*dy+b[2]*dz,w=c[0]*dx+c[1]*dy+c[2]*dz;
    const code=(u>X?1:u< -X?2:0)|(v>Y?4:v< -Y?8:0)|(w>Z?16:w< -Z-140/scale?32:0);
    mask.push(code);common&=code;
  }
  if(common)return null;
  const positions=[],seen=new Map();
  for(let i=0;i<f.length;i+=3){
    if(mask[f[i]]&mask[f[i+1]]&mask[f[i+2]])continue;
    for(let j=i;j<i+3;j++){
      const k=f[j];
      if(!seen.has(k)){
        seen.set(k,positions.length/3);
        positions.push(p[3*k],p[3*k+1],p[3*k+2]);
      }
      indices.push(seen.get(k));
    }
  }
  return indices.length?{name:part.name,positions,indices}:null;
}
function compare(pair,parts,scale,full=false){
  const r=radius(pair,scale),padding=pad(r,2,5);
  const close=full?parts:parts.map(p=>nearby(pair,p,scale,padding+1e-4)).filter(Boolean);
  if(!close.length)return {};
  const out={};
  for(const [key,d] of [['control',0],['slide1',1],['slide5',5],['bound',padding]]){
    const boxes=change(pair,scale,0,0,0,d).map(rotate);
    for(const part of close){
      const hits=boxes.flatMap(b=>windows(b,part,scale));
      if(!hits.length)continue;
      if(hits.some(([l,h])=>l>=0||h>139.3))throw Error('Unexpected interval');
      (out[key]??={})[part.name]=Math.max(out[key]?.[part.name]||0,...hits.map(v=>v[1]));
    }
  }
  // No pose with this rotation and translation range escapes the larger envelope.
  if(!full&&(!out.bound||Math.max(...Object.values(out.bound))<=11))return out;
  for(const [axis,label] of labels.entries())for(const angle of [-2,-.5,.5,2]){
    const boxes=change(pair,scale,axis,angle,11);
    for(const part of close)if(boxes.some(b=>c.crosses(b,part))){
      (out.turns??={})[label+angle]??=[];
      out.turns[label+angle].push(part.name);
    }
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
      const pair=shifted(space.base(p,q,scene,neutral,mode),p,dimensions.turned,1);
      out[mode]=compare(pair,parts,p.stature/640);
    }
    return out;
  });
}
if(require.main===module){
  const {tasks,n,frames,id}=JSON.parse(fs.readFileSync(0,'utf8'));
  const input=frames.map(q=>q==='standing'?m.standing():typeof q==='string'?poses.find(p=>p.id===q):q);
  const rows=tasks?tasks.map(p=>run(p,input,n)):run(profiles.find(p=>p.id===id),input,n);
  process.stdout.write(JSON.stringify(rows));
}
module.exports={nearby,compare,run};
