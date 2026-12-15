'use strict';
// Only compare the same arm configurations when they clear the wall in every state.
const fs=require('node:fs'),assert=require('node:assert/strict');
const g=require('./guided_fit'),v=require('./nine_via'),{arms}=require('./nine_ends');
const {profiles}=require('../project/rig-profiles');
const {shape,groups,trials,radius}=JSON.parse(fs.readFileSync(0,'utf8'));
const profile=profiles.find(q=>q.id===shape),model=g.shape(profile,64);
const checks=trials.map(t=>v.build(t,radius));
const results=groups.map(({label,times,poses})=>{
  const counts=checks.map(v.stat),common=checks.map(v.stat);
  let persistent=0,low=0,high=0,first=null;
  for(const [i,q] of poses.entries()){
    const items=arms(model,profile,q);
    const hits=checks.map(fn=>fn(items));
    hits.forEach((hit,j)=>{if(hit)v.record(counts[j],hit,times[i]);});
    if(!hits.every(Boolean))continue;
    hits.forEach((hit,j)=>v.record(common[j],hit,times[i]));
    if(hits.every(h=>h.any)){
      persistent++;
      if(hits.every(h=>h.low))low++;
      if(hits.every(h=>h.high))high++;
      first??={index:times[i],hits};
    }
  }
  assert.ok(low<=persistent&&high<=persistent);
  return {label,counts,common,persistent,low,high,first};
});
console.log(JSON.stringify(results));
