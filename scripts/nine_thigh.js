'use strict';
// Lower-local depth exclusions for a pair at equal height, facing forward.
const fs=require('node:fs'),assert=require('node:assert/strict');
const m=require('../desk/rig-model'),bands=require('../desk/rig-bands'),curve=require('../desk/belt-curve');
const trial=require('./nine_boxes'),{merge}=require('./nine_column');
const {profiles}=require('../project/rig-profiles'),{poses}=require('../project/rig-poses');

function exclude(x,y,z,lo,hi){
  // The two 150 mm circles share one 303 mm width. Each can move at most
  // 1.5 mm either side of +/-75 mm even with no centre gap.
  const dx=Math.abs(Math.abs(x)-75)+1.5,dy=Math.max(Math.abs(y-lo),Math.abs(y-hi));
  if(Math.hypot(dx,dy)>74.9)return null;
  return [z-27.35,z+27.35];
}

function run({id,n,frames,extra=[]}){
  const p=profiles.find(v=>v.id===id),w=curve.reference(p,n);
  const samples=[m.standing(),...poses,...extra].map((q,j)=>{
    const scene=trial.drawing(p,q,n,w,.5),s=m.shape(p,q).spine;
    const points=[];
    for(const part of [...scene.body,...scene.panels,...scene.zones.filter(bands.primary)]){
      const v=part.positions;
      for(let i=0;i<v.length;i+=3){
        const r=m.mul(m.sub(v.slice(i,i+3),s.o),p.stature/640);
        if(Math.abs(r[0])<=152&&r[1]>=-330&&r[1]<=130&&r[2]>=-110&&r[2]<=560)
          points.push({name:part.name,v:r});
      }
    }
    return {points,id:j<17?q.id:null};
  });
  assert.equal(samples.length,17+extra.length);
  return frames.map(({kg,R,depths})=>{
    const cells=Array.from({length:100},()=>[]);
    const hits=depths.map(()=>[]);
    let reference;
    for(const [index,s] of samples.entries()){
      if(index===17)reference=cells.map(merge);
      if(index%16===0)for(let i=0;i<cells.length;i++)cells[i]=merge(cells[i]);
      const names=depths.map(()=>new Set());
      for(const {name,v} of s.points){
        // Inverse of the joint-relative foot registration used for balance.
        const [x,y,z]=R.map(row=>m.dot(row,v));
        if(z< -70||z>520||Math.abs(x)>150||y< -275||y>75)continue;
        for(let i=Math.max(0,Math.floor((-y-75)/2));i<100&&-2*i>=y-75;i++){
          const span=exclude(x,y,z,-2*i-2,-2*i);
          if(span)cells[i].push(span);
        }
        const span=exclude(x,y,z,-100,-100);
        if(span&&index<17)depths.forEach((d,j)=>{if(d>=span[0]&&d<=span[1])names[j].add(name);});
      }
      for(const [i,row] of names.entries())if(row.size)hits[i].push({pose:s.id,parts:[...row].sort()});
    }
    return {kg,hits,reference:reference||cells.map(merge),spans:cells.map(merge)};
  });
}
if(require.main===module)process.stdout.write(JSON.stringify(run(JSON.parse(fs.readFileSync(0,'utf8')))));
module.exports={run,exclude};
