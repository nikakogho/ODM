'use strict';

// Direction data stay in memory. Only scores and crossing counts leave this process.
const fs=require('node:fs');
const {simulate}=require('../desk/rig-panels');
const {audit}=require('./rig_audit');
const profile=require('../project/rig-profiles.json').profiles.find(p=>p.id==='middle');
const {poses}=require('../project/rig-poses.json');

function score(pose,options,layout){
  const {panels,body,scores}=simulate(profile,pose,layout,options);
  if(scores.length!==6||panels.length!==6)throw Error('Unexpected panel count');
  const result={};
  for(const key of ['elongation','shortening','drift']){
    if(!scores.every(v=>Number.isFinite(v[key])))throw Error('Invalid edge score');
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
  const {frames,options,layouts}=JSON.parse(fs.readFileSync(0,'utf8'));
  const data={};
  for(const layout of layouts){
    const pooled=Object.fromEntries(poses.map(p=>[p.id,score(p,options,layout)]));
    const actual=frames.map(p=>score(p,options,layout));
    data[layout]={pooled,actual};
  }
  process.stdout.write(JSON.stringify(data));
}
