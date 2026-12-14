'use strict';
const fs=require('node:fs'),m=require('../desk/rig-model'),hand=require('../desk/hand');
const {profiles}=require('../project/rig-profiles'),{rotate}=require('./hip_cases');
const {crossingFaces}=require('./rig_audit');
const {bounds}=require('./shoulder_map');
function parts(p,q,arms,hands,n){
  const result={};
  for(const [key,pose] of [['original',q],['midpoint',hand.centered(q,arms)]]){
    const g=m.shape(p,pose),body=m.figure(g,n,.25,true).body.filter(z=>hand.distal(z));
    for(const [k,v] of [[key,body],[key+'Turn',hand.apply({body},g,hands).body]])
      result[k]=v.map(mesh=>({mesh,...bounds(mesh)}));
  }
  return result;
}
function inspect(g,targets,n,drop){
  const bands=m.figure(g,n,drop,true).zones.filter(z=>z.name.endsWith(' thigh band'));
  const row=Object.fromEntries(Object.keys(targets).map(k=>[k,[]]));
  for(const band of bands){
    const box=bounds(band);
    for(const [key,items] of Object.entries(targets))for(const part of items){
      if(part.hi.some((v,i)=>v<box.lo[i]-1e-7||part.lo[i]>box.hi[i]+1e-7))continue;
      if(crossingFaces(band,[part.mesh]).length)row[key].push(band.name[0]+' / '+part.mesh.name);
    }
  }
  return row;
}
function run(batch){
  const out=[];
  for(const {poses,turns,clip,arms,hands,flagged} of batch)for(const p of profiles){
    const base=m.shape(p,poses.waist),first=parts(p,poses.waist,arms,hands,28);
    const original=inspect(base,first,28,.25),lowest=inspect(base,first,28,.5);
    const row={clip,flagged,original,lowest,checks:[]};
    if([original,lowest].some(group=>Object.values(group).some(v=>v.length))){
      for(const n of [28,56]){
        const models=n===28?first:parts(p,poses.waist,arms,hands,n);
        for(const [k,q] of Object.entries(poses)){
          const g=m.shape(p,q);
          for(const form of [g,rotate(g,turns[k])]){
            row.checks.push({lower:inspect(form,models,n,.25),lowest:inspect(form,models,n,.5)});
          }
        }
      }
    }
    out.push(row);
  }
  return out;
}
if(require.main===module)process.stdout.write(JSON.stringify(run(JSON.parse(fs.readFileSync(0,'utf8')))));
module.exports={parts,inspect,run};
