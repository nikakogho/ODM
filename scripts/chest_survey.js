'use strict';
const fs=require('node:fs');
const model=require('../desk/rig-model'),bands=require('../desk/rig-bands');
const {audit}=require('./rig_audit'),{bodyAt,tally}=require('./rig_arms');

function check(p){
  const pose=model.standing(),g=model.shape(p,pose);
  const scene=bands.simulate(p,pose);
  const chest=scene.zones.filter(v=>v.name==='Chest');
  if(chest.length!==1)throw Error('Missing chest band');
  const row={};
  for(const [name,factor] of [['original',1],['narrow',.85],['wide',1.15]]){
    const body=bodyAt(scene.body,g,factor);
    const hits=new Set();
    if(audit(chest,body).body.length){
      for(const part of body){
        if(name==='original'||/ (arm|forearm)$/.test(part.name)){
          if(audit(chest,[part]).body.length)hits.add(part.name);
        }else if(row.original.has(part.name))hits.add(part.name);
      }
      if(!hits.size)throw Error('Missing crossing attribution');
    }
    row[name]=hits;
  }
  return row;
}
function summarize(rows){
  const surfaces=[...new Set(rows.flatMap(r=>Object.values(r).flatMap(set=>[...set])))];
  return {n:rows.length,any:tally(rows,v=>v.size),
    upperArm:tally(rows,v=>v.has('L arm')||v.has('R arm')),
    bySurface:Object.fromEntries(surfaces.map(s=>[s,tally(rows,v=>v.has(s))]))};
}
if(require.main===module){
  const profiles=JSON.parse(fs.readFileSync(0,'utf8'));
  process.stdout.write(JSON.stringify(summarize(profiles.map(check))));
}
module.exports={check,summarize};
