'use strict';
const fs=require('node:fs'),m=require('../desk/rig-model'),b=require('../desk/rig-bands');
const raw=require('../desk/rig-panels'),rim=require('../desk/waist-rims'),curve=require('../desk/belt-curve');
const shape=require('../desk/shoulder-shape'),{standing}=require('../desk/thigh-choice');
const {height}=require('../project/belt-joint'),{poses}=require('../project/rig-poses');
const {inspect,reference}=require('./waist_rims'),{crossingFaces}=require('./rig_audit');

function scene(p,q,n,weights,drop){
  const g=m.shape(p,q);
  const base=raw.simulate(p,q,'wrap',{iterations:12,resolution:n,...b.combined,drop});
  return {g,current:curve.change(shape.apply(rim.build(base,g,true),g,'medium'),weights,height)};
}
function assess(p,n,drop,actions){
  const weights=curve.reference(p,n),result={};
  let rest;
  for(const q of [m.standing(),...actions]){
    const {g,current}=scene(p,q,n,weights,drop);
    if(q.id==='stand')rest=reference(p,current);
    const r=inspect(p,g,current,rest);
    const pairs=[];
    for(const part of [...current.panels,...current.zones.filter(b.primary)]){
      if(!r.issues.includes(part.name))continue;
      for(const body of current.body)if(crossingFaces(part,[body]).length)pairs.push(part.name+' / '+body.name);
    }
    const growth=Math.max(...current.scores.filter((_,i)=>current.panels[i].family==='lower').map(v=>v.elongation));
    result[q.id]={harness:r.harness,gear:r.gear,growth,pairs,
      issues:[...r.issues,...r.detail,...r.hip.map(v=>v+' / Waist'),...r.upper.map(v=>v+' / Waist')]};
  }
  return result;
}
function select(p){
  const baseline=standing(p);
  return {baseline,fine:standing(p,1.2,0,56),round:standing(p,1),narrow:standing(p,1.3),
    closer:standing(p,1.2,-2),wider:standing(p,1.2,2)};
}
function replay(p,n){
  return {lower:assess(p,n,.25,poses),lowest:assess(p,n,.5,poses)};
}
if(require.main===module){
  const {profiles,n}=JSON.parse(fs.readFileSync(0,'utf8'));
  process.stdout.write(JSON.stringify(profiles.map(p=>n?replay(p,n):select(p))));
}
module.exports={scene,assess,select,replay};
