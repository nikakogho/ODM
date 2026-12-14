'use strict';
const fs=require('node:fs');
const {simulate}=require('../desk/rig-panels');
const {audit}=require('./rig_audit');
const {profiles}=require('../project/rig-profiles.json');

// Same scoring as rig_replay.js with an explicit profile argument.
function score(profile,pose,options){
  const {panels,body,scores}=simulate(profile,pose,'wrap',options);
  if(scores.length!==6 || panels.length!==6 || new Set(scores.map(s=>s.name)).size!==6)
    throw Error('Unexpected panel count');
  const result={};
  for(const key of ['elongation','shortening','drift']){
    if(!scores.every(s=>Number.isFinite(s[key])))throw Error('Invalid edge score');
    const worst=scores.reduce((a,b)=>a[key]>=b[key]?a:b);
    result[key]=worst[key];
    result[key+'Panel']=worst.name;
  }
  const hits=audit(panels,body);
  for(const key of ['body','self','other','degenerate'])result[key]=hits[key].length;
  result.drifted=scores.some(s=>s.drift>1e-7);
  result.regions=Object.fromEntries(scores.map(s=>[s.name,{
    body:hits.body.includes(s.name),self:hits.self.includes(s.name),other:hits.other.includes(s.name),
    drifted:s.drift>1e-7,drift:s.drift,elongation:s.elongation,shortening:s.shortening
  }]));
  return result;
}
if(require.main===module){
  const {frames,options}=JSON.parse(fs.readFileSync(0,'utf8'));
  const results=Object.fromEntries(profiles.map(p=>[p.id,frames.map(q=>score(p,q,options))]));
  process.stdout.write(JSON.stringify(results));
}
module.exports={score};
