'use strict';
// Static observations, joint-aligned just like frame_fit.js.
const assert=require('node:assert/strict'),fs=require('node:fs');
const g=require('./guided_fit'),m=require('../desk/rig-model');
const {profiles}=require('../project/rig-profiles');
const zero=[0,0,0],I=[[1,0,0],[0,1,0],[0,0,1]];

function inside(a,b,centre,mm){
  let start=0,end=1;
  for(let k=0;k<3;k++){
    const x=a[k]-centre[k],v=b[k]-a[k],h=mm[k]/2;
    if(Math.abs(v)<1e-10){if(Math.abs(x)>=h)return false;continue;}
    const l=(-h-x)/v,r=(h-x)/v;
    start=Math.max(start,Math.min(l,r));
    end=Math.min(end,Math.max(l,r));
    if(end-start<=1e-10)return false;
  }
  return true;
}

function check(model,{segments,boxes,frames},projected=true){
  const groups=Object.entries(model.groups).map(([key,items])=>({key,items,rec:g.init()}));
  const counts={body:0,boxes:0,wall:0}, witnesses={};
  for(const j of [0,1]){
    assert.ok(m.len(m.sub(model.rear[j],segments[5*j][0]))<1e-7);
  }
  for(const f of frames){
    const links=[];
    for(const j of [0,1]){
      const [under,out,rise,low,high]=segments.slice(5*j,5*j+5);
      links.push(under,out,rise,projected?[low[0],f.contacts[j]]:low,projected?[high[0],f.contacts[j+2]]:high,
                 [high[0],f.anchors[j]]);
    }
    let hit=0;
    for(const {key,items,rec} of groups){
      const mask=g.inspect(items,f,links,zero,key==='legs'?I:f.upper,rec);
      hit|=mask;
      if(mask&63)witnesses.body??={i:f.t,key,contacts:rec.witness.slice()};
      if(mask&64)witnesses.wall??={i:f.t,key,part:rec.wallPart};
    }
    if(hit&63)counts.body++;
    if(hit&64)counts.wall++;
    let crossed=false;
    for(const [k,link] of links.entries()){
      const [a,b]=link.map(v=>f.upper.map(axis=>m.dot(v,axis)));
      for(const [index,centre,mm] of boxes)if(inside(a,b,centre,mm)){
        crossed=true;
        witnesses.boxes??={i:f.t,link:k,box:index};
      }
    }
    if(crossed)counts.boxes++;
  }
  return {samples:frames.length,counts,witnesses,
          armGapMm:Math.min(...groups.flatMap(v=>v.rec.gap)),
          floorMm:Math.min(...groups.map(v=>v.rec.floor)),
          wallMm:Math.min(...groups.map(v=>v.rec.wall))};
}

if(require.main===module){
  const input=JSON.parse(fs.readFileSync(0,'utf8'));
  const profile=profiles.find(v=>v.id===input.shape);
  const result=[32,64].map(n=>{
    const model=g.shape(profile,n);
    return {mesh:n,projected:check(model,input),fixed:check(model,input,false)};
  });
  console.log(JSON.stringify(result));
}
module.exports={inside,check};
