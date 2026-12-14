'use strict';
const fs=require('node:fs'),m=require('../desk/rig-model'),b=require('../desk/rig-bands');
const {profiles}=require('../project/rig-profiles'),{step}=require('./band_order');
const {reference,scenes}=require('./belt_front'),{waist}=require('../desk/waist-rims');
const {targets}=require('./shoulder_map'),{trace}=require('./belt_map'),{audit}=require('./rig_audit');
const gear=require('../desk/fixed'),carried=require('../desk/carried');
const {vector}=require('./path_axis'),{scores}=require('./share_grid');

function inspect(p,scene,base){
  const {panels,body,zones}=scene;
  const changed=[waist(scene),...panels.filter(v=>v.name.endsWith('front'))];
  const other=[...body,...zones.filter(b.primary),...panels].filter(z=>!changed.includes(z));
  const boxes=gear.follow(base.gear,gear.sample(scene),gear.scale(p),true);
  const test=audit(changed,[]),hits=test.self.map(k=>k+' / fold');
  if(test.degenerate.length)throw Error('Collapsed surface');
  const staticParts=targets(other);
  for(const [i,part] of changed.entries()){
    const obstacles=staticParts.concat(targets(changed.slice(i+1)));
    for(const k of Object.keys(trace(part,obstacles)))hits.push(part.name+' / '+k);
    for(const [j,box] of boxes.entries())if(carried.crosses(box,part))hits.push(part.name+' / box '+(j+1));
  }
  return {hits:hits.sort(),...scores(vector(p,panels),base.lengths)};
}
function run(p,frames,n,amounts){
  const ref=reference(p,n),rest=scenes(p,m.standing(),n,ref,amounts),base={};
  for(const k of amounts)base[k]={gear:gear.reference(p,rest[k]),lengths:vector(p,rest[k].panels)};
  return frames.map(q=>{
    const versions=q.id==='stand'?rest:scenes(p,q,n,ref,amounts);
    return Object.fromEntries(amounts.map(k=>[k,inspect(p,versions[k],base[k])]));
  });
}
if(require.main===module){
  const {mode,tasks,n,frames,variants}=JSON.parse(fs.readFileSync(0,'utf8'));
  process.stdout.write(JSON.stringify(tasks.map(t=>mode==='recorded'?
    run(profiles.find(p=>p.id===t.id),frames.slice(t.start,t.end),n,variants):
    run(t,[m.standing(),step],n,variants))));
}
module.exports={inspect,run};
