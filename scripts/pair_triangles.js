'use strict';
// Collect only triangles whose bounding box touches the candidate region.
// Each record keeps a frame, a part and a triangle index for replay.
const fs=require('node:fs'),m=require('../desk/rig-model'),bands=require('../desk/rig-bands');
const front=require('./belt_front'),{profiles}=require('../project/rig-profiles');
const region=[
  [[-155,20,125],[155,260,280]],
  [[-55,200,130],[55,345,205]],
  [[140,125,-85],[270,225,55]],
  [[-270,125,-85],[-140,225,55]]
];
function separate(code){
  for(let r=0;r<region.length;r++)if(((code>>>(r*6))&63)===0)return false;
  return true;
}
function gather(n,frames,offset,emit){
  const p=profiles.find(v=>v.id==='short'),ref=front.reference(p,n),mm=p.stature/640;
  let labels;
  for(const [index,pose] of frames.entries()){
    const scene=front.scenes(p,pose,n,ref,[13.5])['13.5'],s=m.shape(p,pose).spine;
    const parts=[...scene.body,...scene.panels,...scene.zones.filter(bands.primary)];
    const names=parts.map(v=>v.name);
    if(labels&&JSON.stringify(names)!==JSON.stringify(labels))throw Error('Changed mesh order');
    labels=names;
    for(const [which,part] of parts.entries()){
      const v=part.positions,f=part.indices,points=[],out=[];
      let mask=(1<<(6*region.length))-1;
      for(let j=0;j<v.length;j+=3){
        const d=m.sub([v[j],v[j+1],v[j+2]],s.o);
        const point=[mm*m.dot(d,s.x),mm*m.dot(d,s.y),mm*m.dot(d,s.z)];
        let code=0;
        for(let r=0;r<region.length;r++)for(let k=0;k<3;k++){
          if(point[k]<region[r][0][k])code|=1<<(6*r+2*k);
          if(point[k]>region[r][1][k])code|=2<<(6*r+2*k);
        }
        points.push(point);out.push(code);mask&=code;
      }
      if(separate(mask))continue;
      for(let j=0;j<f.length;j+=3){
        const a=f[j],b=f[j+1],c=f[j+2];
        if(!separate(out[a]&out[b]&out[c]))emit(index+offset,which,j/3,points[a],points[b],points[c]);
      }
    }
  }
  return labels;
}
if(require.main===module){
  const {n,frames,offset,file}=JSON.parse(fs.readFileSync(0,'utf8'));
  const poses=frames||[m.standing(),...require('../project/rig-poses').poses];
  const stream=fs.openSync(file,'wx'),buffer=new Float64Array(12*8192);
  let count=0,cursor=0;
  function flush(){
    if(cursor&&fs.writeSync(stream,buffer,0,cursor*8)!==cursor*8)throw Error('Incomplete write');
    cursor=0;
  }
  const labels=gather(n,poses,offset,(i,j,k,a,b,c)=>{
    buffer.set([i,j,k],cursor);buffer.set(a,cursor+3);buffer.set(b,cursor+6);buffer.set(c,cursor+9);
    count++;cursor+=12;
    if(cursor===buffer.length)flush();
  });
  flush();fs.closeSync(stream);
  process.stdout.write(JSON.stringify({n,offset,frames:poses.length,count,labels,region}));
}
module.exports={region,gather};
