'use strict';
// Re-evaluate only the baseline conflicts. Changing the cross-section orientation
// must leave hip and knee positions, the shin, and the foot unchanged.
const fs=require('node:fs'),m=require('../desk/rig-model'),legs=require('../desk/leg-audit');
const {profiles}=require('../project/rig-profiles');
function rotate(g,angles){
  return {...g,sides:g.sides.map((side,i)=>{
    const {o,x,y,z}=side.thigh,a=angles[i];
    const hint=m.sub(m.mul(x,Math.cos(a)),m.mul(z,Math.sin(a)));
    return {...side,thigh:m.frame(o,y,hint)};
  })};
}
function inspect(g,n,drop){
  const {bands,thighs,left,right}=legs.inspect(m.figure(g,n,drop,true));
  const hits=left.map(name=>'L / '+name).concat(right.map(name=>'R / '+name));
  if(bands)hits.push('Both bands');
  return {hits,thighs};
}
function run(batch){
  const results=[];
  for(const {poses,turns,clip} of batch)for(const p of profiles){
    const control=inspect(m.shape(p,poses.waist),28,.25);
    if(control.hits.length===0)continue;
    const row={clip,control,checks:[]};
    for(const [k,q] of Object.entries(poses)){
      const g=m.shape(p,q),twisted=rotate(g,turns[k]);
      for(const n of [28,56])for(const [mode,form] of [['fixed',g],['weighted',twisted]]){
        row.checks.push({k,n,mode,lower:inspect(form,n,.25),lowest:inspect(form,n,.5)});
      }
    }
    results.push(row);
  }
  return results;
}
if(require.main===module)process.stdout.write(JSON.stringify(run(JSON.parse(fs.readFileSync(0,'utf8')))));
module.exports={inspect,rotate,run};
